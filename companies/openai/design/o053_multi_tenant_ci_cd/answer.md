# o053: Design answer

**Core idea:** One relational row for each job is the source of truth. Every state change is a compare-and-swap on that row. A worker holds a lease, and each claim carries a number called the epoch. An old epoch can never change the row, so each job has exactly one accepted result.

**Plan for 60 minutes:** The card shows no round length, so 60 minutes is an assumption. Spend 7 minutes on scope, 5 on scale, 8 on the API and data model, and 12 on one end-to-end flow. Spend 23 minutes on deep dives and 5 on failures and a summary.

**Clarify:**

1. What does "exactly once" cover? I would offer one accepted result for each job, plus a stricter mode for deployments.
2. Are the tenants outside customers or internal teams? Outside customers mean hostile code, so isolation must be stronger.
3. Do we host the workers, or can a tenant bring its own? I would host them first and keep the worker protocol open for both.
4. Do workflows deploy to production, or do they only build and test?
5. How fresh must the live status be, and do users also need live logs?
6. How long do we keep the run history, logs and artifacts?

I would write these promises on the board before I draw:

- An acknowledged push event is never lost, and it creates each matching run once.
- A job has one accepted result, and it releases its dependents once.
- A job whose worker died before the start is safe to run again, because no user code has run.
- One tenant cannot read another tenant's data or take its share of capacity.

**Scale:**

The card gives no numbers. All inputs below are assumptions that I would confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Jobs per day | 1,000,000 runs x 10 | 10,000,000 |
| Mean job rate | 10,000,000 / 86,400 | about 116 per second |
| Peak job rate | 10,000,000 x 0.10 / 3,600 | about 278 per second |
| Peak run rate | 1,000,000 x 0.10 / 3,600 | about 28 per second |
| Busy slots at peak | 1,000,000 jobs x 4 / 60 | about 66,667 |
| Slots at 80% use | 66,667 / 0.8 | about 83,333 |
| Hosts with 8 slots | 83,333 / 8 | about 10,417 |
| Mean busy slots | 10,000,000 x 4 / 1,440 | about 27,778 |
| State changes at peak | 278 x 5 | about 1,390 per second |
| Host heartbeats every 10 s | 10,417 / 10 | about 1,042 per second |
| Metadata at 2 KB per job | 10,000,000 x 2 KB | 20 GB per day, 1.8 TB for 90 days |
| Logs at 0.5 MB per job | 10,000,000 x 0.5 MB | 5 TB per day, 150 TB for 30 days |
| Log rate at peak | 66,667 x 0.5 MB / 240 s | about 139 MB per second |

These numbers lead to three conclusions.

- The control plane is small. A few thousand small writes per second do not force a complex store, so I can keep transactions.
- Compute dominates the cost. Peak use is 2.4 times the mean (66,667 / 27,778), so autoscaling matters.
- I still split the control plane into 16 cells by tenant, because a cell limits the damage of a failure. Each cell then has about 87 state changes per second and about 113 GB of metadata. One failed cell affects about 6% of tenants if they are spread evenly.

**API:**

```text
# From the git host
POST /webhooks/git           signed, carries event_id       -> 202 after a durable write

# From users. The tenant comes from the token, never from the body.
POST /repos/{repo}/runs      Idempotency-Key, {ref, workflow} -> 202 {run_id}
GET  /runs/{run_id}                          -> {version, status, jobs[]}
GET  /runs/{run_id}/events?after={version}   -> server-sent events
GET  /jobs/{job_id}/logs?attempt=&after_seq= -> server-sent events
POST /runs/{run_id}/cancel                   -> 202
POST /runs/{run_id}/rerun    Idempotency-Key -> 202 {new_run_id}
POST /jobs/{job_id}/resolve  {succeeded | failed | retry}  -> 200   # after a lost deploy

# From the host agent. Every call starts at the host.
Claim(session, pool, free_slots, wait=20s) -> [{job_id, epoch, spec}]
Start(job_id, epoch)                       -> ok {short-lived credentials} | stale
Renew(session)                             -> ok {cancel: [job_id]} | dead
Complete(job_id, epoch, result, artifacts) -> ok | stale
```

`Start` and `Complete` are safe to repeat with the same epoch, because a reply can be lost after the commit.

**Data model:**

