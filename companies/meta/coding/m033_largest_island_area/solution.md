# m033: Largest island area in a grid (solution)

The source card tags this question with breadth-first and depth-first search, and it suggests depth-first search for the area. It shows no code and no examples, so the rest of this page is my own work.

**Clarifying questions:**

- Do corners join two cells, or only sides? I assume only sides.
- What should I return when there is no land, or when the grid is empty? I assume 0.
- May I change the grid? I assume no, so I keep a separate table of visited cells.
- How large can the grid be, and can one island fill it? This decides whether recursion is safe.
- Are the cells the integers 0 and 1, or the characters "0" and "1"? I assume integers.

**Brute force:** Start a fresh search from every land cell and count the cells that it reaches. Each search can visit the whole grid, so the time is $O((RC)^2)$ for $R$ rows and $C$ columns. It counts an island of area $A$ a total of $A$ times.

**Optimal approach:** Every cell of an island gives the same count, so one search per island is enough. Scan the grid in row order. When the scan meets a land cell that is not yet visited, search outward from it, mark every cell that you reach, and count those cells. Keep the largest count.

The marks do two jobs. They stop the search from walking in circles, and they stop the outer scan from starting the same island again. Mark a cell when you add it to the work list. If you mark it only when you take it out, two neighbors can both add it, and the area comes out too large unless you check again.

The code uses a list of cells as a queue and loops over it while it grows. A stack gives the same area, because only the set of reached cells matters.

**Why it is optimal:** Take an all-water grid, whose answer is 0. Suppose a correct algorithm skips one cell on that input. If that cell were land, the algorithm would see the same values and still return 0, but the right answer would be 1. So a correct algorithm must read all $RC$ cells of that grid, and $O(RC)$ time matches this bound.

**Complexity:** Each cell enters the work list at most once, and each cell checks four neighbors. The time is $O(RC)$. The visited table and the work list take $O(RC)$ space in the worst case.

**Variants:**

1. **Corners also join cells:** Use eight steps where the base problem uses four. The time and space stay $O(RC)$.
2. **Return the island:** Keep the list of cells and not only its length. The scan meets islands in the order of their smallest cell, so a strict comparison keeps the first one on a tie. Sorting an island of area $A$ adds $O(A \log A)$ time.
3. **Change one cell:** Give each island a label and store its area. For each water cell, add 1 to the areas of the different islands on its four sides. Use a set of labels, because one island can touch the same water cell on several sides. The time is $O(RC)$. Trying each flip with a new search would cost $O((RC)^2)$.
4. **Rows arrive one at a time:** An older row matters only through the groups that still reach the latest row. Keep one group id per column and one area per open group. For the next row, join each land cell with the group above and the group to its left, using union-find. Then renumber the groups that reach this row and drop the others, because no later cell can touch them. The space is $O(C)$. The time is $O(RC\,\alpha(C))$, where $\alpha$ is the very slowly growing inverse Ackermann function.

**Follow-ups:**

1. **What happens to a recursive version on a large island?** Its depth can reach the number of cells in the island. Python stops at a depth of about 1000 by default, so a 32 by 32 block of land can already fail if the search follows one long path. Raising the limit can crash the process on some builds, because the native stack may run out. I use an explicit work list, which lives on the heap.
2. **May you change the input grid, and what does that save?** With permission, I can set each visited cell to 0 and drop the visited table. The work list can still hold many cells, so the worst-case space is not constant. The change also destroys the caller's data and is unsafe when another thread reads the grid. I ask first and copy by default.
3. **What if land cells are added one at a time?** I use union-find with the area stored at each root. A new cell starts as a group of area 1 and joins up to four neighbor groups. The best area never goes down, because land is only added. The cost per addition is $O(\alpha(k))$ amortized after $k$ additions. The code is `max_area_after_additions`. Removing land is harder, because union-find cannot split a group. If all the changes are known in advance, I would process them in reverse, and otherwise I would recompute.
4. **What if the grid is too large for one machine?** I split it into tiles and label each tile on its own. Each tile sends its labels along its border and the area of every label that touches the border. It also sends its largest closed area. A merge step then joins labels that meet across a border and adds their areas. The merge input grows with the tile borders and not with the tile areas. If the merge is still too large, I merge neighboring tiles in rounds.
5. **How would you test it?** I test an empty grid, all water, all land, one cell, one row, one column, a corner touch and a ring. I add a large island to catch recursion problems. Then I compare with a slow method on small random grids. Transposing a grid must not change the answer, which gives one more check.

**Pitfalls:**

- Marking a cell when it leaves the work list can count it twice.
- A row index of -1 does not fail in Python. It reads the last row, so a missing lower-bound check joins opposite edges.
- `max` of an empty sequence raises an error, so the no-land case needs a default of 0.
- Building the visited table as `[[False] * cols] * rows` makes every row the same list.
- In the one-flip variant, adding the area of the same island twice gives an answer that is too large. An all-land grid also has no water cell to try, so start from the largest existing area.
- In the row-by-row variant, an area must be read at the root of a group, because labels in the current row can go stale after a join.

**How to say it in the interview:**

1. "I will confirm that only shared sides join cells, that no land gives 0, and that I should not change the grid."
2. "The simple method searches from every land cell, but it counts each island many times. That is quadratic in the number of cells."
3. "All cells of one island give the same answer, so I visit each island once and mark its cells as I add them."
4. "I use an explicit list and not recursion, because one island can fill the grid and Python limits the depth."
5. "Each cell is added at most once and checks four neighbors, so time and space are both $O(RC)$. Any correct method has to read every cell of an all-water grid, so the time cannot be better in the worst case."
6. "I will trace a small grid with a corner touch, and then check the empty and all-water cases." If time is left, offer the row-by-row version that uses $O(C)$ memory.
