# r025: Distributed task scheduler, model answer

The main idea fits in three sentences. The database is the source of truth for time, and the queue holds only work that is due now. Every step may happen twice, so each state change is a conditional update that only one caller can win. A crashed worker loses its lease, and another worker then runs the task again under the same run key.

**Suggested use of 60 minutes:** Spend 7 on questions and scale, 8 on the API and tables, 12 on the main flow, 18 on the three named concerns, 10 on demo code and 5 on trade-offs.

**Clarify:**

Ask these questions first, and state your default if the interviewer hands the choice back.

- Does "millions" mean tasks stored, tasks per day or tasks per second? I assume 10 million live tasks and 10 million runs per day.
- How late may a task start? I assume 5 seconds to reach the queue at the 99th percentile. A target in milliseconds needs a different design.
- Are tasks one-time only? I assume one-time first, with room in the schema for recurring tasks.
- How long does a task run? I assume 5 seconds on average. This sets the number of workers.
- Can a task safely run twice? This decides what a worker crash may cost. I assume handlers can dedupe on a key that I give them.
- Do tasks depend on each other? I assume not.

**Scale:**

All inputs are assumptions. The arithmetic matters more than the exact values.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 5M one-time + 1M recurring tasks x 5 runs | 10M |
| Average rate | 10M / 86,400 s | about 116 per s |
| Sustained peak | about 10 x average | 1,200 per s |
| Top-of-hour burst | 5M / 24 = 208,000 recurring runs per hour, about 7 percent in one second | 15,000 runs |
| Release rate for the burst | 15,000 / 5 s | 3,000 per s |
| Live task storage | 10M x 1 KB x 2 for indexes | 20 GB |
| Run history | 10M x 0.5 KB x 30 days | 150 GB before indexes and replicas |
| Row writes per run | create run, advance task, mark dispatched, claim, finish, log attempt | 6 |
| Peak row writes | 1,200 x 6 | 7,200 per s |
| Row writes in the burst | 7,200 + 3,000 dispatch marks | 10,200 per s |
| Database primaries | 10,200 / 5,000 per primary = 2.04, raised to a power of two | 4 |
| Busy worker slots | 1,200 x 5 s | 6,000 |
| Worker machines | 6,000 / 50 slots | 120 at peak |

The 5,000 row writes per primary is a cautious planning number, and I would load test it. Storage is small, so write rate and worker slots decide the size of the system.

The queue can receive the burst in 5 seconds, but the workers cannot start it that fast. With 6,000 empty slots and 5-second tasks, the last of the 15,000 runs starts about 10 seconds late. At the sustained peak the slots are already full, so the burst needs spare slots. Finishing it within 60 seconds takes 15,000 x 5 / 60 = 1,250 more slots, or 25 machines. I would therefore report "due to dispatched" and "due to started" as separate targets.

**API:**

```
POST   /tasks                 create. Header: Idempotency-Key
GET    /tasks/{id}            read the definition, the status and the next run time
PATCH  /tasks/{id}            edit, pause or resume. Header: If-Match: <version>
DELETE /tasks/{id}            cancel every run that is not yet claimed
GET    /tasks/{id}/runs       history, newest first, with a cursor
POST   /tasks/{id}/runs/{run_id}/replay     operator action for FAILED or DEAD runs
```

```json
{
  "schedule": {"type": "once", "at": "2026-07-01T14:00:00Z"},
  "handler": "apply_employee_change",
  "payload": {"change_id": 42},
  "retry": {"max_attempts": 8, "base_s": 30, "cap_s": 3600},
  "max_runtime_s": 120
}
```

- The service returns 201 only after the task is committed on the primary and a synchronous replica. This is where the promise "accepted means not lost" begins.
- A repeated create with the same key and body returns the first task. The same key with a different body returns 409.
- A time in the past is accepted and runs at once, because a slow network should not turn a valid task into an error.
- A recurring task uses `{"type": "cron", "expr": "0 9 * * *", "tz": "America/Chicago"}` or `{"type": "interval", "every_s": 300}`.

