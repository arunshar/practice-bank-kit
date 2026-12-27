# s043: Solution

**Clarifying questions:**

- Is the timeout in seconds or milliseconds? I assume milliseconds.
- Does `submit` refuse when the count is already 1,000? I assume yes, because the total may never go above 1,000.
- What does cancelling a task mean? I assume that a waiting task is dropped and its `cancel()` hook is called once.
- What happens to a running task when the timeout passes? I assume that it is left alone and that `shutdown` returns.
- If a task raises, do later tasks with its key still run? I assume yes, and I report the error.
- Should `submit` block when the executor is full? The rules say no, because `submit` must return `false` in that case.

**Brute force:** Keep one list of waiting tasks in submission order, one set of busy keys and one lock. A free worker scans the list for the first task whose key is not busy. This is correct, but one scan costs $O(q)$ for $q$ waiting tasks, and removing from the middle of a list also costs $O(q)$. The scan happens under the lock, so a hot key with 990 waiting tasks slows down every other thread.

**Optimal approach:** The scan is slow because it keeps looking at tasks that cannot run. The fix is to schedule keys and leave the tasks inside their key.

- Each key that has work owns a FIFO queue of its waiting tasks.
- A second FIFO queue, `ready`, holds the keys that have a waiting task and no running task. A key appears there at most once.
- `submit` checks the shutdown flag and the bound, and then appends the task to its key's queue. If the key was idle, it also appends the key to `ready` and wakes one worker.
- Each of the 4 workers takes one key from `ready`, takes one task from that key, and runs the task outside the lock.
- When the task ends, the worker puts the key back on `ready` if the key has more tasks. Otherwise it deletes the key.

While a task runs, its key is not in `ready`, so no other worker can pick a second task with that key. This gives the order within a key without any lock per key.

One lock guards the flag, both counts, the queues and `ready`. The bound check and the append happen in the same locked block, so two submitters cannot both take the last place.

`shutdown` does its work in three steps:

1. Under the lock, it sets the flag, removes every waiting task, clears `ready`, and wakes the idle workers so that they exit.
2. Outside the lock, it calls `cancel()` on the removed tasks.
3. It waits on a condition until no task is running or the deadline passes. The deadline is fixed at the start of the call with a monotonic clock.

**Why it is optimal:**

- **Time:** `submit` must look at the task at least once, so constant time per call is the best possible order. The dictionary and the queues give expected amortized $O(1)$.
- **Shutdown:** It must call `cancel()` once for each of the $q$ waiting tasks, so $\Omega(q)$ work is required, and the code does $O(q)$.
- **Concurrency:** Suppose $k$ keys have unfinished tasks. The rules allow at most $\min(4, k)$ running tasks, because each key runs one task at a time. Whenever a worker is free and a ready key exists, the worker takes it. So once the workers have woken up, exactly $\min(4, k)$ tasks are running. The randomized test checks this number after every step.

This does not claim the shortest total finishing time. That would need task lengths, which the executor does not know.

**Complexity:** Let $q$ be the number of waiting tasks.

| Operation | Time | Notes |
| --- | --- | --- |
| `submit` | expected amortized $O(1)$ | It never waits for a task, only for the short lock. |
| Take a task and finish it | expected amortized $O(1)$ | This excludes the task itself. |
| `shutdown` | $O(q)$ plus the wait | It also wakes up to 4 idle workers. |
| Memory | $O(\text{capacity})$ | A key is deleted when it has no work left. |

If $b$ threads are blocked in `submit_wait` or `shutdown`, each finished task wakes all of them, which adds $O(b)$.

**Variants:**

1. **Wait for room:** `submit_wait` waits on the same condition that a finished task already signals. When it wakes up, it holds the lock again, so it can run the normal accept step at once. Shutdown must also signal this condition. Otherwise a blocked caller would sleep until its own timeout. A task that calls `submit_wait` on its own full executor holds a place while it waits, so the timeout is what ends a possible deadlock.

**Follow-ups:**

