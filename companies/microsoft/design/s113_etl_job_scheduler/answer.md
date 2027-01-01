# s113: Job scheduler for long-running ETL pipelines, design answer

**Core idea:** A relational database holds the truth about every run and task. The service supervises jobs that run on a separate compute engine, so a dead supervisor does not kill the job. Each attempt writes to its own private location, and one database transaction publishes the output and marks the task as done.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 6 on the API and tables, 8 on the main flow and 17 on deep dives. Keep 5 minutes for failures and a summary. If time is short, go deep on recovery, safe output and dependency rules, because the prompt names reliability, retries and dependencies.

**Clarify:**

1. Does the service process the data itself, or does it start jobs on an engine such as Spark? I assume the second.
2. How long do jobs run, and how many run at once? I assume 20 minutes on average and up to 12 hours.
3. Do dependencies stay inside one pipeline, or do they cross teams? I assume both.
4. What do jobs write? I assume tables that are split by date, where a run replaces whole partitions.
5. What does "late" mean for the business? Some reports have a deadline, and I will track it.
6. Do teams rebuild old data? I assume they do, and that work must not delay today's runs.

I would then state the promises:

- An accepted run is never lost.
- A task may execute more than once, but readers see only one complete result.
- A task never starts before its dependency rule is met.

**Scale:**

All inputs are assumptions that I would confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 10,000 pipelines x 2 | 20,000 |
| Tasks per day | 20,000 x 15 | 300,000, about 3.5 per second |
| Mean running tasks | 300,000 x 20 / 1,440 minutes | about 4,170 |
| Tasks in the two peak hours | 300,000 x 0.4 | 120,000, about 17 per second |
| Running tasks at peak | 120,000 x 20 / 120 minutes | 20,000 |
| State changes at peak | 17 x 6 per task | about 100 per second |
| Lease renewals at peak | 20,000 / 30 s | about 670 rows per second |
| Rows created at midnight | 3,000 runs x (1 run + 15 tasks + 20 edges) | 108,000, or 1,800 per second for 60 s |
| Tasks ready at midnight | 3,000 x 2 roots | 6,000 |
| Task history for one year | 300,000 x 1 KB x 365 | about 110 GB |
| Logs | 300,000 x 5 MB | 1.5 TB per day before compression |

These numbers lead to three conclusions.

- The control plane is small. One relational primary with synchronous replicas can hold it, so I would not shard on the first day.
- Compute is the expensive part. Peak use is about 4.8 times the mean (20,000 / 4,170), so priority and autoscaling matter.
- Lost work costs more than a slow start. If a job driver fails with a chance of 0.5 percent per hour, an 8-hour job fails in 3.9 percent of attempts (1 - 0.995^8). Without checkpoints, such a failure wastes about 4 hours on average.

**API:**

```text
PUT  /pipelines/{name}                 publish a new definition version (If-Match)
POST /pipelines/{name}/runs            {interval_start, params}   Idempotency-Key
POST /pipelines/{name}/backfills       {from, to, max_active_runs}
POST /pipelines/{name}/pause | resume
GET  /runs/{run_id}                    run, tasks, states, reason for waiting
POST /runs/{run_id}/cancel
POST /tasks/{task_run_id}/rerun        {include_downstream: true}
GET  /tasks/{task_run_id}/logs?attempt=

# Internal calls from a runner
Claim(runner_id, free_slots)                     -> tasks with lease_epoch
Renew(runner_id, [(task_run_id, epoch, progress)]) -> renewed, lost, cancel
Complete(task_run_id, epoch, outcome, output_manifest) -> ok | stale
```

```yaml
name: daily_sales
schedule: {cron: "0 0 * * *", tz: "UTC"}
max_active_runs: 1
deadline: "06:00"
tasks:
  extract_orders:    {pool: orders_db, timeout: 2h}
  extract_customers: {pool: crm_db, timeout: 1h}
  join_and_clean:    {after: [extract_orders, extract_customers], timeout: 4h,
                      retry: {max_attempts: 5, base: 60s, cap: 30m}}
  build_daily_sales: {after: [join_and_clean],
                      needs: [{dataset: fx_rates, partition: "{interval}"}]}
  load_warehouse:    {after: [build_daily_sales]}
```

