# a151: Online judge like LeetCode, design answer

**Short version:** The web tier stores each submission first and then puts its ID on a queue. Worker hosts pull an ID only when they have a free slot, so a burst becomes waiting time and does not overload the hosts. Each submission runs in a fresh sandbox with no network, and the expected outputs stay outside that sandbox. A message may be delivered twice, but a conditional write keeps one verdict per judging request.

The source gives only a title and three keywords. All numbers and detailed requirements here are my assumptions.

**Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. Is the focus the whole site or the execution service? I cover the whole path and go deepest on execution and queueing.
2. Do we need contests and a leaderboard? I design the everyday judge first and then add contests.
3. How many executions happen per day, and how large is a contest? I assume 10 million per day and 50,000 entrants.
4. How fast must a verdict arrive? I assume 5 seconds at the 95th percentile, and 15 seconds during a contest.
5. Which languages do we support? I assume several, with one versioned image for each language.
6. May the user see the failing hidden case? I show only the count of passed cases during a contest.

**Priorities:** Safety comes first, then correct verdicts, then no lost submissions, then latency. If workers fail, users can still browse problems and submit code.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Everyday average | 10,000,000 / 86,400 s | about 116 per second |
| Everyday peak | 116 x 5 | about 580 per second |
| Contest submissions | 50,000 x 4 x 3 | 600,000 |
| Contest executions with sample runs | 600,000 x (1 + 2) | 1,800,000 |
| Contest average | 1,800,000 / 5,400 s | about 333 per second |
| Contest peak | 333 x 3 | about 1,000 per second |
| Combined peak | 580 + 1,000 | about 1,600 per second |
| Busy slots at combined peak | 1,600 x 2 s | 3,200 |
| Slots at 70% utilization | 3,200 / 0.7 | about 4,570 |
| Hosts with 60 sandbox cores each | 4,570 / 60 | about 77 |
| Hosts for the everyday peak only | 580 x 2 / 0.7 / 60 | about 28 |
| Sandbox starts per host at peak | 1,600 / 77 | about 21 per second |
| Submission code stored | 3,000,000 x 2 KB | 6 GB per day, about 2.2 TB per year |
| Submission and verdict records | 3,000,000 x 1 KB | 3 GB per day, about 1.1 TB per year |
| All hidden tests | 4,000 x 5 MB | 20 GB |
| Status reads at peak | 1,600 per second x 3 polls each | about 4,800 per second |

These numbers lead to three conclusions:

- **CPU is the bottleneck:** The request rate and the storage are modest. The worker fleet drives both cost and latency.
- **Tests fit on each host:** All 20 GB fit on a local disk, so workers do not download tests for every run.
- **Contests are predictable:** The fleet must grow from about 28 to 77 hosts, and we know the start time. We can scale before the contest starts.

**API:**

```
GET  /v1/problems?tag=&difficulty=&cursor=
GET  /v1/problems/{problem_id}

POST /v1/runs                       (sample cases or custom input)
  body: {problem_id, language, code, custom_input?}
  202:  {run_id, status: "QUEUED"}
GET  /v1/runs/{run_id}

POST /v1/submissions
  header: Idempotency-Key: <uuid from the client>
  body:   {problem_id, language, code, contest_id?}
  202:    {submission_id, status: "QUEUED"}
  400 bad language or code too large | 403 contest closed | 429 too many requests

GET  /v1/submissions/{submission_id}
  200: {status, verdict?, passed, total, cpu_ms?, memory_kb?, compile_log?}
GET  /v1/submissions?problem_id=&cursor=      (the caller's own history)

GET  /v1/contests/{contest_id}/leaderboard?cursor=
```

- **Asynchronous result:** The server returns 202 because judging may take several seconds. An open request would hold a connection for the whole wait.
- **Status updates:** The client polls once per second and slows down after 10 seconds. Polling is simple and easy to cache. Server-sent events are a later improvement if polling cost matters.
- **Safe retry:** The submission ID is a hash of the user ID and the idempotency key. A repeated click or a network retry returns the same submission.
- **Access:** Only the owner can read a submission. The server takes the user ID from the session and never from the body.

**Data model:**

