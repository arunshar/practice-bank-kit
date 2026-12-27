# m059 solution: Run dependent tasks concurrently

The source gave only a title and a list of follow-up topics, so this page solves the standard form that `question.md` defines.

**Clarifying questions:**

- Do actions mostly wait for I/O, or do they use the CPU? This decides between threads and processes.
- Does an action need the results of its prerequisites?
- What happens after a failure: stop, skip the dependents, or retry?
- Is there a limit on concurrent actions?
- Is the full graph known at the start, or can tasks arrive while others run?
- Must a cycle be reported before anything runs?

**Brute force:** Scan all tasks and start each one whose prerequisites have succeeded. Repeat the scan after every completion. Each scan costs $O(V + E)$ for $V$ tasks and $E$ prerequisite entries, and there are $V$ completions, so the bookkeeping costs $O(V(V + E))$. The other simple answer runs one task at a time in topological order. Its bookkeeping is cheap, but its wall time is the sum of all durations.

**Optimal approach:** Store two facts for each task: the number of unfinished prerequisites, and the list of tasks that depend on it. The key insight is that one completion can affect only the direct dependents of the finished task. Lower their counts by one, and a task becomes ready exactly when its count reaches zero. No scan is needed.

1. Copy and check the input, and build both structures.
2. Do a dry run of the counts without calling any action. If some tasks never reach zero, there is a cycle. To find it, start at a stuck task and keep stepping to a stuck prerequisite until a task repeats. Each stuck task has a stuck prerequisite, so the walk must repeat.
3. Put the tasks with count zero into a ready heap.
4. One coordinating thread submits ready tasks while a worker is free. Then it waits on a completion queue.
5. A worker runs only the action and puts `(name, result, error)` on the queue. The coordinator stores the result, lowers the counts and submits again.
6. The run ends when no action is running and the coordinator has nothing more to submit.

Only the coordinator changes the graph state. The state therefore needs no lock, and the queue is the only shared structure.

**Why it is optimal:**

- **Bookkeeping:** Every prerequisite entry must be read, because one unread entry could be an unknown name, and the function must reject that. The same holds for every task name. This gives a lower bound of $\Omega(V + E)$. The solution meets it apart from the $\log V$ factor of the heap, which pays for the priority and tie rules. A plain FIFO queue removes the factor when the start order does not matter.
- **Wall time with enough workers:** Let $T_\infty$ be the largest total duration of a chain. No schedule can beat $T_\infty$, because a chain must run in sequence. With a free worker for every ready task, each task starts as soon as its last prerequisite ends, so the run takes exactly $T_\infty$, apart from overhead.
- **Wall time with $P$ workers:** Let $T_1$ be the sum of all durations. No schedule can beat $\max(T_1 / P, T_\infty)$. Our rule never leaves a worker idle while a task is ready. Start from the task that ends last, step back to its prerequisite that ended last, and repeat. This gives a chain of length $L \le T_\infty$. Whenever no task of this chain is running, the next one is ready and waiting, so all $P$ workers are busy with other work. That time is at most $(T_1 - L)/P$. The total is at most $L + (T_1 - L)/P \le T_1/P + (1 - 1/P)\,T_\infty$, which is at most $2 - 1/P$ times the optimum.
- **What is not claimed:** The exact minimum wall time for a fixed $P$ is an NP-hard scheduling problem in general. The code does not try to solve it.

**Complexity:** The bookkeeping takes $O(V \log V + E)$ time and $O(V + E)$ memory, plus the stored results. The program uses at most $\min(P, V)$ worker threads. All graph walks are loops, so a long chain does not reach Python's recursion limit.

**Variants:**

1. **Waves:** In topological order, the wave of a task is one more than the largest wave of its prerequisites. The number of waves equals the number of tasks on the longest chain, and no grouping can use fewer. This takes $O(V + E)$. Waves are easy to print, but they are a poor way to execute. A barrier after each wave makes every task wait for the slowest unrelated task in the wave before it.
2. **Failure isolation and retries:** The coordinator records the error and does not lower the counts of the dependents. Those tasks and their descendants never reach zero, so they are the ones left over at the end. No separate walk is needed to mark them. The retry loop runs inside the worker.
3. **Priorities:** `remaining_work` visits the tasks in reverse topological order and adds each duration to the largest value among its dependents. This takes $O(V + E)$. Use the values as priorities, so the task with the most work behind it starts first. In the small example with 2 workers, input order starts `a` and `b`, then `c`, then `d`, and it ends at time 6. Priority order starts `c` first and ends at time 5. This is a good heuristic, and it can still miss the optimum.

