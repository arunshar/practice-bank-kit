# u020 solution: Count islands in a grid

The source describes a stack-based search for the base count, union-find for added land, and a hash set of land cells for a huge map. The code, the proofs, the row stream and the tests are the bank's own work. Let $m$ be the number of rows and $n$ the number of columns.

**Clarifying questions:**

1. Do corner touches connect land, or only up, down, left and right?
2. Are the cells characters or integers, and are all rows the same length?
3. May I change the grid to mark visited cells?
4. How large can the grid be, and can it be empty?
5. If land is added over time, can the same cell arrive twice, and do you want an answer after every operation?

**Brute force:** Give every land cell its own label. Then sweep the whole grid again and again, and copy the smaller label between neighbors until nothing changes. The number of distinct labels is the answer. The smallest label of an island moves at least one step per sweep, so $O(mn)$ sweeps are enough. The time is $O(m^2n^2)$ and the space is $O(mn)$.

**Optimal approach:** Scan the cells in order. When the scan meets land that no earlier search reached, add one to the count and search the whole island from that cell. The search marks each cell it reaches.

The key insight is that one search reaches exactly one full island. Later cells of that island are already marked, so the scan skips them. The count therefore goes up once per island.

1. Keep a `seen` table, so the input stays unchanged.
2. Use an explicit stack, so a large island cannot exceed the recursion limit.
3. Mark a cell when it goes onto the stack. If you mark it when it comes off, the same cell can enter the stack several times.

On Example 1, the searches start at row 0 column 0, row 2 column 2 and row 3 column 3, so the answer is 3.

**Why it is optimal:** A correct deterministic algorithm must read every cell of an all-water grid, where the count is 0. Suppose that it skips one cell. That cell could be land, and the count would then be 1. The algorithm would see the same data in both cases and give the same output, so it would be wrong on one of them. This gives a lower bound of $\Omega(mn)$ time, and the search matches it.

**Complexity:** The time is $O(mn)$, because each cell enters the stack at most once and has at most four neighbors. The space is $O(mn)$ for the `seen` table and the stack.

**Variants:**

1. **Land is added over time:** `num_islands2` uses union-find, which keeps groups of cells and can join two groups quickly.
   - Give cell $(r, c)$ the number $rn + c$. A new land cell starts as its own group, so the count goes up by one.
   - Look at its four neighbors. For each one that is already land, find the two group roots. If the roots differ, join the groups and lower the count by one. If the roots are equal, change nothing.
   - A new cell that touches $k$ different islands changes the count by $1 - k$. Since $k$ is at most 4, one operation can lower the count by at most 3.
   - A repeated cell skips all of this and reports the old count.
   - **Cost:** With union by size and path halving, $p$ operations take $O(p\,\alpha(p))$ time in total, where $\alpha$ is the inverse Ackermann function and is at most 4 for any realistic size. This bound treats a dictionary access as constant time. The dictionaries hold only land cells, so the space is $O(p)$ and does not depend on $mn$.
   - **Comparison:** Running the base search after every operation costs $O(p \cdot mn)$. At the source limits, that is about $10^8$ cell visits.
2. **Spread of a virus:** `spread_rounds` runs a breadth-first search that starts from all infected cells at once. The answer is the number of layers and not the number of components.
   - Layer $d$ holds the healthy cells whose shortest path to a starting infected cell has length $d$. Those are exactly the cells that fall sick in round $d$.
   - Process one whole layer per round, and count a round only when healthy cells remain. Otherwise the last quiet pass would add one too many.
   - If healthy cells remain after the frontier runs out, no path reaches them, so the answer is $-1$.
   - The time and space are $O(mn)$.
3. **Text input:** `num_islands_from_text` checks the sizes and the rows, and then calls the base function.

**Follow-ups:**