I use DynamoDB for submissions because reads go by key and writes grow steadily. PostgreSQL would also handle this write rate. Problem data is small and rarely changes.

| Store | Key | Main fields |
|---|---|---|
| `problems` | `problem_id` | title, difficulty, tags, statement, limits, `active_test_version` |
| `submissions` | `submission_id` | user, problem, language, contest, `accepted_at`, status, `current_judge_version`, verdict summary, `needs_enqueue` |
| `submission_code` | `submission_id` | source code, at most 64 KB |
| `judgements` | `submission_id`, `judge_version` | verdict, passed, CPU time, memory, test version, image digest, host, finished time |
| `contest_attempts` | `contest_id#user_id#problem_id`, `accepted_at#submission_id` | verdict and judge version, written by the score service |
| `contest_results` | `contest_id#user_id`, `problem_id` | solved flag, accepted time, wrong attempts, version |
| Object storage | `tests/{problem_id}/{version}` | immutable inputs, expected outputs and checker |
| Redis | `contest_id` | sorted set for the leaderboard, plus a short cache of statuses |

- **History index:** A secondary index on `user_id#problem_id` and `accepted_at` serves the history page.
- **Contest attempts:** One key in `contest_attempts` holds every attempt that affects one score. This is a table because a DynamoDB global index is only eventually consistent, so a read right after a verdict could miss that verdict.
- **Small status updates:** The code sits in its own table, so a status change does not rewrite it.
- **Fixed inputs:** Each judging request pins the test version and the image digest. We can then explain or repeat any verdict.
- **Sample runs:** A run record expires after one day.

Submission states:

```
QUEUED -> RUNNING -> DONE (with a verdict)
   ^         |
   +---------+   the message becomes visible again after an infrastructure failure
```

**Architecture:**

```
 Browser
    |---- problem pages ----> CDN ----> Problem service ----> problems table
    |
    v
 API gateway (login, rate limits)
    |
    v
 Submission service --(1) save row and code--> submissions, submission_code
    |
    +--(2) send IDs only--> queues: contest | practice | sample | rejudge
                                |
                                |  hosts pull when a slot is free
                                v
        +------------------ Worker host ---------------------+
        |  Host agent: leases a message, loads cached tests   |
        |     |  one input at a time        ^ output          |
        |     v                             |                 |
        |  Fresh microVM: compile, then run user code         |
        |  (no network, no secrets, no expected outputs)      |
        |                                                     |
        |  Checker, outside the microVM: compares the outputs |
        +----------------------+------------------------------+
                               | (3) conditional write
                               v
                          judgements + submissions
                               | change stream
                               v
                 Score service --> contest_results --> Redis leaderboard
```

**Main path:**

1. The submission service checks the size, language, contest window and rate limit.
2. It saves the code and a QUEUED row that carries a `needs_enqueue` mark. It then sends the message and removes the mark.
3. A host agent with a free slot receives the message and sets the status to RUNNING.
4. The agent takes a ready sandbox, copies in the code and compiles it.
5. The agent feeds test inputs one at a time and checks each output outside the sandbox.
6. The agent commits the verdict, deletes the message and destroys the sandbox.

**Deep dives:**

**1. Isolating untrusted code:**

A plain container shares the host kernel, so one kernel bug can expose the host. I choose a small virtual machine per submission, such as Firecracker, because it gives each submission its own guest kernel. gVisor is a reasonable second choice if virtual machines are not available.

| Threat | Control |
|---|---|
| Escape to the host | MicroVM boundary, unprivileged host process, restricted system calls, fast patching |
| Attacks over the network or data theft | The sandbox has no network device |
| Fork bomb | A limit on processes |
| Memory or disk exhaustion | A memory limit and a small temporary file system |
| Endless loop or sleep | CPU and wall-clock limits that the host enforces |
| Huge output | The agent stops reading at a cap and returns Output Limit Exceeded |
| Hostile compile input | Compilation runs in the sandbox under its own limits |
| Reading another user's code | The sandbox is destroyed after one submission |
| Stealing cloud credentials | The guest has no credentials, and the host role is narrow |

The worker hosts sit in a separate account and subnet. Their role can read tests, read queued code and write verdicts, and it can do nothing else.

**2. Protecting the tests and the verdict:**

