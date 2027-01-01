# p141: Find a value in a matrix whose rows continue one sorted order

**Clarifying questions:**

- Does each row start strictly above the end of the row before it? Yes. This is the fact that makes one search enough.
- Can values repeat inside a row? Yes, the rows are non-decreasing.
- Do you want a yes or no answer, or a position? Yes or no.
- Can the matrix be empty? The limits say no, but I handle it in one line.
- May I trust the order? Yes. A check would read all cells and break the time limit.

**Brute force:** Compare the target with every cell. This takes $O(mn)$ time and $O(1)$ extra space, which is up to 10,000 comparisons here. A binary search in every row takes $O(m \log n)$. Both miss the required $O(\log(mn))$.

**Optimal approach:** Write the rows one after another. The two rules say that the result is a single sorted list with $mn$ values. So run one ordinary binary search on that list, without building it.

The key insight is the index arithmetic. Position $p$ of the joined list is the cell in row $\lfloor p/n \rfloor$ and column $p \bmod n$.

1. Keep a half-open range `[low, high)` of positions that can still hold the target. It starts as `[0, m * n)`.
2. Read the cell at the middle position.
3. If it equals the target, return `True`.
4. If it is smaller, continue with `[middle + 1, high)`. If it is larger, continue with `[low, middle)`.
5. An empty range means that the target is absent.

Here is the run on the source matrix, which has 12 cells and $n = 4$:

| Range | Middle | Cell | Value | Target 3 | Target 13 |
|---|---|---|---|---|---|
| `[0, 12)` | 6 | (1, 2) | 16 | too large | too large |
| `[0, 6)` | 3 | (0, 3) | 7 | too large | too small |
| `[0, 3)` | 1 | (0, 1) | 3 | found | not visited |
| `[4, 6)` | 5 | (1, 1) | 11 | not visited | too small |
| `[6, 6)` | none | none | none | not visited | empty, return `False` |

**Why it is optimal:** Let $N = mn$. One read turns a range of size $s$ into a range of size at most $\lfloor s/2 \rfloor$. The search therefore reads at most $\lfloor \log_2 N \rfloor + 1$ cells.

No deterministic algorithm can have a smaller worst case. Think of an opponent who chooses the values while the algorithm runs.

- The opponent keeps a block of positions that could still hold the target.
- When the algorithm reads a cell inside the block, the opponent keeps the larger side of the block. A block of size $s$ still has at least $\lfloor s/2 \rfloor$ positions after that.
- As long as the block is not empty, both answers are possible, so the algorithm cannot stop.

Emptying a block of size $N$ this way takes at least $\lfloor \log_2 N \rfloor + 1$ reads. The opponent needs distinct values around the target. Take the target 0 and $N \le 10^4$. Position $i$ gets the value $i - N$ on the small side and the value $i + 1$ on the large side. These values fit the limits of the source.

**Complexity:** One comparison or one index step counts as one unit. In variant C, $L$ is the length of the longest row.

| Function | Time | Extra space |
|---|---|---|
| `search_ordered_matrix` | $O(\log(mn))$ | $O(1)$ |
| `find_cell` | $O(\log(mn))$ | $O(1)$ |
| `count_in_range` | $O(\log(mn))$ | $O(1)$ |
| `search_uneven_rows` | $O(\log m + \log L)$ | $O(1)$ |
| `search_overlapping_rows` | $O(m + n)$ | $O(1)$ |

**Variants:**

- **A, position:** Search for the number of cells that are smaller than the target. That number is the position of the first copy, if a copy exists. Then read that one cell. The plain search may stop at any copy, so it does not meet the leftmost rule.
- **B, count in a range:** Count the cells that are at most `largest`, and subtract the cells that are below `smallest`. Each count is one binary search.
- **C, rows of different lengths:** The division trick needs equal lengths, so it fails here. Use two searches. The first one finds the last row whose first value is at most the target, because no other row can hold it. The second one searches inside that row.
- **D, rows that overlap:** The joined rows are no longer sorted, so the base method gives wrong answers. On `[[1,4,9],[2,6,12],[3,7,13]]` it misses the value 2. Start at the top right cell, which is the largest in its row and the smallest in its column. A larger value than the target removes the column, and a smaller one removes the row. This reads at most $m + n - 1$ cells.

**Follow-ups:**

1. **Fewer reads:** No, as the opponent argument shows. For the largest source matrix, $N = 10^4$ and the limit is 14 reads. A hash set answers in expected constant time, but building it reads every cell first.
2. **A second method:** Search for the row first, and then search inside that row. Because $\log m + \log n = \log(mn)$, the order of growth is the same. Two searches also work for rows of different lengths, and they touch few rows after the first phase. One search has less code and only one pair of boundaries. I write one search and mention the other.
3. **Pages on disk:** The first steps jump between rows, so each step can read a new page. Once the range lies inside two neighboring rows, at most two pages matter. The total is about $\log_2 m + 2$ pages. A small index in memory with the first value of every row lowers this to one page.
4. **A sortedness check:** A full check reads all $mn$ cells. Even a check of the row lengths costs $O(m)$, which is more than $O(\log(mn))$ for a tall matrix. I would check once when the matrix is built, and keep the search free of checks.
5. **Overflow:** In C++ and Java, `m * n` can pass the 32-bit limit, for example with 50,000 rows and 50,000 columns. So can `low + high`. I use 64-bit positions, and I write `low + (high - low) / 2`. Python integers do not overflow.
6. **Millions of queries:** The search is already cheap. If the matrix never changes and memory is free, a hash set gives expected $O(1)$ per query. If a batch of $q$ queries arrives already sorted, one pass over the matrix next to the queries takes $O(q + mn)$. That beats $q$ separate searches only when $q$ is large compared with $mn / \log(mn)$.

**Pitfalls:**

- Dividing by the number of rows is wrong. Both `//` and `%` use the number of columns.
- Mixing a closed range with half-open updates skips a cell or loops forever.
- Reading `matrix[0]` before the empty check raises an error for `[]`.
- Searching the first column for the exact target finds only values that start a row.
- Rule 2 must hold for this method. When it does not, the problem is variant D.

**How to say it in the interview:**

1. "I want to confirm that each row starts strictly after the last value of the row above."
2. "Then the rows joined together are one sorted list, and a position maps to a cell by division and remainder."
3. "I run one binary search over positions 0 to $mn$, with the right end excluded."
4. "My invariant is that the target, if it is present, is inside the current range."
5. "Each step halves the range, so the time is $O(\log(mn))$ and the space is constant."
6. "I will trace 3 and 13, and then check one cell, the last cell and a value between two rows."
