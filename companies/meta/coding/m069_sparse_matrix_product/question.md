# m069: Multiply two sparse matrices

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** ML coding | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium (my rating)

**Source:** a reported Meta interview (Aug 2026). Only a title and three keywords were available: sparse vector, matmul and ML coding. One trend table row covers sparse vectors and sparse matrices together, and a list of coding problems also shows the matrix title. The statement below follows the well-known standard form of the problem (LeetCode 311). The function names, examples, limits, variants and follow-ups are mine.

## Problem

You get two integer matrices as lists of rows. Matrix `a` has `m` rows and `k` columns. Matrix `b` has `k` rows and `n` columns. Most entries in both matrices are 0.

Write `multiply(a, b)`. It returns the matrix product as a new list of `m` rows with `n` integers each. The entry in row `i` and column `j` is the sum of `a[i][t] * b[t][j]` over every `t` from 0 to `k - 1`.

The answer must be correct for any input. Your code should also do less work when more of the entries are 0.

## Examples

The source shows no examples. These are mine:

| `a` | `b` | Result | Reason |
|---|---|---|---|
| `[[2, 0, 0], [0, 0, 3]]` | `[[1, 0], [5, 6], [0, 4]]` | `[[2, 0], [0, 12]]` | Row 1 of `b` never matters, because column 1 of `a` is all 0 |
| `[[1, 2]]` | `[[3], [4]]` | `[[11]]` | 1 * 3 + 2 * 4 = 11 |
| `[[1], [2]]` | `[[3, 0, 4]]` | `[[3, 0, 4], [6, 0, 8]]` | The shapes are 2 by 1 and 1 by 3 |
| `[[1, 1]]` | `[[5], [-5]]` | `[[0]]` | Two nonzero products cancel |

## Constraints

The source gives no limits. I use these:

- $1 \le m, n, k \le 300$ for the list-of-rows form.
- Every entry is an integer from $-10^4$ to $10^4$.
- At most about 5% of the entries are nonzero in a typical input, but a full matrix is still legal.

## Variants

The source title names vectors as well as matrices, so variant 1 is close to the report. The exact forms are all mine.

1. **Sparse vector dot product:** Write a class `SparseVector`. `SparseVector(values)` takes a full list of numbers. `SparseVector.from_pairs(length, pairs)` takes `(index, value)` pairs and a length that can be as large as $10^{12}$. `u.dot(v)` returns the dot product. One vector may have far fewer nonzero entries than the other.
2. **Entry lists in and out:** Write `multiply_entries(a_shape, a_entries, b_shape, b_entries)`. Each matrix is a list of `(row, column, value)` entries, and each dimension can be as large as $10^9$. Return the nonzero entries of the product, sorted by row and then by column.
3. **Compressed rows times a vector:** Write `compressed_rows_times_vector(row_starts, columns, values, vector)`. The entries of row `i` are at positions `row_starts[i]` up to but not including `row_starts[i + 1]` in `columns` and `values`. Return the matrix-vector product as a full list.

Example for variant 2: shapes `(2, 3)` and `(3, 2)` with entries `[(0, 0, 2), (1, 2, 3)]` and `[(0, 0, 1), (1, 0, 5), (1, 1, 6), (2, 1, 4)]` give `[(0, 0, 2), (1, 1, 12)]`. This is the first example above in a new format.

Example for variant 3: `row_starts = [0, 1, 1, 3]`, `columns = [1, 0, 2]`, `values = [5, 2, 3]` and `vector = [1, 10, 100]` give `[50, 0, 302]`.

## Follow-ups

The source shows no follow-up questions. These are mine:

1. Which storage format would you pick for each matrix, and why?
2. What changes when only one matrix is sparse, as in an embedding lookup or a graph layer?
3. When is the plain dense method faster, even though it does more arithmetic?
4. How do you run this on many cores, and what limits the speedup?
5. How do you multiply matrices that do not fit on one machine?
6. The entries are now floating-point numbers. What can go wrong?

## Assumptions

- **Input shape:** Every matrix has at least one row and one column, and all its rows have equal length. Anything else raises `ValueError`.
- **Size mismatch:** `ValueError` is raised when the columns of `a` differ from the rows of `b`, or when two vectors differ in length.
- **Output form:** `multiply` returns a full matrix with explicit zeros. `multiply_entries` never lists a zero, even when nonzero products cancel.
- **Inputs stay unchanged:** No function modifies its arguments, and the rows of the result are separate lists.
- **Value type:** Entries are integers. The code does not check value types.
- **Order of pairs and entries:** They may arrive in any order.
- **Repeated positions:** Values at the same position are added together. This covers pairs, entries and columns within one compressed row.
- **Listed zeros:** A pair or entry with value 0 is legal and has no effect.
- **Indices:** An index must be an integer from 0 to the dimension minus 1. A negative index, an index equal to the dimension, or a Boolean raises `ValueError`.
- **Lengths and dimensions:** They must be integers of at least 1. `SparseVector([])` raises `ValueError`.
- **Compressed rows:** There is at least one row. `row_starts` begins at 0, never decreases, and ends at the number of stored values. `columns` and `values` have equal length. Anything else raises `ValueError`.
- **Empty rows:** A row with no stored values is legal and gives 0.
