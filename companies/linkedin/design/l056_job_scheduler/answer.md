# l056: Design answer

The main answer covers the CI/CD form, because the Jul and Aug 2026 onsite reports used it. The deep dives then show how the base form and the calendar form reuse the same core.

**Core idea:** One relational row per task is the only source of truth. Every state change is a compare-and-swap on that row. Workers pull work under a lease, and each lease carries a number that blocks late writes from an old worker.

**Plan for 60 minutes:** Spend 6 minutes on scope, 5 on scale, 7 on the API and data model, 12 on the architecture and 25 on deep dives. Keep 5 minutes for failure modes and a summary.

**Clarify:**

1. Is the scope the scheduler alone, or the path from a code change to live output? I would cover the full path and go deep on the scheduler.
2. Can the source host reach our network? This decides between a webhook and polling.
3. What share of jobs needs a GPU, a special operating system or a large machine?
4. Which work may wait at peak hours, and which work may never wait?
5. Do pipelines deploy to production? Deployments need approvals, locks and stricter retry rules.
6. Do we run code from untrusted forks? This sets the isolation level and the access to secrets.

I would write the promises on the board before drawing:

- An accepted task is durable, and its state is strongly consistent.
- A task runs at least once, and only one attempt can record a result.
- Dispatch takes less than one second when a matching slot is free.
- The dashboard may be 5 seconds behind.

**Scale:**

All CI inputs below are assumptions that I would confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 10,000 engineers x 5 | 50,000 |
| Tasks per day | 50,000 x 20 | 1,000,000 |
| Peak hour (15% of the day) | 1,000,000 x 0.15 | 150,000 tasks, about 42 per second |
| Busy slots at peak, 5 minute mean | 150,000 x 5 / 60 | 12,500 |
| Slots at 80% use | 12,500 / 0.8 | 15,625 |
| Hosts with 4 slots | 15,625 / 4 | about 3,907 |
| Mean busy slots over 24 hours | 1,000,000 x 5 / 1,440 | about 3,470 |
| State writes at peak | 42 x 5 changes | about 210 per second |
| Host heartbeats every 10 s | 3,907 / 10 | about 390 per second |
| Logs at 1 MB per task | 1,000,000 x 1 MB | 1 TB per day raw |
| Artifacts, 10% of tasks at 100 MB | 100,000 x 100 MB | 10 TB per day, 140 TB for 14 days |
| GPUs, 2% of tasks at 20 minutes | 150,000 x 0.02 x 20 / 60 | 1,000 busy at peak |

This arithmetic leads to three conclusions.

- The metadata load is small. State changes and heartbeats add up to about 600 small writes per second at peak. One relational primary can serve that with room to spare, so sharding here is for fault isolation.
- Peak demand is about 3.6 times the daily mean (12,500 / 3,470). Autoscaling therefore matters more than database throughput.
- Artifacts dominate storage, so they need retention rules from the first day.

The base form has a different shape:

- Ten million tasks per day is about 116 per second on average (10,000,000 / 86,400).
- People choose round times. If 20% of tasks fall exactly on the hour, each hour mark has 2,000,000 / 24, or about 83,000 tasks due at once.
- With 64 logical shards, that is about 1,300 tasks per shard, or three claim batches of 500.
- Ten million rows at 1 KB take 10 GB before indexes, so storage is easy and the burst is the hard part.

**API:**

```text
# CI/CD form
POST /repos/{repo}/runs            Idempotency-Key: <key>
     {commit_sha, trigger, params}            -> 202 {run_id}
GET  /runs/{run_id}                           -> run, tasks, states
POST /runs/{run_id}/cancel                    -> 202
POST /tasks/{task_run_id}/approve  {decision} -> 200
GET  /tasks/{task_run_id}/logs?attempt=&from_seq=   (server-sent events)

# Worker protocol. Every call starts at the worker.
Claim(worker_id, labels, free_resources, wait=20s) -> {task, attempt, lease_epoch, expires_at}
Start(task_run_id, lease_epoch) -> ok | stale
Heartbeat(worker_id, [(task_run_id, lease_epoch)]) -> {renewed[], lost[], cancel[]}
Complete(task_run_id, lease_epoch, result, artifacts[]) -> ok | stale

# Base form
schedule(task_id, run_at_ts, payload) -> created | exists | conflict
cancel(task_id)                       -> canceled | too_late | not_found
query(window_start, window_end, cursor, limit) -> {tasks[], next_cursor, as_of}
```

