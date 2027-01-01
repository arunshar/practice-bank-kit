# p141: Find a value in a matrix whose rows continue one sorted order

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Apr 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement with two examples. It shows no variant and no follow-up. Parts of the answer are adapted from the bytedance bank (b098), which asks about the weaker order of variant D.

## Problem

You receive a matrix of integers with `m` rows and `n` columns. Two rules hold:

1. Inside a row, no value is smaller than the value to its left.
2. Every row after the first one starts with a value that is strictly larger than the last value of the row above it.

You also receive an integer `target`. Return `True` when the matrix holds `target`, and return `False` otherwise.

The source asks for a running time of $O(\log(mn))$.

Write `search_ordered_matrix(matrix, target) -> bool`.

## Examples

Examples 1 and 2 come from the source. The others are mine. Examples 1 to 5 use this matrix:

```
 1  3  5  7
10 11 16 20
23 30 34 60
```

| # | `target` | Result | Reason |
|---|---|---|---|
| 1 | 3 | `True` | It is in the first row. |
| 2 | 13 | `False` | It would belong in the second row, between 11 and 16. |
| 3 | 8 | `False` | It falls between the end of one row and the start of the next. |
| 4 | 60 | `True` | It is the last cell. |
| 5 | 0 | `False` | It is below every value. |
| 6 | 5, with the matrix `[[5]]` | `True` | The matrix has one cell. |

## Constraints

These come from the source.

- `1 <= m, n <= 100`.
- Every value and `target` are between $-10^4$ and $10^4$.

## Variants

The source shows none. These four are my own practice extensions.

- **A, position:** Write `find_cell(matrix, target)`. It returns the 0-based `(row, column)` of the target, or `None`. When the target repeats, return the leftmost of its cells. For `[[1,1,2],[4,4,4],[6,7,7]]` and target 7 the result is `(2, 1)`.
- **B, count in a range:** Write `count_in_range(matrix, smallest, largest)`. It returns how many cells hold a value from `smallest` to `largest`, both included. For the matrix of variant A and the range 2 to 6 the result is 5.
- **C, rows of different lengths:** The two ordering rules still hold, but each row may have its own length, such as `[[1,4],[6],[8,8,9,15]]`. Write `search_uneven_rows(rows, target)`.
- **D, rows that overlap:** Each row ascends and each column ascends, but a row may start below the last value of the row above it. An example is `[[1,4,9],[2,6,12],[3,7,13]]`. Write `search_overlapping_rows(matrix, target)`.

## Follow-ups

The source shows none. These are my own practice questions.

1. Can any algorithm read fewer cells in the worst case?
2. Give a second method with the same order of growth. How do the two compare?
3. The matrix is on disk, and one page holds one row. How many pages do you read?
4. Someone added a check that the input is sorted. What does this do to your running time?
5. Your solution is ported to C++ or Java, and the matrix is huge. What can go wrong with the integer types?
6. Millions of queries arrive for the same matrix. What would you change?

## Assumptions

- **Equal values:** Values can repeat inside a row. Rule 2 is strict, so all copies of a value are in one row.
- **Empty input:** The source has at least one cell. The code also accepts `[]` and `[[]]`, and it finds nothing there.
- **Trusted input:** The functions do not check the order or the row lengths, because that check would read too much. The result carries no meaning when a rule is broken.
- **Variant B:** A range with `smallest` above `largest` is empty, so the count is 0.
- **Variant C:** Every row holds at least one value. An empty list of rows gives `False`.
- **Variant D:** Neighbors may be equal in rows and in columns. All rows have the same length.
- The input stays unchanged.
