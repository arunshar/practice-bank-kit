# g155 solution: Count the same-color squares in a grid

The source tags this question with grid and dynamic programming. Its summary hints at the idea below, which looks at each cell as the bottom-right corner of a square. The proof, the code and the variants are mine.

**Clarifying questions:**

- Does a single cell count as a square? I assume yes.
- Do I count every color, or one given color? LC 221 looks at one value only. Here I count every color.
- Do you want the count, the largest side, or both? The same table gives both.
- Does the whole square need one color, or only its border? I assume the whole square.
- How large is the grid, and does it fit in memory?

Let $R$ be the number of rows, $C$ the number of columns, and $m = \min(R, C)$.

**Brute force:** Try every top-left cell and every side, and check every cell of the block. There are $O(RCm)$ blocks with up to $m^2$ cells each, so this takes $O(RCm^3)$ time and $O(1)$ extra space. It is a good test for small grids.

**Optimal approach:** Let `side[r][c]` be the side of the largest one-color square whose bottom-right corner is the cell $(r, c)$.

- **Base case:** In the first row and the first column, `side` is 1.
- **Different colors:** If the cell, its left neighbor, its upper neighbor and its upper-left neighbor do not all share one color, `side` is 1.
- **Same color:** Otherwise `side` is 1 plus the smallest `side` value of those three neighbors.

A cell with `side` equal to $s$ is the bottom-right corner of exactly $s$ one-color squares, with sides $1, 2, \dots, s$. The count is therefore the sum of the table. The largest side is the maximum of the table. Each row needs only the row above it, so the code keeps one earlier row of colors and one earlier row of sides.

**Why it is correct:** Suppose the four cells share one color, and let $t$ be the smallest of the three neighbor values.

1. *The square of side $t + 1$ works.* Each neighbor ends a one-color square of side $t$. Together with the cell $(r, c)$, these three squares cover the whole block of side $t + 1$. The three neighbors share one color, so the block has one color.
2. *No larger square works.* If $(r, c)$ ends a one-color square of side $k \ge 2$, then that square contains a square of side $k - 1$ that ends at each of the three neighbors. So $k - 1 \le t$.

If the four cells do not share one color, no square of side 2 or more can end at $(r, c)$, because it would contain all four.

**Complexity:** Each cell takes $O(1)$ work, and there is no setup beyond one row of ones. Time is $O(RC)$ in total, which includes reading the input. Extra space is $O(C)$. This assumes that two colors can be compared in $O(1)$ time. When the whole grid is in memory and $R < C$, reading it by columns lowers the space to $O(m)$.

**Why it is optimal:** Take an $n \times n$ grid of one color with $n \ge 2$. Changing any single cell to a new color lowers both the count and the largest side. A correct method must therefore read all $n^2$ cells of this grid. So no method beats $O(RC)$ time in the worst case.

**Variants:**

1. **Count by size:** Count how many cells have each `side` value. A cell with `side` equal to $s$ also ends a square of every smaller side, so add the counts from the largest side down to the smallest. Time is $O(RC)$ and extra space is $O(C + m)$, which is $O(C)$.
2. **Rectangles:** The smallest-neighbor rule does not extend to rectangles, because one corner can end many shapes that do not contain each other.
   - *Heights:* For each cell, keep the number of cells of its color that run straight up from it, with the cell itself included.
   - *Count for one corner:* Fix the bottom-right corner $(r, c)$. For each left edge in the same color run of the row, the number of possible rectangles is the smallest height between that edge and $c$. The answer for the corner is the sum of these numbers.
   - *Stack:* Keep a stack of strictly increasing heights, each with the number of left edges that it serves. A new height removes every entry that is at least as tall and takes over its edges. A running total holds the sum. Clear the stack and the total when the color changes along the row.
   - *Cost:* Each cell enters and leaves the stack at most once, so time is $O(RC)$ and extra space is $O(C)$.

**Follow-ups:**

1. **Rows arrive one at a time:** The code already reads the rows in order and keeps one earlier row. It needs $O(C)$ memory for any number of rows.
2. **Position of one largest square:** When `side[r][c]` beats the best value so far, store $(r, c)$ and the side $s$. The top-left corner is $(r - s + 1, c - s + 1)$. Time and space do not change.
3. **Only one given color:** Set `side` to 0 for every cell of another color, and use the same rule for the rest. This is LC 221 for the largest side and LC 1277 for the count.
4. **Size of the count:** An $n \times n$ grid of one color has $n(n+1)(2n+1)/6$ squares. This passes the signed 32-bit limit of $2^{31} - 1$ at $n = 1861$. Python integers do not overflow, and a 64-bit integer is the safe choice in other languages.

**Pitfalls:**

- **Comparing only the sides:** In the grid `RRR`, `RRR`, `RRB`, the last cell has three neighbors that end larger blocks. Its own color differs, so its value is 1.
- **Forgetting the upper-left neighbor:** In the grid `BR`, `RR`, the other three cells match, but the block is not a square of one color.
- **Using 0 for a mismatch:** LC 221 uses 0 there, because such a cell holds the wrong value. Here every cell has some color, so the value is 1.
- **Overwriting the upper-left value:** With a single array, the value from the row above is lost before the next cell needs it. Use two rows, or save that value first.
- **Returning the area:** LC 221 asks for the area. The source asks for the side.

**How to say it in the interview:**

1. "I look at each cell as the bottom-right corner and ask how large a one-color square can end there."
2. "If the cell matches its left, upper and upper-left neighbors, the answer is 1 plus the smallest of their three values. Otherwise it is 1."
3. "A value of $s$ means that exactly $s$ squares end at this cell, so the sum is the count and the maximum is the largest side."
4. "On the grid `RRB`, `RRB`, `BBB`, only the middle cell gets the value 2. The sum is 10, and the largest side is 2."
5. "I visit each cell once and keep one earlier row, so this is $O(RC)$ time and $O(C)$ extra space."
