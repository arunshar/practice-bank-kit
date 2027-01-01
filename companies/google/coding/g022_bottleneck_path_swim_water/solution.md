# g022 solution: bottleneck paths with a heap

**Clarifying questions:**

- Does the cost include the start cell and the end cell? I will assume both count.
- Are moves four-directional only, or are diagonals allowed?
- Are heights distinct, or can they repeat and be negative? The heap solution does not care, but the answer to this decides whether a bucket or union-find trick is possible.
- What should I return when the start equals the end, or when the grid is empty?
- Do you want the path itself or only its cost?
- For the safety variant, is the threshold test strict or inclusive, and are edges directed?
- For the mouse-and-cat variant, does water block only the mouse or also the distance? Do `S` and `T` count toward the minimum, and can the mouse step on the cat?

**Brute force:**

Enumerate every simple path from start to end with DFS and keep the smallest maximum. The number of simple paths grows exponentially with grid size, so this works only for tiny grids. A better baseline tries every distinct height $h$ in increasing order and runs a BFS that only enters cells with height at most $h$. The first $h$ that connects start to end is the answer. That baseline costs $O((RC)^2)$ for an $R \times C$ grid.

**Optimal approach:**

Run Dijkstra, but replace "distance plus edge weight" with "running maximum". Keep `best[cell]`, the smallest path cost found so far to reach that cell. Push the start with cost `grid[start]`. Each time you pop a cell, try its four neighbors with `new = max(cost, grid[neighbor])`. If `new` beats the neighbor's `best`, record it and push it. Skip any popped entry whose cost is larger than the stored `best`, because it is stale. The first time the end cell is popped, its cost is the answer.

The key insight is that a path's cost never goes down when the path grows. Taking a maximum with one more value can only keep the cost the same or raise it. Dijkstra needs exactly that property, which is the same property that nonnegative edge weights give in the usual sum setting.

A second correct approach is binary search over the sorted distinct heights, with a BFS reachability check at each guess. It costs $O(RC \log(RC))$ as well, and the code includes it as `min_max_path_binary_search`. A third approach sorts cells by height and adds them to a union-find structure one by one until start and end join.

**Why it is optimal:**

Correctness follows the standard Dijkstra exchange argument. Suppose the heap pops cell $u$ with cost $c$. Any other path to $u$ must leave the settled set through some frontier cell whose cost is already at least $c$, since the heap gave us the minimum. Extending that path cannot lower its maximum, so no path to $u$ beats $c$.

For the lower bound, any correct algorithm must look at every cell in the worst case, because an unread cell could be a low gap that changes the answer. That gives $\Omega(RC)$. The heap adds a $\log$ factor. When heights are a permutation of $0$ to $RC-1$, a bucket queue or the union-find method gets close to linear time, so mention that as a refinement.

**Complexity:**

- Time: $O(RC \log(RC))$. Each cell is pushed at most four times and each heap operation costs $O(\log(RC))$.
- Space: $O(RC)$ for `best`, the heap and the parent map used to rebuild the path.
- Safety variant on a graph with $V$ nodes and $E$ edges: $O((V + E) \log V)$ time and $O(V + E)$ space.

**Variants:**

1. **Safety values on a weighted graph:** Use the same loop with edge values in place of cell heights. Apply the threshold filter once, while you build the adjacency list, so inadmissible edges never enter the heap. Start the source at cost $-\infty$, because an empty path has no edge yet. Return the cost when the target is popped, or -1 when the heap empties first. A source equal to the target returns 0. The `strict` flag decides between `<` and `<=`, and the tests check a value sitting exactly at the threshold under both settings. An equivalent approach sorts the admissible edges and adds them to a union-find structure until source and target connect, which is Kruskal's minimum spanning tree run until the two nodes meet.
2. **Mouse and cat:** The warm-up is a plain BFS over land cells. For the main question, compute each cell's score as its Manhattan distance to the cat, $|r - r_c| + |c - c_c|$, which takes $O(1)$ per cell. Then flip the objective. Keep `best[cell]` as the largest possible minimum, use a max-heap (store negated values in Python), and relax with `new = min(cur, score(neighbor))`. The proof mirrors the base case, because a path's minimum never rises as the path grows. If the interviewer says distance should respect water, replace the formula with a multi-source BFS from the cat over land, and keep the rest of the code unchanged.

**Follow-ups:**

1. **Network Delay Time:** Run standard additive Dijkstra from the source with a min-heap. Skip a popped entry when its distance differs from `dist[u]`, since a shorter path already settled `u`. After the loop, the answer is the largest finite `dist` value. If any `dist` is still infinite, return -1. Time is $O((V + E) \log V)$. Bellman-Ford would also work in $O(VE)$, and the tests use it as the reference.
2. **Why Dijkstra works for a max objective:** Dijkstra needs a path cost that never decreases when you append an edge. Sums of nonnegative weights have that property, and so does the running maximum. The minimum used in the mouse variant has the mirror property, so the same proof works with a max-heap.
3. **Heap versus binary search:** Both run in $O(RC \log(RC))$. The heap solution finishes in one pass and can stop as soon as the end cell pops. Binary search is easier to prove and reuses a plain BFS, but it repeats the BFS about $\log(RC)$ times. Union-find is the best choice when many start and end queries share one grid, because one sorted sweep answers them all offline.
4. **Testing:** Test a start equal to the end, a single cell, an empty grid, ties in height, very large values and negative values. For graphs, test a disconnected target and an edge whose value equals the threshold. Then compare against a brute force on small random inputs, which is what `test_solution.py` does.

**Pitfalls:**

- The start cell counts toward the cost, so initialize its cost to `grid[start]` and not to 0.
- In the safety variant, which scores edges, a node's cost is final only when the node is popped. Returning when the target is first pushed can give a cost that is too high. On the grid, the first push already gives a cell its final cost, but checking at pop time is correct in every version.
- The stale-entry check matters in the safety variant and in Network Delay Time, where a node can be pushed again with a lower cost. Without the check, old heap entries get expanded again, which wastes work but does not change the answer. On the grid and in the mouse variant, no cell is improved after its first push, so the check never fires.
- The safety variant should not start at 0. A real edge value can be negative, so the empty path starts at $-\infty$.
- The threshold filter must stop a filtered edge from ever pushing a node. Applying it once while building the adjacency list is the safest way.
- The mouse variant needs a max-heap on the running minimum, and the scores of `S` and `T` cap the answer too.
- Recursive DFS for the reachability check can overflow the Python stack on a large grid, so use an explicit queue.

**How to say it in the interview:**

1. "I will restate the cost as the largest value on the path, including both endpoints, and confirm moves are four-directional."
2. "A simple baseline tries each height as a limit and runs BFS. That is quadratic, so I want something faster."
3. "The path cost never decreases when I extend a path. That is the property Dijkstra needs, so I will run Dijkstra with max in place of plus."
4. "I keep a best array, push the start with its own height, skip stale entries, and stop when the end cell pops. That gives $O(RC \log(RC))$ time and $O(RC)$ space."
5. "For the safety variant I filter edges by the threshold while building the graph, then run the same loop. For the mouse variant I flip to a max-heap on the running minimum of cat distance."
6. "I will test the spiral example, a start equal to the end, ties, a disconnected graph and a value exactly at the threshold."
