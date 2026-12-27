# w018 solution: Count upright and inverted fertile pyramids

**Clarifying questions:**

- Does a single fertile cell count? It does not, because the height must be at least 2.
- Do nested and overlapping pyramids each count? They do. Direction, apex and height identify a pyramid.
- May a pyramid touch the border of the grid? It may, but no cell may fall outside.
- Do you want one total, or one count per direction? The base problem wants one total.
- May I assume a clean rectangle of 0 and 1? The code here checks the input and raises `ValueError`.

**Brute force:** Take every fertile cell as an apex and add one row at a time. Stop at the first row that leaves the grid or holds a 0. Add 1 for each height of at least 2 that you reach. Then repeat with the rows growing upward. A pyramid of height $h$ has $h^2$ cells, so one apex can cost $O(\min(m,n)^2)$. The total is $O(mn \cdot \min(m,n)^2)$ time and $O(1)$ extra space, which is too slow for a full 1000 x 1000 grid.

**Optimal approach:** The key insight is that the tallest pyramid at an apex tells you the count for that apex. If the tallest height is $h$, then every height from 2 to $h$ also works, because a shorter pyramid is the top part of the taller one. The apex adds $h - 1$ to the answer.

A big pyramid is also built from smaller ones. An upright pyramid of height $h + 1$ at $(i, j)$ is its apex plus three pyramids of height $h$ that start at $(i+1, j-1)$, $(i+1, j)$ and $(i+1, j+1)$. This gives a recurrence for a fertile cell that is not in the last row or a border column:

$$H(i,j) = 1 + \min\big(H(i+1,j-1),\; H(i+1,j),\; H(i+1,j+1)\big)$$

A barren cell has $H = 0$. A fertile cell in the last row or in a border column has $H = 1$, because a row of width 3 would not fit below it. Work from the bottom row up and add $H - 1$ for each fertile cell. For inverted pyramids, run the same pass from the top row down. Each row needs only the row before it, so two short lists are enough.

**Why it is correct:** Take the three pyramids of height $h$. At depth $k$ they cover columns $j-1-k$ to $j-1+k$, $j-k$ to $j+k$, and $j+1-k$ to $j+1+k$. Together these cover columns $j-1-k$ to $j+1+k$ with no gap, which is exactly row $k+1$ of the pyramid at $(i,j)$. So the larger pyramid is fertile if and only if its apex and the three smaller pyramids are fertile.

**Why it is optimal:** The method takes $O(mn)$ time, and a correct algorithm must sometimes read every cell. Consider a full field of ones with $m \ge 2$ and $n \ge 3$. Every cell belongs to some pyramid of height 2, because it can sit in a row of three that has a fertile neighbor row above or below. Changing any one cell to 0 therefore lowers the count. An algorithm that skips a cell cannot tell these two fields apart, so the worst case needs $\Omega(mn)$ reads. When $m = 1$ or $n \le 2$, the answer is 0.

**Complexity:** The time is $O(mn)$. The extra space is $O(n)$. The solution shown in the source stores two full tables and uses $O(mn)$ space, which is also a fine first answer.

**Variants:**

- **Variant 1, both directions:** The two passes already give separate totals, so the function returns them as a pair.
- **Variant 2, minimum height $t$:** An apex with tallest height $h \ge t$ adds $h - t + 1$. The time does not change.
- **Variant 3, rows arrive once from the top:** Inverted pyramids need no change, because their pass already runs from the top. The upright pass runs the wrong way, so index each upright pyramid by the center of its base. Let $B(i,j)$ be the tallest upright pyramid whose base is centered at $(i,j)$. Let $a(i,j)$ be the largest $w$ such that all cells from $j-w+1$ to $j+w-1$ in row $i$ are fertile, or 0 for a barren cell. A pyramid of height $h$ is a base with $a \ge h$ on top of a pyramid of height $h - 1$ centered one row higher. So $B(i,j) = \min\big(a(i,j),\; B(i-1,j) + 1\big)$, with $B = 0$ above the first row. Two sweeps over the row give $a$. Every height from 2 to $B(i,j)$ works at that base, so the cell adds $B(i,j) - 1$. The time is $O(mn)$ and the memory is $O(n)$.

**Follow-ups:**

1. **Tallest pyramid:** Keep the maximum of $H$ and the cell where it occurs, in both passes. The time stays $O(mn)$. Agree on a rule for ties, such as the first apex in row order.
2. **List every pyramid:** For each apex, yield (direction, apex, height) for heights 2 to $H$. The time is $O(mn + K)$ for $K$ pyramids. $K$ can be far larger than $mn$, so I would return a generator, or return only the apex and its tallest height.
3. **One cell changes:** Store both tables. If cell $(r,c)$ changes, only upright apexes $(i,j)$ with $i \le r$ and $|j - c| \le r - i$ can change. Recompute those cells row by row going up, and adjust the total by each difference. Stop when a whole row shows no change, because the rows above depend only on it. Do the mirrored work for inverted pyramids. This is fast when pyramids are short, but the worst case is still $O(mn)$.
4. **Several cores or a GPU:** Cells in one row do not depend on each other, so each row can be computed in parallel. The rows of one pass must still run in order, which leaves $m$ steps. The two directions are independent and can run at the same time. In NumPy, each step is a minimum over three shifted copies of the previous row. With column strips on several workers, each worker needs one border value from each neighbor per row.
5. **Size of the answer:** A full field gives the largest count, because adding a fertile cell never removes a pyramid. An apex in a full field has $\min(r, c, n-1-c)$ pyramids, where $r$ is the number of rows below it. The sum for a 1000 x 1000 field over both directions is 415,667,000. That is below $2^{31} - 1 = 2{,}147{,}483{,}647$, so a signed 32-bit integer is enough at these limits. I would use 64 bits if the limits could grow.

**Pitfalls:**

- Adding $H$ in place of $H - 1$ counts single cells as pyramids.
- Giving a border cell height 0 is wrong. It has height 1, and its neighbors need that value.
- In Python, `previous[col - 1]` at column 0 silently reads the last column. The loop must skip the border columns.
- Leaving out the middle cell of the three gives a wrong count when only the cell under the apex is barren (Example 4).
- Updating one list in place destroys the left neighbor's old value before you read it. Use a second list or save that value.
- Running both passes in the same row order counts one direction twice.
- The report cites "LeetCode 202", which does not match this problem's number (2088). Prepare the pattern, and do not count on this exact question.

**How to say it in the interview:**

1. "I will confirm the rules first. The minimum height is 2, nested pyramids each count, and nothing may leave the grid."
2. "The brute force grows a pyramid from every cell. It checks the same cells many times."
3. "If the tallest pyramid at an apex has height h, that apex gives h minus 1 pyramids. So I only need the tallest height for each cell."
4. "A pyramid of height h plus 1 is one apex on top of three overlapping pyramids of height h. So the height is 1 plus the minimum of the three cells below, and border cells stay at 1."
5. "I run this from the bottom up for upright pyramids and from the top down for inverted ones. The time is O(mn), and I keep only one previous row."
6. "I will trace the 2 by 4 example. The bottom row has heights 1, 1, 1, 1. The two fertile top cells get height 2, so they add 1 each. The inverted pass adds 0, and the answer is 2."
