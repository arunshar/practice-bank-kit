# d008: Restaurant delivery heatmap, solution

The source states the square coverage rule, one example, the diamond variant and a request for speed at larger scale. The circle, the other examples and follow-ups 1 to 6 were written for this bank.

**Clarifying questions:**

- Is the range a square (Chebyshev distance), or can it change to a diamond (Manhattan distance) or a circle? The shape changes the algorithm, so confirm it first.
- Is a cell at exactly distance `r` covered? I assume that it is.
- Does each covered cell receive the full `d`, or is `d` divided among the cells? I assume the full `d`.
- Can a restaurant sit outside the grid and still reach into it? I assume that it cannot, and I raise `ValueError`.
- How large are `n`, the number of restaurants and `r`? Are the deliveries integers?
- Is the list fixed, or do restaurants open and close between reads?

**Brute force:** For each restaurant, visit every covered cell and add `d`. With $m$ restaurants, this costs $O(n^2 + m \cdot \min(n, 2r+1)^2)$ time. It needs $O(n^2)$ space for the output. When ranges are wide, the time grows to $O(m n^2)$. Write it first, because it is a good test oracle for the faster version.

**Optimal approach:** The method is a 2D difference array followed by a 2D prefix sum. It fits the source tags, which are grid, prefix sum and interval aggregation.

The key insight is that a rectangle needs only four marks. Look at one row first. To add `d` to columns `left` through `right`, put `+d` at `left` and `-d` at `right + 1`. A running sum from the left then gives `d` inside the interval and 0 outside it.

The same idea works in two directions. For the rows `top` to `bottom` and the columns `left` to `right`, place these marks:

| Position | Mark |
|---|---|
| `(top, left)` | `+d` |
| `(top, right + 1)` | `-d` |
| `(bottom + 1, left)` | `-d` |
| `(bottom + 1, right + 1)` | `+d` |

The value of a cell is the sum of all marks above it and to its left, including its own position. A cell inside the rectangle sees only the first mark. A cell to the right or below sees marks that cancel to 0.

The steps are these:

1. Create a mark grid with `n + 1` rows and columns, so that the marks at `right + 1` and `bottom + 1` have a place.
2. Clip each square to the grid and place its four marks.
3. Take one running sum over the whole grid. The code keeps the sum of the current row and adds the finished value from the row above. You can also sum all rows first and then all columns, which gives the same result.

In the source example, the first square covers rows 1 to 3 and columns 2 to 4. The second covers rows 3 to 4 and columns 3 to 4 after clipping. They share cells `(3, 3)` and `(3, 4)`, which hold 2 + 4 = 6.

In Example 1, the first restaurant covers rows 0 to 2 and columns 0 to 2. Its marks are `+5` at `(0, 0)`, `-5` at `(0, 3)`, `-5` at `(3, 0)` and `+5` at `(3, 3)`. The second restaurant puts `+2` at `(1, 2)`. Cell `(1, 2)` therefore sees 5 + 2 = 7.

**Why it is optimal:** The output has $n^2$ cells, and the function must write each of them, so any solution needs $\Omega(n^2)$ time. A solution must also read every `d`. If it skipped one, that `d` could change, the restaurant's own cell would need a new value, and the output would stay the same and be wrong. That gives $\Omega(m)$. Together the bound is $\Omega(n^2 + m)$, and the square and diamond methods reach it.

**Complexity:** The square costs $O(n^2 + m)$ time and $O(n^2)$ space. The range `r` does not appear, so wide ranges are no slower than narrow ones.

**Variants:**

1. **Diamond (Manhattan distance, reported by the source):** This turns the grid by 45 degrees. The identity $|a| + |b| = \max(|a+b|, |a-b|)$ turns the diamond into a square. Set $u = x + y$ and $v = x - y$. A cell is covered when both $|u - (i+j)| \le r$ and $|v - (i-j)| \le r$. Run the square method on a $(2n-1) \times (2n-1)$ grid of $(u, v)$, with $n - 1$ added to $v$ so that no index is negative. Then read cell $(x, y)$ from position $(x + y, x - y + n - 1)$. The cost stays $O(n^2 + m)$ time and $O(n^2)$ space, with a constant about four times larger. Some $(u, v)$ positions match no real cell, and the code never reads them.
2. **Circle:** Four marks do not describe a circle. Handle each row alone. In row `x`, the covered columns form one interval around `j` with half width $\lfloor\sqrt{r^2 - (x-i)^2}\rfloor$. Place two marks in each covered row, and then take a running sum along each row. The cost is $O(n^2 + m \cdot \min(n, 2r+1))$ time and $O(n^2)$ space. I do not claim that this is optimal. With 100,000 wide circles on a grid of 1,000 rows, it does up to 100 million row updates, which is slow in plain Python.