`Complete` is safe to repeat with the same epoch, because the reply may be lost after the commit. `query` returns `as_of`, so the dashboard can show how old its data is.

**Data model:**

```text
pipeline_definition(id, repo_id, commit_sha, dag, policy)
pipeline_run(id, org_id, repo_id, definition_id, commit_sha, trigger, status,
             idempotency_key, created_at)            UNIQUE(repo_id, idempotency_key)
task_run(id, run_id, org_id, repo_id, name, status, remaining_deps, priority,
         pool, requirements, attempt, max_attempts, lease_epoch, lease_expires_at,
         worker_id, ready_at, timeout_s)
task_dependency(task_run_id, upstream_id, allow_failure)
task_attempt(task_run_id, attempt, worker_id, started_at, ended_at, exit_reason)
worker(id, labels, capacity, last_heartbeat_at, state)
usage(scope, scope_id, running, max_running)         -- organization or repository
environment_lock(environment, owner_task_run_id, fence, expires_at)
outbox(id, event, created_at, published_at)
audit_event(id, actor, entity, old_state, new_state, correlation_id, at)

scheduled_task(task_id, shard, run_at, payload_ref, status, lease_epoch, series_id)
         INDEX (shard, run_at) WHERE status = 'SCHEDULED'   -- poller
         INDEX (run_at, task_id)                            -- dashboard, any status
```

I choose a relational database such as PostgreSQL. Dependency release, quota checks and the outbox all need a transaction over several rows. Logs and artifacts go to object storage, and the database keeps only their addresses and checksums.

**Task states:**

```text
PENDING --deps done--> WAITING_APPROVAL --approved--> READY
PENDING --deps done, no approval needed-------------> READY
READY --claim--> LEASED --start--> RUNNING --> SUCCEEDED | FAILED | TIMED_OUT
LEASED or RUNNING --lease expired, attempts left----> READY (attempt + 1)
LEASED or RUNNING --lease expired, none left--------> FAILED
RUNNING --failed or timed out, retry policy allows--> READY (attempt + 1)
WAITING_APPROVAL --rejected-------------------------> CANCELED
PENDING --upstream failed--> SKIPPED
any non-terminal state --cancel--> CANCELED
```

A terminal state never changes. A manual rerun creates a new run that points to the old one, so the history stays true.

**Architecture:**

```text
 source host --webhook--> +-----------------+
 poll repair ------------>| Trigger service |  dedupe, pin the commit,
 timer ------------------>|                 |  parse and validate the DAG
 person ----------------->+--------+--------+
                                   | one transaction: run + tasks + outbox
                                   v
     +------------+       +-----------------+  replicate  +-----------+
     | Reaper     |<----->| Metadata store  |------------>| Followers |
     +------------+       | (source of      |             +-----+-----+
     +------------+       |  truth)         |                   |
     | Dispatcher |<----->+--------+--------+             dashboard reads
     +-----^------+                | outbox
           | Claim, Heartbeat,     v
           | Complete        event stream --> status checks, UI, audit
     +-----+-------------------------------+
     | Worker pools                        |
     |  cpu-small | cpu-large | gpu | mac  |<-- autoscaler for each pool
     |  one fresh sandbox for each task    |
     +-----+-----------------------+-------+
           | log chunks            | artifacts
           v                       v
     +-------------+         +----------------+
     | Log gateway |-------->| Object storage |
     +------+------+         +----------------+
            | server-sent events
            v
         browser
```

1. The trigger service receives a change, pins the commit SHA and reads the pipeline file from that commit.
2. It checks the graph with a topological sort in O(V + E) time. A definition with a cycle gets an error that names the cycle.
3. One transaction writes the run and all its tasks. Root tasks start as READY, or as WAITING_APPROVAL if they need one.
4. A worker with free space makes a long-poll `Claim` call. The dispatcher picks a task by policy and leases it.
5. The worker fetches the code at the pinned commit, runs the task in a sandbox, streams the logs and uploads the artifacts.
6. `Complete` records the result and releases the dependent tasks in one transaction.

