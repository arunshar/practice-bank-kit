# t030: Design answer

**Core idea:** Keep one row per task with its state and a count of unfinished parents. When a task succeeds, one transaction lowers the count of each child, and a child that reaches zero becomes ready. Workers pull ready tasks under a lease, and an attempt number blocks late results.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on scale, 10 on states and the data model, 15 on the core code, 15 on retries and lost workers, and 10 on trade-offs and follow-ups. This is a low-level round, so reach the state machine within the first 15 minutes.

**Clarify:**

1. Are the workers threads or machines? I would design for machines and show that the core is the same.
2. When a task fails for good, should the rest of the job stop? I would skip only its dependents and let other branches finish.
3. Is it acceptable to run a task twice after a crash? I would promise at-least-once execution with one recorded result.
4. Is the graph fixed at submission? I would say yes, and treat dynamic tasks as an extension.
5. How large is the biggest job, and how long do tasks run?
6. Do you want running code or interfaces? I would offer the core transitions in Python.

I would write three invariants on the board, because the later checks depend on them:

- A task starts only after all of its parents have succeeded.
- A terminal state never changes.
- Only the current attempt can change a running task.

**Scale:**

The report gives no numbers. All inputs below are assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Tasks per day | 100,000 jobs x 50 | 5,000,000 |
| Mean start rate | 5,000,000 / 86,400 | about 58 per second |
| Peak start rate, 5 times the mean | 58 x 5 | about 290 per second |
| Running tasks at peak | 290 x 60 s | 17,400 |
| Slots at 80% use | 17,400 / 0.8 | 21,750 |
| Workers with 8 slots | 21,750 / 8 | about 2,720 |
| Row writes for task changes, about 6.5 per task | 290 x 6.5 | about 1,900 per second |
| Lease renewals every 10 s | 17,400 / 10 | 1,740 per second |
| Storage per day | 5M x 500 B tasks + 7.5M x 100 B edges + 5.5M x 300 B attempts | about 4.9 GB |
| Storage for 30 days | 4.9 x 30 | about 147 GB |

The 6.5 writes are one task and one attempt at the claim, then one task, one attempt, one job and 1.5 children at the end. The storage row assumes 1.5 edges and 1.1 attempts per task.

This arithmetic gives two conclusions:

- About 3,600 small writes per second should fit on one well-sized relational primary. I would confirm that with a load test.
- Each state change after submission stays inside one job, but one claim or heartbeat call can list tasks from several jobs. Both calls can run one shard at a time, so `job_id` is a clean shard key when one primary is no longer enough.

**API:**

```text
# Users
POST /jobs   Idempotency-Key: <key>
     {name, tasks: [{id, command, depends_on[], max_retries, timeout_s, priority, pool}]}
     -> 201 {job_id} | 400 {error, cycle[]}
GET  /jobs/{job_id}          -> job state, tasks, attempts
POST /jobs/{job_id}/cancel   -> 202
POST /jobs/{job_id}/repair   -> 201 {new_job_id}     # rerun only what did not succeed

# Workers. Every call starts at the worker.
Claim(worker_id, pool, free_slots, wait=20s) -> [{job_id, task_id, attempt, command, lease_s}]
Heartbeat(worker_id, [(job_id, task_id, attempt)]) -> per task: ok | cancel | stale
Complete(job_id, task_id, attempt, outcome, retryable, output_ref) -> recorded | duplicate | stale
```

`Complete` can be sent again after a lost reply. The server finds the stored attempt and answers `duplicate`, so nothing happens twice.

**Data model:**

```text
job(job_id PK, owner_id, idempotency_key, state, unfinished, failed_count, created_at, ended_at)
     UNIQUE(owner_id, idempotency_key)
task(job_id, task_id, state, remaining_deps, priority, pool, command, timeout_s,
     attempt, retries_used, max_retries, lost_count,
     worker_id, lease_expires_at, available_at, ready_at, output_ref)
     PRIMARY KEY(job_id, task_id)
     INDEX(pool, priority DESC, ready_at) WHERE state = 'READY'
     INDEX(lease_expires_at)              WHERE state = 'RUNNING'
     INDEX(available_at)                  WHERE state = 'RETRY_WAIT'
task_edge(job_id, upstream, downstream)   PRIMARY KEY(job_id, upstream, downstream)
task_attempt(job_id, task_id, attempt, worker_id, started_at, ended_at, outcome, error)
     PRIMARY KEY(job_id, task_id, attempt)
```

