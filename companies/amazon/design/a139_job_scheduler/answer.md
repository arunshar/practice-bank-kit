# a139: Distributed job scheduler with execution logs, design answer

**Short version:** The database is the source of truth, and the queue only carries hints. A dispatch transaction changes the run state and writes an outbox row together, so no accepted job is lost. A worker claims a run with a conditional update that gives it a lease and a fencing token. Delivery is at least once. The business effect is exactly once when the system that receives the effect deduplicates on a stable key for the run.

**Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. Does "exactly once" mean that the code runs once, or that the result is committed once? I assume the second.
2. Where do job effects land? They may land in our own database, in another team's database or in an outside API. The answer decides how strong the promise can be.
3. How late may a job start? I assume 5 seconds to the queue and 60 seconds to the start, at the 99th percentile.
4. How long do jobs run, and how many run per day? I assume 30 seconds on average and 100 million per day.
5. Are recurring jobs needed now? I design one-time jobs first and keep the run separate from the job, so recurrence fits later.
6. How long do we keep logs, and does anyone need to watch them live? I assume 30 days and no live view at first.

**Scale:**

All inputs here are my assumptions, because the source gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average run rate | 100,000,000 / 86,400 s | about 1,160 per second |
| Busiest minute | 1,160 x 5, rounded up | about 6,000 per second |
| Runs due in that minute | 6,000 x 60 s | 360,000 |
| Busy slots on average | 1,160 x 30 s | about 35,000 |
| Busy slots at peak | 6,000 x 30 s | 180,000 |
| Worker hosts at 50 slots each | 35,000 / 50 and 180,000 / 50 | 700 average, 3,600 peak |
| Database transactions per run | create, dispatch, outbox delete, claim, one renewal, finish | 6 |
| Database transactions at peak | 6,000 x 6 | 36,000 per second |
| Load per shard with 64 shards | 36,000 / 64 | about 560 per second |
| Run records | 100,000,000 x 1 KB x 30 days | 3 TB before indexes and replicas |
| Raw logs | 100,000,000 x 100 KB | 10 TB per day |
| Stored logs at 5 to 1 compression | 2 TB x 30 days | 60 TB |

**On-the-minute burst:** The burst matters more than the average. People schedule jobs on the minute, so all 360,000 runs may become due at the same second. Each shard then holds 360,000 / 64 = 5,625 due runs. That is 12 batches of 500. If a batch takes 50 ms, a shard hands them all off in about 0.6 seconds. The 180,000 slots take half of the runs at once. The other half drains at 6,000 per second, so the last one starts about 30 seconds later. This meets the 60-second target if the fleet is scaled up before the burst. The relay is the tighter limit. It must publish 360,000 messages within 5 seconds, which is 72,000 per second, or 7,200 batches of 10. I would run relay workers per shard and load test this step. If they cannot keep up, I would add a small random delay to jobs that allow it. The schedule table shows upcoming load, so scaling can happen ahead of time.

**API:**

```
POST /v1/jobs
  body: {idempotency_key, run_at | cron + timezone, handler, payload,
         retry_policy: {max_attempts, base_delay_s, max_delay_s, attempt_timeout_s},
         on_unknown: RETRY | HOLD}
  201 {job_id, state: SCHEDULED}    the row is committed in two or more zones
  200 {same job_id}                 same key and same body
  409                               same key and a different body

GET  /v1/jobs/{job_id}              definition and latest run
GET  /v1/jobs/{job_id}/runs         run history, paged
POST /v1/jobs/{job_id}/cancel       200 CANCELLED, or 202 cancel requested
GET  /v1/runs/{run_id}/logs?attempt=2   ordered chunks through short-lived signed links
```

The worker protocol is separate from the user API.

```
claim(run_id, worker_id)         -> {token, attempt_no, payload, effect_key, lease_s}, or lost
renew(run_id, token)             -> {ok, cancel_requested}, or lost
finish(run_id, token, outcome)   -> ok, or lost
record_intent(run_id, token)     -> ok, or lost   (sets effect_intent_at before a call to an API with no key support)
```

Two keys do two different jobs. The `idempotency_key` stops a client from creating the same job twice. The `effect_key` stops a run from committing its effect twice.

**Data model:**

