# d034: Job scheduler, model answer

The main idea fits in three sentences. The database is the source of truth for time, and the queue holds only work that is due now. Every step may happen twice, so each state change is a conditional update that only one caller can win. The business effect becomes exactly-once only when the handler dedupes on a stable run key.

**Suggested use of 75 minutes:** Spend 8 on questions and scale, 12 on the API and tables, 15 on the main flow, 30 on deep dives and 10 on failures and trade-offs.

**Clarify:**

Ask these questions first, and state your default if the interviewer hands the choice back.

- How late may a job start? I assume 5 seconds to reach the queue at the 99th percentile. A target in milliseconds needs a different design.
- How many runs happen per day, and how many share the same second? The shared second decides the design more than the daily total.
- How long does a run take? This sets the size of the worker pool.
- What does a job do? I assume it calls a registered handler or an internal HTTP endpoint with a payload.
- Can runs of one job overlap, and what happens to runs missed in an outage? Both become fields on the job.
- Do jobs depend on each other? I assume not. If they do, a workflow engine fits better.

**Scale:**

All inputs are assumptions. The arithmetic matters more than the exact values.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 50M one-time + 10M recurring jobs x 5 runs | 100M |
| Average rate | 100M / 86,400 s | about 1,160 per s |
| Sustained peak | about 10 x average | 12,000 per s |
| Top-of-hour burst | 50M / 24 = 2.1M recurring runs per hour, about 7 percent in one second | 150,000 runs |
| Release rate for the burst | 150,000 / 5 s | 30,000 per s |
| Live job rows | 10M recurring + 50M waiting one-time (1 day mean delay) | 60M |
| Job storage | 60M x 1 KB x 2 for indexes | 120 GB |
| Run history | 100M x 0.5 KB x 30 days | 1.5 TB before replicas |
| Row writes per run | create run, advance job, mark dispatched, claim, finish, log attempt | 6 |
| Peak row writes | 12,000 x 6 | 72,000 per s |
| Row writes in the top-of-hour burst | 72,000 + 30,000 marks for the burst | 102,000 per s |
| Database primaries | 102,000 / 5,000 per primary = 20.4, raised to a power of two | 32 |
| Busy worker slots | 12,000 x 5 s | 60,000 |
| Worker machines | 60,000 / 50 slots | 1,200 at peak |

The 5,000 row writes per primary is a cautious planning number, and I would load test it. The hardest moment is the top of the hour, when marking runs as dispatched can add up to 30,000 row writes per second for about 5 seconds. The primaries are sized for that moment, because the sustained peak alone would need only 16. I would also mark runs in batches and test that moment by itself.

These numbers expose a limit. The queue can receive the burst in 5 seconds, but 60,000 slots finish only 12,000 runs per second. The last of the 150,000 burst runs would start about 12 seconds late, even with no other load. At the sustained peak the slots are already full, so the burst needs spare slots. Finishing it within 60 seconds takes 150,000 x 5 / 60 = 12,500 more slots, or 250 machines. I would report "due to dispatched" and "due to started" as separate targets, and ask callers to allow some jitter on cron jobs.

**API:**

```
POST   /jobs                 create. Header: Idempotency-Key
GET    /jobs/{id}            read the definition and the next run time
PATCH  /jobs/{id}            edit, pause or resume. Header: If-Match: <version>
DELETE /jobs/{id}            cancel every run that is not yet claimed
GET    /jobs/{id}/runs       history, newest first, with a cursor
POST   /jobs/{id}/runs/{run_id}/replay     operator action for FAILED or DEAD runs
```

```json
{
  "schedule": {"type": "cron", "expr": "0 9 * * *", "tz": "America/Chicago"},
  "handler": "send_store_report",
  "payload": {"store_id": 42},
  "retry": {"max_attempts": 8, "base_s": 30, "cap_s": 3600},
  "max_runtime_s": 120,
  "overlap": "allow",
  "misfire": "run_latest"
}
```