The service checks a definition when it is published. It rejects a graph with a cycle by using a topological sort in O(V + E) time. A run keeps the version it started with, so an edit never changes a run halfway.

**Data model:**

```text
pipeline(id, name, owner, status, current_version, next_interval_start, next_due_at)
pipeline_version(pipeline_id, version, definition, code_ref)
pipeline_run(id, pipeline_id, version, kind, backfill_id, interval_start, interval_end,
             status, open_tasks, deadline_at, created_at, request_key)
     UNIQUE (pipeline_id, interval_start) WHERE kind = 'SCHEDULED'
     UNIQUE (backfill_id, interval_start) WHERE kind = 'BACKFILL'
     UNIQUE (pipeline_id, request_key)    WHERE kind = 'MANUAL'

task_run(id, run_id, name, status, rule, waiting_on, failed_parents, skipped_parents,
         pool, priority, ready_at, attempt, max_attempts, lease_epoch, lease_owner,
         lease_expires_at, submission_key, cancel_requested, progress, progress_at)
     INDEX (pool, priority, ready_at) WHERE status = 'READY'
     INDEX (lease_expires_at)         WHERE status = 'RUNNING'
task_edge(parent_id, child_id)
task_attempt(task_run_id, attempt, started_at, ended_at, error_class, engine_job_id)

dataset_partition(dataset, partition_key, version, path, producer_task_run_id,
                  input_versions, published_at)   -- the pointer that readers follow
partition_wait(task_run_id, dataset, partition_key)
pool(name, slots, used)
outbox(id, event, created_at, sent_at)
```

- **Interval and clock:** `interval_start` names the data that a run covers. `next_due_at` names the time when it may start. A late run therefore still reads the right day.
- **Attempt and epoch:** `attempt` counts real submissions to the engine. `lease_epoch` counts changes of supervisor. They differ because a new supervisor can take over a job that is still running.

**Task states:**

```text
WAITING --rule met--> READY --claim--> RUNNING --> SUCCEEDED
   |                    ^                 |
   |                    |                 +-- temporary error --> RETRY_WAIT
   |                    +------- backoff ends --------------------------+
   |                                      +-- permanent error or no attempts --> FAILED
   +--> UPSTREAM_FAILED or SKIPPED
RUNNING --lease expires--> RUNNING under a new supervisor (epoch + 1)
any state that is not final --cancel--> CANCELED
```

**Architecture:**

```text
 users, cron, events
        |
        v
 +-------------+      +---------------------------+
 | Pipeline API|----->| Metadata DB (primary +    |<---- Schedulers (several)
 +-------------+      | synchronous replicas)     |      create runs, end backoff,
                      +---^-----------------+-----+      check deadlines
                          |                 |
        claim, renew,     |                 | outbox
        complete          |                 v
                   +------+------+      message bus --> alerts, lineage, UI
                   | Dispatcher  |
                   +------^------+
                          | long poll
                   +------+------+  submit, poll, kill   +------------------+
                   | Runners     |---------------------->| Compute engines  |
                   | (supervise) |                       | Spark, warehouse,|
                   +------+------+                       | containers       |
                          | logs                         +--------+---------+
                          v                                       | one private path
                   +-------------+                                v for each attempt
                   | Log storage |                        Object storage / tables
                   +-------------+
```

1. A scheduler finds pipelines with `next_due_at <= now()` and takes them with `FOR UPDATE SKIP LOCKED`. One transaction creates the run, its tasks and its edges, and moves the pipeline to the next interval.
2. Root tasks become READY. Other tasks wait on their parents or on a data partition.
3. A runner asks for work. The dispatcher picks tasks by pool limit and priority, and it leases them to that runner.
4. The runner submits the job to the engine under a fixed name, the `submission_key`. It then polls the engine and renews the lease every 30 seconds.
5. The job writes to a path that belongs to this attempt only.
6. The runner checks the output and calls `Complete`. One transaction publishes the output and releases the child tasks.

A runner only supervises, so it uses little memory. At 200 tasks per runner host, the peak needs 20,000 / 200 = 100 hosts, and the heavy work stays in the engine.

**Deep dives:**

### 1. A supervisor dies in the middle of a long job

Many designs restart the job when the worker disappears. That is fine for a 5-second job and wasteful for a 6-hour job. My design separates the job from its supervisor.