I choose a relational database because one completion must change the task, its children and the job together. `attempt` only goes up, so it also serves as the fencing token. `unfinished` counts the tasks that are not in a terminal state, so nobody has to scan the job to see whether it is done.

**Task states:**

| From | Event | To |
|---|---|---|
| PENDING | The last parent succeeds | READY |
| PENDING | A parent fails for good or is skipped | SKIPPED |
| READY | A worker claims it, and `attempt` goes up by 1 | RUNNING |
| RUNNING | The current attempt reports success | SUCCEEDED |
| RUNNING | It fails or times out, and a retry is left | RETRY_WAIT |
| RUNNING | It fails, and no retry is left or the error is permanent | FAILED |
| RUNNING | The lease expires, and `lost_count` is below its limit | READY |
| RUNNING | The lease expires, and the limit is reached | FAILED |
| RETRY_WAIT | `available_at` has passed | READY |
| PENDING, READY or RETRY_WAIT | The job is canceled | CANCELED |
| RUNNING | The job is canceling, and the worker stops or its lease expires | CANCELED |

A root task has no parents, so it starts in READY. SUCCEEDED, FAILED, SKIPPED and CANCELED are terminal.

A job is RUNNING until `unfinished` is zero. It then becomes FAILED if any task failed, and SUCCEEDED otherwise. A canceled job is CANCELING until its last running task stops, and then it is CANCELED. A job with no tasks would never see a completion, so the API rejects it with a 400.

**Architecture:**

```text
 user --> +---------------------+      +----------------------------+
          | API and validation  |----->| Relational store           |
          | (cycle check)       |      | job, task, edge, attempt   |
          +---------------------+      | (only source of truth)     |
                                       +---^-----------^--------^---+
                                           |           |        |
                            claim, complete|           |        | expired leases,
                                           |           |        | due retries
          +---------------------+      +---+-----------+--+  +--+------+
          | Workers, by pool    |<---->| Scheduler nodes  |  | Sweeper |
          | run, renew, report  | RPC  | (no local state) |  +---------+
          +----------+----------+      +------------------+
                     | output and logs
                     v
              object storage
```

1. The API checks the graph. It writes the job, tasks and edges in one transaction.
2. Root tasks are READY at once. A scheduler node reads a batch of them and answers waiting `Claim` calls.
3. The worker runs the command, renews its lease every 10 seconds and stores output in object storage.
4. `Complete` records the result and releases the children in the same transaction.
5. The sweeper handles expired leases and due retries every second. Every node may run it, because each change checks the state first.

**Deep dives:**

### 1. The core in memory

I would write this first. It has every transition except cancellation and timeouts, and it uses one lock. The durable version replaces the lock with a transaction.