Workers use three internal calls: `claim`, `heartbeat` and `complete`. The last two must carry the fencing token, which is a number that rises on every claim.

**Data model:**

I use a relational database, split into 256 logical shards on 4 primaries. A shard is `hash(task_id) mod 256`. A task and its runs share a shard, so one local transaction covers both. Every call and queue message about a run also carries the task ID, because the shard cannot be found from the run ID alone.

`tasks` holds what should happen.

| Field | Why it exists |
|---|---|
| `task_id` | Primary key. It is a hash of tenant and idempotency key, so a repeated create hits the same row. |
| `shard_id` | Lets a scheduler scan only the part it owns |
| `tenant_id` | Access control, quotas and fairness |
| `request_hash` | Detects a reused idempotency key with a different body |
| `status` | `ACTIVE`, `PAUSED`, `CANCELED` or `COMPLETED` |
| `schedule_type`, `schedule_expr`, `tz` | The rule for computing the next time |
| `next_run_at` | The only time that the scheduler searches on. It is null when nothing is left to run. |
| `version`, `schedule_version` | The first gives optimistic locking for edits. The second rises when the schedule changes, and is part of the run's unique key. |
| `handler`, `payload_ref` | What to execute. Large payloads live in object storage. |
| `retry_policy`, `max_runtime_s`, `misfire_policy` | Failure rules for this task |

Index: `(shard_id, next_run_at) WHERE status = 'ACTIVE' AND next_run_at IS NOT NULL`.

`task_runs` holds one planned execution.

| Field | Why it exists |
|---|---|
| `run_id` | A hash of task, schedule version and planned time. It stays the same across retries, so handlers use it as the idempotency key. |
| `task_id`, `shard_id`, `schedule_version` | Link to the task |
| `scheduled_at` | The planned time. It never changes. |
| `ready_at` | When the run may next be sent. It moves on each retry. |
| `status` | See the state diagram |
| `payload_ref` | A copy, so a retry uses the same input after the task is edited |
| `attempt` | Compared with the retry limit. A replay resets it. |
| `fencing_token` | Rises on every claim and never resets |
| `lease_owner`, `lease_expires_at` | Who holds the run, and when others may take it |
| `dispatched_at` | Finds runs whose queue message was lost |
| `started_at`, `finished_at`, `last_error` | History and support |

- Unique constraint: `(task_id, schedule_version, scheduled_at)`.
- Index for release: `(shard_id, ready_at) WHERE status IN ('PENDING','RETRY_WAIT')`.
- Index for recovery: `(shard_id, lease_expires_at) WHERE status = 'RUNNING'`.
- Index for lost messages: `(shard_id, dispatched_at) WHERE status = 'DISPATCHED'`.
- The table is partitioned by day on `scheduled_at`, so old history is archived and dropped as whole partitions.

`run_attempts` keeps one row per attempt with the worker, the times and the error. `shard_leases` stores the owner and the expiry for each scheduler shard.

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
           CANCELED                   FAILED or DEAD -- replay --> PENDING
```

`FAILED` means that a retry cannot help, such as an invalid payload. `DEAD` means that retries ran out. Both states are visible to the owner, so a task that never succeeds is reported and never disappears.

**Architecture:**

```
 callers --> Task API -------> Sharded SQL (tasks, task_runs, run_attempts)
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

1. **Create runs:** Every second it finds tasks with `next_run_at` in the next 60 seconds. One transaction inserts the run and moves `next_run_at` forward, or sets it to null for a one-time task.
2. **Release runs:** Every second it reads runs with `ready_at` in the next 2 seconds and holds them in an in-memory heap. When a run is due, it publishes a small message and then marks the run `DISPATCHED`. The mark applies only if the run is still waiting.
3. **Recover leases:** Every 5 seconds it finds `RUNNING` rows with an expired lease, and moves them to `RETRY_WAIT` or `DEAD`.
4. **Resend lost messages:** It publishes again for runs that have been `DISPATCHED` for too long.

