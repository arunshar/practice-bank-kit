# f093: Total area of the inland lakes in a grid

**Clarifying questions:**

- Does water connect through sides only, or also through corners? The source says four directions.
- Does a region count as sea when a single cell of it lies on the edge? It does.
- Should I return the number of water cells or the number of lakes? The source asks for cells.
- Can the grid be changed in place?
- How large is the grid? It can be 1000 by 1000, so I will not use recursion.

**Brute force:** For each water cell, run a separate search and check whether it reaches the edge. One search costs $O(RC)$, so all of them cost $O((RC)^2)$. A 1000 by 1000 grid of water could then need about $10^{12}$ cell visits.

**Optimal approach:** Turn the question around. It is easy to find the water that is not in a lake, because that water starts at the edge. Start a search from every water cell on the edge and mark everything that it reaches. The water that stays unmarked is exactly the lake water, so count it. Each cell is marked at most once across all the searches.

The code stores the grid as one flat array and uses an explicit stack. A step left or right checks the column, so it stays inside its row.

**Why it is optimal:** Take $R \ge 3$ and $C \ge 3$, and consider a grid of all land. Its answer is 0. Suppose an algorithm never reads some inner cell, and we turn that cell into water. The algorithm sees the same values and still says 0, but the answer is now 1. So a correct deterministic algorithm must read every inner cell, which is $\Omega(RC)$ work. Grids with fewer than 3 rows or columns have the answer 0.

**Complexity:** The time is $O(RC)$. The extra memory is $O(RC)$ for the copy of the grid and the stack.

**Variants:**

1. **How many lakes:** After the sea is removed, each new search over the remaining water is one lake. The count is the number of searches. The public closed islands problem is the same count with the two symbols swapped, because there `0` is land. The time stays $O(RC)$.
2. **Each lake:** Record the size of each of those searches and sort the sizes. The time is $O(RC + L \log L)$ for $L$ lakes.
3. **Corners connect:** Use eight neighbors instead of four. The rest is unchanged. A lake can now drain through a corner.
4. **Rows arrive one at a time:** Keep a union-find (a structure that merges groups) over the water groups that touch the latest row. Each group stores its cell count and whether it touches the edge. A group with no cell in the new row can never grow again. Add its area then, unless it touches the edge. Groups that remain after the last row touch the bottom edge, so drop them. At most $C$ groups are carried over, so the memory is $O(C)$. The code uses path halving without union by size, so the time is $O(RC \log C)$. Adding union by size brings it very close to $O(RC)$.

**Follow-ups:**

1. **What can go wrong in Python?** A recursive search can go as deep as the number of cells in a region. Python stops at about 1000 frames by default. Raising the limit can crash the interpreter, so use a stack or a queue.
2. **You may change the grid. How much memory can you save?** This needs a grid that can be changed, such as a list of lists, because Python strings cannot. You can then mark visited cells in the grid itself, so you need no second copy. The stack or queue can still grow large. The row method in variant 4 needs only $O(C)$ memory and does not change anything.
3. **The grid does not fit in memory:** Read it row by row with the method of variant 4. If even one row is too wide, swap the roles of rows and columns or use tiles.
4. **Land turns into water:** Water regions only merge in this direction. Keep a union-find with the area and an edge flag for each group. Also keep a running total of the areas of groups without the flag. A new water cell merges with the distinct groups of up to four neighbors. Subtract those neighbor groups from the total if they are closed, merge, and add the result back if it is still closed.
5. **Water turns into land:** A region can now split, and a plain union-find cannot undo a merge. If all changes are known in advance, process them in reverse order, which turns each one into the case above. If they arrive live, the simple choice is to search again from the neighbors of the new land cell. That can cost $O(RC)$ per change.
6. **Tiles on many machines:** Each machine labels the water regions of its tile. It reports each region's area, whether it touches the edge of the whole grid, and the labels along the tile border. One merge step joins labels that touch across borders. It then adds up the areas of merged groups that do not touch the edge.

**Pitfalls:**

- Counting only water cells that have land on all four sides is wrong, because a lake can hold many cells.
- Testing only the direct neighbors of a water cell misses a path that reaches the edge further away.
- Forgetting one of the four edges leaves some sea counted as a lake.
- In a flat array, `cell - 1` in column 0 points to the previous row. It does no harm here, because both cells lie on the edge. It does cause wrong answers in general grid searches, so keep the check.
- An index past the end of a flat array raises an error in Python, so check the bounds.
- Marking a cell when it is popped, and not when it is pushed, lets it enter the stack several times.
- The source uses `0` for water. Some similar problems use the opposite.
- In the row method, areas must be added when a group ends, not at every row.

**How to say it in the interview:**

1. "Water on the edge is sea, and so is all water connected to it. Lake water is everything else. I assume four-direction moves."
2. "A search from each water cell repeats work and can reach $O((RC)^2)$."
3. "I will start from the edge instead. I search from every edge water cell and mark what I reach, then count the water that is left."
4. "The grid has up to a million cells, so I use an explicit stack."
5. "This is $O(RC)$ time and memory. I will test the sample, a grid that is all water, a one-row grid and a channel that drains to one edge."
6. "If the grid does not fit in memory, I can process it row by row and keep only the water groups that touch the current row."
