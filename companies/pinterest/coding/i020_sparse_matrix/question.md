# i020: Sparse matrix class: store, print, add, multiply

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Machine Learning Engineer (MLE), including a PhD new grad loop | **Level:** not tagged, except for the new grad loop | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Nov 2026 on the question page, May 2026 on the trend page | **Difficulty:** medium | **Mentions:** 1 | **Frequency:** low

**Source:** reported Pinterest interviews (May and Nov 2026). The page states the four operations, one storage example and the triple-list variant. It gives no method names, no size limits and no example of a sum or a product, so those parts below are mine. The approach section of the page was collapsed and was not read.

## Problem

Most cells of a matrix are zero. Design a class `SparseMatrix` that holds such a matrix in a compact form. It must never build the full grid just to store the matrix or to compute with it.

The source asks for four abilities:

- **Store:** Keep the non-zero cells and enough information to know the shape.
- **Print:** Show the matrix as an ordinary two-dimensional grid with the zeros filled in.
- **Add:** Add two sparse matrices and return a new sparse matrix.
- **Multiply:** Multiply two sparse matrices and return the matrix product as a sparse matrix.

Use this interface, which is mine:

- `SparseMatrix(rows, cols, triples)` builds the matrix from `(row, col, value)` triples in any order.
- `SparseMatrix.from_dense(grid)` builds the matrix from a list of rows.
- `shape` is a property that gives `(rows, cols)`.
- `get(row, col)` returns the value of one cell, which may be zero.
- `triples()` returns the non-zero cells as `(row, col, value)`, sorted by row and then by column.
- `to_dense()` returns the full grid as a list of rows, and `print(matrix)` shows that grid as text.
- `add(other)` and `multiply(other)` return new `SparseMatrix` objects.

In the phone screen, about 15 minutes of resume discussion came before this task. Plan to finish the code in about 40 minutes.

## Examples

**Example 1 (from the source):** This grid has three non-zero cells.

```text
grid    = [[0, 3, 0],
           [4, 7, 0],
           [0, 0, 0]]
triples = [(0, 1, 3), (1, 0, 4), (1, 1, 7)]
```

The remaining examples are mine. They call the matrix above `A`.

**Example 2 (print):** `print(A)` shows these three lines.

```text
0 3 0
4 7 0
0 0 0
```

**Example 3 (add and multiply):**

```text
B = [[0, -3, 0],
     [0,  1, 0],
     [2,  0, 0]]
A.add(B).triples()      -> [(1, 0, 4), (1, 1, 8), (2, 0, 2)]
A.multiply(B).triples() -> [(0, 1, 3), (1, 1, -5)]
```

The cell (0, 1) of the sum is `3 + (-3) = 0`, so the result does not list it.

**Example 4 (different shapes):** `A` is 3 x 3 and `C` is 3 x 2, so the product is 3 x 2.

```text
C = [[ 7, 0],
     [-4, 1],
     [ 0, 0]]
A.multiply(C).triples() -> [(0, 0, -12), (0, 1, 3), (1, 1, 7)]
```

The cell (1, 0) of the product is `4*7 + 7*(-4) = 0`, so the result does not list it.

**Example 5 (large shape):** Both matrices are 10^12 x 10^12. The only triple of the first is `(5, 10^11, 2)`, and the only triple of the second is `(10^11, 7, 3)`. The product has one triple, `(5, 7, 6)`.

## Constraints

- The source gives no size limits, so ask for them.
- Neither `add` nor `multiply` may build a full grid. Their cost must not depend on `rows` or `cols`.
- `multiply` must not multiply two values when either one is zero.
- A result must not keep a cell whose total is zero.
- The operands must stay unchanged.

For practice, assume that a dimension can reach 10^12 and that a matrix holds up to about 10^5 non-zero cells.

## Variants

1. **Triple lists in and out (from the source, PhD new grad ML loop):** `A` and `B` arrive already compressed, as lists of `(row, col, value)` triples for the non-zero cells only. Return `A + B` and `A * B` in the same form. Write `add_triples(a, b)` and `multiply_triples(a, b)`. No shapes are passed in.

## Follow-ups

The source lists no follow-ups. These are likely next questions that I added.

1. Which other storage layouts could you use, and when would you pick each one?
2. When is an ordinary dense matrix the better choice?
3. How would you support changing single cells after the matrix is built?
4. What changes when the values are floats?
5. How would you multiply two matrices that do not fit on one machine?

## Assumptions

- **Meaning of `A * B`:** It is the matrix product. It is not the cell-by-cell product.
- **Shapes that do not fit:** The source does not cover this case. `add` raises `ValueError` unless both shapes are equal. `multiply` raises `ValueError` unless the columns of the first equal the rows of the second. An argument that is not a `SparseMatrix` raises `TypeError`.
- **Shapes in the variant:** The source does not say how the shape is passed. The two functions receive triples only, trust that the shapes fit, and cannot detect a mismatch.
- **Repeated cells:** The source does not say whether a cell can appear twice. Two triples for one cell raise `ValueError`, even when a value is zero. Some libraries add them together, so ask.
- **Zero values:** A triple with value 0 is accepted and not kept. A result cell whose total is 0 is not kept.
- **Order:** Input triples may come in any order. Output triples are sorted by row and then by column.
- **Values:** Every value is a Python integer, so results are exact. A float, a string, `None` or a bool raises `ValueError`.
- **Indices:** They start at 0. An index that is negative, too large or not an integer raises `ValueError`, even when the value is zero. The variant has no upper limit to check.
- **Dimensions:** Each one is an integer of at least 1. An empty grid, an empty row or rows of different lengths raise `ValueError`.
- **Empty lists:** A matrix with no triples is valid and is all zeros. In the variant, an empty list also means an all-zero matrix.
- **Printed form:** Each row is one line, and one space separates the values. The columns are not padded, and there is no newline at the end of the text.