1. **Cancellation:** Cancelling a waiting task is simple, because it never starts. A running task needs its own help. I would pass a stop flag or token into `run`, set it when shutdown begins or when the deadline passes, and ask long tasks to check it. Java can interrupt a thread, but the task must still react to the interrupt. If a task must be killed by force, it has to run in a separate process. Here the workers are daemon threads, so a stuck task does not stop the Python program from exiting.
2. **Task errors:** The worker catches the error, reports it, and restores the key's state in a `finally` block. Later tasks with that key then run. If the state were not restored, the key would stay busy forever and `shutdown` would use its full timeout. Some systems need the other policy, where a failure stops the key, for example when each task builds on the one before. I would then mark the key as failed, cancel its waiting tasks and ask for an explicit reset.
3. **Invariants:** These hold whenever the lock is free:
   - `queued + running <= capacity` and `running <= max_running`.
   - Each key has at most one running task.
   - A key is in `ready` exactly when it has a waiting task and no running task, and it is there once.
   - A key is in the dictionary exactly when it has a waiting or running task.
   - After shutdown begins, `queued` is 0 and `ready` is empty.
4. **Testing:** I control tasks with gates (events), so a test decides when each task ends. One random test does one step at a time and compares the executor with a plain list of unfinished tasks. A race test runs many producers against a shutdown and checks that every accepted task either ran or was cancelled, but not both. Shutdown is tested when idle, with only waiting work, with mixed work, and with a task that outlives the timeout. For the case with only waiting work, the test holds the workers back before they take their first task.
5. **Hash to four workers:** Hashing a key to a fixed single-thread worker is short to write, and it keeps the order. The weakness is that two busy keys can land on the same worker while the other three sit idle. The rules say that different keys "may" run together, so this is legal, but one slow task then delays unrelated keys. I would mention it as the fallback if time runs out.
6. **Fairness:** A key goes to the back of `ready` after each task, so keys take turns. A hot key cannot hold a worker for its whole backlog. It can still fill all 1,000 places and make `submit` refuse others. A limit per key would fix that. Taking turns after every task costs one lock round trip per task. Running a small batch per turn costs less and is less fair.
7. **Lock contention:** The locked blocks are short, so one lock is a good first choice. If profiling shows contention, I would split the keys into shards with their own locks and keep the total count in an atomic counter or a semaphore. This needs work stealing between shards, and shutdown must then close every shard. In standard CPython, threads help tasks that wait for I/O. Tasks that only compute share one interpreter lock, so they need processes or a free-threaded build.
8. **Results:** I would return a future from a second method, because this `submit` must return a bool. The worker sets the result or the exception, and shutdown marks dropped futures as cancelled.
9. **Several machines:** I would use a partitioned log and choose the partition by key, so that each partition has one consumer at a time. A crash can deliver a task twice, so tasks need to be idempotent, or each write needs a sequence number per key. The bound becomes a limit per partition, because one exact global count would need coordination on every submit.

**Pitfalls:**

- Putting the key back on `ready` when its task starts breaks the order. It must go back only after the task ends.
- Checking the bound and adding the task in two separate locked blocks lets two threads take the last place.
- Counting only waiting tasks lets the total reach 1,004.
- Holding the lock during `run()` allows only one task at a time. It also deadlocks when a task calls `submit`, because the lock is not reentrant.
- Calling `cancel()` or the error handler under the lock has the same deadlock risk.
- Using `if` in place of `while` around a condition wait is wrong, because another worker may take the key first.
- Waking one waiter when a task ends is not enough. Two threads may be inside `shutdown`, and both must notice.
- Never deleting idle keys leaks memory when keys are user ids or request ids.
- Computing the deadline after the cancel step, or using the wall clock, makes the timeout drift.

**How to say it in the interview:**

1. "I have about 25 minutes, so I will first settle the timeout unit, the refusal at exactly 1,000, the meaning of cancel, and what an exception does to its key."
2. "My main idea is to schedule keys. A key is ready when it has waiting work and nothing running. Workers take a key, run one task, and put the key back afterwards."
3. "One lock covers the flag, the counts, the queue for each key and the ready queue. Here are the invariants." Write the first three on the board.
4. Write `submit` first, then the worker loop with `finally`, then `shutdown`. Say aloud which lines hold the lock.
5. Trace two keys through submit, finish, failure and requeue. Then trace shutdown with one running and two waiting tasks.
6. "The costs are constant per submit and per task, and linear in waiting tasks for shutdown. I would test with gates and a producer race. Next I would add a stop token for running tasks and a limit per key."
