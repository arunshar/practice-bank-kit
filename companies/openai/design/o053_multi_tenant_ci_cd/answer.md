# o053: Design answer

**Core idea:** One database row for each job is the source of truth. All rows of a run are created at the start as PENDING, and each row has a `step_index`. A worker takes a job with a guarded update that succeeds only while the row is PENDING. The queue only wakes workers, and the scheduler keeps no state in memory. An attempt number on each row lets the database refuse a late result, so each job has exactly one accepted result.

**Plan for 60 minutes:** The page shows no round length, so 60 minutes is an assumption. The order follows the page: start simple and then add detail.

| Step | Content | Minutes |
|---|---|---|
| Clarify | Scope, the meaning of exactly once, scale | 6 |
| 1. Basic flow | One user, jobs in a line, the guarded claim, starting the next job | 18 |
| 2. Fault tolerance | Crashes, leases, timeouts, retries, dead-letter queue | 14 |
| 3. Scaling | Many tenants, fair sharing, image caching | 12 |
| 4. Live page | Status and logs over WebSockets | 5 |
| Close | Trade-offs and a summary | 5 |

**Clarify:**

1. Is a workflow a straight line of jobs? If the answer is yes, I design a line and I do not offer a graph.
2. What does "exactly once" cover? I would offer one accepted result for each job, plus a stricter mode for deployments.
3. Are the tenants outside customers or internal teams? Outside customers mean hostile code, so isolation must be stronger.
4. Do workflows deploy to production, or do they only build and test?
5. How fresh must the live status and logs be?
6. How long do we keep the run history, logs and artifacts?

I would write these promises on the board before I draw:

- An acknowledged push call is never lost, and it creates each matching run once.
- A job has one accepted result, and the next job is released once.
- A job whose worker died before the start is safe to run again, because no user code has run.
- One tenant cannot read another tenant's data or take its share of capacity.

**Scale:**

The page gives no numbers. All inputs below are assumptions that I would confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Jobs per day | 1,000,000 runs x 10 | 10,000,000 |
| Mean job rate | 10,000,000 / 86,400 | about 116 per second |
| Peak job rate | 10,000,000 x 0.10 / 3,600 | about 278 per second |
| Peak run rate | 1,000,000 x 0.10 / 3,600 | about 28 per second |
| Busy slots at peak | 1,000,000 jobs x 4 / 60 | about 66,667 |
| Slots at 80% use | 66,667 / 0.8 | about 83,333 |
| Nodes with 8 slots | 83,333 / 8 | about 10,417 |
| Mean busy slots | 10,000,000 x 4 / 1,440 | about 27,778 |
| State changes at peak | 278 x 4 (queued, taken, started, finished) | about 1,111 per second |
| Lease renewals every 20 s | 10,417 / 20, one statement per node | about 521 per second |
| Metadata at 2 KB per job | 10,000,000 x 2 KB | 20 GB per day, 1.8 TB for 90 days |
| Logs at 0.5 MB per job | 10,000,000 x 0.5 MB | 5 TB per day, 150 TB for 30 days |
| Log rate at peak | 66,667 x 0.5 MB / 240 s | about 139 MB per second |

These numbers lead to three conclusions.

- The control plane is small. A few thousand small writes per second do not force a complex store, so I can keep transactions.
- Compute dominates the cost. Peak use is 2.4 times the mean (66,667 / 27,778), so autoscaling matters.
- I still split the service into 16 cells by tenant, because a cell limits the damage of a failure. Each cell has its own database, queue and Kubernetes cluster. It holds about 651 nodes, 4,167 busy job pods and 113 GB of metadata. One failed cell affects about 6% of tenants if they are spread evenly.

I would introduce cells only in step 3. One cell is enough for the first version.

**API:**

```text
# From the git host
POST /webhooks/git    signed, {event_id, repo_id, ref, before_sha, commit_sha} -> 202 after a durable write

# From users. The tenant comes from the token, never from the body.
POST /repos/{repo}/runs      Idempotency-Key, {ref, workflow} -> 202 {run_id}
GET  /runs/{run_id}                          -> {version, status, jobs[]}
WS   /runs/{run_id}/live?after_version=&after_log_seq=   -> status changes and log lines
POST /runs/{run_id}/cancel                   -> 202
POST /runs/{run_id}/rerun    Idempotency-Key -> 202 {new_run_id}
POST /jobs/{job_id}/resolve  {succeeded | failed | retry}  -> 200   # after a lost deploy

# From the worker. Every call starts at the worker.
Claim(job_id, worker_id)                   -> {attempt, spec} | taken
Start(job_id, attempt)                     -> ok {short-lived credentials} | stale
Renew(worker_id, [(job_id, attempt)])      -> {still_yours: [...], cancel: [...]}
Complete(job_id, attempt, exit_code, artifacts) -> ok | stale
GiveBack(job_id, attempt, reason)          -> ok | stale        # a failure of our machines
```