```sql
-- Loop 1, one transaction per batch
SELECT * FROM tasks
 WHERE shard_id = :s AND status = 'ACTIVE'
   AND next_run_at <= now() + interval '60 seconds'
 ORDER BY next_run_at LIMIT 10      -- raised when the oldest task is nearly due
 FOR UPDATE SKIP LOCKED;

INSERT INTO task_runs (...) VALUES (...)
 ON CONFLICT (task_id, schedule_version, scheduled_at) DO NOTHING;

UPDATE tasks SET next_run_at = :following_time WHERE task_id = :id;

-- Worker claim. Zero rows returned means that this worker did not win the run.
UPDATE task_runs
   SET status = 'RUNNING', attempt = attempt + 1,
       fencing_token = fencing_token + 1, lease_owner = :worker,
       lease_expires_at = now() + interval '60 seconds', started_at = now()
 WHERE run_id = :r AND scheduled_at = :t
   AND status = 'DISPATCHED' AND ready_at <= now()
RETURNING fencing_token, payload_ref;

-- Finish. Zero rows returned means that this worker lost the run.
UPDATE task_runs SET status = 'SUCCEEDED', finished_at = now()
 WHERE run_id = :r AND scheduled_at = :t
   AND status = 'RUNNING' AND fencing_token = :token;
```

There is a small race in loop 2. A fast worker may receive the message before the row says `DISPATCHED`, and its claim then fails. The worker returns the message for a short delay when it sees `PENDING` or `RETRY_WAIT`, and drops it in any other state.

**Deep dives:**

The first three sections answer the three concerns in the report.

**1. Reliability, or why no task is missed or lost:** I walk through each gap where a crash could lose work.

| Crash or loss | Why the task survives |
|---|---|
| The API dies before it replies | The caller retries with the same idempotency key and reaches the same row |
| The primary fails after the reply | The synchronous replica already holds the task |
| A scheduler dies while creating a run | Creating the run and advancing the task are one transaction, so both happen or neither does |
| A scheduler dies before publishing | The row is still `PENDING`, and the next owner of the shard publishes it |
| The queue loses a message | Loop 4 finds the old `DISPATCHED` row and sends it again |
| A worker dies | The lease expires, and loop 3 schedules another attempt |
| All schedulers are down for a while | Queries use `next_run_at <= now() + 60 seconds`, so overdue tasks still match after recovery |

The last row deserves a sentence in the interview. A scheduler that searches only for tasks due in the current second would skip everything that came due while it was down.

**2. Scale, or how it handles millions of tasks:** Waiting tasks cost only storage and an index entry. Loop 1 reads the few rows at the front of the due-time index, so 10 million waiting tasks do not slow it much.

- **Shards:** Scheduler nodes hold 15-second leases on shards. With 8 nodes, each owns 32 of the 256 shards. A lost node delays the tasks in 12.5 percent of shards by about 15 seconds.
- **Correctness:** Shard ownership only saves duplicate scans. The unique key and the conditional updates protect correctness, so two owners for a few seconds do no harm.
- **Polling cost:** The load is 256 shards x 2 fast loops per second, or 512 indexed reads per second. That is 128 per primary.
- **Hot seconds:** Partitioning by minute alone would send every write to the current minute. Hashing by `task_id` spreads each second over all shards.
- **Burst smoothing:** Loop 1 creates runs up to 60 seconds early. The limit of 10 tasks per shard per second allows 2,560 creates per second. The sustained peak uses 1,200, so the remaining 1,360 absorb the 15,000 burst runs in about 11 seconds.
- **Fairness:** Per-tenant limits on concurrency stop one large tenant from filling the workers. Separate pools keep long tasks away from short ones.
- **Ten times more load:** At 100 million runs per day, the same arithmetic gives 102,000 row writes per second and 32 primaries. The 256 shards then sit 8 to a primary, so the data model does not change.

