# o036: Dependency-aware tool-call scheduler for several agents with a global concurrency limit

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE. **Level:** not stated. **Round:** technical phone screen, 60 minutes. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** not stated. **Frequency label:** single report, described as a new question.

**Source:** a reported OpenAI interview (Aug 2026). The source holds two versions. The candidate described a live task with threads and futures. A question card on the same page states a discrete-time simulation, and nobody confirmed that the card matches the live task. The base problem below is the card, because it has exact rules. Variant 3 is the live task, so prepare both.

## Problem

A coding product runs `A` agents at the same time. Each agent launches several tool calls, such as writing code, running tests or running a linter. A tool call can need the results of other tool calls of the same agent. All agents share one global limit: at most `K` tool calls run at once.

Compute when each tool call starts, under these rules.

- **Time:** Time is discrete and begins at 0. A call that starts at time `s` with duration `D` uses one slot and ends at `s + D`.
- **Prerequisites:** A call may start only when all of its prerequisites have ended. Prerequisites never cross agents, and they contain no cycle.
- **Order inside one time:** First count every call that ends at this time and every call that this unlocks. Then start new calls.
- **No interruption:** A running call keeps its slot until it ends.
- **No idle slot:** When a slot is free and a call is ready, a call must start immediately.
- **Choice:** Among the ready calls, the smallest `(agent_id, tool_id)` starts first.

**Input text:** The first line is `A K`. Each agent, numbered from 0, then has a line with its number of calls `Ta`, followed by `Ta` lines `D M d1 ... dM`. These give the duration, the number of prerequisites and the prerequisite ids. Tool ids of one agent run from 0 to `Ta - 1` in input order.

**Output text:** Print one line `start_time agent_id tool_id` per call, ordered by start time and then by `(agent_id, tool_id)`. The last line is `makespan T`, where `T` is the time when all calls have ended.

Write two functions.

- `simulate(agents, limit)` returns `(starts, makespan)`. Here `agents[a][i]` is `(duration, prerequisite_ids)`, and `starts` is the ordered list of `(start_time, agent_id, tool_id)`.
- `solve(text)` reads the input text and returns the output text.

## Examples

**Example 1, from the source:**

```text
Input        Output
2 2          0 0 0
3            0 1 0
3 0          3 0 1
2 1 0        5 0 2
4 1 0        5 1 1
2            makespan 9
5 0
1 1 0
```

The remaining examples are mine.

**Example 2:** The same agents with `K = 1` start at `(0,0,0), (3,0,1), (5,0,2), (9,1,0), (14,1,1)`, and the makespan is 15. With `K = 3` the makespan is 7.

**Example 3:** `simulate([[(1, [1]), (2, [])], [(2, []), (1, [])]], 2)` returns `([(0,0,1), (0,1,0), (2,0,0), (2,1,1)], 3)`. Two calls end at time 2. The end of call (0, 1) unlocks call (0, 0), so both free slots are filled by (0, 0) and (1, 1).

**Example 4:** `simulate([], 1)` returns `([], 0)`.

## Constraints

These come from the source.

- $1 \le A \le 10^5$, and the total number of calls satisfies $1 \le N \le 2 \cdot 10^5$.
- The total number of prerequisite entries is $E \le 5 \cdot 10^5$.
- $1 \le K \le N$ and $1 \le D \le 10^9$.
- The target is $O((N + E) \log N)$ time and $O(N + E)$ extra space.

## Variants

The candidate reported three stages: one agent, several agents at once, and then the global limit. The function names are mine.

1. **One agent, no limit:** Write `earliest_starts(calls)`. It returns the start time of each tool id of one agent when any number of calls may run at once. For the first agent of Example 1 the result is `[0, 3, 3]`.
2. **Several agents, no limit that matters:** Call `simulate` with `K >= N`. Every call then starts at its earliest time. The base problem adds the limit.
3. **Threaded dispatcher (the reported live task):** The interview gave starter code with a dispatcher, plus tests and harness code. The candidate had to write the method that processes a request. The request holds a thread id and a task id. The method returns a `Future[str]` with a dummy response, and the work must use several threads. Each agent runs in its own thread. The starter code was not shown, so this is my interface:
   - `Dispatcher(plans, limit, handler=dummy_response)`, where `plans[thread_id][task_id]` lists the task ids that the call needs.
   - `process_request(Request(thread_id, task_id))` returns a `Future[str]` at once. The call runs after its prerequisites succeeded. At most `limit` handlers run at once over all agents.
   - `close()` refuses new requests and waits for the calls that can still run. The dispatcher also works in a `with` block.

```python
with Dispatcher({7: {0: [], 1: [0]}}, limit=2) as dispatcher:
    late = dispatcher.process_request(Request(7, 1))   # returns at once
    dispatcher.process_request(Request(7, 0))
    late.result()                                      # "thread 7 task 1 done"
```

## Follow-ups

**From the source:**

1. How would you get the same behavior in a real executor, with a thread pool, a semaphore, a condition variable or an async runtime?

**Raised by topics that the source discusses:**

2. What happens to the dependents when a tool call fails, and how do retries fit in?
3. How do you add cancellation and deadlines?
4. How do you keep one large agent from using all the slots, and how do you apply backpressure?

**Mine:**

5. Does this start rule give the smallest makespan?
6. How would you test the threaded version?

**Preparation note from the source:** The recruiter's prompt told Python users to know `Lock`, `RLock`, `Condition`, `Semaphore`, `Event` and `Barrier`, and also bitwise operations. It said that the standard library documentation is available during the interview.

## Assumptions

- **Ties:** A call that ends at time `t` frees its slot at `t`, and a call that it unlocks may start at `t`.
- **Zero duration:** It raises `ValueError`, because the source requires `D >= 1`.
- **Large limit:** `K > N` is accepted and works like `K = N`. A limit below 1 raises `ValueError`.
- **Empty input:** An agent may have no calls. With no calls at all, the makespan is 0. An empty text raises `ValueError`.
- **Repeated prerequisite:** It counts once.
- **Bad ids and cycles:** An id outside `0..Ta-1`, a negative id, a self dependency or a cycle raises `ValueError`.
- **Text format:** Any whitespace separates values, so line breaks are not checked. Only the ten ASCII digits are accepted. Missing or extra values raise `ValueError`. The output has no newline at the end.
- **How the dispatcher knows the prerequisites:** The reported request has only two ids, so the plan is given when the dispatcher is built.
- **Request order:** Requests can arrive in any order and from any thread. A call whose prerequisite was not requested yet waits for that request.
- **Repeated request:** It returns the same future, and the call runs once.
- **Dispatcher ties:** The smallest `(thread_id, task_id)` starts first among the calls that are already requested and ready. A call that arrives later cannot push out a running one.
- **Failure:** The source does not state a rule. In my version the future of a failed call holds its exception. All direct and indirect dependents get `PrerequisiteFailedError`, and other calls go on. There is no retry.
- **Cancellation:** A caller may cancel a future before its call starts. The dependents fail in the same way, but only when the cancelled call would have started. If it could never start, `close` cancels them too.
- **Close:** A call that waits for a prerequisite that nobody requested is cancelled at close. A request after close raises `RuntimeError`.
- **Dummy response:** The text is `"thread <thread_id> task <task_id> done"`. This wording is mine.