- A one-time job uses `{"type": "once", "at": "..."}`, and an interval job uses `{"type": "interval", "every_s": 300}`.
- A repeated create with the same key and body returns the first job. The same key with a different body returns 409.
- A stale `If-Match` returns 412, so two editors cannot silently overwrite each other.

Workers use three internal calls: `claim`, `heartbeat` and `complete`. The last two must carry the fencing token.

**Data model:**

I use a relational database, split into 1,024 logical shards on 32 primaries. A shard is `hash(job_id) mod 1024`. A job and its runs share a shard, so one local transaction covers both. Every call and queue message about a run also carries the job ID, because the shard cannot be found from the run ID alone.

`jobs` holds what should happen.

| Field | Why it exists |
|---|---|
| `job_id` | Primary key. It is a hash of tenant and idempotency key, so a repeated create reaches the same shard and hits the same row. |
| `shard_id` | Lets a scheduler scan only the part it owns |
| `tenant_id` | Access control, quotas and fairness |
| `request_hash` | Detects a reused idempotency key with a different body |
| `status` | `ACTIVE`, `PAUSED`, `CANCELED` or `COMPLETED` |
| `schedule_type`, `schedule_expr`, `tz` | The rule for computing the next time. The zone is needed because 9 a.m. local time moves in UTC. |
| `next_run_at` | The only time that the scheduler searches on. It is null when nothing is left to run. |
| `version` | Optimistic locking for any edit |
| `schedule_version` | Rises when the schedule changes or a paused job resumes, and is part of the run's unique key |
| `handler`, `payload_ref` | What to execute. Large payloads live in object storage. |
| `retry_policy`, `max_runtime_s` | Per-job failure rules |
| `overlap_policy`, `misfire_policy` | The product choices from the clarify step |
| `created_at`, `updated_at` | Audit and debugging |

Index: `(shard_id, next_run_at) WHERE status = 'ACTIVE' AND next_run_at IS NOT NULL`.

`job_runs` holds one planned execution.

| Field | Why it exists |
|---|---|
| `run_id` | A hash of job, schedule version and planned time. It stays the same across retries, so handlers use it as the idempotency key. |
| `job_id`, `shard_id`, `schedule_version` | Link to the job |
| `scheduled_at` | The planned time. It never changes. |
| `ready_at` | When the run may next be sent. It starts equal to `scheduled_at` and moves on each retry. |
| `status` | See the state diagram |
| `payload_ref` | A copy, so a retry uses the same input after the job is edited |
| `attempt` | Compared with the retry limit. A replay resets it to zero. |
| `fencing_token` | Rises on every claim and never resets. This is why it is separate from `attempt`. |
| `lease_owner`, `lease_expires_at` | Who holds the run, and when others may take it |
| `dispatched_at` | Finds runs whose queue message was lost |
| `started_at`, `finished_at`, `last_error` | History and support |

- Unique constraint: `(job_id, schedule_version, scheduled_at)`.
- Index for release: `(shard_id, ready_at) WHERE status IN ('PENDING','RETRY_WAIT')`.
- Index for recovery: `(shard_id, lease_expires_at) WHERE status = 'RUNNING'`.
- Index for lost messages: `(shard_id, dispatched_at) WHERE status = 'DISPATCHED'`.
- The table is partitioned by day on `scheduled_at`, so old history is dropped as whole partitions after archiving.

`run_attempts` keeps one row per attempt with the worker, the times, the outcome and the error. The main row would otherwise lose the history of earlier failures.

`shard_leases` stores the owner, the expiry and an epoch for each scheduler shard.

**States of a run:**

```
             release           claim              ok
  PENDING ----------> DISPATCHED ------> RUNNING ------> SUCCEEDED
     |                 ^      |             |
     |        release  |      |             +-- permanent error --> FAILED
     |                 |      |             |
     |            RETRY_WAIT <--------------+-- retryable error or expired
     |                 |      |             |   lease, attempts remain
     |                 |      |             |
     +-----------------+------+             +-- no attempts left --> DEAD
               |
               v
      CANCELED or SKIPPED          FAILED or DEAD -- replay --> PENDING
```

`FAILED` means that a retry cannot help, such as an invalid payload. `DEAD` means that retries ran out. Operators treat these two cases differently, so they are separate states.

