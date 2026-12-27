# a078: solution

**Clarifying questions:**

1. Do I simulate time from a list of commands, or must a real thread run the tasks? I start with simulated time and offer the thread version later.
2. Which one wins when a cancel arrives exactly at the due time? I assume that the cancel wins.
3. What is the order of tasks with the same time? I assume submission order.
4. Can an id be used again after a cancel? The page says no. My live class allows it, because it is easy to support.
5. What should a cancel do for an unknown or finished task? I assume that it does nothing.
6. Does a task have a duration? I assume that it does not.

**Brute force:** Keep the pending tasks in a list. For each command, scan the list for due tasks and run the smallest one until none is left. With $n$ commands, each command and each executed task costs a scan of $O(n)$, so the total time is $O(n^2)$ and the space is $O(n)$. The tests use this version as the reference.

**Optimal approach:** The scheduler asks one question again and again: which pending task is due first? A min-heap ordered by `(run_at, submission number)` answers it. The submission number gives the tie rule, and it also stops Python from comparing ids.

Cancellation is the harder part, because a heap has no fast way to find an entry in the middle. The key insight is that a cancelled entry may stay in the heap as long as nobody runs it. A dictionary maps each pending id to its submission number. A cancel deletes the id from the dictionary, and the heap entry becomes dead. The scheduler throws a dead entry away when it reaches the top. This is called lazy deletion.

For each command at time $t$, the code does three steps:

1. It runs all live tasks with `run_at < t`.
2. It handles the schedule or cancel command.
3. It runs all live tasks with `run_at <= t`. Only tasks due exactly at $t$ can be left here.

After the last command, it runs everything that is left.

Here is a hand check on the source example. After two commands the heap holds `(3, 1, "B")` and `(5, 0, "A")`. The cancel at time 2 removes A from the dictionary. The final step pops B, which is live, and records `(3, "B")`. It then pops A, which is dead, and records nothing.

**Why it is correct:** Before each command at time $t$, every live task due before $t$ has run. The top live entry is the smallest pair `(run_at, submission number)` among the pending tasks, so the order is right. Step 2 comes between steps 1 and 3, so a cancel at time $t$ stops a task due at $t$ and cannot stop one due earlier.

**Why it is optimal:** Take any $n$ integers $x_0, \dots, x_{n-1}$ with $x_i \ge 0$. Schedule task $i$ at time $i$ with `run_at` equal to $n + x_i$. No task is due before the last command, so the output lists the tasks in sorted order of $x_i$. A scheduler that only compares times therefore sorts $n$ numbers, and comparison sorting needs $\Omega(n \log n)$ comparisons in the worst case. This argument covers comparison-based methods. Integer times allow other methods, such as radix sort offline or a timer wheel online.

**Complexity:** Let $n$ be the number of commands. Dictionary costs are expected, and I count one id as constant size.

| Operation | Time | Notes |
|---|---|---|
| `run_commands` | $O(n \log n)$ | Each task enters and leaves the heap at most once |
| `schedule` | $O(\log m)$ | $m$ is the number of stored records |
| `cancel` | $O(1)$ amortized | A rebuild is paid for by earlier cancels |
| `execute_due_tasks` | $O((k + d + 1) \log m)$ amortized | $k$ tasks run and $d$ dead entries are dropped |
| `run_commands_with_cooldown` | $O(n \log n)$ | See the third variant |

The space is $O(n)$ for `run_commands`. For the live class it is $O(p)$ with $p$ pending tasks, because the heap is rebuilt.

**Variants:**

1. **Live interface:** `TaskScheduler` holds the heap and the dictionary, and `run_commands` is a thin loop over it. The private method `_execute` has an `include_now` flag, which separates "due before $t$" from "due at $t$".
2. **Real background execution:** `BackgroundScheduler` has one worker thread and one condition variable. The worker looks at the first live task. It waits on the condition until that task is due, or without a limit when there is none. `schedule` notifies the condition, because the new task may be earlier than the one that the worker is waiting for. The worker checks everything again after each wake-up. It claims the task while it holds the lock and runs the action after it releases the lock. A cancel that returns `True` therefore means that the action never starts.
3. **Cooldown:** Each kind has its own heap of waiting tasks, ordered by `(run_at, submission number)`. The next start of a kind is $\max(\text{run\_at of its first task}, \text{last start} + \text{cooldown})$. A second heap, the agenda, holds the next start of each kind. When a kind's next start changes, the code pushes a new agenda entry and remembers it as the only valid one. Each schedule, each run and each discovered cancel causes at most one push, so the total time stays $O(n \log n)$. A simpler idea puts a blocked task back in one heap with a later time. That idea takes $O(n^2)$ time when $n$ tasks of one kind are due together, because each run pushes back all the others.