**Follow-ups:**

1. **Very large graph and data:** I would first keep large outputs out of the scheduler. Tasks write to shared storage and pass only a reference. When the graph no longer fits in one process, I would store tasks, edges and counts in a durable database, partitioned by run. A finished task updates its state and its dependents in a transaction, and newly ready tasks go to a queue that a pool of machines reads. Completion messages can arrive twice, so each edge is marked as satisfied once, and the count changes only on that first mark. A task with a million dependents is a hot spot, so I would process its fan-out in batches. For a graph that is only somewhat too large, integer ids and compact edge arrays reduce memory a lot.
2. **Concurrent execution and correctness:** One owner of the state and one completion queue make the argument simple. A task is submitted once, when its count reaches zero, and this happens after all prerequisite results are stored. The alternative lets workers update the counts under a lock. That also works, but the decrement and the test for zero must be one atomic step. Threads suit I/O. In standard CPython builds the global interpreter lock lets one thread run Python bytecode at a time, so heavy CPU work needs a process pool, and then actions and results must be picklable. With `asyncio` the same coordinator uses coroutines, and a semaphore limits them.
3. **Optimization strategies:** I would measure first and compare the wall time with $T_1 / P$ and $T_\infty$. If it is close to $T_1 / P$, more workers help. If it is close to $T_\infty$, more workers do not help, and I would split or speed up the tasks on the longest chain. Other steps are priority by remaining work, caching results by a hash of the inputs, joining tiny tasks to cut overhead, running a task near its data, and separate limits for each scarce resource. Results can be freed after the last dependent has used them, if the caller does not need them.
4. **Failure, hanging and double runs:** A retry helps with temporary errors. It should use a small limit, a growing delay and some random jitter. Actions must be idempotent, because a worker can finish the work and crash before it reports. A hung Python thread cannot be killed safely, so an action needs its own timeout, or it must run in a process that can be stopped. In a distributed version, a worker holds a lease and renews it, and another worker takes the task when the lease expires.
5. **Testing:** I would avoid tests that only measure time. A barrier that needs three running actions proves that three actions overlap. An event that a later task sets proves that a ready task does not wait for an unrelated slow one. A log of start and end events on random graphs checks every prerequisite. One worker makes the order deterministic, so it can test priorities and the failure rule.

**Pitfalls:**

- Actions that block on the futures of their prerequisites can fill a small pool with waiting tasks. If the prerequisites are still in the queue, the program deadlocks. Submit a task only when it is ready.
- Submitting every ready task to the pool at once breaks the priority rule, because the pool runs its own queue in arrival order.
- A worker that catches only `Exception` never reports `SystemExit`, and the coordinator then waits forever.
- Finding the cycle after some tasks have run leaves side effects behind. Check before the start.
- The string `"ab"` is iterable, so it can be read as two prerequisites `"a"` and `"b"`. The code rejects a plain string.
- Tasks downstream of a cycle are also stuck, but they are not part of it. Cut the walk at the first repeated task.
- A dependent that receives the shared result dictionary could change it. Each action gets its own copy of the dictionary, although the values are shared.

**How to say it in the interview:**

1. "I will confirm the interface, the failure rule, and whether the actions are I/O or CPU work."
2. "This is a dependency graph. Running one task at a time in a valid order is the baseline, and it wastes time on independent tasks."
3. "I keep a count of unfinished prerequisites per task. When a task ends, I update only its dependents, and a count of zero means ready."
4. "I do a dry run of the counts first, so a cycle is reported before any side effect."
5. "One coordinator owns all state, and workers only run actions and report through a queue. That removes the need for locks on the graph."
6. "The bookkeeping is near linear. The wall time is within a factor of two of the optimum, and I can use the remaining chain length as a priority to improve it. Then I would talk about failures and scaling out."
