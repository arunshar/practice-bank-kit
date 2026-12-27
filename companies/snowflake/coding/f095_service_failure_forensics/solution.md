# f095 solution: Trace a service outage from logs and call dependencies

**Clarifying questions:**

- Do the error lines form one unbroken block at the end of the log?
- Does `calls[a]` list what `a` calls? Then a failure travels from a callee to its callers.
- Does the result include the service that crashed first?
- Can the call graph have cycles? This decides how Part 3 works.
- If two chains are equally long, is any one of them acceptable?
- How do I learn the failing service from the log? The source leaves this as a separate input.

**Brute force:**

- **Part 1:** Scan the log from the start until a line begins with `[Error]`. This takes $O(n)$ line reads.
- **Part 2:** Start with the crashed service. Scan all of `calls` again and again, and add each caller of a failed service, until a pass adds nothing. This takes up to $O(V \cdot (V + E))$ time.
- **Part 3:** Try every chain with no repeated service and keep the longest. The number of chains can grow exponentially with $V$.

**Optimal approach:**

- **Part 1:** The test "does this line start with `[Error]`" is false for a prefix and true for the rest. Binary search finds the point where it changes. I keep the answer in the range `[low, high]`, where `high` can be $n$. The value $n$ means that no error exists.
- **Part 2:** Reverse the edges, so that each callee lists its callers. A breadth-first search from the crashed service then reaches exactly the failed services. The set of failed services also stops the search from looping on a cycle.
- **Part 3:** The longest chain from a service is that service followed by the longest chain from one of its callers. When the reachable graph has no cycle, each service needs to be solved only once. I store two things per service, its best chain length and the next service on that chain. I build the list once at the end.

The Part 3 code uses its own stack, because a chain of $10^5$ services would pass Python's recursion limit. A caller that is still on the current path means there is a cycle. For ties, each service picks the smallest name among the callers with the greatest length. All those chains have the same length, so this gives the smallest list.

**Why it is optimal:**

- **Part 1:** There are $n + 1$ possible answers. One read shows one of three tags, so $k$ reads can separate at most $3^k$ cases. Any method therefore needs at least $\log_3(n + 1)$ reads in the worst case, which is $\Omega(\log n)$.
- **Parts 2 and 3:** The input is a raw call record. In the worst case, many services call only services that never fail. If a method skips one such entry, we can change it to the end of the longest chain. That change adds a failed service and lengthens the chain. A method must therefore read the whole record in the worst case, so $O(V + E)$ matches the input size.

**Complexity:**

Here $V$ counts services and $E$ counts calls. I treat one name comparison as constant time.

| Part | Time | Extra space |
| --- | --- | --- |
| 1 | $O(\log n)$ | $O(1)$ |
| 2 | $O(V + E)$ | $O(V + E)$ |
| 3 | $O(V + E)$ | $O(V + E)$ |

**Notes on the source:** The page tags are graph, dfs, troubleshooting, distributed-systems and medium.

**Variants:**

- **Loops in the dependencies:** Group the services into strongly connected components. A component is a set of services that can all reach each other. The graph of components has no cycle, so the Part 3 rule works on it. Tarjan's algorithm also outputs each component after all the components it can reach, so one pass in output order is enough. The cost is $O(V + E)$ for the search, plus the cost of sorting the names inside each group.
- **Count services instead of groups:** Give each group a weight equal to its size and maximize the total weight. This total is not the length of a real chain, because a chain with no repeats may not be able to visit every member of a group.
- **A deep chain is enough:** Walk from the start and keep taking any caller that is not yet in the chain. Stop when there is none. The cost is $O(V + E)$, and the result can be much shorter than the longest chain. The source mentions a plain depth-first search without memoization for this case. Such a search that tries every chain can take exponential time, so I use the single walk.

**Follow-ups:**

1. **Find every failed service:** I reverse the edges and search from the crashed service. I mark a service when I add it to the queue, so no service enters twice.
2. **Longest chain:** I first ask whether the graph is acyclic. If it is, each service stores its best length and next service. If it is not, I report the cycle or switch to groups.
3. **Cycles:** A longest chain with no repeated service is NP-hard on a general directed graph, because it would solve the Hamiltonian path problem. Grouping into components changes the question to a chain of groups, which is solvable in linear time. I would say clearly that this is a different question.
4. **The guaranteed `[Warn]` line:** Correctness does not need it, because the first rule already splits the log into two blocks. It allows a small early exit. When a probe shows `[Warn]` and the next line is an error, the next line is the answer. The worst case stays logarithmic.
5. **Storing whole chains:** Each call edge would copy a list of up to $V$ names, so the time becomes $O(V \cdot E)$. The stored lists can take $O(V^2)$ space. Storing the length and the next service avoids both costs.

**Pitfalls:**

- Searching the forward graph gives the dependencies of the crashed service, which is the wrong direction.
- Testing `"[Error]" in line` counts an `[Info]` line that quotes the tag.
- Returning $n$ instead of -1 when the log has no error is an easy slip.
- A plain visited set cannot detect a cycle. A shared caller that is already finished looks visited but is not a cycle.
- A recursive depth-first search fails on a long chain in Python.
- A service that appears only as a callee has no key in `calls`, so use `get` with an empty default.

**How to say it in the interview:**

1. "The log is a block without errors followed by a block of errors, so I binary search for the boundary."
2. "A failure moves from a callee to its callers, so I reverse the edges first."
3. "A breadth-first search from the crashed service gives every failed service in linear time."
4. "For the longest chain I need to know whether there are cycles. May I assume there are none, and raise an error otherwise?"
5. "Each service stores its best length and the next service, and I rebuild the chain once."
6. "With cycles, I would collapse each strongly connected component and take the longest chain of components."