I choose PostgreSQL split into 64 shards. The dispatch step needs a small transaction across the run and the outbox, and one shard can hold both. The shard number is a hash of the caller and the `idempotency_key`, and it is written into the `job_id`. All rows for one job therefore live on one shard, and the uniqueness check on the key is local.

```
job(job_id PK, caller, idempotency_key, body_hash, schedule, timezone, handler, payload,
    retry_policy, on_unknown, status ACTIVE|DONE|CANCELLED, version, created_at)
    UNIQUE (caller, idempotency_key)

job_run(run_id PK, job_id, scheduled_at, fire_at, state, attempt_no, lease_owner,
        lease_expiry, fencing_token, dispatched_at, cancel_requested, result_ref, reason)
        UNIQUE (job_id, scheduled_at)
        INDEX  (fire_at)       WHERE state = 'SCHEDULED'
        INDEX  (lease_expiry)  WHERE state = 'RUNNING'
        INDEX  (dispatched_at) WHERE state = 'DISPATCHED'

run_attempt(run_id, attempt_no, worker_id, started_at, ended_at, outcome, error,
            effect_intent_at, log_state OPEN|UPLOADING|COMPLETE|PARTIAL, log_manifest, PK(run_id, attempt_no))

outbox(event_id PK, run_id, created_at)

effect_receipt(effect_key PK, run_id, outcome, committed_at)   -- lives in the SINK's database
```

- **`scheduled_at` and `fire_at` differ on purpose:** `scheduled_at` names the logical run and never changes. `fire_at` moves forward when a retry waits for its backoff.
- **`effect_key` equals `run_id`:** The key is the same for every attempt. A job with several effects uses `run_id` plus a fixed step name.
- **A job is separate from its runs:** One-time jobs have one run, and recurring jobs have one run per occurrence.

The state machine is below. Every change is a conditional update, so a late actor changes zero rows.

```
             due                claim                 finish ok
SCHEDULED ---------> DISPATCHED --------> RUNNING ---------------> SUCCEEDED
   ^  |                 |  ^                | | |
   |  | cancel          |  | lease expired, | | | no retries left
   |  v                 |  | retries left   | | +---------------> FAILED
   | CANCELLED <--------+  +----------------+ |
   |      ^        cancel                     |
   |      +--- worker confirms the cancel ----+
   |                                          |
   +---------- attempt failed, retry after backoff
```

**Architecture:**

```
 client
   |
   v
+---------+   job + first run    +-------------------------+
| Job API |--------------------->| Metadata DB, 64 shards  |
+---------+   one transaction    | job, run, attempt,      |
                                 | outbox                  |
                                 +-------------------------+
              scan due runs        ^       |          ^  ^
+------------+  mark DISPATCHED    |       | read     |  | claim, renew,
| Schedulers |---------------------+       | outbox   |  | finish
+------------+  + outbox row               v          |  |
+------------+                       +-----------+    |  |
| Reaper     |-----------------------| Relay     |    |  |
+------------+  expired leases       +-----------+    |  |
                (same database)            |          |  |
                                           v          |  |
                                    +-------------+   |  |
                                    | Queue (SQS) |   |  |
                                    +-------------+   |  |
                                           |          |  |
                                           v          |  |
                                    +-------------------------+   effect_key   +--------------+
                                    | Workers (autoscaled)    |--------------->| Effect sinks |
                                    +-------------------------+                | dedupe on key|
                                           | log chunks                        +--------------+
                                           v
                                    +----------------+
                                    | Object storage |
                                    +----------------+
```

The path of one run has six steps.

1. The API writes the job and its first run in one transaction, and then it returns 201.
2. A scheduler finds the due run. In one transaction it marks the run DISPATCHED and inserts an outbox row.
3. The relay publishes the `run_id` to the queue and deletes the outbox row. It may publish twice after a crash.
4. A worker receives the message and tries to claim the run. It deletes the message whether it wins or loses the claim.
5. The worker runs the handler, renews the lease and applies the effect with the `effect_key`.
6. The worker finishes the run with its fencing token and completes the log manifest.

**Deep dives:**

**1. Finding due runs without a single scheduler:**

```sql
SELECT run_id, job_id FROM job_run
WHERE state = 'SCHEDULED' AND fire_at <= now()
ORDER BY fire_at LIMIT 500
FOR UPDATE SKIP LOCKED;
-- same transaction: skip runs with a cancel request, set state = 'DISPATCHED',
-- set dispatched_at = now(), insert one outbox row per run
```

