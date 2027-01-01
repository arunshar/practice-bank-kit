# g037 solution: Grid delivery round trip

**Clarifying questions:**

- Can the courier pass through `S` and `D` cells many times? I assume yes.
- Should the answer be 0 when the grid has no `D` cells? I assume yes.
- Is -1 correct when any single `D` is unreachable? I assume yes.
- Do all moves cost 1, and are diagonal moves allowed? I assume unit cost and four directions.
- Do you want only the cost, or also the route? I return the cost first and add the route as an extension.

**Brute force:**

Run BFS over the state (cell, set of visited deliveries). The state space has $R \cdot C \cdot 2^k$ states with $k \le 9$, which is $10^4 \cdot 512 \approx 5 \cdot 10^6$ states. Each state has four neighbors, so time and space are $O(R C 2^k)$. This is correct and fits the limits, but it is slow in Python and it wastes memory on cells that only connect points of interest. A second brute force tries all $k!$ delivery orders over a precomputed distance matrix. That costs $O(k! \cdot k)$, which is about 3.3 million steps for $k = 9$.

**Optimal approach:**

The key insight is that the courier's walk between two consecutive stops is always a shortest path. So the grid matters only through the distances between the $k + 1$ points of interest (`S` plus every `D`).

1. Run one BFS from `S` and one from each `D`. Read off the $(k+1) \times (k+1)$ distance matrix. An unreachable pair gets infinity.
2. Solve the small traveling salesperson problem with Held-Karp bitmask DP. Let $dp[mask][j]$ be the shortest walk that leaves `S`, covers exactly the deliveries in $mask$ and stands on delivery $j$. Start with $dp[\{j\}][j] = d(S, j)$. Extend with $dp[mask \cup \{n\}][n] = \min(dp[mask][j] + d(j, n))$.
3. Close the tour: the answer is $\min_j dp[full][j] + d(j, S)$. If that value is infinity, return -1.

**Why it is optimal:**

Any optimal walk visits the deliveries in some first-visit order. Replacing each leg between consecutive first visits with a shortest path never increases the cost. So some optimal walk is a concatenation of shortest legs in some order, and Held-Karp checks every order implicitly. For the distance step, every cell must be scanned at least once in the worst case to know whether a wall blocks a delivery, so $\Omega(R C)$ is a lower bound, and the BFS phase costs only a factor $k + 1$ more. The general problem is NP-hard, so an exponential term in $k$ is expected, and Held-Karp's $O(2^k k^2)$ is the best known exact bound for general metric TSP.

**Complexity:**

- Time: $O((k + 1) R C + 2^k k^2)$. For the limits that is about $10^5 + 4 \cdot 10^4$ basic steps.
- Space: $O(R C + 2^k k)$ for one BFS array plus the DP table.

**Variants:**

- **One-way route:** Skip the closing leg and take $\min_j dp[full][j]$. Nothing else changes.
- **Report the route:** Store a parent pointer for each $(mask, j)$ state. Walk back from the best final state to recover the order. The cost and memory stay the same up to a constant.
- **Weighted cells:** Replace each BFS with Dijkstra. The distance phase becomes $O((k+1) R C \log(R C))$, and the DP is unchanged. Entry costs make $d(i, j)$ differ from $d(j, i)$, so the matrix must stay directed.
- **Very large grid:** Keep the same DP, but compute only the $\binom{k+1}{2}$ pairwise distances with A* and the Manhattan heuristic. See the follow-up below.

**Follow-ups:**

1. **Exact ordering for fewer than 10 points:** Held-Karp uses a table of $2^9 \cdot 9 = 4608$ entries and makes $9 \cdot 8 \cdot 2^7 = 9216$ transitions. Backtracking over permutations with pruning (stop when the partial cost already reaches the best tour) also works for $k \le 9$, but Held-Karp has a guaranteed bound and is easy to code.
2. **Shrinking the search on large grids:** Only distances between points of interest matter. Use A* with the Manhattan heuristic for each pair, because Manhattan distance never overestimates a four-direction unit-cost path, so A* stays exact. Bidirectional BFS also cuts the explored area from about $d^2$ to about $2 (d/2)^2$ on open grids. For many queries on a static map, precompute with jump point search, which skips straight runs of open cells, or with a coarse cluster abstraction such as HPA*. One BFS per point is still best when points are far apart and the grid is mostly open, because each A* would explore a large region anyway.
3. **More deliveries:** At $k = 20$, Held-Karp needs $2^{20} \cdot 20 \approx 2 \cdot 10^7$ states, which is fine in C++ and slow in Python. At $k = 50$, exact DP is infeasible, so switch to heuristics: nearest neighbor plus 2-opt or Or-opt, or a solver such as OR-Tools. Christofides gives a 1.5 approximation on metric instances, and grid shortest-path distances form a metric.

**Pitfalls:**

- Forgetting the return leg to `S` gives the one-way answer.
- Some solutions return 0 or a huge number when a delivery is unreachable. Check for infinity before converting to an integer.
- With $k = 0$, the DP over an empty mask should return 0 and must not index an empty list.
- Running BFS from every cell instead of only from points of interest costs $(R C)^2$, which is $10^8$.
- Some solutions treat `S` or `D` as walls during BFS, but both are open cells.
- Bit indexing is easy to get off by one when node 0 is `S` and deliveries are nodes 1 to $k$.

**How to say it in the interview:**

1. Restate the task and confirm revisits, the -1 rule and the zero-delivery case.
2. Point out that only distances between `S` and the deliveries matter, so the grid reduces to a small complete graph.
3. Describe $k + 1$ BFS runs to fill the distance matrix, and state the $O(k R C)$ cost.
4. Describe Held-Karp, its state and transition, and the closing leg back to `S`. State $O(2^k k^2)$.
5. Code it, then trace the `S#D` detour example and the unreachable example.
6. Close with the large-grid follow-up: A* with Manhattan distance per pair, bidirectional search, and heuristics when $k$ grows past about 20.
