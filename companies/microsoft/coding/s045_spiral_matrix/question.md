# s045: Spiral matrix traversal, counterclockwise and fill follow-ups

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

This is a reported Microsoft interview (Aug 2026). The source gave the task, two follow-ups and three test shapes. It gave no cell values, no expected outputs and no size limits. The base problem is LeetCode 54, and the fill follow-up matches LeetCode 59.

## Problem

You receive a rectangular matrix with `m` rows and `n` columns. Start at the top-left cell and walk clockwise: right along the top row, down the right column, left along the bottom row, and up the left column. Then continue the same walk on the smaller block of cells that is still unread, until no cell is left.

Return a flat list of all the values in the order in which the walk reads them. Each cell must appear exactly once, even when the matrix, or the block that is left, is a single row or a single column.

**Functions to write:** The source gives no signature, so these names belong to this bank.

| Task | Function |
|---|---|
| Base task | `spiral_order(matrix)` |
| Follow-up 1 | `spiral_order_counterclockwise(matrix)` |
| Follow-up 2 | `spiral_fill(n)` |
| Variant 1 | `spiral_order_from_top_right(matrix)` |
| Variant 2 | `spiral_positions(rows, columns)` |
| Variant 3 | `matrix_from_spiral(values, rows, columns)` |

## Examples

The source names only the shapes of examples 1 to 3, which are the cases that the interviewer ran. The values and results in those rows, and all of examples 4 to 6, were written for this bank.

| # | Shape | Matrix | Result |
|---|---|---|---|
| 1 | `1 x 5` | `[[1, 2, 3, 4, 5]]` | `[1, 2, 3, 4, 5]` |
| 2 | `5 x 1` | `[[1], [2], [3], [4], [5]]` | `[1, 2, 3, 4, 5]` |
| 3 | `3 x 3` | `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` | `[1, 2, 3, 6, 9, 8, 7, 4, 5]` |
| 4 | `3 x 4` | `[[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]` | `[1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]` |
| 5 | `1 x 1` | `[[42]]` | `[42]` |
| 6 | `0 x 0` | `[]` | `[]` |

## Constraints

- The matrix is rectangular, so all rows have the same length.
- The source gives no size limits. For practice, assume `0 <= m, n <= 1000`. This limit is the bank's choice.
- Values can be negative, and they can repeat.

## Variants

The source reports no variant. These three were added for practice.

1. **Top-right start:** Read the matrix counterclockwise from the top-right cell: left along the top row, down the left column, right along the bottom row, and up the right column. For example 3 the result is `[3, 2, 1, 4, 7, 8, 9, 6, 5]`.
2. **Lazy positions:** Given only `m` and `n`, produce the `(row, column)` pairs of the clockwise walk one at a time, without storing them all.
3. **Rebuild a rectangle:** Given a clockwise spiral list and the numbers `m` and `n`, return the `m x n` matrix that it came from. For `[1, 2, 3, 4, 5, 6]` with `m = 2` and `n = 3` the result is `[[1, 2, 3], [6, 5, 4]]`.

## Follow-ups

The source reports the first two. The third comes from its preparation advice, and the last two were added for practice.

1. Return the values in counterclockwise order. For example 3 the bank expects `[1, 4, 7, 8, 9, 6, 3, 2, 5]`.
2. Given `n`, build an `n x n` matrix and fill it in spiral order. For `n = 3` the bank expects `[[1, 2, 3], [8, 9, 4], [7, 6, 5]]`.
3. Where could a value be read twice, or a cell be written twice? Which small inputs show each problem?
4. How much extra space does your solution use besides the output? Can you make it constant?
5. How would you test all of these functions without working out every expected list by hand?

## Assumptions

The source does not state these points, so each one is a choice of this bank.

- **Counterclockwise start:** The walk starts at the top-left cell and goes down the left column first. Variant 1 covers the other natural reading, which starts at the top-right cell.
- **Fill values:** The fill writes `1, 2, ..., n * n` clockwise from the top-left cell.
- **Fill size:** `n = 0` gives `[]`, and a negative `n` raises `ValueError`.
- **Empty input:** A matrix with no rows, or with rows that have no columns, gives `[]`.
- **Unequal rows:** Rows with different lengths raise `ValueError`.
- **One row or one column left:** The walk reads each remaining cell once, and it never turns back over cells that it has read.
- **Values:** The values are only copied and never compared, so repeated values and values of any type are allowed.
- **Input safety:** The functions never write to the input matrix.
- **Extra space:** The space for the returned list or matrix is not counted.
- **Variants 2 and 3:** A negative dimension raises `ValueError`. In variant 3, the number of values must equal `m * n`, or the function raises `ValueError`. With zero rows the result is `[]`, and with zero columns it is a list of `m` empty rows.
