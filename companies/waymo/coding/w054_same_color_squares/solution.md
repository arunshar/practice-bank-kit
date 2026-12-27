# w054: Solution

**Clarifying questions:**

- Do you want whole regions that are squares, or every square inside the colored area? The two counts differ. A solid 3 by 3 block gives 1 for the first and 14 for the second.
- Does a single cell count as a square of side 1?
- How do the cells arrive: as a dense array, as a list of `(x, y, color)` items, or one at a time?
- Do corner contacts connect cells?
- Can one cell appear twice with two colors?

**Brute force:** Take each filled cell as the corner with the smallest `x` and `y`. Try side 1, 2, 3 and so on, and check that every cell of the block has the same color. For the region count, also check that no cell just outside a side of the block has that color. Let $N$ be the number of filled cells and $S \le \sqrt{N}$ the largest side. Rechecking the whole block at each side costs $O(N S^3)$ lookups. Checking only the new row and column costs $O(N S^2)$ for the cell test, which is $O(N^2)$ in the worst case.

**Optimal approach:** Store the cells in a hash map, so that empty space costs nothing. Start a search from each cell that is not yet visited, and move only to side neighbors of the same color. While you walk the region, record its size and its smallest and largest `x` and `y`. The region is a square exactly when the box has width $w$ equal to height $h$, and the size equals $w^2$.

The test is correct for this reason. All cells of the region lie inside its bounding box, and the box holds $wh$ cells. The cells are distinct, so a size of $wh$ means that no cell of the box is missing. With $w = h$ the region is then a full square. The reverse direction is direct, because a full $k$ by $k$ square has a $k$ by $k$ box and $k^2$ cells.

**Why it is optimal:** Any correct method must read all $N$ colors in the worst case. Take many far-apart pairs of adjacent cells with the same color, so the answer is 0. If a method never reads one cell, change that cell's color. The answer becomes 2, and the method cannot see the difference. So $\Omega(N)$ time is needed, and the search uses $O(N)$ expected time.

**Complexity:** Each cell is visited once and checks four neighbors, so the expected time is $O(N)$ with hash lookups. The extra space is $O(N)$ for the visited set and the stack.

**Variants:**

- **Every square counts:** Let `side[c]` be the side of the largest one-color square whose largest-`x`, largest-`y` corner is `c`. Look at the three neighbors with `x` one smaller, `y` one smaller, or both. If all three share the color of `c`, then `side[c] = 1 + min` of their three values. Otherwise it is 1. A corner with value $s$ owns exactly one square of each side from 1 to $s$, so the answer is the sum of all values. The code computes the three neighbors first with an explicit stack and stores each value once. The expected time is $O(N)$ and the space is $O(N)$. Sorting the coordinates and filling the values in that order is shorter to write, but it costs $O(N \log N)$. This is optimal because every cell must be read. Take far-apart solid 2 by 2 blocks, where each block adds 5. Changing the color of one unread cell drops its block to 4.
- **Cells arrive one at a time:** Use union-find with union by size and path halving. Each root keeps its size and bounding box. When a new cell joins neighbors, subtract 1 for each old group that was a square, merge the boxes, and add 1 if the merged group is a square. Each `add` costs amortized $O(\alpha(N))$ operations, with expected constant time per hash lookup.

**Follow-ups:**

1. *Trying candidate squares one by one.* It does well when the largest side is small, because each anchor then stops after a few checks. It also answers the "every square" question directly. The source states a cost of $O(N \cdot S)$ for it. I could not confirm that bound, because the test of one side-$s$ square reads up to $s^2$ cells. Checking only the new row and column still costs $\Theta(N^2)$ on one large solid square. The recurrence above avoids the repeated reads.
2. *Proof of the square test.* Give the box argument from the optimal approach. Also say that the region must be maximal. A 2 by 2 block with one extra same-color neighbor is one region of size 5, and it does not count.
3. *Removal and recoloring.* Union-find does not support splitting a group. The simple fix is to search again only the regions that touch the changed cell, which costs time in proportion to their size. Subtract their old contribution and add the new one. Structures for fully dynamic connectivity have better bounds, but they are much harder to write.
4. *More than one machine.* Split the plane into tiles by coordinate. Each worker finds the regions inside its tile and reports size, box and the colors of its border cells. A second step merges regions that touch across tile borders, adds sizes and combines boxes. Only then do you test for squares.
5. *Testing without an answer key.* Compare with the brute force on many small random grids. Check invariants too: moving all cells by the same offset keeps both counts, and so does swapping `x` and `y`. The region count can never exceed the count of all squares, because each square region is one of those squares.

**Preparation notes from the source:**

- Practice the graph search or union-find on a map of filled cells, so that the unbounded grid does not force a redesign during the round.
- Write an `is_axis_aligned_square(component)` helper in advance. It is true only when the bounding box is square and completely filled.
- Rehearse the trade-off. The source rates the group-first search as good for many small squares. It rates trying candidates first as good for sparse colors and a small largest side.

**Pitfalls:**

- Checking only `width == height` accepts an L shape or a ring. The size test is needed as well.
- Checking only the size against width times height accepts rectangles.
- Allocating a dense array fails when two cells are $10^{12}$ apart.
- A recursive search overflows Python's default limit of 1000 on a long region.
- Testing for the square before the whole region is visited counts squares that are only part of a region.
- Mixing up the two readings gives a different number, so settle it first.

**How to say it in the interview:**

1. "I want to confirm the count. Is a 3 by 3 solid block one square, or fourteen?"
2. "The grid is unbounded, so I store only filled cells in a map from coordinate to color."
3. "I search each same-color region once and keep its size and bounding box."
4. "A region is a square when width equals height and size equals width squared, because then the box has no gaps."
5. "This is linear in the number of filled cells, and every cell must be read anyway."
6. "If you want every square, or if cells arrive over time, I would change the method as follows."
