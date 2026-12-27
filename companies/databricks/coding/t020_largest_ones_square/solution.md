# Solution: Largest square and rectangle of ones

Only a one-sentence summary was available, so this solves the standard form of both parts. The answer is adapted from the amazon bank (a135).

**Clarifying questions:**

- Do you want the area or the side length? I assume the area.
- Are the cells characters or integers? The code accepts both, and it raises `ValueError` for anything else.
- Can the grid be empty, or can rows differ in length? An empty grid gives 0, and uneven rows raise `ValueError`.
- Do tilted shapes count? I assume that they do not.
- Can the rectangle be a square? I assume that it can.
- May I change the grid? I leave it unchanged.

**Brute force:** The square comes first. Let $s = \min(m, n)$. Try every top-left corner and every side length, and check every cell of each square. There are $O(mns)$ squares with up to $s^2$ cells each, so this takes $O(mns^3)$ time and $O(1)$ extra space.

A better version grows the square from each corner and checks only the new row and column. That takes $O(mns^2)$ time. Prefix sums make each check $O(1)$, which gives $O(mns)$ time and $O(mn)$ space.

For the rectangle, there are $O(m^2n^2)$ choices of two opposite corners. Prefix sums check each one in $O(1)$, so this takes $O(m^2n^2)$ time and $O(mn)$ space.

**Optimal approach:** The square needs one number per cell, and the rectangle needs a stack.

*Part 1, the square.* Let $d(r, c)$ be the side of the largest all-ones square whose bottom-right corner is cell $(r, c)$. If the cell is 0, then $d(r, c) = 0$. If the cell is 1, then

$$d(r, c) = 1 + \min\big(d(r-1, c),\; d(r, c-1),\; d(r-1, c-1)\big).$$

Values outside the grid count as 0. The answer is the largest $d$, squared.

The key insight is that a large square is made of overlapping smaller ones. A square of side $k + 1$ that ends at $(r, c)$ is the corner cell plus three squares of side $k$. Those squares end above it, to its left, and diagonally up and left. The weakest of the three sets the limit.

This is the table of $d$ for the first example.

| Row | Cells | $d$ |
|---|---|---|
| 0 | `10100` | 1 0 1 0 0 |
| 1 | `10111` | 1 0 1 1 1 |
| 2 | `11111` | 1 1 1 2 2 |
| 3 | `10010` | 1 0 0 1 0 |

The largest value is 2, so the area is 4.

Each row needs only the row above it. The code keeps one list and saves the old value of the up-left cell before it is overwritten.

*Part 2, the rectangle.* One side length per cell is not enough here, because a tall thin rectangle and a short wide one can end at the same cell. Fix the bottom row of the rectangle instead. For each column, let $h(c)$ be the length of the unbroken run of ones in that column that ends at this bottom row. An all-ones rectangle on this bottom row is a rectangle that fits under the bars $h(0), \dots, h(n-1)$.

The best rectangle under a row of bars is as tall as its lowest bar. So it is enough to know, for each bar, how far it can stretch left and right before a lower bar stops it. A stack of open bars with increasing heights gives both limits:

- Each stack entry holds a height and the first column where that height still fits.
- When a new bar is not taller than the top entry, that entry cannot continue. Pop it and measure its height times the distance from its start to the current column.
- The new bar then starts where the last popped entry started, because everything in between was at least as tall.
- A final bar of height 0 closes all entries that remain.

For the first example, the bars at row 2 are 3, 1, 3, 2, 2. The bar of height 2 at column 3 pops the bar of height 3 and takes over its start at column 2. The equal bar at column 4 pops it and takes over the same start. The final bar of height 0 then closes it at column 5. It covers columns 2 to 4, so the area is $2 \cdot 3 = 6$.

**Why it is optimal:** First, the square recurrence is correct. Take a cell that holds 1 and let $k$ be the minimum of the three neighbor values.

- **At least $k + 1$:** The three squares of side $k$ and the corner cell together cover the whole square of side $k + 1$ that ends at $(r, c)$. When $k = 0$, that square is the cell itself.
- **At most $k + 1$:** Suppose an all-ones square of side $t$ ends at $(r, c)$. It contains a square of side $t - 1$ that ends at each of the three neighbors, so $t - 1 \le k$.

Every nonempty square has exactly one bottom-right corner, so the maximum over all cells misses nothing.

The rectangle method is also correct. Take a rectangle of the largest area, and let row $r$ be its bottom row.

- Its height equals the lowest bar above its columns at row $r$. A lower bar would put a 0 inside it, and if all bars were taller, it could grow by one row.
- The bars just outside it on both sides are lower than its height, or the grid ends there. Otherwise it could grow wider.
- So its columns are exactly the stretch of its lowest bar. If several bars tie for lowest, each later one pops the one before and takes over its start. The last of them is measured over the full width.

Every measured shape is all ones, so no measured area is too large.

Second, the time matches a lower bound. Take a grid of all zeros, where the answer is 0. If an algorithm leaves one cell unread, that cell could be 1, and the answer would be 1 for both parts. So any correct deterministic algorithm reads all $mn$ cells of that grid. This argument covers time only, and I do not claim that the memory use is the least possible.

**Complexity:** Both parts take $O(mn)$ time and $O(n)$ extra space. The square keeps one row of values. The rectangle keeps one row of heights and a stack of at most $n + 1$ entries. Each bar is pushed once and popped at most once, so a row costs $O(n)$.

**Variants:**

