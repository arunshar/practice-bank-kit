# m087: Design answer for an online code judge with a contest leaderboard

**Short version:** Save each submission before you confirm it, then judge it through a queue on a separate pool of sandbox hosts. Run each submission in a fresh microVM with no network. Store verdicts and standings in PostgreSQL, and serve ranks from a Redis sorted set that you can rebuild at any time.

**What the source expects:** It names a sandbox per submission with limits on CPU, memory and wall-clock time. It names a queue with a pool of workers and a retry after a timeout that is safe to repeat. Source code goes to an object store and results go to a relational database. The leaderboard is a Redis sorted set with a time-based tie break, with shards for global contests. This design uses all of these.

All numbers here are design assumptions, because the source gives none. Say them aloud and let the interviewer change them.

**Plan for 45 minutes:** Spend 10 minutes on scope, scale, the API and the main tables. Then give 15 minutes to the judging half and 15 minutes to the leaderboard half, and keep 5 for failures and trade-offs. The source reports that the leaderboard half often gets too little time, so move on when the first 10 minutes are over.

**Practice drill:** The source suggests a 15-minute version with a timer: 5 minutes for requirements and schema, 5 for the submission path and 5 for the leaderboard.

## **Clarify:**

Ask these questions first, and state the default that you will use:

1. How big is the largest contest? The default is 100,000 participants for 90 minutes with 4 problems.
2. How fast must a verdict arrive? The default is a 95th percentile under 10 seconds, and up to 30 seconds in a burst.
3. How does scoring work? The default is points first and then a time penalty, with 300 seconds for each wrong attempt on a solved problem.
4. Does queue delay affect the score? It does not, because the score uses the time when the server received the code.
5. Must the leaderboard be exact while the contest runs? It may lag by about 5 seconds. The final ranking must be exact.
6. Which languages are needed? The default is C++, Java and Python.

**Functional scope:** Users submit code, get a verdict, join a contest, and read the top of the leaderboard and their own rank. Admins can judge a problem again.

**Quality goals:** These are listed in priority order.

1. Untrusted code never reaches our data or another user's run.
2. A confirmed submission is never lost.
3. Each submission has one official verdict at a time.
4. Practice traffic cannot slow down a contest.

## **Scale:**

**Practice traffic:** 500,000 users x 4 submissions = 2,000,000 per day. Dividing by 86,400 seconds gives about 23 per second. A peak of 5 times the average is about 116 per second.

**Contest traffic:** 100,000 users x 6 submissions = 600,000 in 5,400 seconds. The average is about 111 per second. We design for a burst of 1,000 per second for 60 seconds.

**Judge capacity:** Each submission needs 3 core-seconds, so one slot (one physical core) finishes 1/3 of a submission per second.

- The contest average needs 111 x 3 = 333 slots.
- Serving the full burst with no queue needs 1,000 x 3 = 3,000 slots.
- With a queue, let C be the completed submissions per second. The backlog after 60 seconds is (1,000 - C) x 60, and the last person waits for backlog / C seconds.
- A wait of 30 seconds gives (1,000 - C) x 60 = 30C, so C is about 667 per second. That needs about 2,000 slots.

**Hosts:** A host with 32 physical cores offers 30 slots and keeps 2 cores for itself. 2,000 / 30 is about 67 hosts. We run 80 hosts during a contest, which is 2,400 slots or 800 submissions per second. The burst backlog is then 200 x 60 = 12,000, and the longest wait is 12,000 / 800 = 15 seconds.

**Loss of one zone:** With three zones, about 53 hosts remain. They finish about 530 per second. The backlog reaches 470 x 60 = 28,200, and the longest wait is about 53 seconds. This misses the goal but loses no work, so we accept it.

**Practice pool:** 116 x 3 = 348 slots, which is 12 hosts. We run 16.

**Storage:** 2,000,000 submissions x 5 KB of source is 10 GB per day, or about 3.7 TB per year. This goes to object storage. Result rows at 500 bytes add 1 GB per day. Tests for 3,000 problems at 10 MB each take 30 GB, so every judge host can cache all of them on a local disk.

**Leaderboard:** 100,000 members at about 100 bytes each take about 10 MB, so one contest fits on one Redis node. At most 400,000 solves can raise a score, which averages 74 writes per second. If every participant reads their rank every 10 seconds, that is 10,000 reads per second.

