# c028 solution: matrix pass that keeps the border, then sums of k by k blocks

The report says that task 2 should be solved with a 2D prefix sum. It gives no update rule for task 1 and no examples, so nothing in the source could be checked against the code.

**Clarifying questions:**

- What change does task 1 apply to a cell, and does the new value depend on neighbours?
- Should task 1 edit the matrix in place or return a new one?
- Do the k by k blocks overlap, or are they side by side tiles?
- What should I return when `k` is larger than the matrix?
- Can values be negative, and how large can they get?

**Brute force:** Task 1 needs only a direct double loop. For task 2, visit each of the $(m-k+1)(n-k+1)$ block positions and add its $k^2$ cells. The time is $O((m-k+1)(n-k+1)k^2)$. With $m = n = 1000$ and $k = 500$, that is about $6 \times 10^{10}$ additions.

**Optimal approach:**

- **Task 1:** Loop over rows $1$ to $m-2$ and columns $1$ to $n-2$. The border is never written, so no `if` is needed in the loop. Both ranges are empty when the matrix is too thin to have an inside.
- **Task 2, key insight:** Neighbouring blocks share most of their cells, so the brute force adds the same cells again and again. Any block can be written with four rectangles that all start at the top left corner of the matrix. Those corner rectangles can be computed once.
- **Table:** Let $P[r][c]$ be the sum of the first $r$ rows and first $c$ columns. Row 0 and column 0 of $P$ are zero. Each new entry is $P[r+1][c+1] = P[r][c+1] + (\text{sum of row } r \text{ up to column } c)$.
- **Query:** The block at $(r, c)$ has the sum

$$P[r+k][c+k] - P[r][c+k] - P[r+k][c] + P[r][c].$$

The second term removes the part above the block, and the third removes the part to its left. The area above and to the left was then removed twice, so the last term adds it back once.

In the example with $k = 2$, the block at $(1, 0)$ is $P[3][2] - P[1][2] - P[3][0] + P[1][0] = 17 - 1 - 0 + 0 = 16$.

**Why it is optimal:** Suppose that $k \le \min(m, n)$. Every cell then lies in at least one block. If an algorithm skips a cell, changing that cell changes at least one correct answer, but the algorithm would return the same output. So every correct algorithm reads all $mn$ cells, and $O(mn)$ time cannot be improved by more than a constant factor. For task 1, each of the $(m-2)(n-2)$ inner cells needs its own call to the rule, because the rule is an unknown function.

**Complexity:**

| Function | Time | Extra memory beyond the output |
|---|---|---|
| `apply_to_inner` | $O(mn)$ | $O(1)$ |
| `block_sums` | $O(mn)$ | $O(mn)$ |
| `replace_with_block_sums` | $O(mn)$ | $O(mn)$ |
| `tile_sums` | $O(mn)$ | $O(k)$ for the row slices |
| `largest_block` | $O(mn)$ | $O(mn)$ |
| `block_sum_rows` | $O(mn)$ | $O(kn)$ |
| `RectangleSums` | $O(mn)$ to build, $O(1)$ per query | $O(mn)$ |

These counts treat one addition as constant time. The shape check costs $O(m)$.

**Variants:**

1. **Write the sums back:** Compute all block sums first and write them afterwards. The block at $(r, c)$ is centred on $(r + \lfloor k/2 \rfloor, c + \lfloor k/2 \rfloor)$, so each result row is copied in with that shift.
2. **Blocks that do not overlap:** Tiles share no cells, so adding each tile directly reads each cell at most once. The prefix table is not needed.
3. **Largest block:** Scan the block sums in row order and replace the best only on a strictly larger sum. The strict comparison gives the tie rule for free. Start from `None`, because a start value of 0 fails when every sum is negative.
4. **Rows arrive one at a time:** Keep the last $k$ rows and one running sum per column over those rows. When a row arrives, subtract the row that leaves and add the new one. Then slide a window of width $k$ along the column sums. If the matrix is already in memory, the stored rows are not needed, and the extra memory falls to $O(n)$.
5. **Any rectangle, many queries:** The same table answers any rectangle with four lookups. The public method includes all four edges, so it adds 1 to `bottom` and `right` before it uses the half-open helper.

**Follow-ups:**

1. **The unknown third task:** I would guess a task that uses the block sums. Good candidates are the largest block, sums written back into the inner cells, or many rectangle queries. All three reuse the table from task 2, which is why I keep the table and the four-corner lookup in separate helpers. This is a guess, and the report does not confirm it.
2. **Rules that use neighbours:** An in-place loop would read some cells that were already changed. The simplest fix is to read from a copy and write to the original. For a 3 by 3 rule it is enough to save the old version of the previous row and of the current row, because the row below has not been changed yet. That takes $O(n)$ extra memory.
3. **Number types:** Python integers do not overflow. In C++ the table can hold a sum of $mn$ cells, so I use `int64_t` even when the cells are `int`. With $10^6$ cells of size up to about $2.1 \times 10^9$, the sum stays near $2.1 \times 10^{15}$, which fits. Floating-point cells have a different problem. Subtracting two large prefix values loses low digits, so a small block far from the corner can be inaccurate. Adding each block's cells directly or resetting the running sums from time to time limits the error.
4. **Updates between queries:** One changed cell can change up to $mn$ entries of the prefix table. A 2D Fenwick tree (binary indexed tree) supports both a cell update and a rectangle query in $O(\log m \log n)$. If updates come in rare batches, rebuilding the table once per batch is simpler. If queries are rare, I would keep the plain matrix and add cells on demand.
5. **Large matrices on real hardware:** Store the matrix in one contiguous array and scan it row by row, so that memory is read in order. The column-sum method keeps its working set small, and its column update is a simple loop that a compiler can vectorize. For several threads, split the block positions into horizontal bands. Each band also reads the $k - 1$ rows below it, and the threads share no written data. In Python, NumPy's `cumsum` along both axes with four slices does the same work in compiled code.

**Pitfalls:**

- A table without the extra zero row and column needs special cases at the edges. In Python a missed case reads index `-1` and silently returns a wrong number.
- The result has $m - k + 1$ rows and $n - k + 1$ columns. Forgetting the `+ 1` drops the last block, and it returns nothing when $k$ equals the matrix size.
- Mixing up rows and columns stays hidden on square matrices, so test a matrix that is not square.
- `[[0] * n] * m` creates one row object that appears `m` times. Writing to one row then changes all of them.
- Forgetting to add back the twice-removed corner still gives correct sums in the first row and the first column, so test a block away from both edges.

**How to say it in the interview:**

1. "Before I code, I want to confirm the update rule, whether blocks overlap, and what to return when k is too large."
2. "For the first task I loop only over the inner rows and columns, so the border is never written. Thin matrices fall out as empty loops."
3. "For the second task, the direct way adds k squared cells per block. Neighbouring blocks share most cells, so I will compute sums from the top left corner once."
4. "Each block is then four lookups. I subtract the part above and the part to the left, and I add the corner back because I removed it twice."
5. "I will check a 3 by 4 matrix with k equal to 2 by hand, then k equal to 1, the exact fit, and k too large."
6. "This takes time proportional to the matrix size, and we must read every cell anyway. If memory matters, I can keep column sums instead of the full table."

**Time plan:** The candidate in this report spent too long on the earlier parts, did not finish task 2 and did not pass the round. The interviewer also asked detailed resume questions first. Aim to finish task 1 in about five minutes, so that task 2 and the third task get most of the time.