`Start`, `Complete` and `GiveBack` are safe to repeat with the same attempt, because a reply can be lost after the commit.

**Data model:**

```text
tenants(id, cell_id, plan, weight, max_running)
repos(id, tenant_id, git_host_ref, ...)
push_events(repo_id, event_id, ref, before_sha, commit_sha, processed_at)
         PRIMARY KEY (repo_id, event_id)
ref_state(repo_id, ref, last_sha, seq, last_source)       PRIMARY KEY (repo_id, ref)
runs(id, tenant_id, repo_id, trigger_key, workflow_path, commit_sha,
     status, version, rerun_of, created_at)    UNIQUE (repo_id, trigger_key, workflow_path)
jobs(id, run_id, tenant_id, step_index, name, image, spec, status,
     attempt, max_attempts, worker_id, lease_until, started_at, queued_at, not_before,
     timeout_s, on_worker_loss, exit_code)     UNIQUE (run_id, step_index)
job_attempts(job_id, attempt, node_id, started_at, ended_at, exit_reason, log_uri)
artifacts(run_id, step_index, name, attempt, uri, sha256, size_bytes)
outbox(id, run_id, version, event, published_at)
```

| Index | The query that needs it |
|---|---|
| `jobs UNIQUE (run_id, step_index)` | Find the next job of a run, and block a second copy of a job |
| `jobs (lease_until) WHERE status = 'IN_PROGRESS'` | Find jobs whose worker died |
| `jobs (worker_id) WHERE status = 'IN_PROGRESS'` | Renew all leases of one worker |
| `jobs (tenant_id, status) WHERE status IN ('PENDING', 'IN_PROGRESS')` | Count a tenant's use and find its waiting jobs |

The `trigger_key` is the event ID for a push, and it is the user's idempotency key for a manual start or a rerun. A rerun of the same commit can therefore create a new run, while a repeated click cannot.

I choose PostgreSQL for each cell. A result changes the job, the run and the outbox, and these must commit together. Logs and artifacts go to object storage under a path that starts with the tenant ID. Artifact paths also hold the attempt, so two attempts never overwrite each other.

**Job states:**

```text
PENDING --Claim--> IN_PROGRESS --exit code 0--------------> COMPLETED
                   IN_PROGRESS --other exit code----------> FAILED
                   IN_PROGRESS --time limit reached-------> TIMED_OUT
IN_PROGRESS --our machine failed, tries left--> PENDING (after a wait)
IN_PROGRESS --our machine failed, no tries----> FAILED, and the job ID goes to the dead-letter queue
IN_PROGRESS --worker lost after the start, on_worker_loss=verify--> NEEDS_REVIEW
PENDING --an earlier job failed--> SKIPPED        any open state --cancel--> CANCELED
```

A final state never changes. A rerun makes a new run that points to the old one.

**Architecture:**

```text
 git host --push call--> +---------+    +------------------ cell (one of 16) -----------------+
 repair poll ----------->| Ingress |    |                                                     |
 browser, CLI ---------->| + auth  |--->| Workflow service       Scheduler (stateless, N)     |
                         | routes  |    |  (read YAML, insert     - react to changes          |
                         | tenant  |    |   run and all jobs)     - sweep every 5 s           |
                         | to cell |    |        |                - fair choice, then queue   |
                         +---------+    |        v                   |            |           |
                                        |   +---------------------------+         v           |
                                        |   | PostgreSQL, 3 zones       |   +-------------+   |
                                        |   | runs, jobs, outbox        |   | Job queue   |   |
                                        |   +----+----------------^-----+   +------+------+   |
                                        |        | change feed    |                |          |
                                        |        v                | Claim, Start,  | job ID   |
                                        |  scheduler and          | Renew, Complete|          |
                                        |  live gateway           |                v          |
                                        |                    +----+---------------------+     |
                                        |                    | Kubernetes nodes         |     |
                                        |                    | worker agent, 8 slots    |     |
                                        |                    | one job pod per slot     |     |
                                        |                    | image cache              |     |
                                        |                    +----+-----------------+---+     |
                                        +-------------------------|-----------------|---------+
                                                        log chunks|                 |artifacts
                                                                  v                 v
                        browser <--WebSocket-- live gateway <-- log stream --> object storage
```