```python
import heapq
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from enum import Enum

State = Enum("State", "PENDING READY RUNNING RETRY_WAIT SUCCEEDED FAILED SKIPPED")

@dataclass
class Task:
    name: str
    remaining: int                  # parents that have not succeeded yet
    max_retries: int = 3
    children: list = field(default_factory=list)
    state: State = State.PENDING
    attempt: int = 0                # goes up at each claim, so it fences old workers
    retries_used: int = 0
    lost: int = 0
    lease_until: float = 0.0

class Job:
    """One job. Call every method from any thread."""

    def __init__(self, deps, max_retries=3, lease=30.0, base=1.0, cap=60.0,
                 max_lost=5, clock=time.monotonic):
        self.lease, self.base, self.cap = lease, base, cap
        self.max_lost, self.clock = max_lost, clock
        self.lock = threading.Lock()
        self.ready, self.waiting = deque(), []      # waiting: heap of (due, name)
        self.tasks = {n: Task(n, len(set(p)), max_retries) for n, p in deps.items()}
        for name, parents in deps.items():
            for parent in set(parents):
                if parent not in self.tasks:
                    raise ValueError(f"unknown task {parent!r}")
                self.tasks[parent].children.append(name)
        self._reject_cycle()
        self.unfinished = len(self.tasks)
        for t in self.tasks.values():
            if t.remaining == 0:
                self._make_ready(t)

    def _reject_cycle(self):                        # Kahn's algorithm, O(V + E)
        left = {n: t.remaining for n, t in self.tasks.items()}
        queue = deque(n for n, count in left.items() if count == 0)
        seen = 0
        while queue:
            seen += 1
            for child in self.tasks[queue.popleft()].children:
                left[child] -= 1
                if left[child] == 0:
                    queue.append(child)
        if seen != len(self.tasks):
            raise ValueError("the dependencies contain a cycle")

    def claim(self):
        with self.lock:
            if not self.ready:
                return None
            t = self.tasks[self.ready.popleft()]
            t.state, t.attempt = State.RUNNING, t.attempt + 1
            t.lease_until = self.clock() + self.lease
            return t.name, t.attempt

    def heartbeat(self, name, attempt):
        with self.lock:
            t = self.tasks[name]
            if t.state is not State.RUNNING or t.attempt != attempt:
                return False                        # the worker must stop
            t.lease_until = self.clock() + self.lease
            return True

    def complete(self, name, attempt, ok, retryable=True):
        with self.lock:
            t = self.tasks[name]
            if t.state is not State.RUNNING or t.attempt != attempt:
                return False                        # stale or repeated report
            if ok:
                self._finish(t, State.SUCCEEDED)
                for child in (self.tasks[c] for c in t.children):
                    child.remaining -= 1
                    if child.remaining == 0 and child.state is State.PENDING:
                        self._make_ready(child)
            elif retryable and t.retries_used < t.max_retries:
                delay = min(self.cap, self.base * 2 ** min(t.retries_used, 30))
                t.retries_used += 1                 # 30 stops a float overflow; add jitter
                t.state = State.RETRY_WAIT
                heapq.heappush(self.waiting, (self.clock() + delay, name))
            else:
                self._fail(t)
            return True

    def sweep(self):                                # call this about once a second
        with self.lock:
            now = self.clock()
            while self.waiting and self.waiting[0][0] <= now:
                self._make_ready(self.tasks[heapq.heappop(self.waiting)[1]])
            for t in self.tasks.values():           # a lease heap avoids this scan
                if t.state is State.RUNNING and t.lease_until <= now:
                    t.lost += 1
                    if t.lost < self.max_lost:
                        self._make_ready(t)
                    else:
                        self._fail(t)

    def _make_ready(self, t):
        t.state = State.READY
        self.ready.append(t.name)

    def _finish(self, t, state):
        t.state = state
        self.unfinished -= 1

    def _fail(self, t):
        self._finish(t, State.FAILED)
        stack = list(t.children)
        while stack:                                # skip all descendants
            child = self.tasks[stack.pop()]
            if child.state is State.PENDING:
                self._finish(child, State.SKIPPED)
                stack.extend(child.children)
```

**Cost:** Submission takes O(V + E) time. Releasing children costs O(E) over the whole job, because each edge is used once. A claim takes O(1) time, and a priority heap makes it O(log V).

**Why the skip walk is safe:** Every descendant of a failed task still waits for a parent that never succeeded. It is therefore PENDING or already SKIPPED, and it can never be running.

**Naming the cycle:** The code only reports that a cycle exists. To name it, start at any task whose count stayed above zero and keep moving to a parent that also stayed above zero. The first task that repeats closes the cycle. The API returns that list in `cycle[]`.

**Static order or live counts:** A full topological sort gives one fixed order. Workers that follow it one by one may wait for a slow task while other tasks could run. Live counts expose each task at the first legal moment. The sort is still useful for the cycle check.

### 2. Releasing children in the database

```sql
BEGIN;
SELECT state FROM job WHERE job_id = :j FOR UPDATE;

UPDATE task SET state = 'SUCCEEDED', output_ref = :out
 WHERE job_id = :j AND task_id = :t AND state = 'RUNNING' AND attempt = :a;
-- Zero rows means a stale or repeated call. Roll back, then read task_attempt
-- to answer "duplicate" or "stale".

UPDATE task_attempt SET ended_at = now(), outcome = 'SUCCEEDED'
 WHERE job_id = :j AND task_id = :t AND attempt = :a;

UPDATE task d
   SET remaining_deps = d.remaining_deps - 1,
       state    = CASE WHEN d.remaining_deps = 1 THEN 'READY' ELSE d.state END,
       ready_at = CASE WHEN d.remaining_deps = 1 THEN now() ELSE d.ready_at END
  FROM task_edge e
 WHERE e.job_id = :j AND e.upstream = :t
   AND d.job_id = e.job_id AND d.task_id = e.downstream AND d.state = 'PENDING';

UPDATE job SET unfinished = unfinished - 1 WHERE job_id = :j;
-- When unfinished reaches 0, also set the final job state and ended_at.
COMMIT;
```