**3. A worker crashes during a task:** A worker claims a run with a 60-second lease and renews it every 20 seconds. The moment of the crash decides what happens.

| Moment of the crash | What the system sees | Result |
|---|---|---|
| After receiving the message, before the claim | The message was never acknowledged | The queue delivers it to another worker |
| After the claim, before the effect | The lease expires | Another worker runs it, and nothing is repeated |
| After the effect, before `complete` | The lease expires, exactly as above | Another worker runs it again, so the handler must dedupe |
| After `complete`, before acknowledging the message | The run is `SUCCEEDED` | The repeated message fails its claim and is dropped |

The second and third rows look the same from outside. No scheduler can tell them apart, so exactly-once execution cannot be promised for a general effect. The honest promise is at-least-once execution plus an effect that happens once with help from the handler:

- If the effect is in the handler's own database, it inserts `run_id` into a table with a unique key. That insert shares a transaction with the effect.
- If the effect is an external call, it passes `run_id` as the provider's idempotency key.
- If the provider has no such key, the handler checks the outcome before it retries. Otherwise the team must accept rare duplicates, or set one attempt and accept rare losses.

A worker may also be slow and not dead. It can wake after its lease expired, while a second worker is running the task. The fencing token rejects its late `complete`, and a downstream store can use the same token to reject its late writes.

Recovery takes up to about 65 seconds, which is the 60-second lease plus the 5-second recovery loop. The retry backoff then adds to that. An expired lease uses up an attempt, because a payload that crashes workers would otherwise run forever.

**4. Retries:** The wait is a random value between 0 and `min(cap, base x 2^(attempt - 1))`. With 8 attempts and a 30-second base, the seven maximum waits add up to 3,810 seconds, or about 64 minutes. The mean is half of that.

**5. Demo code:** This in-memory model shows the claim, the lease and the recovery. One lock stands in for the database transaction, and two heaps stand in for the two indexes. Time is a parameter, so a crash can be tested without waiting. The real system also needs the durable store, because this model loses everything when its process dies.

```python
import heapq
import threading
from dataclasses import dataclass

@dataclass
class Task:
    task_id: str
    run_at: float
    payload: object
    ready_at: float
    status: str = "WAITING"   # WAITING, RUNNING, SUCCEEDED, DEAD, CANCELED
    attempt: int = 0
    token: int = 0
    lease_until: float = 0.0

class TaskScheduler:
    def __init__(self, lease_s=60, max_attempts=3, base_s=30):
        self.lease_s, self.max_attempts, self.base_s = lease_s, max_attempts, base_s
        self.tasks = {}
        self.due = []      # (ready_at, task_id)
        self.leases = []   # (lease_until, task_id, token)
        self.lock = threading.Lock()

    def submit(self, task_id, run_at, payload):
        with self.lock:
            old = self.tasks.get(task_id)
            if old:
                if (old.run_at, old.payload) != (run_at, payload):
                    raise ValueError("task_id reused with a different request")
                return old.task_id
            self.tasks[task_id] = Task(task_id, run_at, payload, run_at)
            heapq.heappush(self.due, (run_at, task_id))
            return task_id

    def claim(self, now):
        """Return (task_id, token, payload) for one due task, or None."""
        with self.lock:
            self._recover(now)
            while self.due and self.due[0][0] <= now:
                ready_at, task_id = heapq.heappop(self.due)
                task = self.tasks[task_id]
                if task.status != "WAITING" or task.ready_at != ready_at:
                    continue   # The heap entry is stale.
                task.status = "RUNNING"
                task.attempt += 1
                task.token += 1
                task.lease_until = now + self.lease_s
                heapq.heappush(self.leases, (task.lease_until, task_id, task.token))
                return task_id, task.token, task.payload
            return None

    def heartbeat(self, task_id, token, now):
        with self.lock:
            task = self.tasks[task_id]
            if not self._owns(task, token) or now >= task.lease_until:
                return False
            task.lease_until = now + self.lease_s
            return True

    def complete(self, task_id, token):
        with self.lock:
            task = self.tasks[task_id]
            if not self._owns(task, token):
                return False   # Another attempt has replaced this worker.
            task.status = "SUCCEEDED"
            return True

    def fail(self, task_id, token, now):
        with self.lock:
            task = self.tasks[task_id]
            if not self._owns(task, token):
                return False
            self._retry(task, now)
            return True

    def cancel(self, task_id):
        with self.lock:
            task = self.tasks[task_id]
            if task.status != "WAITING":
                return False
            task.status = "CANCELED"
            return True

    def _owns(self, task, token):
        return task.status == "RUNNING" and task.token == token

    def _recover(self, now):
        while self.leases and self.leases[0][0] <= now:
            _, task_id, token = heapq.heappop(self.leases)
            task = self.tasks[task_id]
            if not self._owns(task, token):
                continue
            if task.lease_until > now:   # A heartbeat extended the lease.
                heapq.heappush(self.leases, (task.lease_until, task_id, token))
            else:
                self._retry(task, now)

    def _retry(self, task, now):
        if task.attempt >= self.max_attempts:
            task.status = "DEAD"
            return
        task.status = "WAITING"
        task.ready_at = now + self.base_s * 2 ** (task.attempt - 1)
        heapq.heappush(self.due, (task.ready_at, task.task_id))
```