I keep a message broker out of the dispatch path. At 42 tasks per second the database can serve as the queue, and this removes one place where two systems can disagree. The outbox feeds a stream for status checks, notifications and audit.

**Deep dives:**

### 1. Trigger: push or pull

One interviewer insisted on pull, so I would show both sides and avoid an argument.

| | Webhook (push) | Polling (pull) |
|---|---|---|
| Delay | About a second | Half the poll interval on average |
| Network | CI needs a reachable endpoint | CI only makes outbound calls |
| Missed changes | Lost deliveries need repair | The next poll finds the current state |
| Load | Matches the number of changes | Matches the number of repositories |

Polling 20,000 repositories every 60 seconds costs 333 requests per second and adds 30 seconds of mean delay. I would use the webhook as a fast hint. A repair poll reads the branch heads of the 5,000 most active repositories every 5 minutes, which is about 17 requests per second. It reads the other 15,000 once an hour, which adds about 4 per second, so no repository depends on webhooks alone.

Both paths create the same key from repository, ref, commit and trigger type, so the unique constraint drops the duplicate. A manual rerun uses a new key from the client. The webhook handler verifies the signature, stores the event and only then replies.

If the network accepts no inbound calls, polling becomes the main path. The word "pull" may also refer to two other steps. Workers do pull jobs from the scheduler, and they do pull code from the source host. I would ask which step the interviewer means.

### 2. Dependency release

On success, one transaction does this work:

```sql
UPDATE task_run SET status = 'SUCCEEDED'
 WHERE id = :t AND lease_epoch = :e AND status = 'RUNNING';
-- Zero rows means a stale or repeated call. Stop here and change nothing else.

UPDATE task_run SET remaining_deps = remaining_deps - 1
 WHERE id IN (SELECT task_run_id FROM task_dependency WHERE upstream_id = :t);
-- Lock these rows in id order first, so that two parents cannot deadlock.
-- Rows that reach 0 move to READY or WAITING_APPROVAL, but only if they are
-- still PENDING. A canceled or skipped task must not come back to life.
-- Insert outbox and audit rows, and lower the usage counters.
```

Two parents can finish at the same moment. The row lock makes their updates take turns, so exactly one of them sees the counter reach zero. The first statement succeeds only once, so a repeated `Complete` cannot lower a counter twice.

When a task fails for good, the same transaction walks the graph and marks its descendants SKIPPED. An edge with `allow_failure` counts as satisfied instead.

### 3. Matching a job to a CPU or GPU worker

- **Declare:** The job states CPU, memory, GPU type and count, operating system and labels. A platform default covers jobs that state nothing.
- **Classify:** The trigger service maps these needs to one pool, such as `cpu-small`, `cpu-large`, `gpu-a100` or `mac`. An impossible request fails at once with a clear message.
- **Filter:** The dispatcher offers a worker only the tasks from pools that it can serve and that fit its free space.
- **Protect scarce hosts:** A CPU job does not use a GPU host by default. A pool may lend spare CPU to short jobs that can be stopped at any time.
- **Pack:** Large requests can starve while small ones fill every gap. After a wait limit, the dispatcher reserves one host for the large job and lets that host drain.
- **Learn:** The system records real CPU, memory and GPU use. It then tells owners when a job asks for a GPU and barely uses it.

### 4. Scheduling order and the claim

For each pool, the dispatcher applies these steps in order.

1. **Admission:** Skip a task if its organization quota or repository limit is full, or if its environment lock is held.
2. **Fair share:** Use deficit round robin across organizations. Each turn adds credit by weight, and a task spends credit equal to its expected slot-minutes. Charging by task count would favor owners of long jobs.
3. **Priority:** Inside one organization, take the highest priority class first.
4. **Aging:** Raise the effective priority with waiting time, so a low class still runs.

```sql
UPDATE task_run
   SET status = 'LEASED', lease_epoch = lease_epoch + 1, worker_id = :w,
       lease_expires_at = now() + interval '30 seconds'
 WHERE id = (SELECT id FROM task_run
              WHERE status = 'READY' AND pool = :pool AND org_id = :org
              ORDER BY priority DESC, ready_at
              LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id, attempt, lease_epoch;
```