The job row is locked first. Two parents that finish together take turns, so exactly one of them moves the count from 1 to 0. Every completion updates the job row anyway, so the early lock mainly fixes the lock order and prevents deadlocks.

A final failure uses the same shape. It sets the task to FAILED, and a recursive query sets its PENDING descendants to SKIPPED. It then raises `failed_count` by 1 and lowers `unfinished` by 1 plus the number of skipped tasks.

The cost is that completions inside one job run one at a time. If a completion holds the lock for 3 ms, one job can finish about 330 tasks per second. That is above the peak rate of the whole service in this estimate. A larger job would need batched completions.

### 3. Handing tasks to workers

```sql
WITH picked AS MATERIALIZED (
  SELECT job_id, task_id FROM task
   WHERE state = 'READY' AND pool = :pool
   ORDER BY priority DESC, ready_at
   LIMIT :n FOR UPDATE SKIP LOCKED
)
UPDATE task t
   SET state = 'RUNNING', attempt = t.attempt + 1, worker_id = :w,
       lease_expires_at = now() + interval '30 seconds'
  FROM picked p
 WHERE t.job_id = p.job_id AND t.task_id = p.task_id
RETURNING t.job_id, t.task_id, t.attempt, t.command;
-- The same transaction inserts the task_attempt rows.
```

- **Why the `WITH` clause:** PostgreSQL may run a plain subquery more than once in some plans, and it could then claim more than `:n` rows. The materialized form runs once.
- **Pull:** A worker asks only when it has a free slot. The scheduler does not need to track free capacity, and new workers need no registration step in the scheduler.
- **Several schedulers:** `SKIP LOCKED` lets them claim different rows without waiting. No leader is needed.
- **Idle workers:** A `Claim` call waits up to 20 seconds at a scheduler node. The node reads a batch for each pool every 100 ms and gives the rows to waiting calls, so idle workers do not query the database.
- **Order inside a job:** Among equal priorities, I would run the task with the longest remaining chain first. A job can never finish faster than its longest chain, or faster than total work divided by slots.
- **Fairness:** One 10,000-task job could fill the queue. I would pick the owner first by weighted round robin, and then pick the best task of that owner.

### 4. Retries

- **Policy:** The delay is `min(60, 1 x 2^retries_used)` seconds, times a random factor from 0.5 to 1. The jitter keeps many failed tasks from hitting a weak service together.
- **Error class:** The worker marks an error as permanent when a repeat cannot help, such as a bad configuration. That task fails at once.
- **Separate budgets:** `retries_used` counts failures of the user's code. `lost_count` counts dead workers, up to 5. A spot machine that vanishes should not use the user's retries, and a task that kills its workers must still stop.
- **Waiting:** A task in RETRY_WAIT holds no worker slot.
- **Timeout:** The worker kills a task after `timeout_s` and reports a retryable failure. The heartbeat handler also compares the start time with the limit, in case the worker does not enforce it.

### 5. A worker dies, or only looks dead

1. The lease lasts 30 seconds, and the worker renews it every 10 seconds.
2. If renewals stop, the sweeper finds the expired lease within about one second. The task is READY again at most about 31 seconds after the last renewal.
3. The next claim raises `attempt` from 1 to 2.
4. The first worker may wake up and report attempt 1. The update matches no row, and the worker gets `stale`.

The sweeper uses the same transaction shape as `Complete`. It locks the job, then checks the state, the attempt and the expiry again, so a renewal that arrives just in time wins.

The attempt number protects only our database. Each attempt writes output to its own path, and `Complete` publishes the winning path. For an external effect, the task sends `job_id/task_id` as an idempotency key, and that key stays the same across attempts.

### 6. Cancel and repair

**Cancel:** One transaction locks the job, sets it to CANCELING, and moves its PENDING, READY and RETRY_WAIT tasks to CANCELED. Running tasks learn of the cancel from their next heartbeat, within 10 seconds. A claim that commits just before the cancel leaves the task RUNNING, so it takes the same path. The sweeper does not retry a task of a canceling job.