```python
# Worker 1 crashes, and worker 2 recovers the task.
s = TaskScheduler(lease_s=60, base_s=30)
s.submit("a", 100, "work")
assert s.claim(99) is None                      # It never starts early.
assert s.claim(100) == ("a", 1, "work")         # Worker 1 claims, then stops.
assert s.claim(160) is None                     # The lease expired, so backoff starts.
assert s.claim(190) == ("a", 2, "work")         # Worker 2 takes attempt 2.
assert s.complete("a", 1) is False              # Worker 1 wakes and is rejected.
assert s.complete("a", 2) is True
```

Submit and claim cost O(log n) amortized. The demo leaves out jitter so that its times can be checked, and it leaves out the cap on the wait. The names map to the tables directly, so say which index each heap replaces while you type.

**Trade-offs:**

| Decision | Choice | What I give up | When I would change |
|---|---|---|---|
| Where waiting tasks live | Database | Polling cost and about one second of delay | A sub-second target needs an in-memory timing wheel that is rebuilt from the database |
| Store | Sharded SQL | More work to operate than one database | One primary is enough for a first version at low volume |
| Queue | Per-message acknowledgment, such as SQS | Strict order and easy replay | A log such as Kafka fits when order per key matters. One slow task can block its partition. |
| Guarantee | At least once | Handlers must dedupe | One attempt suits effects where a repeat is worse than a miss |
| Lease of 60 s, renewed every 20 s | Moderate recovery time | A dead worker is noticed after up to about 65 s | A shorter lease causes more false expiries and more writes |
| Replication | Synchronous to one replica | A few milliseconds on each write | Asynchronous copies suit tasks that may be lost |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Worker is alive but stuck | `max_runtime_s` stops the heartbeat and the handler, and the run is retried |
| Scheduler dies | Another node takes its shards after the lease expires |
| Database primary fails | The synchronous replica takes over. Tasks in those shards run late, but committed tasks survive. |
| Queue is down | Runs stay `PENDING` and are published after recovery at a limited rate |
| Large backlog | Loop 4 must not flood the queue. It resends only when a run is older than the oldest message in the queue. |
| Downstream service is down | A circuit breaker pauses that handler, so runs do not burn all attempts |
| Whole region is lost | Another region starts from an asynchronous copy, so the last few seconds of writes may be missing |