The same transaction raises `usage.running` only while it is below the limit. If that update changes no row, the claim rolls back. Several dispatchers can run at once, because correctness comes from the database and not from a single leader.

### 5. A worker dies in the middle of a task

- The worker sends a heartbeat every 10 seconds, and each lease lasts 30 seconds.
- A reaper scans for expired leases every 5 seconds, so a task returns to READY at most about 35 seconds after the last heartbeat.
- The next claim raises `lease_epoch`. A late `Complete` from the old worker carries the old epoch, and the update changes no row.
- A deployment that cannot renew must stop after 25 seconds, before its lease ends. This reduces overlap, but a paused process can still overlap, so the fence in the next section remains necessary.
- A build or test task may keep running while it retries the heartbeat, because the epoch check already blocks its late result. A renewal after the expiry time still succeeds if the reaper has not yet moved the task.
- Each attempt has its own log and artifact path. The winning `Complete` names the artifacts that count.
- A lost worker uses an infrastructure retry, up to 3 attempts with backoff. A task that kills every host it touches then stops.
- A failed test is a real result, so the default is no retry. Automatic retries there would hide flaky tests.

The epoch protects our own database only. An external system never sees it unless we pass it along, so deployments need the next section.

### 6. Deployments, approvals and locks

A deployment enters WAITING_APPROVAL after its dependencies succeed. The approval stores who approved which commit. The approver must hold a role on that environment.

At claim time, the task takes the environment lock and receives a `fence` number that only goes up. The deploy target stores the highest fence it has seen and rejects a lower one. The idempotency key is the `task_run_id`, which stays the same across attempts, so a second attempt joins the first deployment.

An expired lock is dangerous here, because the first deployment may still be in progress. The next attempt first asks the target for the status of that key. If the target cannot answer, the system pages a person and keeps the environment locked.

### 7. Live build output in the browser

1. An agent outside the sandbox reads the process output. It cuts a chunk every 500 ms or at 64 KB, whichever comes first.
2. The agent masks known secret values and adds `(task_run_id, attempt, seq)` to the chunk.
3. One connection per host carries the chunks of all its tasks to a log gateway, which is chosen by a hash of the task id.
4. The gateway keeps a recent tail in memory and writes larger blocks to object storage every 30 seconds or 1 MB. It acknowledges a chunk only after that block is stored, and the agent keeps unacknowledged chunks on local disk.
5. The browser opens a server-sent events stream with `from_seq`. The gateway sends the stored part first, then the live tail. After a disconnect, the browser resumes from its last sequence number.

At peak, the raw rate is 12,500 tasks x 1 MB / 300 s, or about 42 MB per second. This is a small load. Expected delay is about one second.

Server-sent events fit because data flows in one direction. A build that prints without limit is cut at a cap such as 100 MB, with a visible notice. If the gateway is slow, the agent spools to disk, so the build never blocks on logging. The page escapes the output, because build text can contain hostile HTML.

If a host dies, only the chunks that never reached the gateway are lost, which is about the last 500 ms. A log is lost further back only if the host and its gateway fail together. The page then shows that the attempt ended without a complete log.

### 8. Peak hours with too few workers

Suppose we have 10,000 slots and a 5 minute mean. Capacity is 120,000 tasks per hour against a demand of 150,000. The backlog grows by 30,000 per hour and reaches 60,000 after two hours. If demand then drops to 60,000 per hour, the backlog drains in one hour. The queue is stable over a day, so the policy question is who waits.

I would act in this order:

1. **Remove useless work:** A new push cancels older runs of the same pull request. Cached results skip tasks whose inputs did not change.
2. **Add workers:** The autoscaler targets backlog in slot-minutes divided by the wait goal. It also starts hosts before the known morning peak, because a cold host takes minutes.
3. **Lend idle quota:** An organization can exceed its share while others are idle. The loan ends as slots become free.
4. **Delay by class:** Nightly and batch jobs wait first. Draft pull requests come next, then normal pull requests. Merge queue builds come last.
5. **Reserve:** About 5% of the slots stay free for urgent fixes and rollbacks.
6. **Stop low-class work:** The scheduler may stop a nightly job and requeue it, at most twice. It never stops a deployment.