```text
tenant(id, cell_id, plan, weight, max_running)
repo(id, tenant_id, git_host_ref, ...)
push_event(repo_id, event_id, ref, before_sha, after_sha, processed_at)
         PRIMARY KEY (repo_id, event_id)
ref_state(repo_id, ref, last_sha, seq, last_source)       PRIMARY KEY (repo_id, ref)
run(id, tenant_id, repo_id, trigger_key, workflow_path, commit_sha,
    status, version, rerun_of, created_at)    UNIQUE (repo_id, trigger_key, workflow_path)
job(id, run_id, tenant_id, name, status, remaining_deps, pool, epoch, session_id,
    lost_attempts, on_worker_loss, ready_at, timeout_s)   UNIQUE (run_id, name)
job_dep(job_id, needs_job_id)
job_attempt(job_id, epoch, host_id, started_at, ended_at, exit_reason, log_uri)
host_session(id, host_id, pool, expires_at, state)        -- LIVE or DEAD
tenant_usage(tenant_id, running)
outbox(id, run_id, version, event, published_at)
```

The `trigger_key` is the event id for a push, and it is the user's idempotency key for a manual start or a rerun. A rerun of the same commit can therefore create a new run, while a repeated click cannot.

I choose PostgreSQL for each cell. A job result changes the job, its dependents, the usage count and the outbox, and these must commit together. Logs and artifacts go to object storage under a path that starts with the tenant id. Artifact paths also hold the epoch, so two attempts never overwrite each other.

**Job states:**

```text
PENDING --all needs succeeded--> READY --Claim--> LEASED --Start--> RUNNING
RUNNING --Complete--> SUCCEEDED | FAILED        RUNNING --limit reached--> TIMED_OUT
LEASED  --session dead--> READY                 (no user code ran, always safe)
RUNNING --session dead, on_worker_loss=retry--> READY, or FAILED after 3 lost attempts
RUNNING --session dead, on_worker_loss=verify-> NEEDS_REVIEW --check or person--> any result
PENDING --a need failed--> SKIPPED              any open state --cancel--> CANCELED
```

A final state never changes. A rerun makes a new run that points to the old one.

**Architecture:**

```text
 git host --webhook--> +---------+    +--------------- cell (one of 16) ----------------+
 repair poll --------->| Ingress |    |                                                 |
 browser, CLI -------->| + auth  |--->| Workflow service      Dispatcher      Reaper    |
                       | routes  |    |  (parse, make DAG)    (fair choice)   (dead     |
                       | tenant  |    |        |                  |            hosts)   |
                       | to cell |    |        v                  v               |     |
                       +---------+    |   +--------------------------------+      |     |
                                      |   | PostgreSQL, 3 zones            |<-----+     |
                                      |   | jobs, runs, sessions, outbox   |            |
                                      |   +---------------+----------------+            |
                                      |                   | outbox relay                |
                                      |                   v                             |
                                      |             event stream                        |
                                      +-------^-----------|-----------------------------+
                      Claim, Start, Renew,    |           v
                      Complete                |     +---------------+   server-sent
                                      +-------+---+ | Status + log  |-- events --> browser
                                      | Hosts     | | gateways      |
                                      | agent +   |->               |
                                      | 1 micro-VM| +-------+-------+
                                      | per job   |         v
                                      +-----+-----+   object storage
                                            +--artifacts-->  ^
```

One push flows through the system in this order.

1. Ingress checks the webhook signature, finds the tenant's cell and stores `push_event`. It replies only after that commit.
2. The workflow service reads the workflow files at the pushed commit. It checks the limits and rejects a graph with a cycle.
3. One transaction inserts the run, all its jobs and the outbox rows, and it marks the event as processed. Jobs without dependencies start as READY.
4. A host with free slots calls `Claim`. The dispatcher picks a tenant fairly and leases one of its jobs.
5. The agent prepares a fresh virtual machine and calls `Start`. It runs user code only after it receives `ok`.
6. The agent streams logs to a gateway and uploads artifacts.
7. `Complete` records the result, releases the dependents and frees the tenant's usage in one transaction.
8. The outbox relay publishes each change, and open pages update.

**Deep dives:**

### 1. What exactly once means here

No system can promise that arbitrary user code takes effect exactly once. A worker can finish an outside effect and die before it reports. Nobody can then tell that case apart from a worker that died just before the effect. I would say this early and then give a guarantee for each link.

