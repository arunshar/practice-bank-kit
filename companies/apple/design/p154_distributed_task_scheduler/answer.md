# p154: Design answer

**Short version:** The database record of a task is the queue entry, so there is no second copy to keep in step. Tasks are split over 512 logical partitions, and scheduler nodes own them. A node hands a ready task to a worker for 30 seconds at a time and raises a token on every handover. A worker that goes silent loses the task, and its old token is refused later. A task runs at least once, and its handler makes a repeat harmless.

**A 45-minute plan:** Use 5 minutes for questions, 4 for scale, 8 for the task record, 8 for the states and the handover to a worker, 8 for partitions, 7 for priorities and dependencies and 5 for failures and metrics. The report says that implementation detail mattered most, so write real field names on the board.

**Clarify:**

| Question | Assumption |
|---|---|
| How many tasks, and how long do they run? | 100M a day, 4 seconds on average |
| How soon must a ready task start? | Within 2 seconds at p99 when workers are free |
| Is it harmful to run a task twice? | It can be, so handlers must tolerate a repeat |
| Does a strict order matter? | No. Priority is a strong preference. |
| How large are dependency graphs? | Usually below 1,000 tasks |
| Who submits? | Several internal teams that must not block each other |

**Scale:**

All inputs are assumptions from `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average rate | 100M / 86,400 s | about 1,160 per second |
| Peak rate | 1,157 x 5 | about 5,800 per second |
| Busy slots at peak | 5,787 x 4 s | about 23,000 |
| Worker machines | 23,148 / 32 slots / 75% use | about 965 |
| Row writes per task | 1 insert + 0.5 new edges + 1 lease + 1 finish + 0.5 edges done + 0.5 children + 1 attempt log | 5.5 |
| Row writes at peak | 5,787 x 5.5 | about 32,000 per second |
| Database primaries | 31,829 / 5,000 = 6.4, raised to a power of two | 8 |
| Live and recent records | 100M x 7 days x 1 KB x 2 for indexes | 1.4 TB before copies |

The attempt log gets one row when an attempt ends. Delayed and retried tasks cost a little more, and I leave that out. The figure of 5,000 row writes per second for one primary is a careful planning number, and I would load test it. The writes decide the size of the database, and the run time decides the number of workers. These two numbers are separate, which is why the two parts can scale separately.

**API:**

```text
POST /v1/tasks          Idempotency-Key: <caller's id>
  { "type": "merge_small_files",
    "payload_ref": "store/jobs/42.json",
    "priority": 3,
    "run_at": "2026-07-01T12:30:00Z",           optional
    "depends_on": ["t-17", "t-18"],             optional
    "constraints": {"zone": "a", "memory": "large"},
    "max_attempts": 5, "max_runtime_s": 600 }
  -> 201 {task_id, state}        409 same key with a different body

POST /v1/workflows      many tasks with edges between them, accepted all or none
GET  /v1/tasks/{id}     state, attempt, unfinished parents, next start, last error
GET  /v1/tasks?type=&state=&cursor=
POST /v1/tasks/{id}/cancel
POST /v1/tasks/{id}/replay        operators only, for failed tasks

Workers
  lease(queues, free_slots, wait_s)         -> [{task_id, token, payload_ref, expires_at}]
  heartbeat([{task_id, token}])             -> which ones are still valid, and which to stop
  finish(task_id, token, result | error, retryable)
```

- The service answers 201 after the record is committed in two zones.
- Workers ask for tasks. A server that pushes work would have to guess which worker has room.

**Data model:**

The task record is the center of this question.

| Field | Why it exists |
|---|---|
| `task_id` | Primary key. It is the partition number plus a hash of the caller and the idempotency key. A repeated submit finds the same row, and any call can find the partition from the ID alone. |
| `request_hash` | Detects a reused key with a different request |
| `partition` | `hash(workflow_id) mod 512`. A single task with parents goes to the partition of its first parent. A task without parents uses the hash in its own ID. |
| `type`, `queue` | The handler to run, and the group of workers that can run it |
| `tenant` | Used for fairness and limits |
| `state` | `pending`, `leased`, `succeeded`, `failed` or `canceled` |
| `payload_ref` | A pointer, so a large input never travels through the queue |
| `priority`, `order_key` | The caller's wish, and the number that the queue sorts by |
| `ready_at` | The earliest start. It holds the scheduled time at first and the retry time later. |
| `blockers` | The number of parents that have not finished |
| `runnable` | True when `blockers` is 0 and `ready_at` has passed |
| `lease_owner`, `lease_expires_at` | Who holds the task, and until when |
| `token` | Rises on every handover and never goes down |
| `attempt`, `max_attempts` | Retry count and its limit |
| `max_runtime_s` | Stops a handler that hangs but still sends heartbeats |
| `last_error` | For people who look into a failure |
| `created_at`, `updated_at` | Age, history and clean-up |

```text
edge            (parent_id, child_id) PK, done
task_attempt    (task_id, token) PK, worker, started_at, ended_at, error

