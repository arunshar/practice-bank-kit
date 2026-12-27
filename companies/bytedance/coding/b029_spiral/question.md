# b029: Clockwise spiral read of a matrix with memory limits

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE (e-commerce backend) | **Level:** intern | **Round:** phone screen, first round (60 min) | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

This is a reported ByteDance interview (Sep 2026). The source described the task and its two follow-ups, but it showed no example and gave no size limits. The base problem is LeetCode 54.

## Problem

You receive a matrix with `m` rows and `n` columns. Start at the top-left cell and walk clockwise: right along the top row, down the right column, left along the bottom row, and up the left column. Then continue the same walk on the smaller block of cells that is still unread, until no cell is left.

Return a list of all the values in the order in which the walk reads them.

In the reported round, the interviewer judged only the logic, and the code did not have to compile. The coding part came after a resume discussion and backend questions, so it had less than the full hour. The round was held in Chinese. The reporting candidate had practised only one method and got stuck when the limits were added.

## Examples

The source shows no example. All six examples were written for this bank.

| # | Matrix | Result |
|---|---|---|
| 1 | `[[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]` | `[1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]` |
| 2 | `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` | `[1, 2, 3, 6, 9, 8, 7, 4, 5]` |
| 3 | `[[5, 6, 7]]` | `[5, 6, 7]` |
| 4 | `[[5], [6], [7]]` | `[5, 6, 7]` |
| 5 | `[[42]]` | `[42]` |
| 6 | `[]` | `[]` |

## Constraints

- The output list does not count as extra space.
- The source gives no size limits. For practice, assume `0 <= m, n <= 1000`. This limit is the bank's choice.
- Values can be negative, and they can repeat.

## Variants

The source reports no variant. These four were added for practice.

1. **Layer offsets:** The source's advice is to know two constant-space methods, one with four boundaries and one with an offset for each ring of cells. Write the second one too.
2. **Lazy positions:** Given only `m` and `n`, produce the `(row, column)` pairs of the walk one at a time, with constant memory.
3. **Random access:** Given `m`, `n` and a 0-based index `k`, return the cell that the walk reads at index `k` without walking there. Also solve the reverse task, which maps a cell to its index.
4. **Other walks:** Read the matrix counter-clockwise, starting down the left column. Then rebuild a matrix from its clockwise spiral list, which generalises LeetCode 59.

## Follow-ups

The source reports the first two. The third comes from a warning in its notes. The last two were added for practice.

1. Your first solution keeps a `visited` array. Remove it. You may use only `O(1)` extra space, and the output list is not counted.
2. The input must stay unchanged too, so you cannot write a marker value into cells that you have read. What do you do?
3. Why can the last two sides of a ring repeat cells, and which small inputs show the problem?
4. The matrix is stored on disk row by row, and it does not fit in memory. How do you produce the spiral order?
5. How do you split the work across several threads?

## Assumptions

The source does not state these points, so each one is a choice of this bank.

- **Empty input:** A matrix with no rows, or with rows that have no columns, gives `[]`.
- **Unequal rows:** Rows with different lengths raise `ValueError`.
- **One row or one column left:** The walk reads each remaining cell once. It never turns back over cells that it has read.
- **Values:** The values are only copied and never compared, so repeated values and values of any type are allowed.
- **Input safety:** The function never writes to the matrix, not even for a moment. A read-only input such as a tuple of tuples works.
- **Extra space:** A fixed number of integer variables counts as `O(1)`. The space for the returned list is not counted.
- **Index rules:** In variants 2 to 4, a negative dimension raises `ValueError`. An index `k` or a cell outside the matrix raises `ValueError`, and a negative index never counts from the end.
- **Rebuild size:** The number of values must equal `m * n`, or the function raises `ValueError`. With zero rows the result is `[]`, and with zero columns it is a list of `m` empty rows.