User code can change anything inside its own sandbox, including our test harness. The host therefore treats all output from the sandbox as untrusted data. The expected outputs and the checker never enter the sandbox. The host also measures time and memory from outside.

User code must see an input to solve it, so it could print that input. I hide program output for hidden cases during contests. I also cap the output returned by sample runs.

**3. Running many cases quickly:**

A new process for each case is the cleanest choice. It is slow for languages with a heavy start. If a process takes 50 ms to start, 100 cases add 5 seconds.

I keep one process per submission. The agent sends one input, waits for one output and starts a timer for each case. A crash or a timeout then points to an exact case. The cost is that global variables survive between cases, so the documentation must say this. A problem can request a fresh process for each case.

Fresh sandboxes also need a fast start. Each host keeps about 30 ready sandboxes, restored from snapshots. At 21 starts per second, that covers more than one second of demand. I would load test the refill rate because it depends on the image and the disk.

**4. Queueing and no lost work:**

- **Between the save and the send:** A crash after step 2's save leaves a row with the `needs_enqueue` mark. A sweeper finds marked rows older than 30 seconds and sends them again. The mark also stops the sweeper from resending rows that only wait in a long queue.
- **During the run:** The longest normal run is 10 seconds of compile plus 20 seconds of tests. The timing rerun in deep dive 6 can add at most 20 seconds, which makes 50. I set the visibility timeout to 60 seconds. If a host dies, the message appears again and another host judges it.
- **At the commit:** The worker writes the judgement only if no row exists for that `submission_id` and `judge_version`. The same transaction updates the submission. The first result wins, and a duplicate run changes nothing.
- **Repeated failure:** After three deliveries, the message moves to a dead-letter queue. The submission shows Internal Error, and it does not count against the user.

The system retries only infrastructure failures. Wrong Answer and Time Limit Exceeded are valid results, so they are final.

**5. Fair sharing:**

Contest submissions, practice submissions, sample runs and rejudging have separate queues. Contest work gets reserved hosts, about 1,000 x 2 / 0.7 / 60 = 48. That number includes the sample runs of contest entrants, which are two thirds of the contest load. Idle reserved hosts may take practice work. Rejudging uses only spare capacity.

Each user may have two executions in progress. This limit stops one script from filling a queue, and the API returns 429 beyond it.

**6. Fair time limits:**

- All judging hosts use the same machine type, and one sandbox gets one whole physical core.
- The limit applies to CPU time. A longer wall-clock limit catches code that sleeps.
- Each language has its own multiplier, set by running reference solutions.
- A case that finishes within 5% of its limit runs once more in a fresh process inside the same job. I keep the better time.
- A known test program runs on each host every few minutes. The agent removes a slow host from service.

**7. Scaling:**

The autoscaler watches the age of the oldest message and the queued work per slot. CPU use alone is a poor signal, because a full fleet looks the same with a short or a long queue.

New hosts need a few minutes to load images and tests. I therefore scale by schedule 30 minutes before a contest and react to the queue on other days.

**Example of a zone failure at peak:** Losing one of three zones removes about 26 of 77 hosts. The other 51 hosts have 3,060 slots and finish about 1,530 executions per second. Work arrives at 1,600 per second, so the backlog grows by 70 per second. After 5 minutes it holds 21,000 jobs, which adds about 14 seconds of wait. That is close to the whole contest target, so I would pause sample runs early to protect submissions.

**Trade-offs:**

| Choice | Alternative | Why I choose it |
|---|---|---|
| Queue with pulling workers | Direct calls to workers | A burst waits in the queue, and a dead worker loses nothing. The cost is a small delay. |
| MicroVM per submission | Shared container | Isolation matters most here. The cost is start time, which the ready pool hides. |
| One process for all cases | One process per case | It is much faster for slow-starting languages. The cost is state that survives between cases. |
| Polling | WebSocket | It needs no connection state. The cost is about 4,800 cheap reads per second at peak. |
| At-least-once with one recorded verdict | Trying to run exactly once | A host can always fail after the run and before the commit. Repeating a run is harmless. |
| Own hosts | Serverless functions | We control the core, the timing and the ready pool. Serverless is a good first version for low traffic. |
| Stop at the first failure | Run every case | It saves CPU. The user gets less detail. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Worker host dies | Its runs stop | Messages return after 60 seconds, and other hosts repeat the runs. |
| Queue is unavailable | New work does not start | Rows are saved with the mark, and the sweeper sends them later. |
| Database write fails at commit | The verdict is not saved | The agent retries, and then lets the message return. |
| Bad test version | Many wrong verdicts | We restore the previous version and judge again. |
| Bad language image | Failures in one language | New images go to a few hosts first, and the pinned digest allows rollback. |
| Redis is lost | The leaderboard disappears | We rebuild it from `contest_results`. |
| Suspected sandbox escape | Possible host compromise | We isolate the host, keep it for investigation, replace its credentials and stop that language if needed. |