**Architecture:**

```
 callers --> Job API --------> Sharded SQL (jobs, job_runs, run_attempts)
                                 ^    |  ^                     ^
                  create runs,   |    |  | mark dispatched     | claim,
                  advance time   |    v  |                     | heartbeat,
                               Scheduler nodes                 | complete
                               (own shards by lease)           |
                                 |  publish due runs           |
                                 v                             |
                         Ready queues (by class) -------> Worker pools
                                                               |
                 old partitions --> object storage             v
                                                     handlers and services
                                                     (dedupe on run_id)
```

Each scheduler node runs four loops for the shards that it owns.

1. **Create runs:** Every second it finds jobs with `next_run_at` in the next 60 seconds. One transaction inserts the run and moves `next_run_at` forward.
2. **Release runs:** Every second it reads runs with `ready_at` in the next 2 seconds and holds them in an in-memory heap. When a run is due, it publishes a small message and then marks the run `DISPATCHED`. The mark applies only if the run is still waiting. If the job asks to skip overlaps and an earlier run is still active, the run becomes `SKIPPED` instead.
3. **Recover leases:** Every 5 seconds it finds `RUNNING` rows with an expired lease, and moves them to `RETRY_WAIT` or `DEAD`.
4. **Resend lost messages:** It publishes again for runs that have been `DISPATCHED` for too long.

```sql
-- Loop 1, one transaction per batch
SELECT * FROM jobs
 WHERE shard_id = :s AND status = 'ACTIVE'
   AND next_run_at <= now() + interval '60 seconds'
 ORDER BY next_run_at LIMIT 20      -- raised when the oldest job is nearly due
 FOR UPDATE SKIP LOCKED;

INSERT INTO job_runs (...) VALUES (...)
 ON CONFLICT (job_id, schedule_version, scheduled_at) DO NOTHING;

UPDATE jobs SET next_run_at = :following_time, status = :new_status
 WHERE job_id = :id;

-- Worker claim. Zero rows returned means: drop the message.
UPDATE job_runs
   SET status = 'RUNNING', attempt = attempt + 1,
       fencing_token = fencing_token + 1, lease_owner = :worker,
       lease_expires_at = now() + interval '60 seconds', started_at = now()
 WHERE run_id = :r AND scheduled_at = :t
   AND status = 'DISPATCHED' AND ready_at <= now()
RETURNING fencing_token, payload_ref;

-- Finish. Zero rows returned means: this worker lost the run.
UPDATE job_runs SET status = 'SUCCEEDED', finished_at = now()
 WHERE run_id = :r AND scheduled_at = :t
   AND status = 'RUNNING' AND fencing_token = :token;
```

There is a small race in loop 2. A fast worker may receive the message before the row says `DISPATCHED`, and its claim then fails. The worker returns the message for a short delay when it sees `PENDING` or `RETRY_WAIT`, and drops it in any other state.

**Deep dives:**

**1. No job is lost:** Creating the run and advancing the job happen in one transaction, so a crash leaves both done or neither done. The committed run row then works as the outbox. If the scheduler dies before publishing, the row is still `PENDING` and the next owner publishes it. If the queue loses the message, loop 4 sends it again. If the worker dies, the lease expires and loop 3 recovers the run.

A separate `outbox_events` table is the common alternative. I would add it when other teams need a stream of job events. For dispatch alone it repeats what the run row already says and adds writes.

**2. Repeated execution:** Four guards cover different causes.

| Cause | Guard |
|---|---|
| The caller retries a create | `job_id` comes from the idempotency key |
| Two schedulers own a shard during failover | The unique key on the run |
| The queue delivers twice | Only one conditional claim succeeds |
| A paused worker wakes after its lease expired | The fencing token rejects its status update |

These guards protect the scheduler's own state. They cannot undo an email that was sent just before a crash. The handler must therefore choose one of these methods:

- If the effect is in the handler's own database, it inserts `run_id` into a table with a unique key. That insert shares a transaction with the effect.
- If the effect is an external call, it passes `run_id` as the provider's idempotency key.
- If the provider has no such key, it checks the outcome before retrying. Otherwise the team must accept rare duplicates, or set one attempt and accept rare losses.