- The lease lasts 2 minutes and is renewed every 30 seconds, so a short network fault does not cause a takeover.
- After the lease expires, another runner claims the same RUNNING task. The claim raises `lease_epoch` and leaves `attempt` alone.
- The new runner asks the engine about `submission_key`, which is `{task_run_id}-{attempt}`.

| Engine answer | Action |
|---|---|
| Still running | Take over and keep polling. No work is lost. |
| Succeeded | Check the output and call `Complete` |
| Failed | Apply the retry rules |
| Not known | Submit again with the same key |

The key is chosen before the submit, so a crash between the submit and the reply is safe. The engine must reject a second job with the same key. If it cannot, a thin adapter in front of it keeps a table of keys.

A paused old runner may wake up later. Its `Renew` and `Complete` calls carry the old epoch, so they change no rows. A cleanup loop kills any engine job whose key is no longer current.

### 2. The engine job itself dies

- **Checkpoints:** With a checkpoint every 15 minutes, a crash loses 7.5 minutes on average. A checkpoint is reused only when the code version and the input versions are the same.
- **Smaller tasks:** A 6-hour extract over 24 hourly ranges can become 24 tasks of about 15 minutes. A failure then repeats one range. The cost is more rows and more startup time.
- **Limits:** Each task has a maximum run time. A task that crashes its driver every time runs out of attempts and stops.

### 3. Retry rules

The runner puts each failure in a class, because one rule does not fit all errors.

| Class | Example | Rule |
|---|---|---|
| Temporary | Network error, throttling, lost driver | Retry with backoff |
| Permanent | Bad SQL, missing column, access denied | Fail at once and alert the owner |
| Timeout | The task passed its limit | Retry once, then fail |
| Bad data | A quality check failed | Fail, keep the output for review, publish nothing |

The wait is random between half and all of `min(cap, base x 2^(attempt - 1))`. With a 60-second base and 5 attempts, the four maximum waits are 1, 2, 4 and 8 minutes, or 15 minutes in total. A task in RETRY_WAIT gives back its pool slot, so it blocks nobody.

If a source database goes down, hundreds of tasks fail together. A circuit breaker on that pool stops new starts and sends one probe at a time. Those tasks then keep their attempts for real problems.

### 4. No duplicate and no partial output

A retry is safe only if a repeat of the write is safe. The rule is to write privately, then publish once.

1. Each attempt writes to `/{dataset}/{partition}/{task_run_id}/{attempt}/`.
2. The runner checks the row count, the schema and the null rate.
3. `Complete` moves the pointer and finishes the task in the same transaction.

```sql
BEGIN;
UPDATE task_run SET status = 'SUCCEEDED'
 WHERE id = :t AND lease_epoch = :epoch AND status = 'RUNNING';
-- Zero rows: this caller is stale or repeats itself. Roll back and stop.

UPDATE dataset_partition
   SET version = version + 1, path = :attempt_path, producer_task_run_id = :t
 WHERE dataset = :d AND partition_key = :p;

-- Lower waiting_on for the children, then apply their dependency rule.
-- Lower open_tasks on the run and pool.used, and insert the outbox events.
COMMIT;
```

Readers find the path through the pointer, so they see the old version or the new version and never a mix. Old attempt paths are deleted after a few days.

The transaction covers only data behind our own pointer. Two other cases need more care:

- **External warehouse:** The task loads a staging table. One warehouse transaction then replaces the partition and records `task_run_id` in a small ledger table. A retry reads the ledger first and skips the load if the row exists.
- **Effects that cannot be undone:** An email or a payment file uses `task_run_id` as an idempotency key. If the receiver has no such key, the owner sets one attempt and handles failures by hand.

Extracts must also be repeatable. A task reads the fixed range from `interval_start` to `interval_end` and never uses the current time as a bound.

### 5. Dependency rules

Each task stores how many inputs it still waits for. When a parent reaches a final state, the same transaction lowers `waiting_on` for each child and counts failed and skipped parents. Two parents that finish together take turns on the child's row lock, so exactly one of them sees zero. Every transaction locks child rows in id order, so two parents that share several children cannot deadlock.

