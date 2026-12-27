# b098 solution: Search a 2D matrix with sorted rows and columns

The source gave only the title, so the statement, the examples and the follow-ups are mine. There was no source example to check.

**Clarifying questions:**

1. Does each row start after the last value of the row above? If yes, the matrix is one sorted list and a single binary search works. I assume no.
2. Can values repeat? I assume yes, and the base solution does not change.
3. Do you want a yes or no answer, a position, or a count? I assume yes or no.
4. Can the matrix be empty? I assume yes, and the answer is then `False`.
5. Is one side much longer than the other? That decides whether $O(m + n)$ is good enough.

**Brute force:** Read every cell and compare it with the target. This takes $O(mn)$ time and $O(1)$ extra space. A better first step is a binary search in each row, which takes $O(m \log n)$ time. It uses the row order but almost none of the column order. The code has it as `search_matrix_by_rows`.

**Optimal approach:** Start at the top right corner and walk only left or down.

The key insight is that this corner is the largest value in its row and the smallest value in its column. One comparison therefore removes a full row or a full column:

- If the value is larger than the target, everything below it in the column is also too large. Drop the column and move left.
- If the value is smaller than the target, everything to its left in the row is also too small. Drop the row and move down.
- If the value equals the target, stop.

The invariant says that if the target is in the matrix, it is in rows `row` to `m - 1` and columns `0` to `col`. The current cell is the top right corner of that smaller matrix, so the same argument applies again. When no row or no column is left, the target is absent.

Here is the walk on this matrix:

```
 1  3  6 10
 2  5  8 13
 4  9 11 15
```

| cell | value | target 9 | target 7 |
|---|---|---|---|
| (0, 3) | 10 | too large, move left | too large, move left |
| (0, 2) | 6 | too small, move down | too small, move down |
| (1, 2) | 8 | too small, move down | too large, move left |
| (2, 2) | 11 | too large, move left | not visited |
| (1, 1) | 5 | not visited | too small, move down |
| (2, 1) | 9 | found, return `True` | too large, move left |
| (2, 0) | 4 | not visited | too small, move down and leave the matrix |

The search for 7 reads six cells, which is $m + n - 1$, and returns `False`.

**Why it is optimal:** The walk is optimal in the worst case for a square matrix. Take an $n \times n$ matrix and the target 2. Fill each cell by the sum of its row and column index:

- The value is 0 when the sum is below $n - 1$.
- The value is 1 when the sum is $n - 1$.
- The value is 3 when the sum is $n$.
- The value is 4 when the sum is above $n$.

This matrix is sorted and does not hold 2. Now change any single 1 or any single 3 into a 2. The matrix is still sorted, because the neighbors above and to the left are at most 1, and the neighbors below and to the right are at least 3. There are $n + (n - 1) = 2n - 1$ such cells. An algorithm that skips one of them cannot tell the two matrices apart, so a correct deterministic algorithm must read all $2n - 1$ cells. The walk never reads more than $2n - 1$ cells, so it meets this bound exactly. A test builds this matrix and checks both facts.

The argument covers square matrices only. A long, thin matrix allows a faster search, which variant 4 shows.

**Complexity:** Here $s$ is the shorter side, $t$ is the longer side, and $R$ is the largest value minus the smallest value plus 1.

| Function | Time | Extra space |
|---|---|---|
| `search_matrix`, `find_position` | $O(m + n)$, with at most $m + n - 1$ cells read | $O(1)$ |
| `search_matrix_by_rows` | $O(m \log n)$ | $O(1)$ |
| `count_target` | $O(m + n)$ | $O(1)$ |
| `search_fully_sorted` | $O(\log(mn))$ cells read | $O(1)$ |
| `search_long_matrix` | $O(s \log(1 + t/s))$ cells read | $O(1)$ |
| `kth_smallest` | $O((m + n) \log R)$ | $O(1)$ |

The code also checks that all rows have the same length, which adds $O(m)$ to every function. This matters for two functions. The check is slower than the $O(\log(mn))$ search itself, and it costs $O(t)$ in `search_long_matrix` when the rows are the longer side. In an interview I would state the rectangle assumption and leave the check out of those two functions. All the functions are loops, so Python's recursion limit does not matter.

**Variants:**

1. **Return the position:** The walk already knows the cell. With repeated values it returns the topmost row that holds the target, because it drops a row only when that row cannot hold the target. It returns the rightmost match in that row. Every dropped column had a value above the target in this row or a higher one, so its cell in this row is above the target too.

2. **Count the matches:** Count the cells that are at most the target, and subtract the cells that are below the target. Each count uses one walk. For each row, keep the number of leading cells that belong to the count. This number never grows from one row to the next, because the columns ascend. The boundary therefore moves left at most $n$ times in total.

3. **First version of the problem:** Position `p` of the joined list is the cell `(p // n, p % n)`. Run one binary search over positions $0$ to $mn - 1$. The base walk also gives the right answer here, but it takes $O(m + n)$ time.

