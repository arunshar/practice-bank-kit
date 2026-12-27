# g064 solution: Shortest graph route that avoids broken nodes

**Clarifying questions:**

- Does the length count nodes or edges? (Nodes, both ends included.)
- What should I return when the start or the destination is broken? (Return `-1`.)
- What is the answer when the start equals the destination? (Return `1` if that node works.)
- Can the edge list hold self-loops or parallel edges? (Yes, and they must not break the code.)
- Is the graph connected, and are the ids dense from `0` to `n-1`? (Ids are dense, and the graph may be disconnected.)
- Do I return only the length, or the route too?

**Brute force:** Run a DFS that tries every simple route from the start, skips broken nodes, and keeps the shortest route that reaches the destination. The number of simple routes can grow exponentially in `n`, so the time is $O(n!)$ in the worst case. Space is $O(n)$ for the recursion stack. A plain DFS that marks nodes visited once and never unmarks them is faster but wrong, because the first route it finds is not always the shortest.

**Optimal approach:** Run breadth-first search (BFS) from the start and treat broken nodes as if they were deleted. BFS visits nodes in order of their distance from the start. So the first time BFS reaches the destination, it has found a shortest route. Store the node count in a `dist` array, set `dist[start] = 1`, and set `dist[v] = dist[u] + 1` when you first reach `v` from `u`. Return `dist[dest]` the moment you discover it. Check the two broken endpoints and the start equals destination case before the search begins.

**Why it is optimal:** In the worst case the answer can depend on any node or edge. For example, the only open route may run through the last edge in the list. So any correct algorithm must read the whole input, and $\Omega(n + m)$ is a lower bound. BFS visits each working node once and scans each edge at most twice, so it matches that bound. BFS is correct because all edges cost the same, so the queue holds nodes in layers of increasing distance.

**Complexity:** Time is $O(n + m)$. Space is $O(n + m)$ for the adjacency list and $O(n)$ for the `dist` array, the broken flags and the queue.

**Variants:**

- **Return the route:** Store a `parent` array during BFS. After BFS reaches the destination, walk the parents back to the start and reverse the list. The cost stays $O(n + m)$.
- **Read the practice format:** Read all tokens in order with `split()`. This handles the empty broken line without special code, because an empty line adds no tokens.

**Follow-ups:**

- **Reading A, no limit on broken nodes:** Broken nodes become ordinary nodes, so run the same BFS with an empty broken set. The cost is $O(n + m)$.
- **Reading B, fewest broken nodes first, then shortest:** Give each step the cost pair (1 if the next node is broken else 0, 1). Compare pairs lexicographically and run Dijkstra on them, which gives $O((n + m)\log n)$. A tighter $O(n + m)$ answer exists. Process the nodes in layers by broken count, where entering a broken node costs 1 and entering a working node costs 0. The seeds of layer `j + 1` are created while layer `j` is scanned in order of length, so they arrive already sorted by length. Merging that sorted seed list with an ordinary BFS queue keeps the length tie-break exact in linear time. Dijkstra on pairs is easier to write correctly in an interview, so I coded that one.
- **Reading C, at most `k` broken nodes:** Expand the state to (node, broken nodes used so far) and run BFS on that state graph. It has $n(k+1)$ states, so the cost is $O(k(n + m))$. A useful pruning step keeps, for each node, the smallest broken count seen so far. BFS order means a later visit to the same node is never shorter. So a later visit only helps when it used strictly fewer broken nodes. This is the same idea as the grid problem where you may remove up to `k` obstacles.
- **Many queries on the same graph:** When the broken set is fixed, label each connected component of working nodes once. Then a query answers `-1` right away when the two endpoints sit in different components. Exact distances still need one BFS per query, or all-pairs BFS when `n` is small.
- **Very large graphs:** Bidirectional BFS from both ends usually explores far fewer nodes, because each side grows only to about half the distance. The worst case stays $O(n + m)$.

**Pitfalls:**

- Forgetting to check whether the start or the destination is broken. BFS from a broken start would wrongly succeed.
- Counting edges when the problem counts nodes, which gives an answer that is off by one.
- Marking a node visited when it leaves the queue instead of when it enters. This can push the same node many times and blows up memory on dense graphs.
- Returning `0` or `-1` for start equals destination. The required answer is `1` when the node works.
- Using recursive DFS on a path graph with $2 \times 10^5$ nodes. Python's recursion limit will crash it, and DFS also does not give shortest routes.
- Adding a self-loop twice to the adjacency list. It is harmless for BFS, but it wastes work.
- In reading C, keeping a plain visited set per node. A node first reached with more broken nodes must be revisited when a later route arrives with fewer.

**Report notes:** The reporter said BFS or DFS both work and coded DFS, and the interviewer helped fix a small bug near the end. An exhaustive DFS is correct but exponential, so BFS is the safer answer to give. The record compared the task to the binary-matrix shortest path and the open-the-lock puzzle.

**How to say it in the interview:**

1. "I will confirm that length counts nodes, that broken endpoints give `-1`, and that start equals destination gives `1`."
2. "All edges cost the same, so BFS finds shortest routes. I will treat broken nodes as deleted by skipping them when I scan neighbors."
3. "I store the node count in a `dist` array, mark nodes when I push them, and return as soon as I discover the destination."
4. "This runs in $O(n + m)$ time and $O(n)$ extra space, and no algorithm can avoid reading the whole graph."
5. "I will test the example, a broken endpoint, start equals destination, and a graph with no route."
6. "If broken nodes become passable, I would ask about the rule. A budget of `k` turns into BFS over (node, used) states, and minimizing broken nodes turns into 0-1 BFS or Dijkstra."
