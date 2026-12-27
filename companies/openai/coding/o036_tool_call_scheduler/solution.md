# o036 solution: Dependency-aware tool-call scheduler for several agents with a global concurrency limit

**Clarifying questions:**

- Is this a simulation with known durations, or must the code run real work on threads?
- When a call ends at time `t`, may a call that it unlocks start at `t`?
- Which ready call goes first when slots are scarce?
- Can prerequisites cross agents? Can the input contain a cycle?
- In the threaded version, how do I learn the prerequisites, and can a request arrive before its prerequisite?
- What should happen to dependents after a failure?

**Brute force:** Move the clock one unit at a time. At each step, scan all calls, find the ones that have ended, and start the smallest ready ones. With makespan $T$ this costs $O(T (N + E))$ plus sorting. Durations reach $10^9$, so $T$ can be about $10^{14}$. The tests use this method as the judge on small inputs.

**Optimal approach:** Nothing changes between two completions, so the clock can jump from one completion time to the next. Three structures are enough.

1. Store for each call the number of unfinished prerequisites and the list of calls that depend on it.
2. Keep the ready calls in a min-heap ordered by `(agent_id, tool_id)`. I number the calls agent by agent, so one integer gives the same order.
3. Keep the running calls in a min-heap ordered by end time.
4. While a slot is free and a call is ready, pop the smallest ready call, record its start, and push its end time.
5. Jump to the smallest end time. Pop **every** call that ends then, and lower the counts of its dependents. A count of zero makes a call ready.
6. Repeat until both heaps are empty. If some calls never started, the input has a cycle.

**Why it is correct:** A call becomes ready exactly when its last prerequisite ends, so no call starts too early. Step 4 runs after all completions at the current time, which is the required order. It stops only when no slot is free or no call is ready, so no slot is idle by mistake. Durations are at least 1, so nothing that starts at time $t$ ends at $t$. There is one start phase per time, and it pops ids in ascending order. The output is therefore already sorted.

**Check of Example 1:** Calls (0,0) and (1,0) start at 0. At time 3, (0,0) ends and unlocks (0,1) and (0,2), but only one slot is free, so (0,1) starts. At time 5, (0,1) and (1,0) both end, and this unlocks (1,1). Then (0,2) and (1,1) start, and the last end is at 9.

**Why it is optimal:** Every prerequisite entry must be read, because each one can change the answer. This gives $\Omega(N + E)$. The $N \log N$ part is also needed when durations are only compared and added. Take $m$ agents with two calls each, where call 0 has duration $x_a$ and call 1 needs call 0. With $K = N$, the output lists the second calls in ascending order of $x_a$. That sorts $m$ arbitrary numbers, and comparison sorting needs $\Omega(m \log m)$ steps.

**Complexity:** Each call enters and leaves each heap once, and each prerequisite entry is handled once at constant cost. The time is $O(N \log N + E)$, which is within the target. The space is $O(N + E)$. A run with $N = 2 \cdot 10^5$ and about $5 \cdot 10^5$ entries took under 1 second in a local run. All walks are loops, so a long chain does not reach the recursion limit.

**Variants:**

1. **One agent, no limit:** Visit the calls in topological order. The start time is the largest end time among the prerequisites. No heap is needed, and the cost is $O(N + E)$.
2. **Several agents, no limit that matters:** The agents are independent, so each one could use Variant 1. `simulate` with $K \ge N$ gives the same start times, already merged and sorted.
3. **Threaded dispatcher:** The same counts and ready heap now live behind one lock.
   - `process_request` creates a `Future`, stores it, and returns it. If the call is already unblocked, it goes into the ready heap.
   - `_start_ready` moves calls from the heap to a `ThreadPoolExecutor`, but only while fewer than `limit` calls are running. A blocked call therefore never holds a thread.
   - When a handler ends, its thread sets the future, takes the lock, lowers the counts of the dependents, frees the slot and calls `_start_ready` again.
   - Handlers and future callbacks run without the lock. A callback can safely send the next request.
   - `close` uses a `Condition` to wait until nothing is running. Every end refills the slots before the check, so "nothing running" means that nothing can still run.

**Follow-ups:**

