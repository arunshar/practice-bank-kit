# u131: Build order for one target service, solution

**Clarifying questions:**

- In the pair `(a, b)`, which service comes first? The statement says that `b` is built before `a`.
- Should the result hold only what the target needs? Yes, together with the target itself.
- Is any valid order fine? Yes.
- Can the input contain a cycle? The base problem says no, and the follow-up says yes. I ask whether to raise an error or to return an empty result.
- Can a pair be listed twice, and can a service depend on itself? I accept the first, and I treat the second as a cycle.
- Will there be one target or many targets over the same graph? This decides whether I keep the grouped pairs.

**Brute force:** First collect the target and everything it needs by scanning all pairs again and again. Then scan the collected set again and again, and append every service whose needs are all in the list. Each useful scan adds at least one service. With $m$ pairs in the input and $V$ collected services, this takes $O(V(V + m))$ expected time with hash sets.

**Optimal approach:** Group the pairs by service, so that `needs[a]` lists every `b` that `a` depends on. Then run a depth-first search from the target along these lists, and write a service down when everything it needs is finished.

The search keeps two sets with different meanings:

- `active` holds the services on the current path. We have started them, and we are still working through their needs.
- `done` holds the finished services. They are already in the output.

The steps for one service are:

1. Mark it as active before looking at its needs.
2. Look at each need. If the need is active, the path has returned to itself, so there is a cycle. If it is done, skip it. Otherwise, explore it now.
3. When all needs are finished, move the service from active to done and append it to the output.

The search starts at the target and follows dependencies only, so it visits exactly the services that belong in the answer. Nothing has to be filtered out later. The code keeps its own stack of a service and an iterator over its needs, because a recursive version would hit Python's default limit of 1000 nested calls on a long chain.

This is the trace of example 1 with target 0.

| Step | Event | Active after | Output after |
|---|---|---|---|
| 1 | start 0 | 0 | empty |
| 2 | start 1 | 0, 1 | empty |
| 3 | start 3 | 0, 1, 3 | empty |
| 4 | finish 3 | 0, 1 | 3 |
| 5 | finish 1 | 0 | 3, 1 |
| 6 | start 2 | 0, 2 | 3, 1 |
| 7 | 3 is done, so skip it | 0, 2 | 3, 1 |
| 8 | finish 2 | 0 | 3, 1, 2 |
| 9 | finish 0 | empty | 3, 1, 2, 0 |

**Why it is optimal:** The order is correct because a service is appended only after each of its needs was finished. Let $m$ be the number of pairs in the input. Let $V$ be the number of services in the answer, and let $E$ be the number of pairs `(a, b)` whose `a` is in the answer.

- **Every pair must be read:** Take a target without dependencies, and let all $m$ pairs connect other services without a cycle. The answer is the target alone. If a correct method skips one pair, replace that pair by one that makes the target depend on another service. The method sees no difference, and its answer is now wrong. So one call costs $\Omega(m)$ in the worst case.
- **The answer must be written:** It holds $V$ services, which costs $\Omega(V)$.

One call takes $O(n + m)$ time. The $n$ part comes from making $n$ empty lists. A dictionary that holds only the services seen in pairs would lower the expected time to $O(m + V)$.

**Complexity:** The interviewer wants exact statements, so I give each part.

| Part | Time | Extra space |
|---|---|---|
| Group the pairs by service, once | $O(n + m)$ | $O(n + m)$ |
| One target with the depth-first search | $O(V + E)$ | $O(V)$ |
| One target with the second method | $O(V + E)$ | $O(V + E)$ |

The times for one target are expected times, because the code uses hash sets. Here $V$ and $E$ count only the part that the target can reach. They can be far smaller than $n$ and $m$. In the worst case the target needs everything, and then $V = n$ and $E = m$. The sets are made for each query and hold only visited services. An array of $n$ flags for each query would add $O(n)$.

**Variants:**