The last row limits the promise that no task is lost. If the interviewer wants that promise to cover a lost region, each create must wait for a commit in a second region.

**Metrics to alert on:**

- Track the delay from due to dispatched and from due to started, at the 50th and 99th percentiles.
- Track the age of the oldest due run in each shard. This finds a stuck shard that averages hide.
- Track queue age, busy worker slots, expired leases, retries and new `DEAD` runs, split by handler and tenant.
- Track rejected fencing tokens. A rise means that leases are too short or workers are pausing.
- Run a canary task every minute from a separate system. Alert when it does not arrive, because a dead scheduler may emit no errors.

An hourly audit compares tasks that should have run with runs that reached a final state. It checks the "no task missed" promise directly.

**Follow-ups:**

The report names only the three concerns above. These answers cover likely extensions.

**How would you add recurring tasks?** The schema already supports them. Loop 1 computes the following time in the task's own zone and stores it in UTC. A local time that does not exist in spring runs at the next valid moment. A time that occurs twice in autumn runs on the first one only. After an outage, the default is one run for the latest missed time, but work billed by period needs every run.

**What if a task is canceled or edited just before it runs?** A cancel sets the task to `CANCELED` and cancels its unclaimed runs in one transaction. A message still in the queue then fails its claim. A payload edit also updates `payload_ref` on runs that exist but are not yet due, because loop 1 may have copied the old payload up to 60 seconds early. A schedule edit cancels runs that are not yet due, raises `schedule_version` and computes a new `next_run_at`. Without the version in the unique key, a new schedule that lands on the same time would collide with the canceled row, and the task would silently miss that run.

**What if a queued task is not due yet?** The message is only a hint, and the database decides. The claim checks `ready_at <= now()` with the database clock, so the worker cannot start early. It returns the message with a delay equal to the remaining time. If the wait is long, it sets the run back to `PENDING`, and loop 2 sends it when due.

**What if thousands of tasks share one second?** Deep dive 2 spreads the writes, and the scale section sizes the spare workers. I would also offer callers optional jitter for tasks that do not need an exact time.

**How would you add priorities?** I would use one queue per priority class and reserve some worker slots for each class. A strict order would let a steady flow of urgent tasks starve the rest.

**How would you add dependencies?** I would store the edges and a count of unfinished parents on each run. Finishing a parent lowers the count in the same transaction, and a child becomes `PENDING` at zero. The workflow ID must then choose the shard, so that this transaction stays local. Cycles are rejected at creation.

**Would you use Temporal?** Temporal is a durable execution platform that stores an event history for each workflow and replays it after a crash. It fits work with several steps, long waits or human approval. Its activities may run more than once, so they still need an idempotency key. For 10 million small single-step runs per day, I would compare its cost and operating load with this design first.

**How would you ship it?** Start with one Postgres primary, `SKIP LOCKED` claims and one worker pool. Keep `shard_id` in the schema from the first day, so later sharding does not change the model.

**What a strong answer shows at each level:**

- **SDE-2:** The candidate has a working API, separate task and run tables, a due-time index, retries with backoff, and a claim that prevents two workers from taking one run. The candidate explains lease expiry clearly and can code it.
- **Senior:** The candidate also explains the crash window at every step, uses fencing tokens, defends each field and sizes the top-of-hour burst. Exactly-once is described as an effect that needs the handler.
- **Staff:** The candidate also separates shard ownership from correctness, sets different targets for dispatch and start, and plans fairness across tenants. The build-or-adopt choice includes cost, migration and who operates the system.

**Common mistakes:**

- Marking a run as done when it is dispatched loses the task if the worker then dies.
- Searching only for tasks due in the current second skips tasks after an outage.
- Putting far-future tasks into the queue makes cancel and edit hard.
- Claiming exactly-once execution without mentioning the handler invites an easy challenge.