**Conclusion:** Compute for running code is the expensive part. The leaderboard is small, and its hard part is correctness.

## **API:**

```text
POST /v1/submissions
  header: Idempotency-Key
  body:   {problem_id, language, source, contest_id?}
  202:    {submission_id, status: "queued", received_at}
  403 contest closed or not registered | 413 source over 64 KB | 429 too many

GET  /v1/submissions/{id}
  200: {status, verdict?, failed_test?, cpu_ms?, memory_kb?, compile_log?}

GET  /v1/submissions/{id}/events        server-sent events, one per status change

GET  /v1/contests/{id}/leaderboard?page=1
  200: {as_of, state: "live"|"provisional"|"final", rows: [{rank, user, points, penalty_s}]}

GET  /v1/contests/{id}/leaderboard/me   {rank, points, penalty_s, as_of}

GET  /v1/contests/{id}/leaderboard/friends
  200: {as_of, rows: the top ten friends in the contest, plus the caller}

POST /v1/admin/problems/{id}/rejudge    {test_version, reason}
```

The submit call returns 202 because judging happens later. A retry with the same key returns the first submission. The `as_of` field tells the user how fresh the ranking is.

## **Data model:**

PostgreSQL is the source of truth. Object storage holds source code and test files. Redis holds only data that we can rebuild.

```text
problem(problem_id, points, cpu_limit_ms, memory_limit_mb, active_test_version)
test_set(problem_id, version, object_key, checksum, checker_id)
contest(contest_id, starts_at, ends_at, state)
registration(contest_id, user_id)

submission(submission_id, user_id, problem_id, contest_id?, language,
           source_key, received_at, seq, idempotency_key,
           status, verdict, generation, test_version)
  unique(user_id, idempotency_key)
  index(contest_id, user_id, seq), index(problem_id, submission_id)

judge_result(submission_id, generation, attempt_id, verdict, failed_test,
             cpu_ms, memory_kb, host_id, finished_at)
  unique(submission_id, generation)

standing(contest_id, user_id, points, penalty_s, version, per_problem_json)
  primary key(contest_id, user_id)

outbox(event_id, type, key, payload, published_at)
```

- **`generation`:** It counts how many times we have asked for this submission to be judged. It lets us ignore results from an older request.
- **`seq`:** It is a server-assigned order. It breaks ties between two submissions with the same timestamp.
- **`outbox`:** A row here is written in the same transaction as the state change. A relay then publishes it, so the database and the queue cannot disagree for long.

## **Architecture:**

```text
 Client
   | submit                  | verdict events        | leaderboard reads
   v                         v                       v
+-------------+       +--------------+        +-------------+
| Submit API  |       | Event gateway|        | CDN, 2 s TTL|
+------+------+       +------^-------+        +------+------+
       | one transaction     |                       v
       v                     |                +-------------+
+-------------------+        |                | Rank API    |
| PostgreSQL        |        |                +------+------+
| submission, outbox|        |                       v
| result, standing  |        |                +-------------+
+--+-------------^--+        |                | Redis ZSET  |
   | relay       |           |                +------^------+
   v             |           |                       |
+--------------+ |    +------+-------+        +------+------+
| Queues       | |    | Verdict      +------->| Score       |
| contest      | +----+ service      | events | workers     |
| practice     |      +------^-------+        +-------------+
| rejudge      |             | result
+------+-------+             |
       | lease               |
=======|=====================|======== separate network and account
       v                     |
+----------------------------+-------+
| Judge host agent                   |
|  microVM: compile and run code     |
|  checker: compare output (outside) |
|  local cache of tests and images   |
+------------------------------------+
```

**Steps for one submission:**

1. The API checks the login, contest window, size and rate limit. It writes the source to object storage.
2. One transaction inserts the submission and an outbox row. The API then returns 202.
3. The relay publishes a job to the contest queue or the practice queue.
4. A judge host leases the job, starts a clean microVM, compiles the code and runs the tests.
5. The verdict service saves the result if the generation is still current. The same transaction writes a verdict event.
6. The event gateway tells the user. For a contest, a score worker updates the standing and then Redis.

## **Deep dives:**