The token and the key do different work. The key makes a repeat harmless. The token lets a downstream store reject an old worker after a newer one has written.

**3. A job in the queue before its time:** My design avoids this case, because jobs wait in the database until they are due. That choice makes cancel and edit a simple row update. It also avoids limits on queue delay and a queue full of waiting messages.

An early message can still appear because of clock drift or a manual publish. The claim checks `ready_at <= now()` with the database clock, so the worker cannot start early. It returns the message with a delay equal to the remaining time if that is short. If the wait is long, it sets the run back to `PENDING` and drops the message, and loop 2 sends it when due.

Queue-level delay is a fair option for short waits. Even then, the database row must stay the source of truth.

**4. Sharding and claiming:** Scheduler nodes hold 15-second leases on shards. With 12 nodes, each owns about 85 of the 1,024 shards. A lost node delays about 8 percent of jobs by roughly 15 seconds.

Shard ownership only saves duplicate scans. Correctness comes from the unique key and the conditional updates, so two owners for a few seconds do no harm. This separation is the strongest property of the design.

Polling stays cheap. The load is 1,024 shards x 2 fast loops per second, or about 2,000 indexed reads per second. That is about 64 per primary.

**5. Hot partitions:** There are three kinds of heat.

- **Time:** Partitioning by minute alone would send every write to the current minute. Hashing by `job_id` spreads each second over all shards.
- **The top of the hour:** Loop 1 creates runs up to 60 seconds early, and only publishing happens at the due time. All 150,000 jobs become eligible in the same second, so the early start does not spread the inserts by itself. The limit of 20 jobs per shard per second does that. It allows 1,024 x 20, or about 20,000 creates per second. The normal peak uses 12,000, so the remaining 8,000 finish the burst in about 19 seconds.
- **A large tenant:** Hashing by job spreads its rows. Per-tenant limits on concurrency and a fair choice between tenants stop it from filling the workers. Separate pools keep long jobs away from short ones.

If the database scan becomes the limit, I would add buckets keyed by `(minute, shard)` or a hierarchical timing wheel in memory. The wheel is rebuilt from the database after a crash.

**6. Edits and cancels:** A cancel sets the job to `CANCELED` and cancels its `PENDING`, `DISPATCHED` and `RETRY_WAIT` runs in one transaction. A message still in the queue then fails its claim. A run that is already `RUNNING` gets a best-effort stop signal in its next heartbeat reply. If that run later needs a retry, the transaction that would set `RETRY_WAIT` first locks and reads the job row. It sees `CANCELED` and sets the run to `CANCELED` instead.

A schedule edit cancels `PENDING` runs whose time has not come, raises `schedule_version` and computes a new `next_run_at` after now. A payload edit updates the payload on those same runs. Runs that are already due keep the old settings. The version is in the unique key for a reason. Without it, a new schedule that lands on the same time would collide with the canceled row, and the job would silently miss that run.

A resume after a pause follows the same steps, because the pause may have canceled a run at the same time.

**7. Retries:** The wait is a random value between 0 and `min(cap, base x 2^(attempt - 1))`. With 8 attempts and a 30-second base, the seven maximum waits add up to 3,810 seconds, or about 64 minutes. The mean is half of that. An expired lease uses up an attempt, because a payload that crashes workers would otherwise run forever.

**8. Cron and clocks:** The next time is computed in the job's zone and stored in UTC. A local time that does not exist in spring runs at the next valid moment. A time that occurs twice in autumn runs on the first one only. An interval job adds the interval to the planned time, so lateness does not build up.

**Trade-offs:**

