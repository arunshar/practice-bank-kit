# u030: Leftmost column with at least a one

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: untagged | round: phone screen | reported month: Jun 2026 | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Jun 2026). The source gives a short statement, two examples and the size limits. It has no follow-ups and no discussion.

## Problem

You get a matrix with $m$ rows and $n$ columns, and every cell is 0 or 1. Inside each row, the values never go down from left to right, so any 0s come before any 1s. The rows have no order among themselves.

Find the smallest column index that holds a 1 in at least one row. Columns are counted from 0. Return -1 when the matrix has no 1 at all.

Implement `leftmost_column_with_one(matrix)`, where `matrix` is a list of $m$ rows and each row is a list of $n$ integers.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| Example | `matrix` | Answer | Reason |
| --- | --- | --- | --- |
| 1 | `[[0,0],[1,1]]` | 0 | Row 1 starts with a 1. |
| 2 | `[[0,0],[0,0]]` | -1 | No cell holds a 1. |
| 3 | `[[0,0,0,1],[0,0,1,1],[0,1,1,1]]` | 1 | Row 2 has its first 1 in column 1. |
| 4 | `[[0,0,1],[0,0,0],[0,0,1]]` | 2 | Only the last column holds a 1. |
| 5 | `[[1]]` | 0 | The single cell holds a 1. |

## Constraints

- $1 \le m, n \le 100$.
- Every cell is 0 or 1.
- Each row is in non-decreasing order.

## Variants

The source has no variants. These three are mine, and the first two are common ways to ask this question.

1. **Reads through an object:** You do not get the matrix. You get a `reader` with two methods. `reader.dimensions()` returns the pair `(m, n)`, and `reader.get(row, col)` returns one cell. Implement `leftmost_column_from_reader(reader)` with at most $m + n - 1$ calls to `get`.
2. **Few rows and very many columns:** The reader is the same, but $n$ may be a million while $m$ is small. Implement `leftmost_column_wide(reader, rng=None)` with at most $m(1 + \lceil \log_2 n \rceil)$ calls to `get`. The optional `rng` is a `random.Random` object. When it is given, the function may use it to lower the expected number of calls, and the answer must stay the same.
3. **Which rows reach that column:** Return the sorted list of row indices that hold a 1 in the leftmost column with a 1. Return an empty list when the matrix has no 1. Implement `rows_with_leftmost_one(matrix)`. Example 3 gives `[2]`, Example 4 gives `[0, 2]` and Example 2 gives `[]`.

## Follow-ups

All of these are mine.

1. When is the method for variant 2 better than the method for variant 1, and when is it worse?
2. How can random choices lower the expected number of reads in variant 2?
3. What changes if the rows are not sorted?
4. What changes if every column is also in non-decreasing order from top to bottom?
5. The rows arrive one at a time and cannot be stored. How do you keep the answer up to date?
6. Should the function check that every row is sorted?

## Assumptions

1. **Access:** The source shows a plain matrix as input and does not mention a reader object. The base function takes a list of lists, and variant 1 covers the reader. The source calls the input `binaryMatrix`, and I shortened the name.
2. **Index base:** Rows and columns are counted from 0, which matches Example 1.
3. **Shape:** The matrix has at least one row and one column. An empty matrix, an empty row, rows of different lengths or a row that is a string raises `ValueError`.
4. **Cell values:** A cell must be the integer 0 or 1. Any other value that the function reads raises `ValueError`, and this includes `True`, `1.0` and `"1"`. The function does not promise to find a bad value in a cell that it never reads.
5. **Row order:** The caller guarantees sorted rows. The functions do not check this, and the answer for an unsorted row is not defined.
6. **Ties:** Several rows may have their first 1 in the same column. The base answer is the column only, so the tie does not matter. Variant 3 returns all of those rows.
7. **Size limits:** The upper limit of 100 is not enforced.
8. **Reader:** Sizes that are not integers of at least 1 raise `ValueError`. The number of calls to `dimensions()` is not limited, and only calls to `get` count as reads. The functions never call `get` outside the matrix.
9. **Input changes:** The functions do not modify the matrix.