One push flows through the system in this order.

1. Ingress checks the signature, finds the tenant's cell and stores the push event. It replies only after that commit.
2. The workflow service reads the YAML file at the pushed commit and checks it against the limits.
3. One transaction inserts the run, **all** of its jobs as PENDING and the outbox rows. It also marks the event as processed.
4. The scheduler sees the new run and puts only job 0 on the queue.
5. A worker receives the job ID and runs the guarded claim. It deletes the message after the claim commits.
6. The worker prepares a job pod with the job's Docker image. It calls `Start`, and it runs user code only after it receives `ok`.
7. The worker sends log chunks while the job runs, and it uploads artifacts at the end.
8. `Complete` records the result and an outbox row in one transaction.
9. The change feed tells the scheduler. It finds the row with the next `step_index` and queues it. The same feed updates the open pages.

**Deep dives:**

### 1. What exactly once means here

**At-least-once** means that the work may repeat but is never lost. **Exactly-once** means one effect, with no loss and no repeat. A queue with redelivery gives at-least-once delivery. The guarded update then removes the repeats, so the database sees each result once.

No system can promise that arbitrary user code takes effect exactly once. A worker can finish an outside effect and die before it reports. Nobody can then tell that case apart from a worker that died just before the effect. I would say this early and then give a guarantee for each link.

| Link | Danger | Protection |
|---|---|---|
| Push to run | The call is repeated, or a service dies in between | Durable event row and a unique key on the run |
| Run to jobs | Only half of the jobs are created | One transaction for the run and all its jobs |
| Job to queue | The message is lost or sent twice | A sweep sends it again, and the claim drops the copy |
| Job to worker | Two workers take the same job | The guarded update, which only one of them can win |
| Worker to user code | The worker dies before the start | `Start` must commit before any user code runs |
| User code to result | Two attempts report | Only the current attempt can record a result |
| Result to next job | The next job is released twice | The release only sends a message, and the claim is guarded |
| User code to outside systems | A deployment happens twice | A stable key, a fence and the `verify` mode |

The database gives one outcome for every link except the last one. The last link needs help from the outside system.

### 2. The guarded claim

I would write this statement on the board. It answers the question about two workers.

```sql
-- Claim: move the job from PENDING to IN_PROGRESS.
UPDATE jobs
   SET status = 'IN_PROGRESS',
       attempt = attempt + 1,
       worker_id = :worker,
       lease_until = now() + interval '60 seconds',
       started_at = NULL
 WHERE id = :job
   AND status = 'PENDING'
RETURNING attempt, spec;
```

Two workers can run this at the same moment. The database locks the row for the first one. The second one waits, checks the condition again on the new row, finds IN_PROGRESS and changes nothing. A worker that gets no row back deletes its message and moves on.

The other two steps follow the same pattern.

```sql
-- Start: commit this before any user code runs.
UPDATE jobs SET started_at = now()
 WHERE id = :job AND attempt = :attempt AND status = 'IN_PROGRESS'
   AND started_at IS NULL;
-- No row, but the job row shows this attempt in progress: the first reply was lost. Return ok.
-- Any other reason for no row: return "stale", and the worker runs nothing.

-- Complete, in one transaction.
SELECT version FROM runs WHERE id = :run FOR UPDATE;
UPDATE jobs SET status = 'COMPLETED', exit_code = 0
 WHERE id = :job AND attempt = :attempt AND status = 'IN_PROGRESS';
-- No row means a stale or repeated call. Read the job row. Return ok if this attempt
-- already recorded the result, and "stale" if not. Change nothing else.
UPDATE runs SET version = version + 1,
       status = CASE WHEN :step = :last_step THEN 'SUCCEEDED' ELSE status END
 WHERE id = :run;
INSERT INTO outbox (run_id, version, event) VALUES (:run, :new_version, :event);
```

If the job fails or reaches its time limit, the same transaction marks the later jobs as SKIPPED and the run as FAILED. Every change to a job also raises `runs.version` and inserts an outbox row in the same transaction. I show this only for `Complete`, and `Claim` and `Start` do the same. Each of these transactions locks the run row first, so two of them cannot wait for each other in a circle. The change feed reads the outbox.

The claim does not check that the earlier job is COMPLETED, because the scheduler queues a job only after that check. I could add the check to the claim as a second guard.

### 3. Starting the next job

Two ways exist to learn that job 1 has finished.

