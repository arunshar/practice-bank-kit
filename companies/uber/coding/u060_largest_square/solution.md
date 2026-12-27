# Solution: Largest square of ones

This solves the standard form that the source page gives. The candidate's own report says only that the interviewer asked for the largest square area after an earlier problem. That earlier problem was probably u007, so Variant 1 below solves the same change with the u007 rule. Prepare both.

**Clarifying questions:**

- What makes a square valid? It could be all ones, or it could keep the rule of the earlier problem. I assume all ones.
- Do you want the area or the side length? I assume the area.
- Are the cells characters or integers? I assume characters, and I raise `ValueError` for anything else.
- Can the grid be empty, or can rows differ in length? An empty grid gives 0, and uneven rows raise `ValueError`.
- Do tilted squares count? I assume that they do not.
- May I change the grid? I leave it unchanged.

**Brute force:** Let $s = \min(m, n)$. Try every top-left corner and every side length, and check every cell of each square. There are $O(mns)$ squares with up to $s^2$ cells each, so this takes $O(mns^3)$ time and $O(1)$ extra space.

A better version grows the square from each corner and checks only the new row and column. That takes $O(mns^2)$ time. Prefix sums make each check $O(1)$, which gives $O(mns)$ time and $O(mn)$ space.

**Optimal approach:** Let $d(r, c)$ be the side of the largest all-`"1"` square whose bottom-right corner is cell $(r, c)$. If the cell is `"0"`, then $d(r, c) = 0$. If the cell is `"1"`, then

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

**Why it is optimal:** First, the recurrence is correct. Take a `"1"` cell and let $k$ be the minimum of the three neighbor values.

- **At least $k + 1$:** The three squares of side $k$ and the corner cell together cover the whole square of side $k + 1$ that ends at $(r, c)$. When $k = 0$, that square is the cell itself.
- **At most $k + 1$:** Suppose an all-`"1"` square of side $t$ ends at $(r, c)$. It contains a square of side $t - 1$ that ends at each of the three neighbors, so $t - 1 \le k$.

Every nonempty square has exactly one bottom-right corner, so the maximum over all cells misses nothing.

Second, the time matches a lower bound. Take a grid of all `"0"`, where the answer is 0. If an algorithm leaves one cell unread, that cell could be `"1"`, and the answer would be 1. So any correct deterministic algorithm reads all $mn$ cells of that grid. This argument covers time only, and I do not claim that the memory use is the least possible.

**Complexity:** The time is $O(mn)$. The extra space is $O(n)$ for one row of values. A full table would use $O(mn)$ space. At the largest size, 300 by 300, that is 90,000 cell updates. The text version also stores the split input, which takes $O(mn)$ space.

**Variants:**

- **Bounded spread:** Fix a side $s$ and ask whether any square of that side is valid. The maximum of each $s$ by $s$ block comes from two passes of the sliding window maximum. The first pass runs along each row with window $s$. The second pass runs down each column of those results with window $s$. Each pass uses a deque of indices with decreasing values, so it costs $O(mn)$. The minimum works the same way on negated values. A valid square contains valid squares of every smaller side, because removing cells cannot raise the maximum or lower the minimum. So a binary search on $s$ is correct. The total is $O(mn \log \min(m, n))$ time and $O(mn)$ space. In the example with `limit = 2`, side 2 fits because the top-left block holds 1, 2, 2 and 3, and side 3 fails because its spread is 8.
- **Where it is:** Store the corner when a strictly larger side appears. The scan goes row by row. For squares of the same side, the order of bottom-right corners equals the order of top-left corners. So the first square of the final side has the smallest `top`, then the smallest `left`. The top-left corner is $(r - d + 1, c - d + 1)$. The cost does not change.
- **How many squares:** Exactly $d(r, c)$ all-`"1"` squares end at cell $(r, c)$, with sides 1 to $d(r, c)$. The answer is the sum of all $d$ values. For the first example, the rows add up to $2 + 4 + 7 + 2 = 15$. This is LeetCode 1277.
- **Some zeros allowed:** The recurrence does not carry over, because the three smaller squares overlap and their zero counts cannot be combined with a minimum. Build 2D prefix sums of the zeros, so the count in any square takes $O(1)$ time. Keep the best side so far. At each top-left corner, grow the side while the next larger square fits and stays inside the limit. A square within the limit contains smaller ones within the limit, so the growth never stops too early. The side grows at most $\min(m, n)$ times in total, so the time is $O(mn)$. The space is $O(mn)$.
- **Largest rectangle:** One number per cell is not enough, because a tall thin rectangle and a short wide one can end at the same cell. For each row, keep the height of the run of `"1"` cells that ends there. Then find the largest rectangle under those bars with a stack of increasing heights. Each bar is pushed once and popped at most once, so a row costs $O(n)$. The total is $O(mn)$ time and $O(n)$ space. This is LeetCode 85.
- **Rows arrive one at a time:** The base method already reads each row once and stores one row of values, so it works on an iterator. The base function calls this version.

