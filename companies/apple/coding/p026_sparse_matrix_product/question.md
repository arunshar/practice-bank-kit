# p026: Sparse matrix multiplication

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not tagged, round phone screen, difficulty medium, reported Aug 2026, 1 mention.

**Source:** a reported Apple interview (Aug 2026). The page named the task as LeetCode problem 311 and gave no function signature, no examples and no size limits. The signatures below are mine.

## Problem

You receive two integer matrices. Matrix `a` has `m` rows and `k` columns, and matrix `b` has `k` rows and `n` columns. Most cells of both matrices are zero.

Return the matrix product, which has `m` rows and `n` columns. The cell in row `i` and column `j` of the product is the sum of `a[i][t] * b[t][j]` over every `t` from `0` to `k - 1`.

Write `multiply(a, b)`, which takes both matrices as lists of rows and returns the product as a new list of rows. A correct version of any speed is a fair start. The finished version must avoid wasted work on zero cells.

## Examples

The source shows no examples, so all four are mine.

**Example 1:** the shapes are 3 x 4 and 4 x 2, so the product is 3 x 2.

```text
a = [[2, 0, 0, 1],
     [0, 0, 0, 0],
     [0, 3, 0, 0]]
b = [[0, 5],
     [4, 0],
     [6, 7],
     [1, 0]]
product = [[1, 10],
           [0, 0],
           [12, 0]]
```

**Example 2:** `a = [[1, 1]]` and `b = [[4, 0], [-4, 9]]` give `[[0, 9]]`. The two terms of the first cell cancel.

**Example 3:** `a = [[0, 0]]` and `b = [[1], [2]]` give `[[0]]`.

**Example 4 (for Variant 1):** both shapes are 10^12 x 10^12. The only entry of `a` is `(5, 10^11, 2)`, and the only entry of `b` is `(10^11, 7, 3)`. The result is `[(5, 7, 6)]`.

## Constraints

- The source gives no size limits, so ask for them.
- The number of columns of `a` must equal the number of rows of `b`.
- The finished `multiply` must not perform a multiplication in which either factor is zero.
- The inputs must stay unchanged.

## Variants

The source asks for a sparse version but fixes no format. These two concrete versions are mine.

1. **Entry lists:** Write `multiply_entries(a_shape, a_entries, b_shape, b_entries)`. Each matrix arrives as its shape and a list of `(row, column, value)` tuples in any order. Return the nonzero cells of the product in the same form, sorted by row and then by column. The dimensions can be as large as 10^12, so the cost must not depend on them.
2. **A matrix type:** Write a class `SparseMatrix(rows, cols, entries)` that keeps only nonzero cells. It has the attribute `shape` and the methods `from_dense`, `to_dense`, `entries`, `nonzero_count`, `get` and `multiply`. Unlike variant 1, its memory may grow with the number of rows.

## Follow-ups

The first two come from the source. The others are likely next questions that I added.

1. How do you optimize the code when both inputs are sparse?
2. How should the sparse matrices be stored?
3. What changes when only one of the two matrices is sparse?
4. When is the plain dense method the better choice?
5. How would you run the product on many cores, or when the matrices do not fit in memory?

## Assumptions

- **Input format:** The base problem uses lists of rows and returns a list of rows. The source leaves the format open, so agree on it first.
- **Values:** Every value is a Python integer, and results are exact. A float, a string, `None` or a bool raises `ValueError`.
- **Empty matrices:** Every dimension is at least 1. An empty matrix, an empty row or a dimension below 1 raises `ValueError`.
- **Ragged rows:** Rows of different lengths raise `ValueError`.
- **Shapes that do not fit:** The code raises `ValueError` when the columns of `a` do not equal the rows of `b`.
- **Indices:** They start at 0. An index that is negative, too large or not an integer raises `ValueError`, even when the value of that entry is zero.
- **Repeated cells:** Two entries for the same cell raise `ValueError`, even when one value is zero. Some libraries add them together, so ask.
- **Zero entries:** An entry with value 0 is allowed and ignored.
- **Cancelled cells:** A product cell whose terms add up to 0 is a zero cell. It never appears in the output of `entries` or `multiply_entries`.
