# b044: Multiply two sparse matrices

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE (full time). **Level:** not stated. **Round:** phone screen. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** not stated.

**Source:** a reported ByteDance interview (Oct 2026). Only a short summary of the interview was available. The candidate confirmed the topic, sparse matrix multiplication, and matched it to LeetCode 311. The dense input format, the limits and the source example below are a reconstruction for practice, and the source says so. The storage format used in the interview is not known.

## Problem

You receive two integer matrices. Matrix `A` has `m` rows and `k` columns, and matrix `B` has `k` rows and `n` columns. Most of the entries in both matrices are zero.

Return the product `C = A x B`, which has `m` rows and `n` columns. Each cell is defined by

$$C[i][j] = \sum_{t=0}^{k-1} A[i][t] \cdot B[t][j].$$

Your code should use the zeros. It should not spend a multiplication on a pair where either value is zero.

**Text format for practice:** The input is a JSON object with the keys `A` and `B`, and each one holds a list of rows. Print `C` as a JSON list of rows.

Write `multiply(a, b)`, which returns the dense product, and `solve(text)`, which handles the text format.

## Examples

This example comes from the source:

| A | B | Output |
|---|---|---|
| `[[1,0,0],[-1,0,3]]` | `[[7,0,0],[0,0,0],[0,0,1]]` | `[[7,0,0],[-7,0,3]]` |

In the text format, the input is `{"A":[[1,0,0],[-1,0,3]],"B":[[7,0,0],[0,0,0],[0,0,1]]}` and the output is `[[7,0,0],[-7,0,3]]`.

I wrote these examples to cover the edge cases:

| A | B | Output | Reason |
|---|---|---|---|
| `[[-3]]` | `[[4]]` | `[[-12]]` | This is the smallest legal size. |
| `[[0,0]]` | `[[1,2,3],[4,5,6]]` | `[[0,0,0]]` | A zero matrix gives a zero product of the right size. |
| `[[1,1]]` | `[[5],[-5]]` | `[[0]]` | Two nonzero products cancel. |
| `[[1],[0],[2]]` | `[[3,0,4]]` | `[[3,0,4],[0,0,0],[6,0,8]]` | A column times a row gives a full matrix. |

## Constraints

These are the practice limits. The report does not confirm them.

- `1 <= m, k, n <= 200`.
- Each entry is an integer from `-10000` to `10000`.
- The sizes match, so the number of columns of `A` equals the number of rows of `B`.
- A row, a column or a whole matrix can be all zeros.

## Variants

The source shows no variant. I added all of these, because the storage format is the main unknown:

1. **Triplet input:** Each matrix arrives as a list of `(row, column, value)` entries in any order, together with the sizes `(m, k, n)`. Return the nonzero cells of the product as triplets. The sizes can be far too large for a dense matrix. Write `multiply_triplets(a_entries, b_entries, shape)`, where `shape` is `(m, k, n)`.
2. **Compressed row input and output:** Each matrix is stored in compressed sparse row (CSR) form. The nonzero values and their columns sit in two flat lists, row by row, and a third list says where each row starts. Return the product in the same form. Write `multiply_csr(a, b)` on the `CsrMatrix` type of the exercise file, and `dense_to_csr(matrix)`, which builds that type.
3. **One row times one column:** Two sparse vectors arrive as lists of `(index, value)` pairs, sorted by index. Return their dot product. Write `sparse_dot(u, v)`.

## Follow-ups

The source shows no follow-up. I added all of these:

1. The same sparse matrix is multiplied by many dense vectors. What do you store, and what does each product cost? Write `multiply_vector(matrix, vector)` for a CSR matrix.
2. How can you tell, before you multiply, how much work the sparse method will do? When is a dense method the better choice? Write `count_multiplications(a, b)`, which returns the number of pairs `A[i][t]`, `B[t][j]` in which both values are nonzero.
3. The matrices do not fit in the memory of one machine. What changes?
4. How would you use many cores?

## Assumptions

1. The base problem takes dense lists of rows and returns dense lists of rows, as in the practice format. The real interview format is unknown.
2. All values are integers. A float, a string, `None` or a boolean raises `ValueError`. Values above the practice limit are accepted.
3. A dense matrix needs at least one row and one column. An empty matrix raises `ValueError`, because `[]` cannot say how many columns it has.
4. Rows of different lengths and inner sizes that do not match raise `ValueError`.
5. The functions do not change their input, and the rows of the output are separate lists.
6. **Zero-size rule:** The triplet and CSR forms store their sizes, so they accept a size of 0. A negative size raises `ValueError`.
7. **Index rule:** Each index must be at least 0 and strictly below its size. A negative or too large index raises `ValueError`.
8. **Repeated cells:** In variant 1, entries that share a cell are added together. In variant 2, the columns inside a row must strictly increase, so a repeated column raises `ValueError`.
9. **Stored zeros and cancellation:** An input entry with value 0 is accepted in every sparse form. The sparse outputs never contain a zero, even when nonzero products cancel.
10. The output of variant 1 is sorted by row and then by column. The output of variant 2 has increasing columns in each row.
11. In variant 3, the indices must be nonnegative and strictly increasing. An empty list is a zero vector, and its dot product is 0.
12. The text function ignores extra keys. Bad JSON, a missing key, or lists nested too deeply for the parser raise `ValueError`.