**Follow-ups:**

1. **Can you prove it?** Use the two bounds above. The three squares plus the corner cover the larger square, which gives the lower bound. Every larger square contains the three smaller ones, which gives the upper bound.
2. **Very wide or very tall grid:** Keep one value per cell of the shorter side. If the grid is in memory and has fewer rows than columns, scan column by column. The recurrence is symmetric, so the answer is the same, and the extra space is $O(\min(m, n))$. If the rows come from a stream, the scan must follow the rows, and this method keeps $O(n)$ values.
3. **Many sub-rectangle queries:** Compute $d$ once and build a 2D sparse table for range maximum over $d$. That table takes $O(mn \log m \log n)$ time and space. For a query, binary search the side $t$. A square of side $t$ fits when some cell inside the query has $d \ge t$, lies at least $t - 1$ rows below the query's first row, and lies at least $t - 1$ columns right of its first column. Each test is one $O(1)$ range maximum, so a query takes $O(\log \min(m, n))$ time. The search is valid because a fitting square contains a fitting square of every smaller side.
4. **Several cores:** Cells on the same anti-diagonal do not depend on each other, so they can run in parallel. In practice I would split the grid into tiles and process the tiles by anti-diagonal, which means less waiting between threads. Another way is to split the grid into bands of rows. Each band then needs the last row of $d$ from the band above, so the bands run as a pipeline.
5. **Testing without an answer key:** Compare against the brute force on small random grids with different densities of `"1"`. Also check properties. Transposing or flipping the grid must not change the area. Turning a `"0"` into a `"1"` must not lower it. The variant with `max_zeros = 0` must match the base problem.
6. **The rule becomes "values within a limit":** The bottom-right-corner recurrence no longer works, because the neighboring squares can each be valid while their union is not. The grid `[[1, 9], [9, 1]]` with `limit = 1` shows this. Every single cell is valid, so the recurrence would give side 2, but the 2 by 2 square has spread 8. The monotone property still holds, so I can still binary search on the side. I replace the recurrence with a sliding window maximum and minimum, which is the two-deque idea from u007 used once per direction.

**Pitfalls:**

- Assuming the all-ones rule when the interviewer said only "largest square". Ask which rule applies before coding.
- Using `limit = 0` on a 0 and 1 grid as if it were the base problem. That also accepts a square of all zeros.
- Returning the side length when the question asks for the area.
- Testing `if cell:` on characters. The string `"0"` is true in Python, so every cell would count as a one.
- Taking the minimum of only two neighbors. The grid `["011", "111", "111"]` shows the error, because the up-left value is needed.
- Overwriting the up-left value in the one-row version before it is used.
- Forgetting to write 0 for a `"0"` cell in the one-row version, so an old value stays.
- Building the table with `[[0] * n] * m`, which makes every row the same list.
- Reading index `-1` at the first row or column. Python then returns a value from the far end and raises no error.

**How to say it in the interview:**

1. "I will confirm that a valid square means all ones, that cells are characters, that you want the area, and that an empty grid gives 0."
2. "The brute force tries every corner and every side, and it repeats a lot of work on overlapping squares."
3. "I will define the value of a cell as the side of the largest square that ends there. If the cell is a one, its value is one plus the smallest of the three neighbor values."
4. "This holds because the three smaller squares and the corner cover the larger square, and any larger square contains all three."
5. "I will code it with one row and a saved up-left value. Then I will trace the third row of the example by hand."
6. "The time is $O(mn)$, and every cell must be read in the worst case. The space is $O(n)$. If you want the position or the number of squares, I can read both from the same values."