| Link | Danger | Protection |
|---|---|---|
| Push to run | The event is repeated, or a service dies in between | Durable event row and a unique key on the run |
| Run to jobs | Only half of the jobs are created | One transaction for the run and all its jobs |
| Job to worker | Two workers take the same job | Compare-and-swap that raises the epoch |
| Worker to user code | The worker dies before the start | `Start` must commit before any user code runs |
| User code to result | Two attempts report | Only the current epoch can record a result |
| Result to dependents | A dependent is released twice | The release is in the same transaction as the result |
| User code to outside systems | A deployment happens twice | A stable key, a fence and the `verify` mode |

The first six links are exact, because they live inside our database. The last link needs help from the outside system.

### 2. Claim, start and complete

The dispatcher picks a candidate from memory without a lock. The database then decides.

```sql
-- Claim. Every transaction locks in the same order: session, run, job, tenant_usage.
SELECT 1 FROM host_session WHERE id = :s AND state = 'LIVE' FOR SHARE;
SELECT version FROM run WHERE id = :run FOR UPDATE;
UPDATE job SET status = 'LEASED', epoch = epoch + 1, session_id = :s
 WHERE id = :job AND status = 'READY' RETURNING epoch;
UPDATE tenant_usage SET running = running + 1
 WHERE tenant_id = :t AND running < :max_running;
-- Roll back if any statement matches no row. Otherwise raise run.version,
-- insert the outbox row and commit.

-- Complete
SELECT version FROM run WHERE id = :run FOR UPDATE;
UPDATE job SET status = :result
 WHERE id = :job AND epoch = :e AND status = 'RUNNING';
-- No row means a stale or repeated call. Return the stored result if the epoch
-- matches, and "stale" if it does not. Change nothing else.
-- Only when :result is SUCCEEDED. A failed job skips its descendants instead.
UPDATE job SET remaining_deps = remaining_deps - 1
 WHERE status = 'PENDING'
   AND id IN (SELECT job_id FROM job_dep WHERE needs_job_id = :job);
-- Move jobs that reach 0 to READY. Lower tenant_usage, raise run.version,
-- insert the outbox rows and commit.
```

The lock on the run row makes the changes of one run take turns. Two parents that finish together therefore cannot both release the same child. The cost is a limit on one run. If a transaction takes 5 ms, one run handles about 200 changes per second. A run of 1,000 jobs needs about 5,000 changes, or 25 seconds of lock time spread over its life. That is acceptable, and different runs do not block each other on this lock.

If the job fails, the same transaction marks its descendants as SKIPPED.

### 3. Crashes and lost networks

A host holds one session for all its jobs. It renews the session every 10 seconds, and the session lasts 60 seconds. One renewal covers 8 jobs, so heartbeats stay near 1,042 writes per second across all cells.

- **Dispatcher crash:** The dispatcher keeps only a cache of ready jobs. A new one rebuilds that cache from the database. If a claim committed but the reply was lost, the host never calls `Start`. The dispatcher returns a job to READY if it stays LEASED for more than 60 seconds.
- **Host crash:** The reaper scans every 5 seconds. It marks an expired session DEAD, handles each of its jobs and lowers the tenant's usage count. Recovery begins at most about 65 seconds after the last renewal.
- **Crash before the start:** The job is LEASED, so no user code ran. The job returns to READY. A late `Start` from the old host then fails, because the state or the epoch has changed. `Start` also requires a LIVE session, so it fails even before the reaper reaches this job.
- **Crash after the start:** A build or test job runs again with a new epoch. The user sees attempt 2 and the reason. A job that loses 3 hosts stops as FAILED.
- **Lost network:** The host cannot renew, although it still runs. A `verify` job stops itself 50 seconds after the agent sent its last successful renewal, measured on a local monotonic clock. This is before the session can expire at the server. A build job may continue, because its late result is refused if a new attempt exists.
- **Paused host:** A frozen machine can wake up after its session ended and run for a moment. No timer removes this case completely, so the fence in the next section is still needed.

### 4. Deployments and other effects outside the system

- Each job gets a stable key, which is its `job_id`. The key does not change between attempts, so a target that supports idempotency keys can drop a repeat.
- The epoch also works as a fence. A target that stores the highest epoch for this job refuses a lower one. Different jobs that deploy to one environment need a separate lock with its own rising number.
- In `verify` mode, a lost job moves to NEEDS_REVIEW. A user-supplied check asks the target if version X is live. A clear yes records success, and a clear no allows a new attempt.
- If the check cannot answer, a person decides through `resolve`. The job waits, because a blocked deployment is safer than a double one.

This mode trades availability for safety. A job without the setting trades the other way.