- Each scheduler holds a short lease on some shards, which avoids wasted scans. Correctness does not depend on that lease. Two schedulers on one shard skip each other's locked rows, and the state check stops a second dispatch.
- A scheduler polls each shard once per second and loops at once while batches come back full. This keeps the handoff inside the 5-second target.
- If jobs needed starts within milliseconds, the scheduler would load the next minute into an in-memory timing wheel. The table would still be the source of truth.

**2. Claim, lease and fencing token:**

```sql
UPDATE job_run
SET state = 'RUNNING', lease_owner = :worker, lease_expiry = now() + interval '60 seconds',
    fencing_token = fencing_token + 1, attempt_no = attempt_no + 1
WHERE run_id = :run AND state = 'DISPATCHED' AND NOT cancel_requested
RETURNING fencing_token, attempt_no;
```

- One row back means that the worker owns the run. No row means that the message was a duplicate or the run was cancelled.
- The worker renews every 20 seconds, so it can miss two renewals before the 60-second lease ends. All times use the database clock.
- The reaper checks for expired leases every 5 seconds. A crash is therefore noticed within about 65 seconds of the last renewal.
- The reaper sends the run back to DISPATCHED with a new outbox row if attempts remain. It also republishes runs that sit in DISPATCHED for longer than a normal queue wait, such as 5 minutes, so a message lost by the queue does not lose the job.
- A simpler version lets a worker claim an expired RUNNING row directly. I send all recovery through the reaper, so the attempt limit is checked in one place.
- A paused worker can wake up after its lease ended. Its `renew` and `finish` calls carry an old token and change zero rows. The token protects our own tables. An outside system is protected only if it checks the token or the `effect_key` too.

**3. What exactly once means, and what to say when the interviewer insists:**

I would first agree with the goal, and then I would show the one case that no scheduler can remove.

> A worker calls a payment API and then crashes before it records the result. The next worker cannot tell whether the payment happened. If it retries, the payment may happen twice. If it does not retry, the payment may never happen. The scheduler cannot solve this alone. The payment API can solve it by remembering the key of the first request.

I would then state the contract in three levels.

| Where the effect lands | How we do it | What we promise |
|---|---|---|
| A database that we can write a receipt into | The receipt and the change commit in one transaction. | The effect commits exactly once. |
| An API that accepts an idempotency key | We send `effect_key`. The API stores it and returns the first result to a repeat. | The effect is exactly once while the API remembers the key. |
| An API with no key support | We record the intent before the call. After a crash we look up the result, or we hold the run for a person. If the effect can be undone, the owner can also supply a compensating action, such as a refund. A deduplication layer in front of the API is another option. | We offer at least once or at most once, and the job owner picks. |

The database case looks like this.

```sql
BEGIN;
INSERT INTO effect_receipt(effect_key, run_id, outcome, committed_at)
VALUES (:run, :run, :outcome, now()) ON CONFLICT DO NOTHING;
-- one row inserted: apply the business change in this transaction
-- no row inserted: skip the change and return the stored outcome
COMMIT;
```

- **Receipt location:** The receipt belongs in the sink's database. If it sat in the scheduler's database, a crash between the two commits would bring back the same problem.
- **Old workers:** An old worker is harmless in the database case. If it commits first, the new worker finds the receipt and reports the stored outcome. The effect still happened once.
- **Key memory:** The outside API must remember keys long enough. Its memory must outlast our longest retry window. If it keeps keys for 24 hours, we stop automatic retries before then.
- **Unknown outcomes:** The `on_unknown` setting covers the third row. RETRY accepts a possible duplicate. With HOLD, the reaper checks `effect_intent_at`. If an intent was recorded and the result cannot be looked up, it ends the run as FAILED with reason OUTCOME_UNKNOWN and alerts the owner.

Three popular suggestions solve only part of the problem.

- An atomic status check before the run gives one current owner. It does not cover a crash after the effect.
- A FIFO queue removes duplicate messages within a time window. It does not know whether a worker finished its effect.
- Flink gives exactly-once results for its own state and for sinks that support its commit protocol. It does not cover an arbitrary outside call.

**4. Retries:**