GPU supply often cannot grow within minutes. The GPU pool therefore depends on quotas, reservations and delay, and the CPU pool depends on autoscaling. The page shows each user the reason for the wait and an estimated start time.

### 9. Base form: timers, buckets and the dashboard

A task goes to one of 64 logical shards by a hash of `task_id`, and 4 physical databases hold the shards. A poller for each shard reads rows with `run_at <= now()` every 250 ms through the partial index. That is 64 x 4, or 256 small queries per second.

**Pickup budget:** The poll adds at most 250 ms. Three claim batches at an assumed 50 ms add 150 ms, and delivery adds about 50 ms. The total is 450 ms, which is inside one second when slots are free.

At an hour mark, 83,000 due tasks would need 83,000 free slots to start at once. The claims alone are about 21,000 row updates for each of the 4 databases, so I would load test this burst before I promise one second. I would offer optional jitter for tasks that do not need an exact second. I would also report dispatch delay and capacity delay as separate metrics.

`schedule` commits on the leader before it returns, and the poller reads the leader. `cancel` is a compare-and-swap from SCHEDULED to CANCELED. A claim is a compare-and-swap from SCHEDULED to LEASED, so exactly one of the two wins. When the claim wins, `cancel` returns `too_late`, and the next heartbeat reply asks the worker to stop on a best-effort basis. The worker passes `task_id` to the payload code as its idempotency key, so a second attempt can detect work that is already done.

**Bucket size:** A wide-column store has no such secondary index, so the partition key becomes `(shard, time_bucket)`. The table assumes 10 million tasks spread over one day and 64 shards.

| Bucket | Partitions per day | Mean rows per partition | Partitions for a one-hour query |
|---|---|---|---|
| 1 second | 5,529,600 | about 2 | 230,400 |
| 1 minute | 92,160 | about 109 | 3,840 |
| 1 hour | 1,536 | about 6,510 | 64 |

I would choose one minute with `run_at` as the sort key. Poll rate and bucket size are then separate choices, because the poller reads a short range inside the current bucket. The poller also rereads older buckets until every row in them is claimed. A task whose time has already passed goes into the current bucket.

**Dashboard:** `query` reads one follower of each of the 4 databases, merges the four sorted results and pages by `(run_at, task_id)`. Counts for each minute come from a small rollup table. If a follower is more than 5 seconds behind, the service leaves it out of rotation. The dashboard never reads the leader without a rate limit.

**Recurring jobs:** The claim of one occurrence also inserts the next one, in the same transaction. `UNIQUE(series_id, run_at)` blocks a duplicate. After an outage, a policy on the series chooses to run once, run all or skip.

### 10. Calendar form

Store the local wall time, the IANA zone name and the recurrence rule for an event. Store UTC only for each computed occurrence. A weekly 09:00 meeting must stay at 09:00 after a clock change, and a rule stored in UTC would shift by an hour.

- **Expansion:** A job expands each series for the next 90 days into an `occurrence` table. A read beyond that range expands the rule on demand.
- **Exceptions:** An edit to one instance is stored under `(series_id, original_start)`. An edit to "this and later events" ends the old series and starts a new one.
- **Clock jumps forward:** A local time such as 02:30 may not exist. I would shift it by the length of the gap, to 03:30.
- **Clock jumps backward:** A local time may occur twice. I would use the first one.
- **Zone rule changes:** A new time zone database triggers a new expansion of future occurrences in the affected zones.
- **Conflicts:** Two events overlap when `a.start < b.end AND b.start < a.end`. A room uses a database exclusion constraint, so two bookings cannot both commit. A person may accept overlapping events, so the service only warns.

### 11. Isolation and secrets

