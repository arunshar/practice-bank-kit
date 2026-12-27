# l034: Sparse vector and sparse matrix products

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE, RS | **Level:** untagged | **Round:** untagged, listed as 60 minutes | **Reported month:** untagged | **Mentions:** 1

**Source:** a reported LinkedIn interview (month untagged). Only a short summary was available, and its last sentence is cut off. The summary asks for the two classes, the two products, no dense form, and a bar on both time and memory. The interface, the examples, the limits, the variants and the follow-ups below are mine. The two base problems are close to LeetCode 1570 and LeetCode 311.

## Problem

Most cells of a vector or a matrix are zero. Design two classes that keep only the nonzero cells, and implement the products on them.

`SparseVector` has these operations:

- `SparseVector(values)` builds the object from an ordinary list of numbers.
- `SparseVector.from_entries(length, entries)` builds it from `(index, value)` pairs in any order.
- `entries()` returns the nonzero `(index, value)` pairs in increasing order of index.
- `length` is a property that gives the number of cells, zeros included.
- `dot(other)` returns the sum of `self[i] * other[i]` over all positions.

`SparseMatrix` has these operations:

- `SparseMatrix(rows)` builds the object from an ordinary list of rows.
- `SparseMatrix.from_entries(num_rows, num_cols, entries)` builds it from `(row, column, value)` triples in any order.
- `entries()` returns the nonzero triples in increasing order of row and then column.
- `shape` is a property that gives the pair `(number of rows, number of columns)`.
- `multiply(other)` returns the matrix product `self * other` as a new `SparseMatrix`.

Two requirements come from the source. The products must not build the dense form of any operand or result. The time must be better than one step per cell of the $M \times N$ dense matrix when most cells are zero, and the memory must be as small as you can make it.

## Examples

The source shows no examples. All of these are mine:

```text
u = [0, 2, 0, 0, 5, 0]
v = [3, 4, 0, 1, -1, 0]
SparseVector(u).entries()            -> [(1, 2), (4, 5)]
SparseVector(u).dot(SparseVector(v)) -> 3        (2*4 + 5*(-1))
```

```text
A = [[2, 0, 0],        B = [[ 0, 4],
     [0, 1, 3]]             [ 6, 0],
                            [-2, 0]]

A * B = [[0, 8],
         [0, 0]]
SparseMatrix(A).multiply(SparseMatrix(B)).entries() -> [(0, 1, 8)]
```

The cell in row 1 and column 0 is `1*6 + 3*(-2) = 0`, so the result does not keep it.

```text
n = 10**9
P = SparseMatrix.from_entries(n, n, [(5, 7, 2), (n - 1, 0, 3)])
Q = SparseMatrix.from_entries(n, n, [(7, n - 1, 10), (0, 0, 1)])
P.multiply(Q).entries() -> [(5, 999999999, 20), (999999999, 0, 3)]
```

## Constraints

The source gives no numeric limits. I use these:

- Each dimension is between 0 and $10^{12}$ when the object comes from `from_entries`.
- One object holds at most about $10^5$ nonzero cells.
- Values are integers or finite floats, and they may be negative.

## Variants

All of these are mine.

1. **Uneven sizes:** Implement `dot_uneven(first, second)`. It returns the same number as `first.dot(second)`. One vector may have a few nonzero cells while the other has a million, and either argument may be the small one.
2. **Matrix times vector:** Implement `SparseMatrix.multiply_vector(vector)`, which returns the product as a `SparseVector`.
3. **Result too large for memory:** Implement `product_rows(left, right)`. It returns an iterator over `(row, cells)` pairs, one pair for each row of the product that has a nonzero cell. Rows come in increasing order, and `cells` is a list of `(column, value)` pairs in increasing order of column. Only one result row should be in memory at a time.

## Follow-ups

All of these are mine. The summary mentions a list of coordinates as a representation, but its verdict on that choice is cut off, so follow-up 1 asks the question directly.

1. Is a plain list of coordinates good enough? Compare it with your layout on memory and on the work of each product.
2. When does your product lose to an ordinary dense product?
3. How would you use many cores or many machines for one large product?
4. What changes if single cells are updated between products?
5. How do rounding errors affect the claim that you keep only nonzero cells?

## Assumptions

- **Meaning of the time bar:** The summary does not say which matrix is $M \times N$. I read it as "do not spend a step on each dense cell". The work of a product should depend on the nonzero cells, and it should not depend on the dimensions.
- **Dense constructors:** Reading an ordinary list costs one step per cell, and nothing can avoid that when the input arrives dense. The bar applies to the products and to `from_entries`.
- **Zero values:** A zero in the input is accepted and not kept. This includes `-0.0`. A result cell that adds up to exactly zero is not kept either, and no tolerance is applied to floats.
- **Repeated coordinates:** The same coordinate given twice raises `ValueError`, even when one of the values is zero.
- **Indices:** An index must be an `int` from 0 up to the dimension minus 1. A negative index, an index equal to the dimension, a float or a `bool` raises `ValueError`.
- **Dimensions:** A dimension must be a nonnegative `int`. Zero is allowed. `SparseMatrix([])` has shape 0 by 0.
- **Values:** A value must be an `int` or a finite `float`. A `bool`, a string, an infinity or a NaN raises `ValueError`.
- **Shapes:** Rows of different lengths raise `ValueError`. Operands whose sizes do not match raise `ValueError`, and `product_rows` raises it at the call, before the first row is requested.
- **Empty overlap:** A dot product with no shared nonzero position is 0. This covers two vectors of length 0.
- **Results are independent:** Operands never change during a product, and later edits to the input lists do not affect the objects.
- **Float range:** I assume that products and sums stay inside the float range, so I do not check results for overflow.