| Option | How it works | Benefit | Cost |
|---|---|---|---|
| Change data capture | The database sends a signal when a row changes. Here the watched table is the outbox. Examples are PostgreSQL `NOTIFY` and DynamoDB Streams. | The next job starts at once | One more part, and some signals can be lost |
| Polling | The scheduler asks the database again and again | It is simple and misses nothing | It is slower, or it loads the database |

I use the signal for speed and a slow poll for safety. PostgreSQL does not store a `NOTIFY` for a listener that is disconnected, so the signal alone could lose a job.

On the signal for job $k$, the scheduler looks up the row with `step_index` equal to $k + 1$ and queues it. If no such row exists, the run is finished. The sweep finds the same jobs without any signal:

```sql
-- Jobs that may start now: the first step, or a step whose previous step is COMPLETED.
SELECT j.id, j.tenant_id
  FROM jobs j
  JOIN runs r ON r.id = j.run_id AND r.status = 'RUNNING'
  LEFT JOIN jobs p ON p.run_id = j.run_id AND p.step_index = j.step_index - 1
 WHERE j.status = 'PENDING'
   AND (j.step_index = 0 OR p.status = 'COMPLETED')
   AND j.not_before <= now()
   AND (j.queued_at IS NULL OR j.queued_at < now() - interval '2 minutes');
```

The set of jobs that may start is a query over the rows, so the scheduler needs no memory. A new scheduler can take over at any moment, and several can run together. Two schedulers may queue the same job twice, and the claim drops the second message.

I would never keep the running jobs in a hash map inside a server. That state dies with the server.

### 4. Crashes, timeouts and retries

A worker renews the leases of all its jobs every 20 seconds with one statement, and a lease lasts 60 seconds.

- **Crash between the message and the claim:** The queue hides a received message for 30 seconds. The worker never deletes it, so it appears again and another worker takes it.
- **Crash after the claim:** The row is IN_PROGRESS, and its lease runs out. The sweep runs every 5 seconds. It sets the row back to PENDING and queues the job again. Recovery starts at most about 65 seconds after the last renewal.
- **Scheduler crash:** Another scheduler runs the same query. If a scheduler wrote `queued_at` and died before it sent the message, the sweep sends the message after 2 minutes.
- **Lost network:** The worker cannot renew, although its container still runs. A new attempt gets a higher number. The old worker's calls fail because the attempt or the status no longer matches. A `verify` job stops itself 50 seconds after the worker sent its last successful renewal, measured on a local monotonic clock.
- **Database down:** Workers keep their containers running and try again with growing, randomized waits. After recovery, the sweep waits 60 seconds before it takes back any job, so that live workers can renew first.

**A trap in the common answer:** Many candidates keep the message hidden while the job runs and let it reappear after a crash. The next worker then runs the guarded update, but the row says IN_PROGRESS, so the update changes nothing and the job is stuck. Something must also handle the expired lease. My sweep does that, so the message can be deleted right after the claim. The queue then never has to hide a message for a 6 hour job.

```sql
-- Sweep: take back jobs whose worker is gone and that are safe to repeat.
UPDATE jobs SET status = 'PENDING', worker_id = NULL, queued_at = NULL
 WHERE status = 'IN_PROGRESS' AND lease_until < now()
   AND attempt < max_attempts
   AND (started_at IS NULL OR on_worker_loss = 'retry');
```

A second statement moves started `verify` jobs to NEEDS_REVIEW. A third one fails the jobs that have no tries left.

**A job that runs too long:** Each job has its own time limit. The worker kills the container at the limit and reports TIMED_OUT. The pod also carries the limit in `activeDeadlineSeconds`, in case the worker is stuck. A lease and a time limit solve different problems. The lease finds a dead worker, and the limit stops a live job that hangs.

**A container that fails:** The worker reads the exit code and the reason.

- A nonzero exit code from the user's command is a real result. The job is FAILED, and the service does not repeat it unless the YAML file asks for that.
- A failed image download, a full disk or a lost node is our problem. The worker calls `GiveBack`, and the job goes back to PENDING with a later `not_before`.

**Retry rule:** A job gets three tries in total. The waits after the first two failures are about 10 and 60 seconds, with some random spread. After the third failure, the job is FAILED and its ID goes to a dead-letter queue, where a person can inspect it. I count tries on the job row. The queue's own receive count is a poor measure, because harmless duplicate messages raise it too.

### 5. Deployments and other effects outside the system