**Follow-ups:**

1. **Memory with many cancels:** A cancelled task that is due next year would stay in the heap until then. I rebuild the heap from the live entries when it holds more than $2p + 64$ entries for $p$ pending tasks. A rebuild costs $O(m)$ and removes more than $m/2$ dead entries. Each dead entry comes from one cancel and is removed once, so the cost is $O(1)$ amortized per cancel. An indexed heap is the alternative. It stores each task's position and deletes in $O(\log p)$ time right away, but it needs more code.
2. **Threads without a busy loop:** I use a condition variable with a timeout, as in the second variant. A monotonic clock matters here, because the wall clock can jump. `sleep` is a poor choice, because a new earlier task cannot wake it.
3. **Slow or failing tasks:** My version runs actions one at a time, so a slow action delays the others. In production, the timer thread should only hand due tasks to a worker pool. The pool needs a size limit and a rule for a full queue. My worker catches the exception of one action, records it and continues. Retries need a limit and a growing delay.
4. **Crashes:** I would write each schedule and cancel to durable storage before I confirm it. After a restart, the service reads the pending tasks and rebuilds the heap. The process can also crash between running a task and recording it. The service must then either run it again or risk losing it. Most systems run it again, which is at-least-once execution, and they ask for tasks that are safe to repeat.
5. **Many machines:** I would split the tasks by a hash of the id, so that a schedule and its cancel reach the same shard. Each shard keeps only the near future in memory and loads later tasks from an index on `run_at`. A worker claims a task with a conditional write and a lease. If a worker stalls past its lease, another worker may start the same task, so a task can run twice. An idempotency key makes the repeat harmless.
6. **Repeating tasks:** After a run, I schedule the next one at the old `run_at` plus the period. Using the finish time would let the schedule drift. A cancel must stop the whole series, so the series has one id. I would also ask whether missed runs should be skipped or caught up.
7. **All commands known in advance:** No heap is needed. A task is cancelled if a cancel for its id comes after its schedule command at a time that is at most `run_at`. I filter out those tasks and sort the rest by `(run_at, submission number)`. The time is still $O(n \log n)$. The heap is needed when tasks arrive as a stream.

**Pitfalls:**

- Running all tasks due at or before $t$ before the command breaks the tie rule, because a cancel at the due time then comes too late.
- A heap of `(run_at, task_id)` orders ties by id. The submission number has to come second.
- A set of cancelled ids is risky. A cancel for an unknown id would stay in the set and block a later task with that id.
- A plain set of active ids fails when ids can be reused. The old entry looks live again and runs at the old time. Comparing the submission number fixes this.
- A thread version that does not notify on `schedule` misses a new task that is earlier than the current one.
- Running an action while holding the lock blocks every other call. It can also deadlock when the action calls `schedule` and the lock is not reentrant.
- Remember to run the remaining tasks after the last command.

**How to say it in the interview:**

1. "Let me first fix the rules. I will simulate time, a cancel at the due time wins, and ties run in submission order. Is that fine?"
2. "I always need the earliest pending task, so I use a min-heap ordered by run time and then by submission number."
3. "A heap cannot delete from the middle quickly. I keep a dictionary of live tasks, and I skip dead entries when they reach the top."
4. "For a command at time t, I run what is due before t, handle the command, and then run what is due at t. That order gives the tie rule."
5. "Each task enters and leaves the heap once, so the time is $O(n \log n)$ and the space is $O(n)$. Let me trace your example and then a cancel at the due time."
6. "In a real service I would rebuild the heap when dead entries dominate, and I would use a condition variable to sleep until the next task. I can write that part if you want it."
