# s082 solution: Number of islands

**Clarifying questions:**

- Do cells that touch only at a corner join? The problem says no.
- Are the cells characters or integers? They are the characters `'0'` and `'1'`.
- May I change the grid? I assume that I may not, so I keep a separate table of visited cells.
- Can the grid be empty or have rows of different lengths? The constraints exclude both. I return 0 for an empty grid and raise `ValueError` for uneven rows.
- Do I read the text input myself, or do I receive a parsed grid? I write the counting function first and add a small parser around it.

**Brute force:** Give every land cell its own label. Sweep the grid again and again, and let each cell take the smallest label among its land neighbors. Stop when a sweep changes nothing, then count the distinct labels. A label needs fewer than $mn$ steps to cross its island. That gives at most $mn$ sweeps of $O(mn)$ work, so the time is $O((mn)^2)$. The space is $O(mn)$. The tests use this method as the independent check.

**Optimal approach:** Scan the grid in reading order. When the scan meets land that no earlier search has visited, that cell must belong to a new island, so add 1 to the count. Then run a breadth-first search (BFS) from the cell and mark every land cell that it reaches. The search marks the whole island, so the scan never counts that island again.

The key insight is that each island is counted once, at its first cell in reading order. The search exists only to mark the other cells as already counted.

The same loop becomes an iterative depth-first search (DFS) when you replace `queue.popleft()` with `queue.pop()`. The count stays the same, because both orders visit every cell that the start can reach.

The text version drops the blanks from each line, checks the size on the first line, and passes the rows to the same function.

**Why it is optimal:** Any correct algorithm must read every cell in the worst case. Suppose an algorithm answers 0 on an all-water grid without reading some cell. Change that one cell to land, and the algorithm sees the same values and still answers 0. The right answer is now 1. So the worst case needs $\Omega(mn)$ reads, and the search matches that bound.

**Complexity:** The time is $O(mn)$, because each cell enters the queue at most once and each visit checks four neighbors. The space is $O(mn)$ for the visited table and the queue. At the limit of 300 by 300 there are 90,000 cells.

**Variants:**

- **Text input:** This is the format from the source. Parsing reads each character once, so the time stays $O(mn)$. Splitting each line on spaces is not enough, because a row may arrive as `11110` or as `1 1 1 1 0`. Removing the blanks handles both forms.
- **No search allowed:** The class is a union-find structure. `find` walks to the root and shortens the path on the way. `union` links the smaller tree under the larger one and reports whether a merge really happened. Then scan the grid. Each land cell adds 1 to the count, and each successful union with the land above or to the left subtracts 1. These two directions cover every neighboring pair once. Example 1 has 9 land cells and 8 successful unions, so the answer is 1. Example 2 has 5 land cells and 1 successful union, so the answer is 4. The time is $O(mn \, \alpha(mn))$, where $\alpha$ is the inverse Ackermann function, which is at most 4 for any practical size. The space is $O(mn)$.
- **Land that appears over time:** Keep the union-find alive between steps. A new land cell adds 1, and each successful union with one of its four land neighbors subtracts 1. A repeated position changes nothing. For $k$ positions, the time is $O(mn + k \, \alpha(mn))$ and the space is $O(mn)$ besides the output. A new search after every step would take $O(k \, mn)$ time.

**Follow-ups:**

1. **Compare the methods:** BFS, DFS and union-find each do a constant number of steps per cell on a fixed grid, apart from the $\alpha$ factor in union-find. Recursive DFS is the shortest to write, but the recursion can become as deep as the number of land cells. A full 300 by 300 grid can need a depth of 90,000, and Python stops at about 1,000 by default. BFS keeps its frontier in an explicit queue, so it has no such limit. An iterative DFS with its own stack is safe too. Union-find needs more code, but it can absorb new land without starting again. I pick BFS for a fixed grid and union-find when land arrives over time.
2. **Overwrite the map:** Turning visited land into water removes the visited table. The source's own solution does this. The caller then loses the map, and two threads can no longer share it, so I ask first. The worst-case bound stays $O(mn)$, because the queue can still grow. On a full grid, a BFS from the corner holds only about one or two diagonals, which is $O(\min(m, n))$ cells. A maze that branches like a binary tree can put a constant fraction of all cells in the queue at once. A middle option is a bit array, which needs one bit per cell and leaves the map alone.
3. **Rows arrive one at a time:** Keep only the previous row and its group labels. For the new row, add 1 for each land cell and subtract 1 for each successful union with the left or upper neighbor. Then renumber the groups that appear in the new row and drop the rest. The union-find holds at most two rows of labels, so the memory is $O(n)$.
4. **Corners join too:** The search checks eight neighbors. The union-find scan also checks the upper-left and upper-right cells. The complexity does not change, but example 2 would then give 1.
5. **Land turns back into water:** Plain union-find has no split operation, because it does not remember which edges held a group together. If every change is a removal and the whole list is known in advance, I process it in reverse, so each removal becomes an addition. For a few live removals, I search again. A dynamic connectivity structure handles many live changes, but it is too long for a coding round.
6. **Many machines:** Split the map into tiles. Each machine counts the islands inside its tile and gives each one a label that is unique across machines. It sends the count and the labels of its border cells to a coordinator. The coordinator adds the counts, then runs union-find over the pairs of land cells that face each other across a tile border. Each successful union subtracts 1. Only border labels travel, so a tile with side $s$ sends $O(s)$ data for $O(s^2)$ cells. If the borders are too many for one coordinator, merge neighboring tiles in rounds and keep only the outer border after each merge.

**Pitfalls:**

- The grid holds characters. In Python the string `'0'` is truthy, so `if grid[r][c]` treats water as land.
- Mark a cell when it enters the queue. If you mark it when it leaves, the same cell can enter several times.
- Negative indices are valid in Python, so a missing lower bound check joins opposite borders of the grid.
- The flat index of a cell is `row * n + col`. Using `m` as the factor fails on grids that are not square. A check for a left neighbor that uses only the flat index also joins the end of one row to the start of the next.
- Subtract 1 only when `union` really merges two groups. A 2 by 2 block of land has four neighboring pairs but only three merges.
- If you use `group_count` over all cells, you must subtract the water cells, because each one is still its own group.
- Overwriting works only when a row is a list. A row that is a Python string cannot be changed in place.

**How to say it in the interview:**

1. "I will confirm that only the four side neighbors join, that the cells are characters, and that I should leave the grid unchanged."
2. "The grid is a graph, and I need the number of connected components. I choose BFS with a queue, because recursion could go 90,000 levels deep at these limits."
3. "I scan the grid. Each unvisited land cell starts a new island, and a search marks the rest of that island."
4. "This takes time proportional to the number of cells. That is the best possible in the worst case, because an unread cell could hide an island."
5. "I will trace the example. The first cell starts one island, the search marks all 9 land cells, and the scan finds nothing new, so the answer is 1."
6. "Then I test a single cell, a corner contact and a full grid. If land can arrive over time, I would switch to union-find."
