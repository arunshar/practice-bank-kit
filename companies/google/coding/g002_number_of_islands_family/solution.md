# g002 solution: Number of Islands family

**Clarifying questions:**

1. Do cells connect four ways, or do diagonals count too? The frontend loop used eight-way connectivity, and the new-grad loop changed the rules in an unreported way.
2. How are land and water encoded? The satellite version uses `"X"` and `"."` in place of `1` and `0`.
3. How large can the grid be? A 1000 by 1000 grid of land breaks recursive DFS in Python, so I should plan an iterative traversal.
4. May I modify the input grid? Overwriting visited land saves the `seen` array, but many interviewers want the input left alone.
5. In the satellite version, what is the coordinate (r, c) for? I would offer three readings: the size of the region at that cell, whether the cell is land, or the list of cells in that region.
6. For streaming, is the grid size known up front, and can the same cell arrive twice?

**Brute force:**

For each land cell, check whether it is reachable from every earlier land cell and merge labels until nothing changes. Repeated label relaxation like this takes $O((RC)^2)$ time in the worst case, because a long snake-shaped island can need $O(RC)$ passes over $O(RC)$ cells. The test file uses this method as its reference because it is simple and shares no code with the real solution.

**Optimal approach:**

Scan the grid once in row order. When the scan finds a land cell that no traversal has visited, it has found a new island, so add one to the count. Then run a BFS from that cell and mark every land cell reachable from it as visited. Later the scan skips those cells, so each island is counted exactly once.

The key insight is that islands are connected components of a graph. Each land cell is a node, and an edge joins two adjacent land cells. Counting islands is the same as counting the times the scan has to start a fresh traversal.

Mark a cell as visited when it enters the queue. If you wait until it leaves the queue, the same cell can be queued several times, and the queue can grow far beyond $RC$.

The Union-Find version gives every cell an id $r \cdot C + c$. For each land cell it unions with the land neighbors already scanned, meaning up and left for four-way and also up-left and up-right for eight-way. Each successful union merges two sets. The answer is the final number of sets minus the number of water cells, because water cells stay as singleton sets.

**Why it is optimal:**

Any correct algorithm must read every cell at least once. A single unread cell could be an isolated land cell, which would change the answer by one. That gives a lower bound of $\Omega(RC)$ time. BFS touches each cell once and checks a fixed number of neighbors (four or eight) per cell, so it meets the bound with $O(RC)$ time.

**Complexity:**

1. BFS or iterative DFS takes $O(RC)$ time. It uses $O(RC)$ space for the `seen` array, and the BFS queue holds $O(R + C)$ cells on a solid block of land but can hold $O(RC)$ cells in the worst case.
2. Union-Find takes $O(RC \cdot \alpha(RC))$ time, where $\alpha$ is the inverse Ackermann function and is at most 4 for any real input. It uses $O(RC)$ space for the parent and size arrays.
3. Streaming add-land takes $O(\alpha(mn))$ amortized time per addition and $O(mn)$ space. Rerunning BFS after each of $k$ additions would cost $O(k \cdot mn)$.

**Variants:**

1. **Diagonal connectivity:** Swap the four direction offsets for eight. Everything else stays the same. In Union-Find, the backward neighbors become up, left, up-left and up-right. The code exposes this as `diagonal=True`. The iterative BFS handles 1000 by 1000 grids without touching the recursion limit, which the practice version asked for.
2. **Lightly modified new-grad version:** The report did not say what changed, so the right move is to ask. Likely changes are diagonal connectivity, a different land symbol, counting the largest island in place of the count (`largest_island`), or counting distinct island shapes. The same BFS supports all of them with a small change to what you record per island.
3. **Satellite image version:** Pass `land="X"` to the same functions. For the coordinate, `region_at(grid, r, c)` runs one BFS from (r, c) and returns its cells, and `island_size_at` returns the area. A water coordinate returns an empty region. The BFS itself visits only the region, but allocating the `seen` array costs $O(RC)$, so one query costs $O(RC)$ as written. A hash set of visited cells brings a single query down to $O(\text{region size})$. If many coordinate queries come, label every cell with its component id and size once in $O(RC)$, and then answer each query in $O(1)$.
4. **FDE round:** The static count is followed by streaming add-land. Write the static count so that the Union-Find class is already a separate piece, and the second part then becomes a short addition.