4. **One side is much longer:** Keep the same walk along the shorter side, and gallop along the longer side. Galloping tries jumps of 1, 2, 4 and so on until it passes the boundary, and then it binary searches inside the last jump. Dropping $d$ cells costs at most $2\log_2(1 + d) + 3$ reads. The drops add up to at most $t$ over $s$ lines. The logarithm is concave, so the total is largest when the drops are equal. That gives at most $s(2\log_2(1 + t/s) + 3)$ reads. If the rows are the longer side, swap the two indexes, because the transposed matrix is sorted in the same way.

   This is also optimal up to a constant factor among algorithms that learn about a cell by comparing it with the target. Cut the long side into $s$ blocks of $w = \lfloor t/s \rfloor$ cells and use the anti-diagonal blocks. Blocks before them hold very small values, and blocks after them hold very large values. Each anti-diagonal block is then its own sorted list, and its content does not restrict the other blocks. Ruling out a target in a sorted list of $w$ cells takes $\lfloor \log_2 w \rfloor + 1$ comparisons in the worst case, and one comparison helps only one block. The total is at least $s(\lfloor \log_2 w \rfloor + 1)$, which is $\Omega(s \log(1 + t/s))$.

5. **The k-th smallest value:** Binary search on the value. For a guess `v`, count the cells that are at most `v` with one walk. The answer is the smallest `v` whose count is at least `k`. That `v` is in the matrix, because the count goes up only at values that are present. This needs integer values. For values of any ordered type, merge the rows with a heap, which takes $O(m + k \log m)$ time and $O(m)$ space.

**Follow-ups:**

1. **Which corners work?** The top right and bottom left corners work, because one neighbor direction goes up and the other goes down. At the top left corner both directions go up. A value that is too small there removes only one cell, and it does not say which way to go. The bottom right corner has the mirrored problem.

2. **Can any algorithm beat $O(m + n)$ on a square matrix?** No deterministic algorithm can in the worst case. The construction above forces $2n - 1$ reads.

3. **How does a binary search in each row compare?** It takes $O(m \log n)$ time. That is slower than the walk on a square matrix. It is faster when there are few rows and many columns, such as 10 rows and a million columns. There it needs about 200 comparisons, and the walk may need about a million. Variant 4 covers both shapes with one method.

4. **What changes when values repeat?** The base code does not change. A value above the target still removes the rest of its column, and a value below the target still removes the rest of its row. Only the position and count versions need a stated rule.

5. **What if the rows descend while the columns ascend?** Start at the top left corner. That cell is now the largest in its row and the smallest in its column. Move right when the value is too large, and move down when it is too small. The rule is to start where one direction goes up and the other goes down.

6. **How many pages does it read from disk?** Suppose a page holds $B$ cells and rows are stored one after another. Each move down can touch a new page, and the moves left cross about $n/B$ page borders in total. The walk reads about $m + n/B$ pages. If the columns are the shorter side, a copy stored column by column swaps the two roles. A small in-memory index of the first and last value of each row also lets us skip rows that cannot hold the target.

7. **What about millions of queries?** Build a hash set of all values once, in $O(mn)$ time and space. Each query then takes $O(1)$ expected time. If that memory is too much, keep the walk, which needs no preparation. Updates to the matrix would also need a count per value in the hash table.

8. **Which tests would you write?** I would test an empty matrix, a row with no columns, one cell, one row and one column. I would also search for every corner value, a target below and above all values, an absent target inside the value range, and repeated values. A random test against a full scan covers the rest.

**Pitfalls:**

- Starting at the top left or bottom right corner leaves two possible directions and no safe choice.
- Reading `matrix[0]` before checking for an empty matrix raises an error.
- Stopping at `col > 0` skips the first column. The correct condition is `col >= 0`.
- In Python, a column index of -1 silently reads the last cell of the row. The loop condition must run before the read.
- Running one binary search over the joined rows is wrong for this problem, because the joined rows are not sorted.
- Finding the row first by its first value is also wrong. Several rows can have ranges that cover the target.
- A recursive split into four quadrants drops only one quadrant per comparison with the middle value. On a square matrix it follows $T(n) = 3T(n/2) + O(1)$, which gives about $O(n^{1.585})$ and is slower than the walk.
- In `kth_smallest`, `int((lo + hi) / 2)` rounds toward zero, so the loop can run forever on negative values. Use `(lo + hi) // 2`.

**How to say it in the interview:**

1. "I want to confirm the order first. Rows and columns are each sorted, but a row can start below the end of the row above. Is that right?"
2. "A full scan takes $O(mn)$ time, and a binary search in each row takes $O(m \log n)$ time. Neither one uses both orders fully."
3. "I will start at the top right corner. It is the largest value in its row and the smallest in its column, so each comparison removes a row or a column."
4. "My invariant is that the target, if present, is in the rows from `row` down and the columns up to `col`." I then write the loop and trace one target that is present and one that is absent.
5. "It reads at most $m + n - 1$ cells and uses constant space. For a square matrix this is the best worst case, because $2n - 1$ cells near the anti-diagonal can each hide the target."
6. "If one side were much longer, I would gallop along it, and the number of cells read would drop to $O(s \log(1 + t/s))$."
