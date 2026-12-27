# g108 solution: Minimum total toll when driving against one-way roads

**Clarifying questions:**

- Are junctions numbered from 0 or from 1?
- Can tolls be zero or negative?
- Can two roads join the same pair of junctions?
- Do I pay the toll every time I go against a road?
- Do you want only the cost, or also the trip?
- What are the limits on $n$, $m$ and $c$?

**Brute force:** Turn each road into two moves, one free and one that costs $c$. Then try to improve every distance using every move, and repeat that $n$ times. This is Bellman-Ford, and it takes $O(nm)$ time. With $n = m = 10^5$ that is about $10^{10}$ steps, which is too slow. Listing every simple path is slower still, because the number of paths can grow exponentially.

**Optimal approach:** The key insight is that this is an ordinary shortest path problem on a changed graph. A road `(u, v, c)` becomes an edge $u \to v$ of weight $0$ and an edge $v \to u$ of weight $c$. No weight is negative, so Dijkstra's algorithm applies.

1. Keep the best known cost for each junction, and start with cost 0 at $s$.
2. Take the cheapest waiting junction from a min-heap.
3. Skip it if a cheaper cost was already recorded for it.
4. Stop if it is $t$. Its cost is final.
5. Otherwise try both kinds of moves out of it, and push every junction whose cost improves.

If the heap empties first, return $-1$.

**Why it is optimal:** The method is correct because every weight is at least zero. When a junction leaves the heap with cost $d$, every other waiting entry costs at least $d$. A trip through one of them can only add to that, so $d$ cannot improve.

Any correct method has to read all $m$ roads in the worst case, so $\Omega(m)$ time is needed. The heap method is within a logarithmic factor of that. I do not claim that the logarithm is necessary, because faster shortest path algorithms exist in theory.

**Complexity:** The time is $O(n + m \log m)$ and the space is $O(n + m)$. The heap can hold up to $O(m)$ entries. When there are no parallel roads, $\log m$ is $O(\log n)$, so people often write $O((n + m) \log n)$.

**Variants:**

The first variant is reported separately, and that report expects 0-1 BFS and also accepts Dijkstra. The other two are practice additions.

- **Count the wrong-way moves:** Every weight is now 0 or 1. Use a deque: push a junction to the front after a free move and to the back after a paid move. This is called 0-1 BFS, and it takes $O(n + m)$ time.
- **Return the trip:** Record the previous junction each time a cost improves. Walk those records back from $t$ to $s$ and reverse the list.
- **Read the text format:** Read all the values, check that there are exactly $4 + 3m$ of them, and call the base function.

**Follow-ups:**

1. **Why not count roads with plain BFS?** BFS finds the trip with the fewest roads. A longer trip can be cheaper. In example 3, one road costs 9 and two roads cost 0.
2. **How large can the answer be?** A cheapest trip never needs to repeat a junction, so it uses at most $n - 1$ moves. The answer is at most $(n - 1) \cdot 10^9$, which is about $10^{14}$. That overflows a 32-bit integer, so C++ needs `long long` and Java needs `long`.
3. **What if a toll is negative?** Take a road `(u, v, c)` with $c < 0$. Driving it forward and then backward costs $0 + c < 0$, and you can repeat that forever. If the road is connected to $s$, ignoring directions, and $t$ is in the same part of the map, the total has no minimum. Otherwise no trip from $s$ to $t$ can use the road. If trips may not repeat a junction, this becomes a different problem, and I would ask which rule applies.
4. **One start and many targets?** Run the search once from $s$ without stopping early, and then answer each target in $O(1)$. For many starts and one target, search from the target with every move reversed.
5. **What if following a road also costs something?** Give the forward edge that cost in place of zero. The same algorithm works while all costs are zero or more.
6. **Can free loops shrink the map?** Yes. Junctions in one strongly connected component of the original roads reach each other for free. Merge each component into one node, using Tarjan's or Kosaraju's algorithm in $O(n + m)$ time. The answers stay the same. It helps most when there are many queries.

**Related practice:** The source links LeetCode 743 (Network Delay Time) and 1631 (Path With Minimum Effort) as similar problems.

**Pitfalls:**

- Adding only the reverse edge, or only the forward edge, gives a wrong graph.
- Plain BFS gives the wrong answer because the weights differ.
- Marking a junction as finished when it is first pushed is wrong. A cheaper trip can arrive later.
- Skipping the check for out-of-date heap entries repeats work and can make the search much slower.
- An "infinity" as small as $10^9$ is wrong here, because real totals can be far larger.
- A recursive search can exceed Python's recursion limit on a chain of $10^5$ junctions. This solution is iterative.
- A negative label would index from the end of a Python list, so the code rejects it.

**How to say it in the interview:**

1. "Each road gives me two moves: forward for free, and backward for $c$."
2. "So I need the cheapest path in a graph with non-negative weights, and that is Dijkstra."
3. "I will build an adjacency list with both edges, then run a min-heap from $s$ and stop when I pop $t$."
4. "The time is $O(n + m \log m)$ and the space is $O(n + m)$. I will use 64-bit totals in a typed language."
5. "I will check the example, then $s = t$, a target with no roads, zero tolls and parallel roads."
6. "If every toll were 1, I would switch to a deque and get linear time."