1. **Cycles:** In the depth-first search, a cycle exists exactly when a need is active. The path from that need to the current service, plus this last step, is the cycle, and `CycleError` reports it. In the other direction, suppose that the target can reach a cycle and the search ends without an error. Look at the first service of the cycle that finishes. It needs the next service of the cycle, which is not finished yet. But a service finishes only after all of its needs, so this is a contradiction. `build_order_or_empty` returns `[]` in the same situation. The source suggests an empty string, and for a result of type `list` the empty list is the matching choice.
2. **A second method:** `build_order_or_empty` uses Kahn's algorithm. It first collects the services that the target needs with a breadth-first search along `needs`. It then counts the unfinished needs of each collected service and puts those with a count of 0 in a queue. Each service that leaves the queue lowers the count of every service that depends on it. If the output is shorter than the collected set, a cycle blocks the rest. This method needs a second table, `users`, which points the other way.
3. **All services:** Run the same search from every service that is not done yet, and share `done` between the runs. The time is $O(n + m)$, and the space is $O(n + m)$ with the grouped pairs. Any cycle is an error here.
4. **Many targets:** `BuildPlanner` groups the pairs once in $O(n + m)$. Each query then costs $O(V + E)$ for its own target. The `done` set must be new for each query, because every answer has to be complete.
5. **Parallel builds:** A service can start one round after the latest of its needs, and in round 0 when it has none. I compute a valid order first, so the rounds of all needs are known when I reach a service. The number of rounds equals the number of services on the longest dependency chain that starts at the target. The services of one chain need one round each, so no plan is shorter. The time is $O(V + E)$ after the grouping.

**Follow-ups:**

1. **Cycle in the graph:** I notice it when the search meets a service that is still on the current path, or when Kahn's algorithm stops early. I prefer to raise an error that names the cycle, because the user must fix the input. If the interviewer wants a plain value, I return an empty list. A valid order is never empty, so the two cases cannot be confused. A cycle that the target does not reach is not an error for this target.
2. **Exact cost:** Grouping the pairs takes $O(n + m)$ time and space for $n$ services and $m$ pairs. The search takes $O(V + E)$ time, where $V$ counts the target and the services it needs, and $E$ counts the pairs that start at those services. Its extra space is $O(V)$ for the two sets, the stack and the output. Saying "$O(n)$" alone is wrong, because the number of pairs can be much larger than $n$.
3. **The part that matters:** Start at the target and follow the pairs from `a` to `b`, and record every service that you visit. Both breadth-first and depth-first search work. The source calls this a reverse search, because it thinks of edges that point from a dependency to the service that uses it. Walking along those edges instead would find the services that need the target, which is a different set.
4. **A very long chain:** The depth-first search uses its own stack, so the depth is limited only by memory. Kahn's algorithm has no deep path at all. The test runs a chain of 30,000 services through both methods.
5. **A changed service:** A change moves in the other direction, from a service to the ones that depend on it. I build the reversed lists, walk from the changed service to collect everything that is affected, and keep those services from a valid order of the whole graph. Removing items from a valid order keeps the rest valid. The time is $O(n + m)$. I describe this one and do not code it here.

**Pitfalls:**

- The direction is easy to reverse. The pair `(a, b)` means that `b` comes first. Say one example aloud before you write code.
- One `visited` set is not enough to detect cycles. In example 1, service 3 is met twice and there is no cycle.
- Appending a service when it is first seen gives a wrong order. It must be appended when its needs are finished.
- Sorting the whole graph and then filtering also works, but it costs $O(n + m)$ for each target.
- In Kahn's algorithm, count a repeated pair in both tables or in neither. Otherwise, a service can become ready too early.
- A negative label would index from the end of a Python list without an error, so check both ends of the range.
- For parallel builds, the shortest distance from the target gives wrong rounds. A direct need can also be needed by another need, and then it must be built earlier.

**How to say it in the interview:** The report says that interviewers press hard on the complexity, so prepare that sentence before you start.

1. "The pair `(a, b)` means that `b` is built first. I return only the target and what it needs, and any valid order is fine."
2. "I group the pairs by service, and then I search depth first from the target. A service goes into the output when all of its needs are finished."
3. "I keep two sets. Active means that the service is on my current path, and done means that it is finished. Meeting an active service proves a cycle."
4. "I use my own stack, because a long chain would exceed Python's recursion limit." Then write the code.
5. "Let me trace the diamond, where the shared service is skipped the second time, and then add one pair that closes a cycle."
6. "Grouping costs $O(n + m)$ once. The search costs $O(V + E)$, where $V$ is the number of services the target needs, plus the target, and $E$ is the number of pairs that start at them. The extra space for the search is $O(V)$."
7. "The other standard method counts unfinished needs and uses a queue. It has the same time, and its cycle check compares two lengths."