### 1. Safe execution

Assume that every submission is an attack. It may fork without end, fill the disk, open a network connection, read hidden answers or try to escape.

**Choice:** Each submission gets its own microVM, restored from a prepared snapshot of the language image. A microVM has its own guest kernel, so a kernel bug inside the guest does not directly expose the host. We destroy it after the submission.

**Layers inside and around the microVM:**

- **Network:** The guest has no network device.
- **Files:** The root file system is read-only. Scratch space is a small in-memory disk with a size limit.
- **Limits:** Control groups cap CPU time, memory and the number of processes. The host also enforces a wall-clock limit, because a sleeping program uses no CPU time.
- **Output:** The host stops reading after a fixed size and returns an output limit verdict.
- **Identity:** The program runs as an unprivileged user, and a system call filter blocks calls that it does not need.
- **Secrets:** The guest holds no credentials. The host agent has a short-lived token that can only lease jobs, read tests and send results.

**How a container runs the code:** The interviewer may ask how Docker actually executes a submission. A container is a normal Linux process with a limited view and limited resources. It is not a small machine. These are the steps:

1. **Before the contest:** Each judge host pulls the language images, so no download happens during a run.
2. **Start:** The worker asks the Docker daemon for a container. The daemon passes the request to containerd, and a low-level runtime called runc sets up the process.
3. **Limited view:** runc puts the process in new namespaces. It then sees only its own process ids, mounts, host name and users. With the network set to none, it has only a loopback device.
4. **Files:** The image layers are mounted read-only through an overlay file system. A writable layer normally sits on top. For a judge, I make the whole root read-only, add a small in-memory disk for scratch files, and mount the source file read-only.
5. **Resources:** Control groups (cgroups) hold the limits. The CPU limit slows the process down, the memory limit makes the kernel kill it, and the process limit stops a fork bomb.
6. **Rights:** All capabilities are dropped, the user is not root, and gaining new rights is blocked. A seccomp filter checks each system call number and refuses the calls that the program does not need.
7. **Run:** runc starts the program. The worker writes the test input to it, reads a limited amount of output, and starts a wall-clock timer.
8. **Stop:** At the limit, the worker kills the container. Killing the first process of the container also kills all its children. The worker reads the exit state and the memory events, so it can tell a memory kill from a timeout.
9. **Cleanup:** The container and its scratch disk are deleted.

```text
docker run --rm -i --network none --read-only \
  --tmpfs /work:rw,exec,size=64m \
  --mount type=bind,source=/jobs/42,target=/src,readonly \
  --memory 256m --memory-swap 256m --cpus 1 --pids-limit 64 \
  --cap-drop ALL --security-opt no-new-privileges \
  --security-opt seccomp=judge.json --user 65534:65534 \
  judge-cpp:12 /judge/run
```

This command is an illustration, and I have not run it here. Two options are easy to miss. `-i` keeps the input open, so the worker can send the test data. Docker mounts a `--tmpfs` disk with `noexec` by default, so a compiled program in `/work` cannot start without `exec`. The scratch files also count toward the memory limit.

The key weakness is step 3: the process still calls the kernel of the host. A bug in that kernel can let hostile code out, and this is why the design uses a microVM.

**Choosing the sandbox:**

| Option | How it isolates | Cost | Good fit |
|---|---|---|---|
| Container with seccomp | Namespaces, cgroups and a system call filter on the host kernel | It starts fast and adds almost no CPU cost. A kernel bug reaches the host. | Trusted or internal code |
| nsjail | The same kernel features, set up by one small tool without a daemon | It starts fastest. The kernel is still shared, and we write the policy for each language. | Short native programs, or a second layer inside a guest |
| gVisor | A kernel written in user space answers most system calls | System calls and file access become slower, and some calls are missing. Pure computation is close to normal speed. | Container tools with a stronger wall |
| Firecracker | A microVM with its own guest kernel on hardware virtualization | It needs hosts with virtualization, plus guest images and kernels to maintain. Snapshots make the start fast. | Hostile code from strangers, as here |

**Does the language matter?** It changes the limits more than the wall.