- Each job gets a stable key, which is its job ID. The key does not change between attempts, so a target that supports idempotency keys can drop a repeat.
- The attempt number also works as a fence. A target that stores the highest attempt for this job refuses a lower one. Different jobs that deploy to one environment need a separate lock with its own rising number.
- In `verify` mode, a lost job moves to NEEDS_REVIEW. A user-supplied check asks the target if version X is live. A clear yes records success, and a clear no allows a new attempt.
- If the check cannot answer, a person decides through `resolve`. The job waits, because a blocked deployment is safer than a double one.

A frozen machine can wake up after its lease ended and run for a moment. No timer removes this case completely, so the fence at the target is still needed.

### 6. From push to run without loss or repeats

The git host may make a call twice, late or never.

- **Repeat:** The primary key on `(repo_id, event_id)` drops it.
- **Crash after the reply:** The event row has no `processed_at`, so a sweep picks it up again. The unique key on the run stops a second copy.
- **Loss:** A repair poll compares the branch head at the git host with `ref_state`. If they differ, it creates a synthetic event with a key made from the ref, the commit and the next `seq`. The poll sees only the newest head, so several lost pushes to one branch become one run.
- **Poll and push call race:** The poll reads `seq` before it calls the git host, and it writes only if `seq` has not changed. If the real call arrives later with the same commit, and `last_source` is the poll, the service links it to the existing run.

The page says that the call carries only the repository ID and the commit hash. I would ask for an event ID. A user can push commit A, force the branch to B, and then push A again. That is a new push, and it deserves a new run. Without an event ID, I would use the repository, the commit and the workflow file as the key, and a second push of A would need a manual rerun.

### 7. Fair sharing between tenants

Take a pool of 100 slots and a mean job time of 4 minutes. One slot becomes free every 2.4 seconds (240 / 100). Tenant A starts 5,000 runs of one job each, and then tenant B starts 10.

- **First in, first out:** 4,900 jobs of tenant A wait ahead of tenant B. That takes about 196 minutes (4,900 x 4 / 100).
- **Fair choice:** The scheduler gives the next slot to the tenant with the lowest `running / weight`. Tenant B gets the next 10 free slots, so its last job starts after about 24 seconds.

The choice must happen before the queue, because a plain queue serves messages roughly in order of arrival. The scheduler therefore keeps the waiting jobs in the database and sends only as many messages as there are free slots.

The scheduler also enforces a hard limit for each tenant. It locks the tenant's row, counts the jobs that are IN_PROGRESS or already queued, marks new jobs as queued only up to the limit, and commits. Then it sends the messages. The lock keeps two schedulers from passing the limit together, and the count comes from the rows, so it cannot drift.

Fair compute is not enough. Each tenant also needs limits on push calls, waiting jobs, log volume and artifact storage. A tenant that creates 100,000 jobs gets a clear error at run creation and not an endless queue.

### 8. Isolation between tenants

- **Quotas:** Each tenant has its own Kubernetes namespace. A `ResourceQuota` limits its total CPU and memory, and each pod has its own limits.
- **Compute:** A container shares the kernel with its neighbors, which is a weak border for hostile code. Job pods therefore use a sandboxed runtime such as gVisor or Kata Containers. The tenant still sees a normal Docker container.
- **Worker agent:** The agent runs outside the job pod. User code never sees the agent's credentials or another job's attempt number. Job pods get no Kubernetes service account token.
- **Secrets:** `Start` returns credentials that live for minutes and cover one repository and one environment. A run from a fork gets none. The agent masks known secret values in the logs, but masking is only a second defense.
- **Data:** Every row carries `tenant_id`, and row-level security checks it as a second guard. Object paths start with the tenant, and each tenant has its own encryption key.
- **Network:** A job pod cannot reach the control plane, the node metadata address or other tenants' pods. Outbound traffic has limits, because free compute attracts abuse such as coin mining.
- **Large tenants:** A tenant with strict needs can have its own cell and its own nodes.

### 9. Making containers start faster

- **Node cache:** A Kubernetes node keeps the images that it has downloaded until its disk fills past a limit. A second job with the same image starts without a download.
- **Loading ahead of time:** I load the most used images on every node before any job needs them. New node images already contain them.
- **Nearby registry copy:** Suppose that 10% of peak jobs miss the cache and the image has 1 GB. That is about 28 GB per second (278 x 0.10 x 1 GB), so each cell needs its own registry copy.
- **Exact versions:** I resolve an image tag to a digest when the run is created. All attempts of a job then use the same image, and a changed tag cannot serve an old copy.
- **Warm reserve:** Nodes take minutes to start, so I keep spare nodes and add more before the known daily peak. The target is running demand plus queued demand, minus the jobs that a tenant limit blocks.