**Repair:** A repair creates a new job with the same graph. It copies the SUCCEEDED tasks with their output addresses and sets the other counts from the parents that did not succeed. The old job stays unchanged, so the history remains correct.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Database as the queue | One source of truth and no double write | Claims load the primary | Claims reach several thousand per second |
| Count of unfinished parents | O(1) check for readiness | The count must change exactly once per edge | A job is small enough to recheck all parents |
| Lock on the job row | Simple proof and no deadlocks | Completions in one job run in turn | One job finishes hundreds of tasks per second |
| Workers pull | Natural backpressure | Open long-poll calls | Placement needs a global view, such as many GPUs at once |
| 30 second lease | Quick recovery | A long pause causes a second run | Tasks are costly to repeat |
| Skip dependents only | Useful work continues | A doomed job still uses slots | The user picks fail-fast |
| Fixed graph | Full validation before the start | No tasks created at run time | Users need a map over a list found at run time |

If a separate queue becomes necessary, I would write an outbox row in the release transaction and publish it later. The queue message is then only a hint, and the claim still checks the database.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Crash between success and release | None | Both are in one transaction, so both happen or neither does. |
| Scheduler node dies | Waiting calls break | Workers reconnect to another node, which has the same view. |
| `Claim` reply is lost | A task is RUNNING with no worker | The lease expires, and the task returns to READY. |
| `Complete` reply is lost | The worker sends it again | The server answers `duplicate`. |
| Database failover | Writes pause | A synchronous replica takes over. The sweeper then waits one full lease, so live workers can renew first. |
| Clocks differ | Leases could end early | Only the database clock decides expiry. |
| A bad worker fails every task quickly | It drains the queue | Quarantine a host after repeated failures, and retry on a different host. |
| A count is wrong because of a bug | A task waits forever | A check recomputes counts from the edges and alerts on a mismatch. |

**Signals to watch:**

- Time from READY to RUNNING (p50 and p99) for each pool.
- Oldest READY task, queue depth and slot use.
- Expired leases, stale reports and retries per task type.
- Jobs that are RUNNING with no task in READY, RUNNING or RETRY_WAIT. This number must be zero, because such a job is stuck.

I would page on stuck jobs, and on old READY tasks while matching slots are idle. A long queue with full workers is a capacity warning.

**Follow-ups:**

1. **Two parents finish together:** The job lock makes them take turns. One lowers the count from 2 to 1, and the other from 1 to 0. Only the second one makes the child ready.
2. **A slow worker and a new worker both finish:** The attempt number decides. The older attempt gets `stale`, and its output path is never published.
3. **Exactly-once execution:** I cannot promise it, because a worker can finish an effect and die before it reports. I promise one recorded result and give the task a stable key for its external effects.
4. **A very large job from one team:** Weighted round robin picks the owner first. A limit on running tasks per owner gives a hard cap.
5. **Finish early:** Run the task with the longest remaining chain first. It is a good heuristic, but it is not always optimal with limited workers.
6. **Cleanup after a failure:** Add a rule per task. The default is `all_success`. With `all_done`, a parent in any terminal state lowers the count, so the skip walk stops at that task. The claim that descendants of a failed task are always PENDING then holds only along `all_success` paths.
7. **Cancel a job that is half done:** Cancel the waiting tasks at once and tell running workers through the heartbeat. A task that finishes first keeps its SUCCEEDED state.
8. **Resume a failed job:** Use the repair call from deep dive 6.
9. **Testing:** Use a fake clock and random graphs. Drive random claims, failures, lost workers and late reports, and check the three invariants after each step. Then kill the real process between any two statements and check that every job still ends.
10. **Ten times the load:** That is about 2,900 starts and 36,000 small writes per second. I would shard by `job_id` and move lease renewals to an in-memory lease service. Each scheduler node would own some shards for claims.

**Extra variant, recurring jobs:** A timer creates one job for each planned time, with the key `(schedule_id, planned_time)`. The unique constraint blocks a second copy. A policy decides whether runs may overlap.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are a coach's judgment.

- **Mid-level:** The candidate draws a correct state machine, rejects cycles, uses parent counts and limits retries. The core code works for the diamond example.
- **Senior:** The candidate adds the release transaction, leases, the attempt check and idempotent calls. The race between two parents and the late worker come up without a prompt.
- **Staff:** The candidate uses numbers to defend the database queue and states its limit. Fair sharing, separate retry budgets, stuck-job detection and a plan for sharding are part of the first design.

**A sentence to say:** "I will start from the failures that a user of this scheduler would see, as users of Step Functions, Temporal and Slurm see them."