- Each handler error is either retryable or permanent. A permanent error, such as an invalid payload, ends the run at once.
- The delay before a retry is a random value between 0 and `min(max_delay, base_delay x 2^(attempt - 1))`. The random part stops many failed runs from returning together.
- One transaction marks the attempt FAILED, sets the run to SCHEDULED and moves `fire_at` forward. The source shows this as FAILED going back to SCHEDULED. I keep FAILED as a final run state, so a user never sees a failed run come back to life.
- A timeout is an unknown outcome. The retry is safe only because it reuses the same `effect_key`.
- Runs that use all attempts stay queryable. A manual "resume" keeps the key. A manual "run again" makes a new run with a new key. Its `scheduled_at` is the current time, so it does not break the unique constraint.

**5. Execution logs:**

- A log agent on the host reads stdout and stderr, writes to local disk first and uploads compressed chunks. Each chunk has a sequence number and a checksum.
- The object path is `logs/{shard}/{job_id}/{run_id}/{attempt_no}/{sequence}.gz`. Every claim has its own attempt number, so a stale worker never overwrites newer logs.
- The manifest lists the chunks in order with sizes, checksums and the exit status. A small manifest is stored in the `run_attempt` row, and a large one is stored as an object.
- A chunk closes at 1 MB or 60 seconds. An average run then makes one upload, which is 100 million uploads per day. At a list price of about 5 dollars per million uploads, that is about 500 dollars per day. The price is from memory and should be checked.
- A host crash can lose up to 60 seconds of logs. A job that cannot accept this sets a 5-second flush, which makes about six uploads for a 30-second run.
- If a worker dies, the reaper lists the uploaded chunks and writes a manifest marked PARTIAL. The user sees what was saved and a clear note that the end is missing.
- If object storage is down, the run can still succeed. Its `log_state` stays UPLOADING, and the agent retries from disk.
- A lifecycle rule deletes objects after 30 days. Handlers must not print secrets, and the agent masks known secret patterns.

**6. Cancellation:**

- Cancel on a SCHEDULED or DISPATCHED run with `attempt_no = 0` is a conditional update to CANCELLED. No worker has claimed the run, so no effect exists. A later claim then finds no matching row.
- A run that waits for a retry is different, because an earlier attempt may have committed its effect before it failed. Cancel sets `cancel_requested` and returns 202. That flag blocks new claims, and the reaper settles the run as described below.
- Cancel on a RUNNING run sets `cancel_requested` and returns 202. The worker learns about it at the next renewal, which is at most 20 seconds later.
- If the worker dies after a cancel request, or the run was waiting for a retry, the reaper does not dispatch the run again. It checks for a recorded effect where it can, and then it ends the run as SUCCEEDED or CANCELLED.
- If the effect commits first, the run ends as SUCCEEDED. The API documents this race.

**7. Recurring jobs:**

- The transaction that first dispatches one occurrence also inserts the next one. The unique constraint on `(job_id, scheduled_at)` makes a repeat insert harmless.
- The next time is computed from the schedule and its time zone. The job sets a rule for hours that a clock change skips or repeats.
- An overlap rule says whether a new occurrence may start while the last one runs. A missed-run rule says whether to run all, only the latest or none after an outage.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Sharded PostgreSQL | It gives local transactions, partial indexes and `SKIP LOCKED`. | We must operate and rebalance shards. | I would use DynamoDB transactions if the team wants no database operations. The due index would then use time buckets with a spread suffix, so that one minute is not a hot partition. |
| Database plus queue | The queue absorbs bursts, and workers do not poll the database. | It needs an outbox, a relay and a reaper. | At a few hundred runs per second, workers can claim rows directly and the queue can go. |
| Outbox | State and message cannot disagree. | It adds one write and a small delay. | I would keep it as long as there is a queue. |
| Deleting the message after the claim | Long runs do not depend on the visibility timeout, which SQS caps at 12 hours. | The reaper must exist and be monitored. | For short jobs only, the queue's own redelivery could replace part of the reaper. |
| 60-second lease | Short pauses do not cause a second run. | Recovery takes about a minute. | A shorter lease fits urgent jobs and costs more renewals. |
| At least once by default | No accepted job is dropped. | Sinks must deduplicate. | HOLD fits jobs where a duplicate is worse than a delay. |