- **C++:** The program makes few system calls, so a strict filter works. The compiler needs more memory and more files than the program, so compile and run have separate limits.
- **Java:** The virtual machine starts many threads, so a process limit of 64 may be too low. Its start time is large, so a snapshot with a warm runtime helps. The heap limit must stay below the memory limit.
- **Python:** Imports open many files, which is the slow case for gVisor. The time limit gets a larger factor, because the language is slower.

I keep one sandbox type for all languages, because one wall is easier to audit. A snapshot needs one extra step. Every restored guest starts from the same memory, so we give it fresh random seeds and the current time.

**Hidden answers:** The expected output never enters the guest. The host sends the test input, collects the output, and compares it outside the guest. A custom checker reads output from hostile code, so it runs in its own sandbox.

**Compilation:** The compiler also runs inside the guest. Source code can make a compiler use huge amounts of memory or include files from the machine.

**Between tests:** Each test starts a new process. We kill all remaining processes and clear the scratch space, so one test cannot pass data to the next.

**Fair timing:** We measure CPU time and give each run a full physical core. All contest hosts use the same hardware type. A reference program runs on every host at regular intervals, and a slow host leaves the pool. We stop a run at 110% of the CPU limit. When a run ends between 100% and 110%, we run it again and keep the better time. Each language has its own limit factor.

### 2. The judging pipeline

**No lost work:** The API confirms only after the database commit. The outbox relay may publish a job twice, but it will not skip one.

**Leases:** A worker holds a job for a short lease and renews it while it runs. If the host dies, the lease expires and another host takes the job. The job may therefore run twice.

**One official result:** The write below makes a second run harmless. Only the first result for the current generation changes the row.

```sql
UPDATE submission
SET status = 'done', verdict = :v
WHERE submission_id = :id AND generation = :g AND status <> 'done';
```

The service writes the `judge_result` row and the outbox event only when this update changes one row.

**Internal failures:** A host fault is not the user's fault. We retry up to 3 times on different hosts, then mark an internal error and alert the team. It never counts as a wrong attempt.

**Separate pools:** Contest, practice and rejudge jobs have their own queues. Contest hosts are started before the contest, because starting hosts during a one-minute burst is too late. Practice hosts can lend slots to a contest, but contest hosts do not take practice jobs while a contest is live.

**Fair sharing:** Each user may have 2 submissions in flight and at most 50 per contest problem. This stops one person from filling the queue.

**Less work per submission:** We stop at the first failed test, because the scoring rule does not give partial credit. Tests that fail often can run early. The failed test number must still follow a fixed published order, so we reorder only when we hide that number.

### 3. The live leaderboard

**Score calculation:** A score worker does not add points to a counter. It reads all of that user's submissions in the contest that have a verdict, sorted by `seq`, and computes the standing again. The user has at most 200 of them (4 problems x 50), so this is cheap.

This choice solves three problems at once:

- A repeated event gives the same answer.
- Verdicts that finish in the wrong order still give the right penalty, once all of them are done.
- A changed verdict after a rejudge needs no special reversal code.

**Order of updates:** Events are partitioned by contest and user. The worker locks the user's `standing` row, computes, and increases `version`. A small Lua script in Redis writes only when the new version is larger than the stored one. An old update therefore cannot replace a newer one.

**One number for sorting:** Each contest has its own sorted set, with the contest id in the key. A sorted set orders by one number, so we combine points and penalty:

```text
score = points x 10,000,000 - penalty_seconds
```

With 4 problems and 50 attempts each, the penalty stays below 5,400 + 200 x 300 = 65,400 seconds. This is far below 10,000,000, so the penalty can never outweigh a point. Redis scores are double-precision floats, which hold integers exactly up to 2^53. Our values stay far below that.

**The form in the source:** The source suggests `score * 1e10 - submit_ms`, where the earlier submission wins a tie. It fits contests without a penalty rule. Two details matter:

- I count the milliseconds from the start of the contest. A timestamp since 1970 is about 1.8 x 10^12, which is larger than one point (10^10). Users with a solve would still sort correctly, because they all carry the same offset. A user without any solve would have the value 0 and would stand above every user with fewer than about 180 points.
- The values must stay below 2^53, which is about 9.007 x 10^15. So this form supports scores up to about 900,000 points.

In the example from the question, the scores are D 79,997,600, B 69,998,320, A 69,998,200 and C 29,999,700. The order is D, B, A, C, as expected.