index  ready      (partition, queue, order_key)     where state = 'pending' and runnable
index  waiting    (partition, ready_at)             where state = 'pending' and not runnable and blockers = 0
index  leases     (partition, lease_expires_at)     where state = 'leased'
```

Dependencies are rows, because a finished parent must find its children quickly. A list of parent IDs inside the child would force a search.

**States:**

```text
                 lease                       finish ok
   pending  --------------->  leased  ------------------>  succeeded
   ^  |                         |
   |  | cancel                  | error or silence
   |  v                         v
   | canceled        attempts left?  -- no -->  failed
   |                         |
   +------- yes, after a wait
```

`failed` is a visible end state, so a task never disappears. A task that waits for a parent, for its start time or for a retry is always `pending`. The fields `blockers` and `ready_at` say which one it is.

**Architecture:**

```text
 callers --> [API] ----------------> [Task database: 8 primaries, 512 partitions,
                                      each row in 2 of 3 zones before the reply]
                                          ^         |
                 conditional updates      |         |  ready and waiting rows
                                          |         v
                                     [Scheduler nodes]
                                      own partitions through a 15 s lease
                                      keep the head of each queue in memory
                                          ^   |
                      lease, heartbeat,   |   |  tasks with tokens
                      finish              |   v
                                     [Workers, grouped by queue]
                                          |
                                          v
                              [Payload store]   [Systems that the handlers change]
```

**How a task reaches a worker:**

1. A worker asks a scheduler node for up to as many tasks as it has free slots. The call waits for a few seconds when nothing is ready.
2. The node takes the best ready task from its memory and makes a conditional update in the database. The task goes out only if exactly one row changed.
3. The worker loads the payload, runs the handler and sends a heartbeat every 10 seconds. An average task ends before the first one.
4. The worker sends `finish` with its token. One transaction ends the task and unlocks its children.
5. The node also runs three small loops for its partitions. One makes waiting tasks runnable, one ends expired leases, and one removes old rows.

```sql
-- Hand a task to a worker. Zero rows means that someone else changed it first.
UPDATE task
   SET state = 'leased', lease_owner = :worker, token = token + 1, attempt = attempt + 1,
       lease_expires_at = now() + interval '30 seconds', updated_at = now()
 WHERE task_id = :id AND state = 'pending' AND runnable
RETURNING token, payload_ref, lease_expires_at;

-- Finish. All three statements are one transaction, and it stops if the first changes no row.
UPDATE task SET state = 'succeeded', lease_owner = NULL, updated_at = now()
 WHERE task_id = :id AND state = 'leased' AND token = :token AND lease_expires_at > now();

UPDATE edge SET done = true WHERE parent_id = :id AND NOT done RETURNING child_id;

UPDATE task SET blockers = blockers - 1, updated_at = now(),
                runnable = (blockers = 1 AND ready_at <= now())
 WHERE task_id = ANY(:children) AND state = 'pending';