- **Where the square is:** Store the corner when a strictly larger side appears. The scan goes row by row. For squares of the same side, the order of bottom-right corners equals the order of top-left corners. So the first square of the final side has the smallest `top`, then the smallest `left`. The top-left corner is $(r - d + 1, c - d + 1)$. The cost does not change.
- **How many squares:** Exactly $d(r, c)$ all-ones squares end at cell $(r, c)$, with sides 1 to $d(r, c)$. The answer is the sum of all $d$ values. For the first example, the rows add up to $2 + 4 + 7 + 2 = 15$. This is LeetCode 1277.
- **Some zeros allowed:** The recurrence does not carry over, because the three smaller squares overlap and their zero counts cannot be combined with a minimum. Build 2D prefix sums of the zeros, so the count in any square takes $O(1)$ time. Keep the best side so far. At each top-left corner, grow the side while the next larger square fits and stays inside the limit. A square within the limit contains smaller ones within the limit, so the growth never stops too early. The side grows at most $\min(m, n)$ times in total, so the time is $O(mn)$. The space is $O(mn)$.
- **Where the rectangle is:** A popped entry with height $h$ and start $c_0$, closed at column $c$ while the bottom row is $r$, is the rectangle $(r - h + 1, c_0, h, c - c_0)$. The proof above shows that every rectangle of the largest area is measured. So taking the smallest `(top, left, height)` among those of equal area settles the ties. "First found wins" would be wrong here, because a tall rectangle with a smaller `top` can finish in a later row. The cost does not change.
- **Rows arrive one at a time:** The base method already reads each row once and stores one row of values, so it works on an iterator. The function for Part 1 calls this version. The rectangle method also needs only one pass over the rows.

**Follow-ups:**

1. **Can you prove it?** Use the two bounds above. The three squares plus the corner cover the larger square, which gives the lower bound. Every larger square contains the three smaller ones, which gives the upper bound.
2. **Very wide or very tall grid:** Keep one value per cell of the shorter side. If the grid is in memory and has fewer rows than columns, scan column by column. The recurrence is symmetric, so the answer is the same, and the extra space is $O(\min(m, n))$. If the rows come from a stream, the scan must follow the rows, and this method keeps $O(n)$ values.
3. **Many sub-rectangle queries:** Compute $d$ once and build a 2D sparse table for range maximum over $d$. That table takes $O(mn \log m \log n)$ time and space. For a query, binary search the side $t$. A square of side $t$ fits when some cell inside the query has $d \ge t$, lies at least $t - 1$ rows below the query's first row, and lies at least $t - 1$ columns right of its first column. Each test is one $O(1)$ range maximum, so a query takes $O(\log \min(m, n))$ time. The search is valid because a fitting square contains a fitting square of every smaller side.
4. **Several cores:** Cells on the same anti-diagonal do not depend on each other, so they can run in parallel. In practice I would split the grid into tiles and process the tiles by anti-diagonal, which means less waiting between threads. Another way is to split the grid into bands of rows. Each band then needs the last row of $d$ from the band above, so the bands run as a pipeline.
5. **Testing without an answer key:** Compare against the brute force on small random grids with different densities of ones. Also check properties. Transposing or flipping the grid must not change the area. Turning a 0 into a 1 must not lower it. The variant with `max_zeros = 0` must match Part 1. The rectangle area must be at least the square area, and it must not change when the grid is transposed.
6. **Can the square method solve the rectangle?** Not unchanged. The square works because one number describes every all-ones square that ends at a cell, since the smaller ones sit inside the largest one. Rectangles that end at a cell have no single largest one that contains the rest. In `["01", "11"]`, the 1 by 2 and the 2 by 1 rectangles both end at the last cell, and neither contains the other. The part that does carry over is the row-by-row scan with one stored value per column.
7. **Why is the rectangle code linear in the number of cells?** The inner `while` loop looks costly, but each pop removes an entry that was pushed once in the same row. A row has $n + 1$ pushes, counting the final 0, so it has at most $n + 1$ pops. The total over $m$ rows is $O(mn)$.

**Pitfalls:**

- Returning the side length when the question asks for the area.
- Testing `if cell:` on characters. The string `"0"` is true in Python, so every cell would count as a one. The code turns each cell into an integer first.
- Forgetting the final bar of height 0, so bars that reach the last column are never measured.
- Starting the new bar at its own column after pops. It must start where the last popped bar started.
- Worrying about equal bars. Popping on `>=` or only on `>` gives the same largest area. With `>=` the last equal bar is measured at full width, and with `>` the first one is.
- Taking the minimum of only two neighbors. The grid `["011", "111", "111"]` shows the error, because the up-left value is needed.
- Overwriting the up-left value in the one-row version before it is used.
- Forgetting to write 0 for a cell that holds 0 in the one-row version, so an old value stays.
- Building the table with `[[0] * n] * m`, which makes every row the same list.
- Reading index `-1` at the first row or column. Python then returns a value from the far end and raises no error.

**How to say it in the interview:**

1. "I will confirm the cell type, that you want the area, and that an empty grid gives 0."
2. "For the square, the brute force tries every corner and every side, and it repeats a lot of work on overlapping squares."
3. "I will define the value of a cell as the side of the largest square that ends there. If the cell is a one, its value is one plus the smallest of the three neighbor values."
4. "This holds because the three smaller squares and the corner cover the larger square, and any larger square contains all three."
5. "I will code it with one row and a saved up-left value, and trace the third row by hand. The time is $O(mn)$ and the space is $O(n)$. Every cell must be read in the worst case."
6. "For the rectangle, I fix the bottom row and turn the columns above it into bars. A stack of increasing heights gives the widest stretch of each bar. Each bar is pushed and popped at most once, so the time stays $O(mn)$ and the space stays $O(n)$."