**Queries:** `ZREVRANGE` reads a page. For a rank with ties, use 1 plus `ZCOUNT` of all scores strictly above mine. Both take logarithmic time, plus the page size for the first one.

**Delivery:** All users share the top pages, so the CDN keeps each page for 2 seconds. Clients poll the visible page every 3 seconds with random jitter. The cache and the poll together add at most about 5 seconds. A client reads its own rank every 10 seconds, and once more shortly after its own verdict arrives. That is about 10,000 reads per second on Redis replicas. Pushing every rank change would be wasteful, because one solve can move thousands of people by one place.

**Top ten among friends (the variant in the source):** The global board cannot answer this, because a friend may stand at rank 40,000. Each user needs a separate small ranking.

1. When the user opens the contest, we intersect the friend list with the registered participants and cache the result. In our assumptions, 500 friends shrink to about 20.
2. On each read, one `ZMSCORE` call fetches the scores of these 20 users. The API sorts them and returns the first ten, with the user's own row added.
3. If 100,000 users refresh every 10 seconds, that is 10,000 calls per second and 200,000 score lookups per second on the replicas. Without the intersection it would be 5,000,000 lookups per second, so step 1 matters.

The alternative is one sorted set per user, updated on every solve of a friend. Writes stay small, at 74 solves x 20 friends = about 1,480 per second. Memory is 100,000 x 20 x 100 bytes = 200 MB. Reads become a plain page of a sorted set. The cost is more state to repair after a rejudge or a changed friendship. I start with the read-time version, and I switch when reads become the bottleneck. A private profile must be left out of both versions.

**Shards for a global contest:** One Redis node holds one contest of our size. For a much larger contest, split the users over shards by user id.

- **The top page stays exact:** Each shard returns its own first 100, and the API merges them. The true top 100 is always among these rows.
- **A deep rank needs every shard:** The rank is 1 plus the sum of `ZCOUNT` over all shards, so each rank read costs one call per shard.
- **Approximate rank:** A histogram holds the number of users per score range and is refreshed every few seconds. The rank is the count in all higher ranges plus an estimate inside the user's own range. The error is at most the number of users in that one range. A user at rank 812,000 does not notice this, and the page says "about".

**Ending a contest:** The API rejects code received after `ends_at`. Jobs that arrived in time still run, and the board says "provisional". When no contest submission is pending, we compute all standings from PostgreSQL once more and publish them as "final".

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Isolation | MicroVM per submission | Container with a system call filter | A container starts faster and packs more densely. It shares the host kernel, which is a larger risk for hostile code. |
| Burst handling | Queue plus 2,400 warm slots | 3,000 or more slots and no queue | We save 20% or more of the hosts and accept a wait of about 15 seconds. |
| Score update | Compute again from verdicts | Increment a counter | The counter is cheaper, but duplicates, reordering and rejudging can make it wrong. |
| Rank store | Redis sorted set | SQL query with a rank function | SQL is fine for a small contest. It would sort 100,000 rows repeatedly under 10,000 reads per second. |
| Leaderboard delivery | Polling through a CDN | Push over open connections | A few seconds of delay is acceptable, and caching makes reads cheap. |
| Verdict delivery | Server-sent events, with polling as backup | Polling only | A user waits for one event, so a push gives quick feedback with little traffic. |
| Queue | Managed queue with leases | Partitioned log | Jobs take different times. With a log, one slow job blocks the jobs behind it in the partition. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Judge host dies | Its jobs stop | Leases expire, and other hosts run the jobs again. |
| One submission crashes hosts repeatedly | It could remove many hosts | After 3 attempts it moves to a dead-letter queue, and we block that source hash. |
| Queue is unavailable | Verdicts are delayed | The API still accepts code. The outbox keeps the jobs and publishes them later. |
| PostgreSQL primary fails | New submissions fail for a short time | A synchronous standby in another zone takes over. Clients retry with the same key. |
| Redis loses its data | Ranks are missing | We show the last cached page and reload 100,000 standings from PostgreSQL. |
| Wrong test data | Correct code is rejected | We publish a new test version and start a rejudge. |
| Sandbox escape is suspected | Hosts may be compromised | We drain and rebuild the hosts, revoke their tokens and pause new runs. |