Build code is untrusted code. Each task gets a fresh sandbox, and a small virtual machine is safer than a shared-kernel container. A run from a fork receives no secrets. Trusted runs receive short-lived credentials that are limited to one repository and one environment. An untrusted branch cannot write to the cache that the main branch reads.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Database as the queue | One source of truth and simple recovery | Claims load the primary | Claims reach several thousand per second |
| Workers pull | Easy scaling, no inbound access to workers | Long-poll connections | Placement needs a global view, such as multi-host GPU jobs |
| 30 second lease | Fast recovery | False expiry during a long pause | Longer for tasks that are costly to repeat |
| At-least-once execution | Work survives failures | Payloads need idempotency | Effects that cannot repeat wait for a person |
| Follower reads for the dashboard | Protects the schedule path | Up to 5 seconds of delay | A user needs to see their own write at once |
| Fresh sandbox per task | Strong isolation | Slower start | Warm pools for trusted repositories |
| Fair share before priority | One team cannot block the rest | An urgent task may wait for its turn | The reserved slots cover true emergencies |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Dispatcher crash | Claims move to another instance | All state is in the database, so nothing is rebuilt |
| Database failover | Writes pause for a short time | A synchronous replica takes over with every lease and epoch |
| Database outage longer than a lease | Workers cannot renew | Build and test tasks keep running. The reaper waits one full lease after recovery, so they can renew first and a mass requeue is avoided. Deployments stop and follow section 6. |
| `Complete` reply lost | The worker sends it again | The same epoch returns the stored result |
| Webhook lost or repeated | A run is late or requested twice | The repair poll finds it, and the unique key drops the copy |
| Outbox publisher down | Status checks are late | Rows wait and are sent later, and consumers drop repeats |
| Log gateway down | Live view stops | The agent spools, and the browser resumes by sequence number |
| Bad worker image | A pool fails quickly and drains the queue | Quarantine a host after repeated infrastructure failures, and roll out images in stages |
| Wrong clock on a host | Leases could look valid for too long | Only the database clock decides expiry |

**Signals to watch:**

- Dispatch delay (p50 and p99) with a free slot, and queue wait for each pool, class and organization.
- Oldest READY task, backlog in slot-minutes and worker use for each pool.
- Expired leases, rejected stale completions and infrastructure retry rate.
- Delay between a parent's success and the release of its child.
- Webhook-to-run delay, and the number of runs found only by the repair poll.
- Environment lock wait, approval wait, replica lag and log delay.

**Alerts:** I would page on a dispatch p99 above one second for 5 minutes. I would also page when a pool has old READY tasks and idle matching slots, because that pattern means the scheduler is broken. A long queue with full workers is a capacity warning.

**Follow-ups:**

1. **What if a worker dies during a task?** The lease ends, the reaper returns the task to READY within about 35 seconds, and the next claim raises the epoch. The old worker's result is refused. Deployments also check the target by idempotency key first.
2. **How do you match a CI job to a CPU or GPU worker?** The job declares its needs, and the service maps them to one labeled pool. Workers claim only what fits. GPU hosts are kept for GPU jobs, and a reservation protects large requests.
3. **What happens at peak when workers run short?** Cancel outdated runs, scale the CPU pool, lend idle quota, and then delay nightly work first. Reserved slots keep urgent fixes moving, and aging prevents starvation.
4. **How does the page show live output?** An agent sends numbered chunks to a gateway, and the browser reads them over server-sent events. The sequence number gives resume and replay.
5. **Push or pull from the source host?** Use a webhook for speed and a slow poll for repair. Use polling alone when the CI network accepts no inbound calls.
6. **How would you grow tenfold?** That gives about 420 tasks and 2,100 state writes per second at peak. I would split into cells by organization, each with its own database, dispatcher and gateways. A cell also limits the damage of a bad release. A shared worker pool then needs a broker that hands slots to cells.
7. **Can you promise exactly-once execution?** No. A worker can finish the effect and die before it reports. We promise one recorded result, and a key lets the payload drop a repeat.

**What a strong answer shows at each level:**

- **Senior:** The candidate gives a correct data model, a lease with heartbeats, dependency release in a transaction and idempotent calls. The design handles a dead worker and a lost message.
- **Staff:** The candidate settles the scope early, uses numbers to choose the design, and covers the path across trigger, scheduler, workers, logs and deployment. Candidate reports say that a design inside one service caps the level at Senior. Fair sharing, peak policy and the limit of the epoch check come up without a prompt.
- **Senior Staff:** The candidate brings real CI opinions on labeled pools, GPU scarcity, untrusted code, cache safety, merge queues and flaky tests. The candidate also explains who sets quotas, how teams move over from an old system, and which measure shows that developers wait less. A generic template failed at this level in one report.

**A sentence to say:** "I will design the scheduler from the failures that users of tools such as Step Functions, Slurm and GitHub Actions see."
