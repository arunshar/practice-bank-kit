# a007 solution: Total distance from drop-offs to their nearest warehouse

The source gives only a short summary, which names a search that starts from all warehouses at once. The details below are my own work. Let $M$ and $N$ be the grid sides, $K$ the number of drop-offs and $P$ the number of warehouses.

**Clarifying questions:**

1. Does the driver move in four directions, and does every step cost 1?
2. Can the driver pass through warehouses and other drop-offs?
3. Is the distance one way or a round trip?
4. What should I return when there are no drop-offs, or no warehouses?
5. Can a warehouse serve any number of drop-offs?
6. How large is the grid, and may I assume that it is rectangular?

**Brute force:** Run one breadth-first search (BFS) from each drop-off and stop at the first warehouse. Each search can visit the whole grid, so the time is $O(K \cdot MN)$. With many drop-offs that becomes $O(M^2N^2)$. The space is $O(MN)$ for one search.

**Optimal approach:** Search outward from the warehouses. Put every warehouse in one queue at distance 0 and run a single BFS.

The key insight is that a road has the same length in both directions, so the search may run from the warehouses to the drop-offs. Imagine one extra node that connects to every warehouse by an edge of length 0. The distance from that node to a cell is the distance from the cell to its nearest warehouse. BFS reaches cells in order of distance, so the first visit to a cell gives its final distance.

1. Scan the grid once. Queue every warehouse and count the drop-offs.
2. Pop a cell and look at its four neighbors. Skip a neighbor that is blocked or already has a distance.
3. Give each new cell the distance of the popped cell plus 1. If it is a drop-off, add the distance to the total and lower the count.
4. Stop when the count reaches 0 or the queue is empty. Return the total if the count is 0, and return -1 otherwise.

On Example 1, the two warehouses start at distance 0. Both drop-offs are reached at distance 2, so the total is 4.

**Why it is optimal:** Any correct deterministic algorithm must read every cell of some grids. Take a grid with only open cells, where the answer is 0. If the algorithm skips one cell, that cell could be a drop-off, and the answer would then be -1. The algorithm would give the same output for both grids, so it would be wrong on one. This gives a lower bound of $\Omega(MN)$ time, and the BFS matches it.

**Complexity:** The time is $O(MN)$, because each cell enters the queue at most once and has at most four neighbors. The space is $O(MN)$ for the distance table and the queue. The number of warehouses does not change either bound.

**Variants:**

1. **Fewest steps from one start cell:** This is the same BFS with one cell in the queue. It returns as soon as the target is popped. The time and space are $O(MN)$.
2. **Rotting Oranges:** All rotten oranges start together, and each BFS level is one minute. The answer is the largest distance of any fresh orange, where the base problem uses the sum. The loop stops as soon as no fresh orange is left, which avoids an extra minute at the end. The time and space are $O(MN)$.

**Follow-ups:**

1. **Report each drop-off:** Store the source warehouse next to the distance, and copy it from the popped cell to each new cell. Drop-offs without an entry are unreachable. The tie rule comes from the seeding order. Warehouses enter the queue in row-major order, so level 0 is sorted by warehouse. If one level is sorted by warehouse, each cell in the next level is first reached from its parent with the smallest warehouse, and the cells are added in that same order. By induction, every cell gets the smallest warehouse among its nearest ones. `nearest_warehouse_by_drop_off` implements this.
2. **Weighted roads:** Replace the queue with a min-heap and run Dijkstra's algorithm from all warehouses at once. The weights must not be negative. The time becomes $O(MN \log(MN))$. If every weight is 0 or 1, a deque with pushes at both ends keeps it at $O(MN)$. If the cost depends on the cell being entered, the search must charge for the cells that the real trip enters, because the search may run against the direction of travel.
3. **One-way roads:** First ask whether the driver travels from the warehouse to the drop-off or the other way. For trips that start at a warehouse, search along the roads. For trips that end at a warehouse, search along the reversed roads. The time does not change.
4. **Live updates:** A new warehouse or a reopened road can only lower distances. Start a BFS from the changed cell and continue only into cells whose distance improves, then adjust the total. A new block or a closed warehouse can raise distances, and this is harder. Clear every cell whose shortest paths all used the changed cell, then search again from the border of that region. Simply rerunning the $O(MN)$ search is a good first version when updates are rare. Batching the updates also helps.
5. **A map larger than memory:** Split the grid into tiles and store them on separate workers. Process one BFS level at a time, and send the border cells of each level to the neighboring tiles. Each level needs one synchronization round, so a long corridor makes this slow. A compact table with one visited bit per cell reduces memory, because only the current and next levels need full coordinates. If the grid is mostly blocked, store only the open cells.
6. **Warehouse capacity:** The single search no longer works, because the nearest warehouse may be full. Compute the distance from every warehouse to every drop-off with $P$ searches, which takes $O(P \cdot MN)$. Then solve a minimum-cost flow problem in which each warehouse has a capacity and each drop-off needs one unit. Greedy assignment by distance can give a total that is not minimal.

**Pitfalls:**

- One BFS per drop-off gives the right answer but is too slow when there are many drop-offs. One test has 62,499 drop-offs and a single corner warehouse, which is a hard case for this method.
- If a cell is marked when it is popped, it can enter the queue several times. Mark it when it is pushed.
- Python accepts index -1 and reads the opposite edge, so check the lower bound as well as the upper one.
- The first drop-off that is reached must not end the search. Later drop-offs still count.
- Drop-offs can be crossed, so the search must also push drop-off cells.
- An empty queue does not mean success. Compare the number of drop-offs reached with the number that exist.
- A recursive depth-first search does not visit cells in distance order, and it can exceed the default recursion limit of 1000 in Python.

**How to say it in the interview:**

1. "I will confirm the movement rule, whether drop-offs can be crossed, and what to return when there are no drop-offs."
2. "The direct method runs one BFS per drop-off, which costs $K$ times the grid size."
3. "Distances are the same in both directions, so I can start one BFS from all warehouses together. The first time I reach a cell is its shortest distance to any warehouse."
4. "I count the drop-offs first. I add each distance when I reach the drop-off, and I return -1 if any are left at the end."
5. "I will trace a three by four grid by hand, and then a grid with a blocked drop-off."
6. "The time and space are both $O(MN)$, and any method must read the whole grid. If roads had different costs, I would replace the queue with a heap."