Cached private images need care. A node must check that the tenant may use an image even when the image is already on the disk. Kubernetes has the `AlwaysPullImages` admission control for this, and it checks the registry without downloading existing layers again.

### 10. Live status and logs

**Status:** Every change to a run or its jobs raises `version` and writes an outbox row with that version. The change feed brings the row to the live gateway. The feed may deliver a row twice, and the page drops any version that it has already seen.

1. The page calls `GET /runs/{id}` and gets a snapshot at version 41.
2. It opens a WebSocket with `after_version=41`.
3. The gateway first sends the stored events after 41 and then the live ones.
4. After a disconnect, the page connects again with its last version. If the events are too old, the page loads a new snapshot.

**Logs:** The worker cuts the output into numbered chunks about once per second. The log service stores each chunk in a durable stream first, and then the gateway pushes it to the open WebSockets for that job. A background process writes larger blocks to object storage for the long term. Storing first means that a page reload never shows less than the live view did.

The gateway pushes a job's logs only while somebody watches it, so the pushed volume is far below the 139 MB per second that is stored. A slow browser gets a "some lines skipped" mark and can read the full log from storage.

The data flows in one direction, so server-sent events would also work. I choose WebSockets because the page expects them and because the same connection can carry a cancel button or a later debug shell.

### 11. The build cache round (variants 1 to 3)

The interviewer gives almost nothing in this round. I would say the plan aloud: define the goal, draw the simple pipeline, add the cache, and then break it.

**Starting point:** A YAML file lists the jobs. Each job begins in an empty container, downloads its dependencies, compiles everything and throws the result away.

**Questions that define the goal:** What is slow today: the image download, the dependency download or the compile step? How often do two runs share the same inputs? May a stale result ever be served? I would set the goal as a lower median run time, with the rule that a cached result must equal a fresh one.

**What to cache:** I see three kinds, and each has its own rule.

| Kind | Example | Key | On a near match |
|---|---|---|---|
| Image layers | Compiler, system packages | Parent layer plus the build instruction and its input files | Reuse the lower layers that match |
| Dependency folder | Downloaded packages | Hash of the lock file, platform and tool version | An older folder is a fair start, because the package manager corrects it |
| Step output | Compiled binary | Hash of everything that the step can read | Never use it |

**The key of a step output:** I hash the command, the image digest, the platform, the declared environment variables, the contents of the input files, the digests of earlier outputs that it uses and a cache format version. File times do not belong in the key, because a fresh checkout changes them. A step that reads the network or the clock has an input that the key does not see. Such a step runs without network access, or it is marked as not cacheable.

**Where the cache lives:**

| Place | Benefit | Cost |
|---|---|---|
| Disk of the node | Fastest, with no network | A job helps only later jobs on the same node, and the data goes away with the node |
| Redis | Fast lookup shared by all nodes | Memory is too expensive for large files |
| Object storage | Cheap, large and shared | Each hit needs a download |

I would combine them. Object storage holds the files under the hash of their contents. Redis or a database table maps a key to that hash. The node disk keeps recent files. A worker checks the disk first and then the shared index. A failed lookup counts as a miss, so a cache outage makes runs slower but not wrong.

**Is it worth it?** Suppose that a step takes 120 seconds, its output is 500 MB and the network moves 200 MB per second. Moving the output takes 2.5 seconds. With a hit rate of 70%, the mean is 0.7 x 2.5 + 0.3 x (120 + 2.5) = 38.5 seconds, which saves about 68%. The same output from a 5 second step pays off only above a hit rate of 50%, because 2.5h + 7.5(1 - h) is below 5 only when h is above 0.5. Cheap steps with large outputs should not be cached.

**What can go wrong:**

- **Poisoned entries:** A pull request from a stranger could write a bad binary under a good key. Each tenant has its own cache. Untrusted branches can read the main branch's entries, but their own writes stay in a separate scope.
- **Many misses at once:** Ten runs of one commit would all build the same step. A short lease on the key lets one build it while the others wait with a time limit.
- **Broken files:** The worker checks the content hash after each download and treats a mismatch as a miss.
- **Growth:** Each tenant has a storage limit, and the least recently used entries go first. Entries that an open run uses are kept.
- **Deployments:** A job with outside effects never comes from the cache.

A hit still goes through the normal job row. The worker claims the job, finds the entry and completes the job with a note that names the source run. The exactly-once rules do not change.

I would watch the hit rate for each step, the time saved, and the time spent on lookups and uploads. I would also rebuild a small sample of hits and compare the hashes, because that test finds inputs that are missing from a key.