```

This is Postgres syntax, and I did not run it. In the last statement, `blockers = 1` reads the value from before the update, so it means "this was the last parent".

**Deep dives:**

**1. One queue or many?**

One central queue gives a perfect global order, and it is easy to reason about. It also puts all 32,000 writes per second on one primary that I trust with 5,000. All workers would also fight over the same few rows at the head of the queue.

I split in two ways.

- **By kind of work:** Each group of constraints maps to a named queue, such as `cpu`, `large-memory` or `zone-a`. Workers subscribe only to queues they can serve. A task is then never offered to a worker that must refuse it.
- **By hash:** Each queue is spread over 512 logical partitions. The peak is then about 11 tasks per second for each partition. Partitions move between 8 primaries without any change to the task IDs.

The cost is a looser order. The most urgent task in one partition may start a little later than a less urgent one in another. A node owns many partitions and picks the best head among them, so the error stays small.

**Idle partitions:** A worker must not search 512 partitions for its next task. The node knows which of its partitions have ready tasks. If it has none, it names another node that does.

**2. Leases and heartbeats**

- **Lease length:** A lease lasts 30 seconds, and a worker renews it every 10. One lost heartbeat is then harmless, because the next one still arrives in time. A dead worker is noticed after at most 30 seconds plus one pass of the loop, which runs every 5 seconds.
- **The token:** A slow worker can wake up after its task went to someone else. Its token is now too low, so `finish` changes no row. The worker should also pass the token to the system it writes to, and that system can refuse an old one.
- **One clock:** Only the database clock decides when a lease ends. A worker stops its own handler a few seconds before the end when it cannot renew.
- **Hanging handlers:** A heartbeat proves that the process lives. It does not prove progress. `max_runtime_s` ends the handler even when heartbeats arrive.

**3. At least once, and why not exactly once**

Suppose a worker repairs a file and dies before it sends `finish`. The scheduler sees the same silence as when the worker died before the repair. It cannot tell the two apart, so it must run the task again or risk losing it.

I therefore promise at least one run, and I make a second run harmless:

- A handler that writes to a database inserts `task_id` into a table with a unique key, in the same transaction as its change.
- A storage chore writes its output under a new name that contains the token. It then switches the file list with a conditional update. A second run finds the switch already made.
- A call to another service passes `task_id` as the idempotency key.

**4. Priority and fairness**

Strict priority has a known fault. A steady flow of urgent tasks means that the least urgent ones never run.

I sort by one fixed number: `order_key = ready_at + priority x 60 seconds`. A task with priority 5 is treated as if it arrived five minutes later. It can be passed only by more urgent tasks that become ready within those five minutes, so each task reaches the head in the end. The number does not change while the task waits, so the index stays valid.

Fairness between teams needs a second step, because one team could submit ten million urgent tasks. Within each queue, the node takes turns between tenants by weight. A tenant also has a limit on tasks that run at the same time. Unused room goes to the others.

**5. Dependencies**

- **Counting:** Each task stores the number of unfinished parents. A finished parent lowers the count of each child in its own transaction. The child becomes runnable at zero.
- **Two parents at once:** Both transactions update the same child row, so the database runs them one after the other. Only the second one sees `blockers = 1`. Each transaction first locks its children with `SELECT ... ORDER BY task_id FOR UPDATE`. One fixed order prevents a deadlock.
- **Doing it twice:** The `done` flag on the edge changes only once, so a repeated message cannot lower the count twice.
- **A parent that finishes during the submit:** The submit transaction locks the parent rows before it counts the unfinished ones. Otherwise the child could wait for a parent that is already done.
- **Cycles:** A single task can name only parents that already exist, so it cannot close a cycle. A whole workflow is checked before it is accepted. The check removes tasks without open parents again and again, and a cycle is what remains.
- **Failure:** When a parent fails for good, its descendants fail with the reason `parent_failed`. An operator can replay the parent, and the service then resets those descendants.

A workflow shares one partition, so all of this stays in local transactions. A task whose parents sit in two partitions is the exception. The far parent then reports through the message relay of follow-up 10.

**6. Crashes, delays and poison tasks**

- **Retries:** The wait is `min(600 s, 10 s x 2^(attempt - 1))` with a random factor. An error that cannot heal, such as invalid input, fails at once.
- **Delayed tasks:** They sit in the `waiting` index. The loop reads only the front of that index each second, so a million tasks for next week cost nothing today.
- **Poison tasks:** An expired lease counts as an attempt. A task that kills every worker therefore ends as `failed` after `max_attempts`.
- **Innocent neighbors:** A worker machine runs 32 tasks. One poison task that crashes the process also ends the other 31, and each of them loses an attempt. After the first expired lease, I run the suspects one at a time in a separate process. The guilty task then crashes alone.
- **A broken handler:** If most tasks of one type fail, the scheduler pauses that type and raises an alert. Without the pause, a short outage of another system would use up all attempts.

**7. Model code**

`scheduler_model.py` in this folder implements one partition in memory, with submit, dependencies, priorities, leases, heartbeats, retries and expiry. `test_scheduler_model.py` has 9 tests that pass. One of them compares 150 random histories with a simple version that scans every task.

- **Cost:** A submit with d parents costs O(d + log n) heap and map steps, where n is the number of tasks. A lease costs O(q + log n) amortized, where q is the number of queues that the worker names. The model puts a renewed lease back into its heap later, and I charge that O(log n) step to the heartbeat. A finished task costs O(c log n) for its c children. A final failure visits every waiting descendant once, along with their edges. These bounds treat task IDs and payloads as short.
- **What it leaves out:** It has no tenants, no cancel call and no random factor in the wait, and it loses everything when the process ends.
- **How to use it:** In the room, write only `lease`, `succeed` and `expire`. Say which index each heap stands for.

**8. Scaling each part alone**

| Part | Signal | Action |
|---|---|---|
| Workers | Age of the oldest ready task in a queue | Add machines to that queue's group |
| Database | Row writes per primary | Move logical partitions to new primaries |
| Scheduler nodes | CPU, and time to answer a lease call | Add nodes, which take over some partitions |
| Payloads | Bytes per second | The object store grows by itself |

At 10 times the load, the same arithmetic gives about 64 primaries. The 512 partitions then sit 8 to a primary, and the record does not change. Before I bought that hardware, I would group several finishes into one commit and move the attempt log to a cheaper store.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| The task table is the queue | One truth, easy cancel and status | The database carries every handover | Very short tasks at a much higher rate suit a log or a message broker |
| Workers pull | Natural balance | A long-held call per idle worker | I would keep it |
| 30 s lease | Few false alarms | A dead worker costs up to 35 s | A queue for urgent short tasks can use 10 s |
| Priority as a time offset | No starvation, a fixed sort key | Very urgent tasks can wait behind old ones | A separate queue with reserved workers for emergencies |
| A workflow in one partition | Local transactions | A huge graph heats one partition | Follow-up 10 |
| At least once | No lost tasks | Handlers must tolerate repeats | Never, for general tasks |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A worker dies | Its tasks wait up to 35 s | Leases end, and other workers take over |
| A scheduler node dies | Its partitions pause for about 15 s | Another node takes them. Running tasks keep their leases in the database. |
| Two nodes believe they own a partition | Both offer the same task | The conditional update lets one of them win |
| A primary fails | Its partitions pause | A synchronous copy takes over, and no accepted task is lost |
| The network cuts off a zone | Workers there cannot renew | They stop their handlers, and the tasks run elsewhere |
| Another system is down | Many retries | The type is paused, and attempts are kept |
| Too many tasks arrive | The backlog grows | Limits per tenant at submit, with a clear error |

**The five metrics that the source names:**

- **Queue depth:** It shows how much work waits. It says little alone, because 10,000 tasks may be one second of work or one day.
- **Task age:** The age of the oldest ready task is my main alarm. I page someone when it passes 60 seconds in an urgent queue.
- **Retry rate:** A jump for one task type points to a bad release or a broken dependency.
- **Lease timeout rate:** A rise means dying workers, long pauses or a lease that is too short.
- **Worker use:** High use with growing age means that machines are missing. Low use with growing age means that tasks are stuck or wait for a limit.

I add two more. I count refused tokens, and I run a small test task through every queue each minute.

**Follow-ups:**

1. **The record:** The table above lists each field and its reason. The token and `blockers` are the two fields that people forget.
2. **One queue or many?** One queue fails on writes and on contention at its head. I split by kind of work and then by hash.
3. **Is the worker alive?** It renews a 30-second lease every 10 seconds. Silence ends the lease.
4. **Priority and fairness:** A fixed time offset gives priority without starvation. Turns and limits per tenant give fairness.
5. **Dependencies:** Edges are rows, each child counts its open parents, and the last parent makes it runnable.
6. **Delays, crashes and poison tasks:** An index by time, leases with tokens, and an attempt limit with isolation cover them.
7. **Metrics:** Age of the oldest ready task comes first. The other four explain it.
8. **Exactly once?** No, because silence after the effect looks like silence before it. At least one run plus a safe repeat gives the same visible result.
9. **Two parents finish together:** The row lock puts the two updates in order, and only the last one sees the count reach zero.
10. **A graph with a million tasks:** One partition on a primary of its own can do about 5,000 / 5.5 = 900 tasks per second, so the graph needs at least 18 minutes. To go faster, I spread the graph over partitions. A finished parent then writes a message in its own transaction, and a relay applies it to the child's partition. The `done` flag makes a repeated message harmless.
11. **Cancel:** A pending task changes to `canceled` at once. For a running task, the next heartbeat answer tells the worker to stop. The effect may already have happened, so cancel is a request and not an undo.
12. **Build or adopt?** For workflows with long waits and many steps, I would look at a durable workflow engine first. For simple queues, a managed queue is enough. I would build this only when dependencies, fairness and placement rules at this rate do not fit those products.

**What a strong answer shows at each level:**

The source names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate writes a sensible task record, uses leases with expiry, retries with a growing wait and explains why a task may run twice.
- **ICT4:** The candidate adds the token, the conditional updates, the indexes and the partition key, and shows by arithmetic why one queue is not enough. Dependencies are resolved by a count in the same transaction.
- **ICT5:** The candidate finds the submit race, the innocent neighbors of a poison task and the limit of one partition for a huge graph. Priority cannot starve anyone, and every choice has a condition under which it would change.

**Mistakes to avoid:**

- Do not promise exactly-once execution.
- Do not delete a task from the queue when a worker takes it.
- Do not use worker clocks to decide when a lease ends.
- Do not resolve dependencies by scanning all waiting tasks.
- Do not scale workers on queue depth alone.