| Decision | Choice | What I give up | When I would change |
|---|---|---|---|
| Where waiting jobs live | Database | Polling cost and about one second of delay | A sub-second target needs a timing wheel |
| Store | Sharded SQL | More work to operate than one database | One primary is enough for a first version at low volume |
| Queue | Per-message acknowledgment, such as SQS | Strict order and easy replay | A log such as Kafka fits when order per key matters. One slow job can block its partition. |
| Guarantee | At least once | Handlers must dedupe | One attempt suits effects where a repeat is worse than a miss |
| Lease of 60 s, renewed every 20 s | Moderate recovery time | A dead worker is noticed after up to about 65 s | A shorter lease causes more false expiries and more writes |
| Missed recurring runs | Run the latest only | Older missed runs | Billing by period needs every run, with a limit on catch-up speed |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Worker dies | The lease expires, the run waits for its backoff, and another worker claims it |
| Worker is alive but stuck | `max_runtime_s` stops the heartbeat and the handler, and the run is retried |
| Scheduler dies | Another node takes its shards after the lease expires |
| Database primary fails | A synchronous replica takes over. Jobs in those shards run late, but committed jobs survive. |
| Queue is down | Runs stay `PENDING` and are published after recovery at a limited rate |
| Large backlog | Loop 4 must not flood the queue. It resends only when a run is older than the oldest message in the queue. |
| Downstream service is down | A circuit breaker pauses that handler, so runs do not burn all attempts |
| Whole region is lost | Another region starts from an asynchronous copy, so the last few seconds of writes may be missing |

**Metrics to alert on:**

- Track the delay from due to dispatched and from due to started, at the 50th and 99th percentiles.
- Track the age of the oldest due run in each shard. This finds a stuck shard that averages hide.
- Track queue age, busy worker slots, expired leases, retries and new `DEAD` runs, split by handler and tenant.
- Track rejected fencing tokens. A rise means that leases are too short or workers are pausing.
- Run a canary job every minute from a separate system. Alert when it does not arrive, because a dead scheduler may emit no errors.

An hourly audit compares expected runs with stored runs for a sample of recurring jobs. It catches errors in the next-time logic.

**Follow-ups:**

**What if a queued job is not due yet?** The short answer is that the message is only a hint and the database decides. The worker's claim fails before `ready_at`, and the run is sent again when due. Deep dive 3 gives the details.

**Why does each field exist?** Name the query or failure that needs the field. If you cannot name one, remove it. Good examples to rehearse are `ready_at` against `scheduled_at`, `fencing_token` against `attempt`, and `version` against `schedule_version`.

**What is Temporal, and how does it work?** Temporal is a durable execution platform. You write a workflow as ordinary code, and the platform lets it continue after a crash.

- The Temporal service stores an event history for each workflow in a database. Your own workers poll task queues and run the code.
- After a crash, a worker replays the history through the workflow code to rebuild its state. Workflow code must therefore be deterministic.
- Side effects go in activities, which have timeouts and retries. An activity may run more than once, so it still needs an idempotency key.
- Timers are stored by the service, so a workflow can sleep for days without holding a worker. Its Schedules feature starts workflows on a calendar or interval, with overlap and catch-up policies.

**Should you use it here?** I would use Temporal when jobs have several steps, long waits or human approval, and the company already runs it. For 100 million small single-step runs per day, each run would write several history events, so I would test the cost first. Either way, I would explain the timer, the claim and the retry myself. The report suggests that naming a product only moves the question to how it works.

**How would you ship it?** Start with one Postgres primary, `SKIP LOCKED` claims and one worker pool. Keep `shard_id` in the schema from the first day, so later sharding does not change the model.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate has a working API, separate job and run tables, a due-time index, retries with backoff, and a claim that prevents two workers from taking one run.
- **Senior:** The candidate also explains the crash window at every step, uses leases with fencing, and defends each field. The top-of-hour burst is sized with numbers. Exactly-once is described as an effect that needs the handler.
- **Staff:** The candidate also separates shard ownership from correctness, sets different targets for dispatch and start, and plans fairness across tenants. The build-or-adopt choice includes cost, migration and who operates the system.

**Common mistakes:**

- Putting far-future jobs into the queue makes cancel and edit hard.
- Keeping one table for jobs and runs loses the history of recurring jobs.
- Claiming exactly-once execution without mentioning the handler invites an easy challenge.
- Naming Temporal without explaining replay and activities leaves the main question open.