1. **Real executor:** The scheduler keeps the counts and the ready heap, and it dispatches only when one of $K$ permits is free. The tools differ in how they hold the permits.
   - **Thread pool:** Use $K$ workers, and submit a call only when a worker is free. The pool queue is first in, first out, so submitting early would break the id order.
   - **Semaphore:** The coordinator acquires a permit first and then picks the smallest ready call. The worker releases the permit at the end. Acquiring the permit inside a blocked worker wastes threads.
   - **Condition variable:** $K$ worker threads wait until the ready heap is not empty. A completion pushes the unlocked calls and notifies the workers. The wait must sit in a loop that checks the state again.
   - **Async runtime:** A waiting coroutine is cheap, so each call can simply await its prerequisites and then take a permit. This is right for tool calls that mostly wait on the network. I ran this short version, and it kept the limit. Its semaphore serves waiters in arrival order, so it does not keep the id order. Its plans must be checked for cycles first, or it waits forever.

```python
async def run_agents(plans, limit, call_tool):
    slots = asyncio.Semaphore(limit)
    tasks = {}

    async def run_one(agent, tool):
        # Await the prerequisites first, and take a slot only after that.
        await asyncio.gather(*(tasks[agent, p] for p in plans[agent][tool]))
        async with slots:
            return await call_tool(agent, tool)

    for agent, plan in plans.items():
        for tool in plan:
            tasks[agent, tool] = asyncio.create_task(run_one(agent, tool))
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    return dict(zip(tasks, results))
```

   Real durations are not known in advance and events can arrive in any order. The rules stay the same, but the exact schedule can differ between runs.

2. **Failure and retries:** I fail all direct and indirect dependents with an error that names the failed call, and I let the other calls go on. A retry helps with temporary errors. It happens before the call is declared failed, with a small limit, a growing delay and some random jitter. The call should give up its slot during the delay. A tool call such as a file write must be idempotent, for example through a key per `(agent, task, step)`, because it can finish and still look failed. If the scheduler must survive a crash, it stores each state change before it unlocks dependents.
3. **Cancellation and deadlines:** Cancelling an agent marks its waiting calls as cancelled and sends a stop signal to the running ones. A Python thread cannot be stopped safely from outside, so the handler must check an `Event`, or the tool must run in a subprocess that can be killed. A deadline belongs to the agent, and each call gets the time that is left. The slot is freed only when the work has really stopped, or the global limit is broken.
4. **Fairness and backpressure:** The smallest-id rule can starve agents with large ids while small ones keep sending work. I would give each agent its own ready heap and serve the agents in turn, or by weight. A cap per agent also works, but it can leave slots idle, so I would let agents borrow unused slots. For backpressure, I would bound the number of accepted and unfinished calls per agent, and reject or delay new requests above it.
5. **Smallest makespan:** The rule does not promise it. In Example 1, starting (0,2) at time 3 before (0,1) ends everything at 8, while the required order ends at 9. The total work is 15 on 2 slots, so 8 is the minimum. More slots can even hurt: the tests hold a known case that ends at 12 with 3 slots and at 15 with 4. Finding the minimum is NP-hard in general. Any rule without idle slots stays within a factor of $2 - 1/K$ of it, and a common heuristic starts the call with the longest remaining chain first.
6. **Testing the threaded version:** I avoid tests that only measure time. A `Barrier` of three proves that three calls overlap. A gate `Event` holds the only slot while other requests queue up, and this makes the start order exact. A random test lets each agent thread send its requests in random order, and the handler checks the prerequisites and the peak count.

**Pitfalls:**

- Starting new calls after the first completion at a time gives wrong ties. Take all completions at that time first.
- A worker that blocks on `future.result()` of a prerequisite can deadlock. With one slot, a dependent that runs first waits forever for a call that cannot start.
- A negative id such as `-1` silently points at the last call in a Python list.
- Sorting ids as text puts 10 before 2.
- Setting a future while the lock is held runs user callbacks under the lock. A callback that sends a request then deadlocks with a plain `Lock`.
- Unlocking dependents before the result is set lets a dependent start while its prerequisite still looks unfinished.
- Catching only `Exception` in the worker loses `SystemExit`, and the caller then waits forever.

**How to say it in the interview:**

1. "I will first confirm whether you want a simulation or real threads, and what the tie and failure rules are."
2. "Each agent is a dependency graph. I keep a count of unfinished prerequisites per call, and a count of zero means ready."
3. "One heap holds ready calls by agent and tool id, and one holds running calls by end time. The clock jumps to the next completion."
4. "At each time I process all completions, then I fill the free slots. That is $O(N \log N + E)$."
5. "For the dispatcher, the same state sits behind one lock. `process_request` returns a future at once, and a call takes a slot only when it can run."
6. "Then I would test overlap with a barrier and order with a gate, and I would talk about failures, cancellation and fairness."