I would also ask whether to build this at all. EventBridge Scheduler with SQS and Step Functions covers many cases. A custom service makes sense when run history, logs, fencing and the effect contract must sit behind one API.

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The API crashes before it answers | The client retries with the same `idempotency_key` and gets the same job. |
| A scheduler dies before the commit | Nothing changed, so another scheduler finds the run. |
| A scheduler dies after the commit | The outbox row is durable, and the relay publishes it. |
| The relay publishes twice | The second claim changes zero rows. |
| The queue loses a message | The reaper republishes a run that stays DISPATCHED too long. |
| A worker dies before the effect | The lease ends and another attempt runs. |
| A worker dies after the effect | The retry meets the receipt or the stored key and does not repeat the effect. |
| A worker pauses and wakes up late | Its old token fails, and its logs stay under its own attempt. |
| A payload crashes every worker | The attempt limit stops it. The run ends as FAILED and an alert fires. |
| A database primary fails | A replica in another zone takes over. Commits are synchronous across zones, so accepted jobs survive. That shard starts runs late during the failover. |
| The whole service was down for an hour | One-time runs start late, in order of time. The relay limits its rate, and recurring jobs follow their missed-run rule. |

I would alarm on these signals.

- **Dispatch lag:** This is the age of the oldest due run that is still SCHEDULED, per shard. The alarm fires above 5 seconds.
- **Start lag:** This is the 99th percentile of start time minus `fire_at`. The alarm fires above 60 seconds.
- **Outbox age and queue age:** These show whether the relay or the workers are behind.
- **Lease expiries per minute:** A jump points to crashing workers or a slow database.
- **Duplicate effects stopped:** This counts retries that met an existing receipt. It shows that the protection is used, and a jump points to an unhealthy step.
- **Unknown outcomes:** Each one needs an owner, so any count above zero opens a ticket.
- **Lost-job audit:** An hourly check compares accepted jobs with runs that are finished or have a valid future action. The difference must be zero.
- **Log completion:** This is the share of attempts with a COMPLETE manifest five minutes after the end.

I would test the design by killing a process after each numbered step of the run path. The test then checks for one receipt per run and no lost run.

**Follow-ups:**

The first question was reported. The others are practice questions that I consider likely.

1. **"I need exactly once. How?" (reported)** I give the payment example, and then the three-level contract. I ask where the effect lands, and I design that case in full.
2. **How do you stop one caller from filling the fleet?** Each caller has a limit on running slots. The relay holds back runs over the limit and serves callers in turn. Urgent work gets its own queue and reserved slots.
3. **What if a job runs for ten hours?** Renewals keep the lease alive. The handler saves checkpoints under the `run_id`, and a new attempt resumes from the last one. Each checkpoint write checks the fencing token.
4. **How do you add shards?** I create many logical shards at the start, such as 1,024, and place them on fewer servers. Growth then moves whole logical shards, and `job_id` values do not change.
5. **How do you support job dependencies?** A run starts in a WAITING state with a count of unfinished parents. The transaction that finishes a parent also lowers the count. For large workflows I would use a workflow engine.
6. **How do you survive a region loss?** Each job has a home region, and its rows are copied to a second region. If the copy is asynchronous, the last few seconds of state may be missing after failover. Stable effect keys then keep repeated runs safe, but only if the sink's receipts also survive.
7. **How can users watch logs live?** The agent also sends lines to a short-lived stream. Object storage remains the permanent copy.
8. **How do you deploy without a wave of retries?** A stopping worker takes no new claims and finishes its current runs. It hands back what remains at the deadline.

**What a strong answer shows at each level:**

The report did not state a level, so this table is my coaching view.

| Level | What the interviewer should see |
|---|---|
| L4 | The candidate draws the API, database, queue, workers and log storage. The state machine is correct, and the candidate says that jobs must be idempotent. |
| L5 | The candidate adds the outbox, the conditional claim, the lease and the fencing token without prompting. The candidate walks through a crash after the effect and sizes the on-the-minute burst. |
| L6 | The candidate turns "exactly once" into a contract for each kind of sink and stays calm under pressure. The answer covers unknown outcomes, fairness, shard growth, audits and the choice to build or buy. |

**Time plan for a 55-minute round:** Leadership Principles may take 20 to 30 minutes. That can leave about 30 minutes for the design. I would spend 4 minutes on questions, 3 on scale, 8 on the main path, 10 on claims and exactly once, and 5 on logs, failures and monitoring.