- **User metrics:** I track the time from submit to verdict at the 50th, 95th and 99th percentiles, by queue and language.
- **Queue metrics:** I track the oldest message age, the arrival rate, the finish rate and the dead-letter count.
- **Worker metrics:** I track slot use, ready sandboxes, start time and the timing check on each host.
- **Quality metrics:** I track the verdict mix per problem and language. A sudden drop in the accepted rate often means a bad test or image.
- **Constant check:** A test account submits one known solution for each verdict type every minute.
- **Alerts:** Someone is paged if the oldest contest message is over 10 seconds old, if Internal Error passes 0.1%, or if a sandbox tries a forbidden action at an unusual rate.

**Follow-ups:**

1. **Contest with 50,000 participants:** I scale before the start, reserve 48 hosts and use the contest queue. Problem pages come from the CDN, but only after the start time. If capacity runs short, I pause rejudging first and sample runs second.
2. **Live leaderboard:** The score service reads the change stream. For each verdict, it saves the attempt in `contest_attempts` and then recomputes that user's result on that problem from a strongly consistent read of all attempts, ordered by `accepted_at`. It saves the result only if its version has not changed since the read, and it repeats the step otherwise. Verdicts can finish out of order, so adding to a counter would give wrong penalties. Redis stores one sorted-set score, `solved x 10^7 + (10^7 - 1 - penalty_seconds)`. The top pages are cached for a few seconds.
3. **Worker death in the middle of a run:** The message becomes visible after 60 seconds, and another host starts again. The conditional write protects against the first host coming back late. If 60 seconds is too slow for a contest, a 10-second lease with heartbeats finds the failure sooner.
4. **Fair time limits:** I use one machine type, one physical core per sandbox, CPU time and tested language multipliers.
5. **Wrong hidden test:** I publish a new immutable test version and find the affected submissions. Each one gets a new `judge_version` on the rejudge queue. Old judgements stay as history. The submission moves only to a higher judge version, and the scores are then recomputed.
6. **Several correct outputs or interactive problems:** Each problem names a checker, such as exact match, number tolerance or a custom program. Custom checkers run in their own sandbox, since they parse hostile output. An interactive problem connects the user program to a judge program through the agent.
7. **Copied solutions:** An offline job normalizes the code into tokens and compares fingerprints within one contest problem. A person reviews close matches before any penalty, because short solutions often look alike.
8. **New language:** I build an image with a compile command, a run command and an input adapter. I set the time multiplier from reference solutions. I then release the image to a few hosts and run the known-verdict checks.

**What a strong answer shows at each level:**

- **SDE I (L4):** The candidate separates the web tier from the workers with a queue. They store the submission first, return an ID and set time and memory limits. They know that untrusted code cannot run on the web server.
- **SDE II (L5):** The candidate sizes the fleet from CPU seconds. They explain isolation layers, visibility timeouts, duplicate delivery and the conditional verdict write. They scale on queue age and keep expected outputs outside the sandbox.
- **SDE III (L6):** The candidate leads with the threat model and the failure cases. They cover fair timing, reserved contest capacity, out-of-order scoring, versioned rejudging, image rollout and what to shed first. They also name a simple first version and say when to replace it.

**Time plan for a 55-minute round:** Leadership Principles may take 20 to 30 minutes, which can leave about 30 minutes for design. I would spend 4 minutes on questions, 3 on scale and 8 on the main path. I would then spend 10 minutes on isolation and queueing, and 5 on contests, failures and monitoring.