**Custom image layers:** An image is a stack of layers, and a layer's key includes its parent. A change in a low layer therefore rebuilds all layers above it. I order layers from the least changed to the most changed: base system, compiler, dependencies and then source code.

Suppose that jobs use 4 compilers and 6 sets of dependencies in every combination. A plain stack needs 4 compiler layers and 24 dependency layers, because each dependency layer sits on one compiler. If the two parts live in separate folders and do not read each other, I can build them as independent layers and combine them when the image is put together. That needs 4 + 6 = 10 layers. BuildKit supports this with `COPY --link`. Dependencies that are compiled by the chosen compiler are not independent, so their key must include the compiler, and the saving disappears for them.

**Artifacts between jobs:** Job 1 uploads its output to object storage, and job 2 downloads it. The metadata row is the commit point.

1. The worker starts a multipart upload to a path that holds the run, the step and the attempt. A 5,120 MB file in 64 MB parts has 80 parts.
2. It uploads parts in parallel with a checksum for each. A failed part is sent again alone, so one error costs 64 MB and not the whole file.
3. After a short network loss, the worker asks the store for the list of finished parts and sends only the missing ones.
4. It completes the upload, and the file becomes visible as a whole.
5. `Complete` inserts the `artifacts` row with the hash in the same transaction as the job result.
6. Job 2 reads only artifacts that have a row, and it checks the hash.

If the worker dies, the new attempt uses a new path, so the two never mix. The unfinished parts still cost money. A lifecycle rule on the bucket aborts uploads that are older than one day, which is safe because a job runs for at most 6 hours. In Amazon S3, an upload has at most 10,000 parts, and every part except the last has at least 5 MB (MiB), so the part size must grow for very large files.

If an artifact has expired before a rerun of job 2, the service says so and offers to run job 1 again. It does not start job 2 with a missing file.

### 12. The graph variant (this bank's own practice)

I would build this only if the interviewer asks for jobs that fan out and join again. The line becomes a directed acyclic graph, and three things change.

- A `job_deps(job_id, needs_job_id)` table replaces the rule about `step_index`. The workflow service rejects a file with a cycle.
- Each job has `remaining_deps`. The transaction in `Complete` lowers it for every dependent job, and a job may start at 0.
- Two parents can finish at the same moment. The lock on the run row makes the two transactions take turns, and each parent lowers the counter once because its own guarded update succeeds once.

```sql
UPDATE jobs SET remaining_deps = remaining_deps - 1
 WHERE status = 'PENDING'
   AND id IN (SELECT job_id FROM job_deps WHERE needs_job_id = :job);
```

Releasing the dependents costs $O(V + E)$ over a whole run with $V$ jobs and $E$ dependencies. The lock limits one run to about 200 changes per second if a transaction takes 5 ms. A failed job marks all of its descendants as SKIPPED, and the other branches continue.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Line of jobs | Simple states and one lookup for the next job | No parallel jobs inside a run | Users ask for fan-out |
| Database row as the truth, queue as a wake-up | The queue can lose or repeat messages without harm | Each claim writes to the primary | A cell needs thousands of claims per second |
| Signal plus sweep | Fast and safe | Two paths to test | A small service can use the poll alone |
| 60 second lease | It survives a short database failover | Slow recovery of a lost job | Users need faster recovery more than fewer false alarms |
| Delete the message after the claim | No long hiding time for long jobs | The sweep must work | Jobs are short, so the visibility timeout alone is simpler with a claim that accepts expired leases |
| Retry after a lost worker by default | Most crashes need no person | User code can run twice in part | The tenant sets `verify` |
| Sandboxed pods | Strong isolation | Slower start and lower density | Trusted internal tenants could share plain containers |
| Own state machine | A small core with clear guarantees | We must build and test it | Workflows gain loops, long timers or signals, where an engine such as Temporal fits |
| Cells by tenant | A failure reaches fewer tenants | Uneven load and tenant moves | A very small service can start with one cell |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Workflow service dies while it handles a push | The run is late | The sweep repeats the event, and the unique key blocks a copy |
| All schedulers in a cell are down | Running jobs finish, but no new job starts | Any new scheduler continues from the rows |
| Queue is down | No new job starts | Jobs stay PENDING, and the sweep queues them again later |
| Database failover in a cell | Writes pause for that cell | A synchronous replica takes over with all attempts and leases |
| Reply to `Complete` is lost | The worker repeats the call | The same attempt gets `ok` again |
| Change feed is down | Pages show old status, and the next jobs start later | The sweep starts jobs, and a page reload still shows the truth |
| Git host is down | New runs cannot read code | Events stay unprocessed and retry with growing waits, and running jobs continue |
| Bad node image | Many jobs fail quickly | Remove a node after repeated setup failures, and release images in stages |
| Bad control plane release | A cell misbehaves | Release one cell at a time, starting with an internal one |

