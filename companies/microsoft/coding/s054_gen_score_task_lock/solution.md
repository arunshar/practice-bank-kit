# s054 solution: Task lock that orders gen and score tasks by id

**Clarifying questions:**

- What is the interface of `TaskLock`? The source did not show it, so this answer uses `acquire` and `release` with a kind and an id.
- What happens to a score when its gen fails? This answer fails the score fast, so no thread waits forever.
- Can one id have several scores, and may they overlap? This answer allows both.
- Is the full task list known at the start, or do tasks arrive over time? Part 2 assumes a known list, and the variant handles arrivals.
- What do the tasks spend their time on? Network calls suit threads, and pure Python computation does not.

**Brute force:** Run all the gens in parallel, wait for the whole group, and then run all the scores. The code is short and correct, and the coordination work is $O(n)$ for $n$ tasks. The cost is idle time. One slow gen holds back every score, including scores whose own gens ended long ago. Another simple version polls a set of finished ids in a loop, and it wastes CPU time while it waits.

**Optimal approach:** The solution has two parts.

1. **The lock:** One mutex guards a dictionary from id to state. The state says whether the gen is new, running, done or broken. Each id also has its own `Condition`, built on the shared mutex. A score calls `wait_for` until its gen is done or broken. `release("gen", id)` changes the state and calls `notify_all` on the condition of that id only. The mutex is held for a few dictionary steps and never while an action runs.
2. **The pool:** A correct lock can still sit inside a pool that deadlocks. Suppose that there are two workers and the queue starts with two scores. Both workers block, and no thread is left to run the gens. `run_pool` puts all gens before all scores in the queue. When a worker takes a score, every gen has already been taken by some worker. Gens never wait, so each one ends, and then every waiting score wakes.

The key insight is that the order rule and the thread supply are two separate problems. The lock solves the first one, and the queue order solves the second one.

**Why it is optimal:** Every task has to be started and recorded, so any scheduler does $\Omega(n)$ work. The lock and `TaskPool` do $O(1)$ expected work per task plus one wake-up per waiting score, so their coordination is $O(n)$ in total. `run_pool` also sorts its queue once, and the Complexity section covers that cost.

The finishing time depends on the schedule. `run_pool` keeps the lock simple, but a worker can sleep on a score while another score could run. `TaskPool` removes that loss, because a worker is idle only when no accepted task may start. For a batch that is submitted at time 0, let $T_1$ be the sum of all task times, $T_\infty$ the longest gen plus score pair, and $W$ the worker count. Whenever a worker is idle, every unfinished chain has a running task, so the longest remaining chain shrinks. This gives a finishing time of at most $T_1/W + (1 - 1/W)\,T_\infty$. No schedule can beat $\max(T_1/W, T_\infty)$, so `TaskPool` is within a factor of $2 - 1/W$ of the best schedule. The bound ignores the coordination time and assumes that task times do not depend on the order.

**Complexity:**

- `acquire` and `release` take $O(1)$ expected time without the waiting. A gen release wakes $k$ waiting scores in $O(k)$ time.
- `TaskPool` does $O(n)$ expected coordination work. `run_pool` also sorts the queue by a two-value key. A general sort costs $O(n \log n)$ in the worst case, so that is the safe bound for `run_pool` as written. Two list passes would build the same order in $O(n)$.
- The space is $O(n)$ for results and states, plus one stack per thread.

**Variants:**

1. **Tasks that arrive over time:** Gens cannot be sorted to the front when they have not arrived yet. `TaskPool` therefore never gives a blocked score to a worker. It keeps a ready queue, plus a dictionary from id to parked scores. When a gen succeeds, its parked scores move to the ready queue. When a gen fails, they are marked as skipped. `close` first skips the scores whose gen never arrived. Workers exit once the pool is closed and every accepted task has a result.

**Follow-ups:**

1. **First-in, first-out queue with a blocking lock:** The pool deadlocks when scores occupy all $W$ workers while a needed gen is still in the queue. More threads only move the limit. The two fixes are gens first for a known list, and parked scores for arrivals.
2. **Other locks:** One global lock held during each action makes the pool serial. One mutex per id gives exclusion, and exclusion is not order. A score could take the mutex before its gen does. A mutex per id also stops two scores of one id from overlapping. A `threading.Event` per id is a good short answer in an interview. It needs a separate failure flag that is written before `set()` is called.
3. **The GIL:** In the standard CPython build, one thread runs Python bytecode at a time. Threads still help when an action waits for a network call or runs native code that releases the GIL. For scoring in pure Python, I would send the scores to a process pool. The free-threaded build changes this, and the code here stays correct because it guards its shared state with a mutex.
4. **Retries:** I would retry inside the gen task, before `release` is called. The scores then see only the final outcome. I would limit the number of attempts, wait longer after each one, and make the action safe to repeat. A retry after `release(ok=False)` would need a new attempt number, because some scores have already given up.
5. **State growth:** The lock cannot tell by itself when the last score for an id has come. The caller can state the number of scores when the gen starts, and the lock deletes the state when the count reaches zero. An explicit `forget(id)` call also works. A time limit is weaker, because a late score would then wait for a gen that already ended.
6. **General dependencies:** Each task gets a counter of unfinished parents and a list of children. A finished task lowers the counter of each child, and a child at zero enters the ready queue. This is a parallel topological sort with $O(V + E)$ work. Cycles have to be rejected, because their counters never reach zero.
7. **Different machines:** In-memory conditions no longer work. I would store the gen output and its status in a durable table, and enqueue the score messages in the same transaction or through an outbox table. Queues often deliver a message more than once, so scoring needs an idempotency key. Workers need leases, so that a crashed gen is retried.
8. **Testing:** I force the interleavings with events and barriers, and I avoid long sleeps. I run every blocking call under a deadline, so a deadlock becomes a failed test. A seeded random test then compares the statuses with a serial model and checks in a log that each gen ended before its scores started.

**Pitfalls:**

- Blocking workers on scores that come before their gens is the main trap. Test with one worker and with the scores first.
- A gen that raises has to release the lock with `ok=False`. Otherwise its scores wait forever.
- `wait` has to sit behind a check of the state, because the gen may have ended before the score arrives. `wait_for` does this check.
- `notify` wakes only one score. Several scores of one id need `notify_all`.
- An action must run outside the mutex, or the pool becomes serial.
- Catching only `Exception` lets `SystemExit` end a worker thread without a release.

**How to say it in the interview:**

1. "I will first confirm the interface, what happens when a gen fails, and whether tasks arrive over time."
2. "The rule is one edge per id, so I keep a small state per id under one mutex, and each id gets its own condition."
3. "A score waits until its gen is done or broken. A gen release sets the state and wakes only the scores of that id."
4. "Now I check the pool. If scores fill all the workers, nobody can run the gens, so for a known list I queue the gens first."
5. "For arrivals I park a blocked score by id and move it to the ready queue when its gen ends, so no worker sits on a blocked task."
6. "I test with one worker and scores first, then a failing gen, then a random run against a serial model."