### 5. From push to run without loss or repeats

The git host may send an event twice, late or never.

- **Repeat:** The primary key on `(repo_id, event_id)` drops it.
- **Crash after the reply:** The event row has no `processed_at`, so a sweeper picks it up again. The unique key on the run stops a second copy.
- **Loss:** A repair poll compares the branch head at the git host with `ref_state`. If they differ, it creates a synthetic event with a key made from the ref, the SHA and the next `seq`. The poll sees only the newest head, so several lost pushes to one branch become one run.
- **Poll and webhook race:** The poll reads `seq` before it calls the git host, and it writes only if `seq` has not changed. If the real webhook arrives later with the same `after_sha`, and `last_source` is the poll, the service links it to the existing run.

The event id matters because a SHA alone is not enough. A user can push commit A, force the branch to B, and then push A again. That is a new push, and it deserves a new run.

A burst of pushes can waste capacity. A workflow can name a concurrency group, and a newer run in the group then cancels the older one. This is the user's choice, because some teams need a result for every commit.

### 6. Fair sharing between tenants

Take a pool of 100 slots and a mean job time of 4 minutes. One slot becomes free every 2.4 seconds (240 / 100). Tenant A queues 5,000 jobs, and then tenant B queues 10.

- **First in, first out:** 4,900 jobs of tenant A wait ahead of tenant B. That takes about 196 minutes (4,900 x 4 / 100).
- **Fair choice:** The dispatcher gives the next slot to the tenant with the lowest `running / weight`. Tenant B gets the next 10 free slots, so its last job starts after about 24 seconds.

The dispatcher applies three rules in order. It skips tenants at their hard limit, it picks the tenant with the lowest weighted use, and it takes that tenant's oldest ready job. A tenant can use idle capacity up to its hard limit. The limit is part of the claim transaction, so two dispatchers cannot exceed it together.

Fair compute is not enough. Each tenant also needs limits on webhook rate, queued jobs, log volume and artifact storage. A tenant that creates 100,000 jobs gets a clear error at run creation and not an endless queue.

### 7. Isolation between tenants

- **Compute:** Each job runs in a fresh micro virtual machine that is destroyed afterward. A container shares the kernel with its neighbors, which is a weak border for hostile code.
- **Host agent:** The agent runs outside the virtual machine. User code never sees the session or another job's epoch.
- **Secrets:** `Start` returns credentials that live for minutes and cover one repository and one environment. A run from a fork gets none. The agent masks known secret values in the logs, but masking is only a second defense.
- **Data:** Every row carries `tenant_id`, and row-level security checks it as a second guard. Object paths start with the tenant, and each tenant has its own encryption key.
- **Cache:** A build cache belongs to one tenant. An untrusted branch can read the main branch's cache, but it cannot write to it.
- **Network:** A virtual machine cannot reach the control plane, the host metadata address or other virtual machines. Outbound traffic has limits, because free compute attracts abuse such as coin mining.
- **Large tenants:** A tenant with strict needs can have its own cell and its own hosts.

### 8. Real-time status and logs

Every change to a run raises `run.version` in the same transaction and writes an outbox row with that version. The relay may publish a row twice, and the client drops any version that it has already seen.

1. The page calls `GET /runs/{id}` and gets a snapshot at version 41.
2. It opens the event stream with `after=41`.
3. The gateway first sends the stored events after 41 and then the live ones.
4. After a disconnect, the page reconnects with its last version. If the events are too old, the page loads a new snapshot.

The load is small. Peak has about 1,390 changes per second, and two viewers for each run would give about 2,780 messages per second. Server-sent events fit because the data flows in one direction.

Logs take a separate path, because they are about 139 MB per second at peak and do not need transactions. The agent sends numbered chunks for each attempt. The gateway keeps a short tail in memory and writes blocks to object storage. The agent keeps a chunk on local disk until the gateway confirms that it is stored.

### 9. Workers and autoscaling

Each pool has a target of running demand plus queued demand, minus the jobs that a tenant limit blocks. Counting blocked jobs would add hosts that cannot help.