**Signals to watch:**

- **Correctness:** Track refused stale results, jobs with two live containers, repeated run keys and jobs in NEEDS_REVIEW.
- **Speed:** Track push-to-run delay, ready-to-start delay for each tenant, image cache hit rate and change-to-page delay.
- **Fairness:** Track the oldest ready job among tenants that are below their limit.
- **Capacity:** Track busy slots, the warm reserve and queued slot-minutes.
- **Health:** Track expired leases, jobs found by the sweep, dead-letter queue size, outbox age and replica lag.

**Alerts:** I would page when a tenant below its limit waits for more than one minute while slots are free. That pattern means the scheduler is broken. A checker also looks for runs whose jobs are all finished but whose status is still open.

**Test plan:** I would kill each process at every step between two commits and check that each job still has one accepted result. I would also freeze a worker for longer than its lease and confirm that its late calls are refused.

**Follow-ups:**

1. **How do you stop a second run after a crash?** The claim admits one worker at a time, and each claim raises the attempt number. An old attempt cannot record a result. User code can restart after a crash in the middle, and `verify` jobs never restart blindly.
2. **How do you avoid losing a job?** The job row exists before any message does. The queue shows an unclaimed message again, and the sweep finds expired leases and ready jobs without a message.
3. **What if two workers take the same task?** Both run the guarded update. The row lock lets one change PENDING to IN_PROGRESS, and the other gets zero rows and drops its message.
4. **Which SQL statement takes a job?** It is the first statement in deep dive 2. The important part is `WHERE id = :job AND status = 'PENDING'`, and the worker must check the number of changed rows.
5. **What starts job 2?** The change feed tells the scheduler that job 1 is COMPLETED, and the scheduler queues the next `step_index`. The sweep does the same work if the signal is lost.
6. **What if the database is down, a job hangs or a container fails?** Workers wait and retry with growing delays. A time limit kills a hung job. The exit code decides between a real failure and a repeat.
7. **How often do you retry?** I allow three tries with growing waits for failures of our machines. After the third failure, the job ID goes to the dead-letter queue.
8. **How do you keep tenants apart?** I use namespaces with quotas, sandboxed pods, short-lived secrets for one repository, a tenant ID on every row and fair choice before the queue.
9. **How do containers start faster?** Nodes keep images, common images are loaded ahead of time, and each cell has a registry copy.
10. **How do live logs reach the page?** The worker sends numbered chunks, the log service stores them, and a gateway pushes them over a WebSocket. After a disconnect, the page asks for the chunks after its last number.
11. **At-least-once or exactly-once?** The queue delivers at least once. Exactly once applies to the accepted result in our database. Outside effects need a key or a fence at the target.
12. **What if the scheduler crashes after it hands out a job?** If the message was sent, a worker claims the job as usual. If it was not sent, the sweep sends it after 2 minutes.
13. **What if a worker loses its network but keeps running?** Its lease runs out, and a new attempt starts with a higher number. The old result is refused. A `verify` job stops itself before the lease ends.
14. **What if a push call is lost or repeated?** The event key drops repeats, and the repair poll finds losses. The `seq` check keeps the poll and the push call from creating two runs.
15. **What changes at ten times the load?** Peak becomes about 2,780 jobs and 11,110 state changes per second. I would add cells, so the load of each cell stays the same. The routing table is the shared part, and ingress must be able to work from a cached route.

**Mistakes that the page names:** Candidates keep running jobs in memory, forget the race between two workers, forget timeouts, say "I would use a transaction" without writing it, and ignore the fact that there are many tenants.

**What a strong answer shows at each level:**

The page shows no level, so these bars are coaching judgment and not reported criteria.

- **Mid-level:** The candidate draws a clear path from push to result for a line of jobs. The answer has a queue, workers, a job table, the guarded update, retries and a status page.
- **Senior:** The candidate defines exactly once with care. The answer has leases, attempt numbers, a signal backed by a sweep and duplicate-safe push calls, and it handles a crash at each step.
- **Staff:** The candidate raises tenant fairness, hostile code, cells and the limit of fencing for outside effects without a prompt. In the build cache round, the candidate sets the goal, the key and the numbers without help. The candidate also says which parts to leave out of the first version.

**A sentence to say:** "I will start from the failures that a user of this system would notice."
