# w076: Sparse matrix times a dense vector from either side

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Sep 2025 (last asked 29 Sep 2025) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Sep 2025). The source gives the class name, the two products, the cost rule and some notes. It shows no examples, no method names and no size limits.

## Problem

Most cells of a large matrix are zero. Write a class `SparseMatrix` that stores only the nonzero cells. It must support two products with an ordinary dense vector:

- The right product $M v$ takes a vector with one number for each column. It returns one number for each row.
- The left product $v^T M$ takes a vector with one number for each row. It returns one number for each column.

The work must follow the number of nonzero cells. A method that visits all `rows * cols` cells is not accepted.

The interviewer grades two things besides the code. You must choose a way to store the cells and defend it against the alternatives. You must also explain how the two products differ in cost.

This bank uses the following interface. The names are mine, except for the class name.

- `SparseMatrix(num_rows, num_cols, entries)` builds the matrix from `(row, column, value)` triples in any order.
- `SparseMatrix.from_rows(rows)` builds it from an ordinary list of rows.
- `right_multiply(vector)` and `left_multiply(vector)` return lists.
- `shape` is a property that gives `(num_rows, num_cols)`.
- `entries()` returns the nonzero triples by row and then by column.

## Examples

The source shows no examples. All of these are mine.

```text
M = [[2, 0, 0,  1],
     [0, 0, 0,  0],
     [0, 3, 0, -1]]

right_multiply([1, 2, 3, 4]) -> [6, 0, 2]        (2*1 + 1*4, 0, 3*2 - 1*4)
left_multiply([1, 5, 2])     -> [2, 6, 0, -1]    (2*1, 3*2, 0, 1*1 - 1*2)
entries()                    -> [(0, 0, 2), (0, 3, 1), (2, 1, 3), (2, 3, -1)]
```

A matrix with 50000 rows, 50000 columns and 10000 nonzero cells must finish both products quickly. Its dense form would have 2.5 billion cells.

## Constraints

The source gives the cost rule and no numeric limits. I chose these.

- Each dimension is between 0 and $10^6$.
- The matrix has at most $10^6$ nonzero cells.
- Values are integers or finite floats, and they may be negative.

## Variants

The first two come from the notes in the source. The others are practice additions from this bank.

1. **Separate output numbers:** Write `TwoWaySparseMatrix` with the same interface. In both products, each output number must be one sum that reads only the stored cells of its own row or column. Different output numbers can then be computed at the same time without shared writes. Extra memory is allowed.
2. **Transpose:** Write `transpose()`, which returns a new `SparseMatrix`. Its time must not depend on `rows * cols`, and it must not use a comparison sort.
3. **Changing cells:** Write `EditableSparseMatrix(num_rows, num_cols)`. It starts with zeros only. `set(row, column, value)` writes one cell, `stored_cells()` returns the number of nonzero cells, and both products work as before.
4. **Sparse times sparse:** Write `multiply(other)`, which returns the product of two sparse matrices as a `SparseMatrix`.

## Follow-ups

The first three come from the notes in the source. The others are mine.

1. Which ways to store the cells did you consider, and what does each one cost in time and memory?
2. Explain in terms of the CPU cache why one direction is faster than the other.
3. What can go wrong with integer values in a language with fixed-width numbers?
4. How would you run each product on many threads?
5. When is a dense matrix the better choice?

## Assumptions

- **Size of the output:** The vectors are dense, so reading the input and writing the output costs at least `rows + cols` steps. I read the cost rule as "nonzero cells plus rows plus columns".
- **Zeros:** A zero in the input is accepted and not stored. This includes `-0.0`.
- **Repeated cells:** A cell that is named twice raises `ValueError`, even if one of the values is zero.
- **Indexes and sizes:** A dimension is an `int` of at least 0. An index is an `int` from 0 to the dimension minus 1. Anything else raises `ValueError`, and a `bool` is not accepted.
- **Values:** A matrix or vector value is an `int` or a finite `float`. Anything else raises `ValueError`. I assume that the results stay inside the float range.
- **Shapes:** Rows of different lengths and vectors of the wrong length raise `ValueError`. In `multiply`, the number of columns on the left must equal the number of rows on the right.
- **Empty matrices:** A matrix may have 0 rows or 0 columns. An output number without any stored cell is 0.
- **Inputs:** No function changes its input. A `SparseMatrix` does not change after it is built.