| Rule | A task starts when | Use |
|---|---|---|
| `all_success` (default) | Every parent succeeded | Normal data steps |
| `all_done` | Every parent reached a final state | Cleanup and cluster shutdown |
| `none_failed` | No parent failed, and skips are fine | A join after an optional branch |

Under the default rule, a failed parent makes the child UPSTREAM_FAILED, and a skipped parent makes it SKIPPED. Both are final states and spread down the graph. They have separate names because an operator must act on the first and can ignore the second.

**Recovery by an operator:** The operator fixes the cause and calls `rerun` with `include_downstream`. One transaction resets that task and its descendants, and it recomputes the counters from `task_edge`. The attempt number keeps growing, and `max_attempts` rises instead. If the number went back to 1, the new run would reuse an old `submission_key`, and the engine would report the old job's result. Finished tasks elsewhere in the graph keep their output, so a failure in the last step does not repeat the first five hours.

**Data from another pipeline:** A task can wait for a partition, such as `fx_rates` for the same day. This is better than a guess such as "start at 03:00", because it reacts to the real event. Publishing a partition lowers `waiting_on` for every task that waits for it.

There is a race here. A task may register its wait at the same moment as the partition is published, and each transaction could miss the other. Both transactions therefore lock the `dataset_partition` row before they read or change any wait on it. The row exists as an empty placeholder before the first publish.

Each wait has a time limit, and the owner gets an alert that names the missing partition. If a partition is published again later, the service marks its consumers as stale and lets the owner choose a rerun. An automatic rerun of everything downstream could be very expensive.

### 6. Who runs first

- **Pools:** A pool limits how many tasks touch one resource. An `orders_db` pool with 10 slots protects that database from 500 parallel extracts.
- **Claim:** The dispatcher raises `pool.used` only while it is below `slots`, in the same transaction as the lease. A periodic check recounts the running tasks and repairs any drift.
- **Priority by slack:** Slack is the deadline minus now minus the expected time of the longest remaining path. The expected time comes from recent runs. The task with the least slack goes first. Time passes equally for all tasks, so the stored priority is only the deadline minus the expected remaining time.
- **Fairness:** Each team has a share of the slots. A team may borrow idle slots, and it gives them back as its tasks end.

At midnight, 6,000 tasks become ready. Claims in batches of 100 need 60 batches. At an assumed 50 ms per batch, one dispatcher finishes in about 3 seconds. Compute startup is the real wait, so the autoscaler adds machines before midnight.

### 7. Backfill

A one-year rebuild of the example is 365 runs x 5 tasks, or 1,825 tasks. At 20 minutes each, that is about 608 slot-hours. With 100 slots it takes a little over 6 hours.

Backfill runs have their own kind, a lower priority class and a cap on slots and active runs. They still use the same source pools, so they cannot overload a source. New results stay in private paths until each partition is ready.

A backfill and a scheduled run may write the same partition. The service allows only one active writer per partition, and the second one waits. The later writer then wins on purpose.

### 8. Where the message queue fits

A queue message must not stay locked for the whole job. Azure Service Bus locks last at most 5 minutes before a renewal, and a lost lock causes a second delivery. A 6-hour job spans 72 such periods, so it would depend on at least 71 renewals in a row. The queue also cannot answer which tasks are waiting for which parent.

I use the database for claims, because 17 tasks per second is a small load. Priorities and pool limits also change after a task becomes ready, and a queue would freeze the old order. The message bus carries events from the outbox, such as "partition published" and "run failed".

If the interviewer wants a queue for dispatch, I would send only `task_run_id` as a hint. The worker claims the row in the database and acknowledges the message at once. The lease then covers the long run, and a sweep resends hints for tasks that stay READY too long.

**Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| One relational database for state | Simple transactions across tasks and output | One write primary | Split by team into cells when writes reach several thousand per second |
| Supervisor separate from the engine | Long jobs survive runner failures and deployments | Needs a stable job name in the engine | Short jobs can run inside the runner |
| 2-minute lease | Few false takeovers | Up to about 2 minutes to notice a dead runner | Shorter for tasks with tight deadlines |
| Private path, then publish | No partial or duplicate data | Extra storage and a pointer lookup | Use the table format's own atomic commit if all data lives there |
| Whole-partition replace | Repeats are harmless | Rewrites data that did not change | Merge by key for large tables with few changes |
| Wait on data partitions | Starts at the right moment | Teams must declare their outputs | A timed start suits sources that send no signal |
| Small tasks | Less lost work | More scheduling and startup | Keep one task when it takes under about 15 minutes |