**Follow-ups:**

1. **Streaming add-land:** Keep a Union-Find over all $mn$ cells and a boolean array that says which cells are land. When cell (r, c) arrives, ignore it if it is already land. Otherwise add one to the count, then union it with each neighbor that is already land. Every union that merges two different sets subtracts one from the count. Return the count. A new cell can join up to four separate islands at once, which drops the count by three, and the test `test_merge_four_islands_at_once` checks that case. If the grid is unbounded, replace the arrays with a dictionary keyed by `(r, c)`.
2. **Lakes:** Run the same traversal over water cells. For each water region, record whether any cell lies on the border. A region that touches the border is open sea, and every other region is a lake. An equivalent approach first floods all water reachable from the border and then counts the remaining water components. Ask whether water connects diagonally. With four-way water, a pocket that touches the open corner only at a diagonal is still a lake, and the test `test_diagonal_leak_under_4way` shows both answers. A common pairing is eight-way land with four-way water, because diagonal land walls then fully seal a lake.
3. **Union-Find rewrite:** Keep a small `UnionFind` class with `find` (path halving) and `union` (by size, returning True on a real merge) ready from memory. With that class in hand, the rewrite of the static count takes about ten lines, because you only union each land cell with its backward land neighbors. The report warned that retrofitting the rewrite took the rest of one onsite. The fix is to finish the BFS fast and to write `UnionFind` as a separate class from the start.

**Pitfalls:**

1. Recursive DFS on a 1000 by 1000 land grid recurses about one million levels deep and crashes Python. Use BFS with a deque or an explicit stack.
2. Marking cells as visited at dequeue time lets one cell enter the queue several times.
3. An empty grid `[]` or a grid with empty rows `[[]]` should return 0 and must not raise an `IndexError` on `grid[0]`.
4. The Union-Find count must subtract water cells, or else you must start the set count at zero and add one per land cell.
5. In streaming, a repeated position must not add one to the count again.
6. In streaming, decrement only when `union` reports a real merge. Two neighbors can already belong to the same island.
7. Mixing up `"1"` and `1` is a silent bug when the grid arrives as strings. Ask about the type early.
8. In the lakes follow-up, an all-water grid has zero lakes, because every water region touches the border.

**How to say it in the interview:**

1. "I will treat each land cell as a node and connect adjacent land cells, so the island count is the number of connected components. Before coding, I want to confirm whether diagonals count and how big the grid can get."
2. "I will scan in row order. Each unvisited land cell starts a new island, and an iterative BFS marks the whole island so the scan never counts it again. I use BFS so a large grid cannot overflow the call stack."
3. "Every cell is read once and has at most eight neighbors, so the time is $O(RC)$. No algorithm can do better, because an unread cell could be an isolated island."
4. "For streaming additions, rerunning BFS each time costs $O(mn)$ per update. I will use Union-Find, where each new land cell adds one island and each real merge with a neighbor removes one, which gives near-constant time per update."
5. "For lakes, I run the same traversal on water and discard any region that touches the border."
6. "I will test the empty grid, one cell, a checkerboard under both connectivity rules, a duplicate add, and a cell that merges four islands at once."

**Note on the source examples:** All four examples in the record check out against the code. The second diagonal example gives 1 only under eight-way connectivity, and the same grid gives 3 under four-way connectivity. The streaming example does not state a grid size, so the tests use a 2 by 2 grid, which is the smallest grid that holds all three positions.