**Metrics to watch:**

- **User experience:** Track time from receipt to verdict at the 50th, 95th and 99th percentiles, split by contest and practice.
- **Capacity:** Track the age of the oldest job, the arrival rate and the busy slots. Queue age is a better alarm than queue length, because it is the delay that users feel.
- **Correctness:** Track internal errors, duplicate results that were dropped, and the share of runs that needed a second timing check.
- **Leaderboard:** Track the delay from verdict to Redis. A checker compares sampled users in Redis with PostgreSQL.
- **Security:** Alert on blocked system calls, unexpected host processes and any network attempt from a judge host.
- **Canaries:** Submit known accepted, wrong, slow and crashing programs to every pool each minute, and check the verdicts.

## **Follow-ups:**

1. **How does Docker run the code?** It starts a normal Linux process in its own namespaces, on a read-only image, with cgroup limits, no extra rights and a system call filter. The worker adds the wall-clock limit and kills the container at the end. Section 1 lists the nine steps. I then say that the host kernel is shared, so hostile code needs a stronger wall.
2. **gVisor, Firecracker or nsjail?** nsjail is the lightest and shares the host kernel. gVisor puts a user-space kernel in between and slows down system calls. Firecracker gives each run its own guest kernel and needs hosts with virtualization. I choose Firecracker for code from strangers and use nsjail inside the guest as a second layer.
3. **How do you protect hidden tests and the host?** Expected output stays outside the guest, and the guest has no network and no credentials. A program does see each test input, so it could try to print it. We show output only for sample tests, which closes the direct path. The verdict itself still leaks a little information, and the attempt limit slows that down.
4. **What happens when a worker dies?** The user keeps seeing "running" until another host finishes the job. The conditional update accepts one result per generation, so the verdict counts once.
5. **What happens in the last minute?** The queue grows to about 12,000 jobs and clears in under a minute. The score uses the receive time, so waiting costs nobody points. The board stays provisional until the queue is empty.
6. **How do you handle verdicts in the wrong order?** Suppose attempt 1 is still running when attempt 2 is accepted. The user gets a provisional standing without a penalty. When attempt 1 fails, the worker computes again and adds 300 seconds.
7. **How do you judge a problem again?** Increase `generation` for the affected submissions, set `status` back to queued, and send them to the rejudge queue. The `verdict` column keeps the old value until the new result arrives, so the page and the score worker still use it. The page shows a notice in the meantime. During a live contest, this queue gets a fixed share of the contest slots, so new submissions still move. After the contest, build a second sorted set and switch the board to it in one step, so users do not see a half-updated ranking.
8. **How do you keep time limits fair?** Use CPU time, one physical core per run, one hardware type per contest, reference programs and a second run near the limit.
9. **What changes for ten million participants?** The sorted set would take about 1 GB, so memory still fits on one node. Read traffic becomes about 1,000,000 rank reads per second, and that forces the change. Keep the top pages exact by merging the shards, and answer deep ranks from the score histogram of section 3, refreshed every 30 seconds. Users near the top get an exact rank, because few rows stand above them.

## **What a strong answer shows at each level:**

One related report is for E4 and another is for E5. The source does not say what it expects at each level, so this section is our own coaching guide.

- **E4:** The candidate separates the API from judging with a queue, isolates the code, and uses a sorted set for ranks. The candidate can explain a worker crash and the steps of a container run when asked.
- **E5:** The candidate sizes the judge pool with arithmetic and raises duplicate runs, contest isolation and the last-minute burst without being asked. The candidate defines the scoring rule before designing the board, and defends microVMs over containers with a clear reason.
- **E6:** The candidate treats this as a security and fairness system. The answer covers rejudging during a live contest, timing fairness, a final ranking that can be checked, and the response to a sandbox escape. The candidate also explains the cost of warm capacity and what to build first.

**Common mistakes:**

- Spending half of the round on requirements and tables, so that the leaderboard never gets discussed. The source reports this one.
- Saying "we use Docker" without being able to explain what it does.
- Running code on the API servers, or relying on a time limit alone for safety.
- Using the verdict time for the penalty, which makes queue delay change the ranking.
- Treating Redis as the only copy of the scores.
- Spending most of the round on the leaderboard and leaving no time for the sandbox.