Hosts take minutes to start, so I keep a warm reserve and start hosts before the known daily peak. Virtual machines start from a prepared snapshot, so a warm host can meet the 5 second goal. A capacity service moves hosts between cells every minute. A host leaves one cell only after it drains, so one session never belongs to two cells.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Database as the queue | The state and the queue cannot disagree | Claims load the primary | A cell needs thousands of claims per second |
| Custom state machine | A small core with clear guarantees | We must build and test it | Workflows gain loops, long timers or signals, where an engine such as Temporal fits |
| Lock on the run row | Simple and correct release and version order | About 200 changes per second for one run | Runs grow far beyond 1,000 jobs |
| 60 second session | It survives a short database failover | Slow recovery of a lost job | Users need faster recovery more than fewer false alarms |
| Retry build jobs by default | Most crashes need no person | User code can run twice in part | The tenant sets `verify` |
| Virtual machine per job | Strong isolation | Slower start and lower density | Trusted internal tenants could share containers |
| Cells by tenant | Small blast radius | Uneven load and tenant moves | A very small service can start with one cell |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Workflow service dies while it handles a push | The run is late | The sweeper repeats the event, and the unique key blocks a copy |
| Database failover in a cell | Writes pause for that cell | A synchronous replica takes over with all epochs and sessions |
| Database outage longer than a session | No host in the cell can renew | The reaper waits 60 seconds after recovery so that live hosts can renew first. `verify` jobs have already stopped and go to review. |
| Reply to `Complete` is lost | The agent repeats the call | The same epoch returns the stored result |
| Outbox relay is down | Pages show old status | Events wait in the table, and a page reload still shows the truth |
| Git host is down | New runs cannot read code | Events stay unprocessed and retry with backoff, and running jobs continue |
| Bad host image | Many jobs fail quickly | Remove a host after repeated setup failures, and release images in stages |
| Bad control plane release | A cell misbehaves | Release one cell at a time, starting with an internal one |

**Signals to watch:**

- **Correctness:** Track refused stale results, jobs with two live attempts, repeated run keys and jobs in NEEDS_REVIEW.
- **Speed:** Track push-to-run delay, ready-to-start delay for each pool and tenant, and change-to-page delay.
- **Fairness:** Track the oldest ready job among tenants that are below their limit.
- **Capacity:** Track busy slots, the warm reserve and queued slot-minutes.
- **Health:** Track dead sessions, sweeper finds, outbox age and replica lag.

**Alerts:** I would page when a tenant below its limit waits for more than one minute while matching slots are free. That pattern means the scheduler is broken. A checker also scans for runs whose jobs are all finished but whose status is still open, because that state should be impossible.

**Test plan:** I would kill each process at every step between two commits and check that each job still has one accepted result. I would also freeze a host for longer than its session and confirm that its late calls are refused.

**Follow-ups:**

1. **Can you really promise exactly-once execution?** I promise one accepted result and one release of dependents. User code can restart after a crash in the middle, and `verify` jobs never restart blindly. Outside effects need a key or a fence at the target.
2. **What if the scheduler crashes after it hands out a job?** The claim is already in the database. The host continues if it got the reply. If it did not, `Start` never happens, and the job returns to READY after 60 seconds.
3. **What if a worker loses its network but keeps running?** Its session expires, and a new attempt starts with a higher epoch. The old result is refused. A `verify` job stops itself before the session ends.
4. **What if a push event is lost or repeated?** The event key drops repeats, and the repair poll finds losses. The `seq` check keeps the poll and the webhook from creating two runs.
5. **How do you stop one tenant from starving others?** Use weighted fair choice, a hard limit in the claim transaction, and limits on queued jobs and events.
6. **How do you run untrusted code near secrets?** Use one virtual machine per job, short-lived credentials, no secrets for forks, and an agent outside the virtual machine.
7. **How does the page recover after a disconnect?** It sends its last version, and the gateway replays the later events. An old client loads a new snapshot.
8. **What changes at ten times the load?** Peak becomes about 2,780 jobs and 13,900 state changes per second. I would add cells, so the load of each cell stays the same. The routing table and the capacity service are the shared parts, and hosts must be able to work from a cached route.

**What a strong answer shows at each level:**

The card shows no level, so these bars are coaching judgment and not reported criteria.

- **Mid-level:** The candidate draws a clear path from push to result. The answer has a queue, workers, a job table, retries and a status page.
- **Senior:** The candidate defines exactly once with care. The answer has leases, epochs, a transactional release of dependents and duplicate-safe webhooks, and it handles a crash at each step.
- **Staff:** The candidate raises tenant fairness, hostile code, cells and the limit of fencing for outside effects without a prompt. Numbers drive the choices, and the candidate says which parts to leave out of the first version.

**A sentence to say:** "I will start from the failures that a user of this system would notice."