**Failure modes and monitoring:**

| Failure | Effect and response |
|---|---|
| Runner dies | Another runner takes over the live job after the lease expires |
| Scheduler dies | Other instances continue, because no instance is special |
| Scheduler creates a run twice | The unique key on pipeline and interval blocks the second one |
| Database fails over | Running jobs continue in the engine. Runners renew after recovery, and takeovers wait for one full lease period. |
| `Complete` reply is lost | The runner repeats the call, sees the task finished under its epoch, and stops |
| Engine is down | Its pool stops new starts, and running tasks wait for the engine's answer |
| Job is alive but stuck | `progress` has not changed for a set time, so the owner gets an alert. The run limit then ends it. |
| Bad data arrives | The quality check fails, nothing is published, and the last good version stays visible |
| Long outage of the service | Missed intervals run in order, under `max_active_runs` |

**Signals to watch:**

- Track the delay from due time to run creation, and from READY to RUNNING, for each pool.
- Track the slack of each run with a deadline. Alert when the slack becomes negative, which is before the deadline passes.
- Track the age of the oldest READY task, pool use and the retry rate by error class.
- Track lease takeovers and stale `Complete` calls. A rise means that runners are unstable.
- Track task time against its own recent median. A task at three times its median deserves a look.
- Track the freshness of each dataset, because users care about data and not about tasks.
- Run a small test pipeline every 5 minutes and alert from a separate system when it does not finish.

**Alert routing:** The pipeline owner gets one message for the first failed task, with its error class and the number of blocked tasks. The platform team gets paged for scheduler delay, database trouble and missing test runs.

**Follow-ups:**

The source lists no follow-ups, so these are practice questions.

1. **A worker dies five hours into a six-hour job. What happens?** Another runner takes over within about 2 minutes and finds the job by its fixed name. The job continues. If the engine job died too, the next attempt starts from the last checkpoint.
2. **How do you avoid duplicate rows after a half-finished write?** Each attempt has a private path. Only the holder of the current epoch can publish, and the publish replaces the whole partition.
3. **What happens after an upstream task fails?** Its dependents become UPSTREAM_FAILED, and unrelated branches continue. The operator reruns the failed task with its descendants, and finished work stays.
4. **How do you wait for another team's data?** The task declares the dataset and partition. The publish transaction releases it, and a time limit catches data that never comes.
5. **How do you rebuild one year safely?** Use a separate run kind with a lower priority, a slot cap and the same source pools. Check a sample of partitions before the full rebuild.
6. **How do you notice a job without progress?** A heartbeat proves only that the runner is alive. The job also reports rows or stages, and an alert fires when that number stops changing.
7. **How would you grow tenfold?** That means 3 million tasks per day, about 1,000 state changes and 6,700 lease renewals per second at peak. I would first renew one lease per runner host, and then split teams into cells with separate databases.
8. **Would you build or adopt?** Airflow or Azure Data Factory already covers schedules, graphs and retries, so I would start there for a normal data team. I would build only for a clear gap, such as takeover of live jobs or atomic publishing across many engines. The output rules in section 4 are needed in both cases.

**What a strong answer shows at each level:**

The report gives no level, so these are my own expectations.

- **Mid-level:** The candidate has separate tables for definitions, runs and tasks, checks for cycles, and releases a child when its parents finish. Retries have backoff and a limit.
- **Senior:** The candidate also handles a dead worker with leases and epochs, makes the output safe to repeat, and separates temporary errors from permanent ones. The numbers show that the control plane is small.
- **Principal:** The candidate also avoids lost work on long jobs, plans backfills and deadlines, and defines data contracts between teams. The build-or-adopt choice includes migration and operating cost.

**Common mistakes:**

- Restarting a six-hour job because its supervisor lost the network for a moment wastes a lot of compute.
- Claiming exactly-once execution invites an easy challenge. Promise one published result instead.
- Naming runs by the current time makes a retry or a backfill read the wrong data.
- Spending the slot on sharding misses the point, because the task rate is low.
