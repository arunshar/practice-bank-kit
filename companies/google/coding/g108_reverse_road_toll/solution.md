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

The first variant is reported on its own page, which expects 0-1 BFS and also accepts Dijkstra. The other two are practice additions of mine.

- **Count the wrong-way moves:** Turn each edge $u \to v$ into two moves, $u \to v$ with weight 0 and $v \to u$ with weight 1. Then run 0-1 BFS. It is a BFS that uses a deque in place of the queue. When a move lowers the cost of a node, push that node to the front after a free move and to the back after a paid move. The time and the space are $O(n + m)$. See `min_wrong_way_moves`.

  **Why ordinary BFS is not enough:** Ordinary BFS finds the path with the fewest edges, and it does not look at which way each edge points. Take the edges $3 \to 0$, $0 \to 1$, $1 \to 2$ and $2 \to 3$, with start 0 and end 3. BFS returns the path 0, 3, which has one edge and goes the wrong way, so it costs 1. The path 0, 1, 2, 3 has three edges and costs 0. BFS on the forward edges alone also fails, because the source example has no path from 0 to 4 that uses only forward edges.

  **Deque invariant:** The costs in the deque never decrease from front to back, and the last cost is at most one more than the first. Suppose the front node has cost $d$. A free move gives cost $d$, which belongs at the front. A paid move gives cost $d + 1$, which belongs at the back. So both pushes keep the invariant, and nodes leave in order of cost. A node whose cost was lowered still has an old copy near the back. That copy does no harm, because no move out of the node improves anything when the copy leaves.

  **Comparison with Dijkstra:** The proof is the same. Both methods take the cheapest waiting node next, and since no weight is negative, its cost is final when it leaves. Dijkstra needs a heap to find that node among arbitrary weights, which gives $O(n + m \log m)$ time. With weights 0 and 1 the deque is already in order, so each push and pop is $O(1)$. A node's cost can be set to $d + 1$ and lowered at most once more, to $d$. So each node enters the deque at most twice, and the total time is $O(n + m)$. Dijkstra still gives the right answer here. It is the same as calling `min_total_toll` with every toll set to 1.
- **Return the trip:** Record the previous junction each time a cost improves. Walk those records back from $t$ to $s$ and reverse the list.
- **Read the text format:** Read all the values, check that there are exactly $4 + 3m$ of them, and call the base function.

**Follow-ups:**

1. **Why not count roads with plain BFS?** BFS finds the trip with the fewest roads. A longer trip can be cheaper. In example 3, one road costs 9 and two roads cost 0.
2. **How large can the answer be?** A cheapest trip never needs to repeat a junction, so it uses at most $n - 1$ moves. The answer is at most $(n - 1) \cdot 10^9$, which is about $10^{14}$. That overflows a 32-bit integer, so C++ needs `long long` and Java needs `long`.
3. **What if a toll is negative?** Take a road `(u, v, c)` with $c < 0$. Driving it forward and then backward costs $0 + c < 0$, and you can repeat that forever. If the road is connected to $s$, ignoring directions, and $t$ is in the same part of the map, the total has no minimum. Otherwise no trip from $s$ to $t$ can use the road. If trips may not repeat a junction, this becomes a different problem, and I would ask which rule applies.
4. **One start and many targets?** Run the search once from $s$ without stopping early, and then answer each target in $O(1)$. For many starts and one target, search from the target with every move reversed.
5. **What if following a road also costs something?** Give the forward edge that cost in place of zero. The same algorithm works while all costs are zero or more.
6. **Can free loops shrink the map?** Yes. Junctions in one strongly connected component of the original roads reach each other for free. Merge each component into one node, using Tarjan's or Kosaraju's algorithm in $O(n + m)$ time. The answers stay the same. It helps most when there are many queries.

**Related practice:** The page for the toll problem names two classic problems as similar, which are Network Delay Time and Path With Minimum Effort.

**Pitfalls:**

- Adding only the reverse edge, or only the forward edge, gives a wrong graph.
- Plain BFS gives the wrong answer because the weights differ.
- Marking a junction as finished when it is first pushed is wrong. A cheaper trip can arrive later.
- In variant 1, pushing every move to the back of the deque still gives the right answer in this code, because a node is scanned again whenever its cost drops. It can take quadratic time, though. On a test graph with 8,001 nodes it took 3.6 seconds in one run and 12 seconds in another, and the correct push order took about 0.01 seconds.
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
6. "If every toll were 1, I would switch to 0-1 BFS. Free moves go to the front of a deque and paid moves go to the back, so the time is linear."
7. "Ordinary BFS would be wrong there, because it counts roads and not wrong-way moves."