The row method also solves the diamond with half width $r - |x - i|$. It is easier to write under time pressure, so it is a sound first answer. It also makes the shape easy to swap, because only the half-width formula changes.

**Follow-ups:**

1. **Busiest cell:** Scan the heatmap once and keep the first strictly larger value. This takes $O(n^2)$ time, and the scan sequence gives the smallest row and then the smallest column on a tie.
2. **Live updates:** With the base method, one change means a new running sum over the grid, which costs $O(n^2)$. A 2D Fenwick tree stores the same corner marks and returns the sum of marks above and to the left of a cell. Adding or removing a restaurant updates four corners, and a read is one sum. Each operation costs $O(\log^2 n)$ time, and the tree uses $O(n^2)$ space. The class also counts the open restaurants, so a removal that matches nothing fails before it damages the totals. If updates come in batches, rebuild the grid once per batch, and each read then costs $O(1)$.
3. **Very large grid:** A grid with one billion rows and columns does not fit in memory. For squares, the values change only at the edges, and $m$ restaurants give at most $2m$ distinct row edges and $2m$ distinct column edges. Coordinate compression keeps only those edges and gives a grid of $O(m^2)$ blocks. If the caller needs only the peak value, sweep over the rows and keep a segment tree over the columns with range add and global maximum. That takes $O(m \log m)$ time and $O(m)$ space. For a few single-cell reads, check each restaurant directly in $O(m)$ time per read.
4. **Fractional demand:** The difference method adds and then subtracts, so floats can leave a small error in cells that should be 0. In Python, `0.1 + 0.2 - 0.1 - 0.2` prints about `2.8e-17`. A very large value can also hide a small one, because `1e16 + 1 - 1e16` gives `0.0`. Scale the demand to integers, for example to tenths of a delivery, and divide at the end. `fractions.Fraction` is exact but slower.
5. **More data than one machine:** The marks simply add, so the work splits well. Each worker turns its restaurants into corner marks and sums them by position. A reduce step adds the marks from all workers. There are at most $(n+1)^2$ positions, whatever the number of restaurants is. Then run one running sum along the rows and a second one along the columns, and each pass splits by row or by column. Retries must not count a record twice, so remove duplicates by restaurant id and day first.
6. **Better model:** It is not realistic if the heatmap should predict the number of deliveries. A restaurant with range `r` adds `d` to each covered cell, so its total grows with the covered area. A better model gives each cell a weight that falls with distance and rises with population. The weights of one restaurant should sum to 1, so that its total stays `d`. Compare both versions with real orders from later days that the model has not seen. The simple sum is still a fair measure of how much delivery activity can reach a cell.
7. **Larger scale (from the source):** Name the cost of the direct loop first, which is $O(m \cdot \min(n, 2r+1)^2)$ for $m$ restaurants. With $m = 100{,}000$ and ranges that cover a grid of side 1,000, that is $10^{11}$ additions. Then replace the loop with four corner marks per restaurant and one running sum, which costs $O(n^2 + m)$ time. Keep the direct loop and compare both versions on small random inputs. If the interviewer then raises `n` or asks for live changes, move to follow-up 3 or 2.

For senior and staff rounds, the source says to expect two follow-ups with working code and passing tests. It does not name them. Follow-ups 1 and 2 are good timed practice, and both are in `solution.py`.

**Preparation from the source:** Practice the four-corner pattern on a small grid until you can write it from memory. In the round, write the direct version first, check it on the example and then refactor.

**Pitfalls:**

- The mark grid needs an extra row and column. Without them, a square that touches the last column raises an index error.
- The negative marks go at `right + 1` and `bottom + 1`. Marks at `right` and `bottom` drop the last covered row and column.
- Clip before you index. An unclipped `i - r` can be negative, and Python then writes to the end of the list without an error.
- `[[0] * n] * n` repeats one row object `n` times. Build each row in its own step.
- Use `math.isqrt` for the circle. It is exact for every integer. `math.sqrt` raises `OverflowError` when `r * r` is too large for a float.
- Do not mix up rows and columns. A test with a restaurant off the diagonal catches this mistake.

**How to say it in the interview:**

1. "I want to confirm that the range is a square that includes its edge, clipped to the grid. I will keep the shape easy to change."
2. "I will first write the direct solution, which adds `d` to every covered cell, and check it on the example. Wide ranges make it cost $m n^2$, so I will keep it as a test oracle."
3. "A square needs only four corner marks. One running sum over the grid then fills in every cell."
4. "I will write the clipping carefully, with one extra row and column, and trace the small example with two restaurants."
5. "This takes $O(n^2 + m)$ time. We must write every cell and read every restaurant, so the bound cannot improve."
6. "For a diamond I turn the coordinates by 45 degrees and reuse the same code. For a circle I mark one interval per row. If restaurants change live, I store the marks in a Fenwick tree."