1. **The map is too large for memory:** The right answer depends on what does fit, so I ask that first.
   - **Little land:** Store only the land cells in a hash set, as `num_islands_from_cells` does. Take any cell out of the set, search from it, and remove each cell that the search reaches. The time is $O(L)$ on average and the space is $O(L)$ for $L$ land cells. The size of the map does not matter.
   - **Much land, but one row fits:** `IslandStream` reads one row at a time. A new row can touch only the row directly above it, so I keep one island label per column. Each run of land in the new row adds one to the count. Each contact with land above joins two labels, and the count drops by one only when they were different islands. Then I renumber the labels that touch the new row and forget the others. One row costs $O(n\,\alpha(n))$ time, and the memory is $O(n)$ numbers.
   - **Many machines:** Split the map into blocks and count the islands inside each block. Each block also reports the labels along its border. A final union-find joins labels that meet across a block edge, and it lowers the total by one for each real join. This final step handles only border cells. If even the borders do not fit, write the pairs of touching labels to disk and join them with an external connected-components job. I describe this case and have not coded it.
2. **Largest island after each added cell:** Store the size of each group at its root. A new cell has size 1, and a join adds the two sizes. Keep one running maximum and compare it with the new size after each join. The maximum never needs to go down, because added land only makes islands grow or join. `largest_island_sizes` returns these numbers, and it shares its loop with `num_islands2`. The extra work per operation is constant.
3. **Union-find for the base problem:** `num_islands_second_method` scans the cells once. Each land cell adds a group, and it joins the land above it and the land to its left. Every pair of touching cells is seen once this way, from the lower or right cell. The answer is the number of groups. The time is $O(mn\,\alpha(mn))$ and the space is $O(mn)$. A search is simpler and slightly faster on a fixed grid. Union-find is the better start when land will be added later. The source suggests practicing `parent`, `rank` and `size` arrays. Union by size already keeps the trees shallow, so one `size` table can do the work of both `rank` and `size`.
4. **Recursion:** A recursive search can go as deep as the number of cells in the island. A 300 by 300 map that is all land has 90,000 cells, and Python's default limit is 1000 frames. I ran a plain recursive version under Python 3.14. It worked on an all-land 30 by 30 map and raised `RecursionError` on an all-land 40 by 40 map. The explicit stack avoids this.
5. **Changing the grid:** If the interviewer allows it, I overwrite reached land with `0` and drop the `seen` table. The stack can still use $O(mn)$ space in the worst case. The caller loses the map, so I ask first. The rows must be lists for this, because Python strings cannot change.
6. **Land that turns back into water:** Union-find cannot split a group, so it does not support this directly. If all operations are known in advance and cells are only removed, process them in reverse, because each removal then becomes an addition. If additions and removals are mixed but known in advance, a segment tree over time with a union-find that can undo joins works. If they arrive live, the simple choice is to search the affected island again after each removal, which costs time in proportion to its size.

**Pitfalls:**

1. Comparing a cell with the integer 1 when the grid holds characters. The test is then false for every cell, and the answer is 0.
2. Marking a cell when it leaves the stack. The same cell can then enter the stack several times.
3. Joining cell numbers $k$ and $k + 1$ without a column check. The last cell of one row and the first cell of the next row have such numbers, but they do not touch.
4. Lowering the count for every land neighbor. A cell that closes a ring touches the same island twice, and only a join of two different islands lowers the count.
5. Adding one to the count again when a position repeats.
6. Letting a negative row or column through. Python would then read from the other end of the grid without an error.
7. Counting one round too many in the spread variant, or forgetting the case where some healthy cells stay out of reach.
8. Keeping old labels forever in the row stream. The memory then grows with the number of rows.

**How to say it in the interview:**

1. "I will confirm that only up, down, left and right connect, and ask whether I may change the grid."
2. "Each island is a connected component. I scan the cells, and each time I meet unmarked land I count one island and mark all of it."
3. "I use an explicit stack, because a 300 by 300 map of land would exceed Python's recursion limit. The time and space are both $O(mn)$, and every cell must be read, so the time cannot be better."
4. "Before I move on, I test an empty map, a corner touch, a ring and a U shape."
5. "If land arrives one cell at a time, I switch to union-find. A new cell adds one island, and each join of two different islands subtracts one."
6. "For the largest island, I keep the size at each root and one running maximum. It never goes down, because land is only added."
