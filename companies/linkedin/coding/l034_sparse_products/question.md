# l034: Sparse vector and sparse matrix products

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE, RS | **Level:** Staff in the one report | **Round:** onsite coding, listed as 60 minutes | **Reported month:** Nov 2025 (last asked 16 Nov 2025) | **Mentions:** 1, marked as a single report | **Difficulty:** hard

**Source:** a reported LinkedIn interview (Nov 2025). The source gives the two classes with their method signatures, the acceptance rules and a list of discussion points. It gives no worked example. The base problems are close to LeetCode 1570 and LeetCode 311.

## Problem

Most cells of a vector or a matrix are zero. Design two classes from scratch that keep only the nonzero cells, and implement the products on them. Each object starts with all cells at zero, and the caller then sets single cells.

`SparseVector` has these operations:

- `SparseVector(length)` creates a vector of zeros.
- `set(idx, val)` stores `val` at position `idx`.
- `get(idx)` returns the value at position `idx`.
- `dot(other)` returns the sum of `self[i] * other[i]` over all positions.

`SparseMatrix` has these operations:

- `SparseMatrix(rows, cols)` creates a matrix of zeros.
- `set(r, c, val)` stores `val` at row `r` and column `c`.
- `matmul(other)` returns the matrix product `self * other` as a new `SparseMatrix`.

The source gives these acceptance rules:

- The memory must grow with the number of nonzero cells. It must not grow with rows times columns.
- `dot` must take time in the order of the sum of the two nonzero counts. Time in the order of the smaller count is also accepted, when the layout allows it.
- `matmul` must take about $\mathrm{nnz}(A)$ steps times the average number of nonzero cells in one line of $B$, where $\mathrm{nnz}(A)$ is the number of nonzero cells of $A$. It must not take rows times inner size times columns.
- Multiplying the matrices in dense form is graded as a fail, even when the result is right.

The source has no way to read a result matrix, so this entry adds a few read operations. `SparseMatrix` also has `get(r, c)` and the property `shape`, which is the pair `(number of rows, number of columns)`. `SparseVector` has the property `length`. Both classes have `entries()`, which returns the nonzero cells in increasing order as `(index, value)` pairs or `(row, column, value)` triples.

## Examples

The source shows no examples. All of these are mine:

```text
u = SparseVector(6); u.set(1, 2); u.set(4, 5)
v = SparseVector(6); v.set(0, 3); v.set(1, 4); v.set(3, 1); v.set(4, -1)
u.dot(v)     -> 3        (2*4 + 5*(-1))
u.set(4, 1)              the new value replaces 5
u.dot(v)     -> 7        (2*4 + 1*(-1))
u.set(1, 0)              the cell is cleared
u.entries()  -> [(4, 1)]
```

```text
A = [[2, 0, 0],        B = [[ 0, 4],
     [0, 1, 3]]             [ 6, 0],
                            [-2, 0]]

A * B = [[0, 8],
         [0, 0]]
A.matmul(B).entries() -> [(0, 1, 8)]
```

The cell in row 1 and column 0 is `1*6 + 3*(-2) = 0`, so the result does not keep it.

```text
n = 10**9
P = SparseMatrix(n, n); P.set(5, 7, 2);      P.set(n - 1, 0, 3)
Q = SparseMatrix(n, n); Q.set(7, n - 1, 10); Q.set(0, 0, 1)
P.matmul(Q).entries() -> [(5, 999999999, 20), (999999999, 0, 3)]
```

## Constraints

The source gives no numeric limits. I use these:

- Each dimension is between 0 and $10^{12}$, except in variant 1, where the number of rows is at most about $10^6$.
- One object holds at most about $10^5$ nonzero cells.
- Values are integers or finite floats, and they may be negative.

## Variants

1. **Three arrays (from the source, as the next step on memory):** The interviewer may keep asking for less memory. Implement `SparseMatrix.to_csr()`, which returns the lists `(data, indices, indptr)`. The cells of row `r` are `data[indptr[r]:indptr[r + 1]]`, and `indices` holds their columns in increasing order. My example: a 4 by 5 matrix with the cells `(0, 1, 5)`, `(0, 4, 7)`, `(2, 2, 8)` and `(3, 0, 9)` gives `([5, 7, 8, 9], [1, 4, 2, 0], [0, 2, 2, 3, 4])`.

The next four are practice variants from this bank. They use read-only classes that never change after they are built.

2. **Read-only classes:** Implement `CompressedVector` and `CompressedMatrix`.
   - `CompressedVector(values)` and `CompressedMatrix(rows)` build an object from an ordinary list or a list of rows.
   - `CompressedVector.from_entries(length, entries)` and `CompressedMatrix.from_entries(num_rows, num_cols, entries)` build it from pairs or triples in any order.
   - Both have `entries()`. The vector has `length` and `dot(other)`. The matrix has `shape` and `multiply(other)`, which returns a new `CompressedMatrix`.
   - The memory of a matrix must not grow with its number of rows, so the $10^9$ by $10^9$ example must work here too.
3. **Uneven sizes:** Implement `dot_uneven(first, second)` for two `CompressedVector` objects. It returns the same number as `first.dot(second)`. One vector may have a few nonzero cells while the other has a million, and either argument may be the small one.
4. **Matrix times vector:** Implement `CompressedMatrix.multiply_vector(vector)`, which returns the product as a `CompressedVector`.
5. **Result too large for memory:** Implement `product_rows(left, right)` for two `CompressedMatrix` objects. It returns an iterator over `(row, cells)` pairs, one pair for each row of the product that has a nonzero cell. Rows come in increasing order, and `cells` is a list of `(column, value)` pairs in increasing order of column. Only one result row should be in memory at a time.

## Follow-ups

1. **Layouts (from the source):** Compare a list of `(index, value)` pairs in sorted order, a map from index to value, and the three arrays of variant 1. Which one do you choose for building, for reading single cells, for `dot` and for `matmul`?
2. **Fill-in (from the source):** When does the product of two sparse matrices become denser than its inputs?
3. **Libraries (from the source):** How do the formats in `scipy.sparse` compare, and what does a conversion between them cost?
4. **Recommender training (from the source, for MLE candidates):** How does this connect to lookups in an embedding table and to sparse gradients?
5. **Dense product (mine):** When does your product lose to an ordinary dense product?
6. **Scale (mine):** How would you use many cores or many machines for one large product?
7. **Updates (mine):** What changes when single cells are updated between products and the matrix is kept in the three arrays?
8. **Rounding (mine):** How do rounding errors affect the claim that you keep only nonzero cells?

## Assumptions

- **Setting a cell twice:** The last value wins. The values are not added.
- **Setting a cell to zero:** The cell is cleared and is no longer stored. This includes `0.0` and `-0.0`.
- **Reading a cell:** A cell that was never set, or that was cleared, returns 0.
- **Cost of the `matmul` rule:** The source words its bound with the cells in one column of $B$. This entry accepts the average over the rows of $B$ or over its columns.
- **Results that cancel:** A result cell that adds up to exactly zero is not kept. No tolerance is applied to floats.
- **Repeated coordinates in `from_entries`:** The same coordinate given twice raises `ValueError`, even when one of the values is zero.
- **Indices:** An index must be an `int` from 0 up to the dimension minus 1. A negative index, an index equal to the dimension, a float or a `bool` raises `ValueError`. The check also runs when the new value is zero.
- **Dimensions:** A dimension must be a nonnegative `int`. Zero is allowed. `CompressedMatrix([])` has shape 0 by 0.
- **Values:** A value must be an `int` or a finite `float`. A `bool`, a string, an infinity or a NaN raises `ValueError`.
- **Shapes:** Rows of different lengths raise `ValueError`. Operands whose sizes do not match raise `ValueError`, and `product_rows` raises it at the call, before the first row is requested.
- **Empty overlap:** A dot product with no shared nonzero position is 0. This covers two vectors of length 0.
- **Results are independent:** Operands never change during a product. A later `set` on an operand does not change an earlier result, and later edits to input lists do not affect the objects.
- **Float results:** The order of the additions is not fixed in the base classes, so a float result may differ in its last digits from a dense computation. I also assume that products and sums stay inside the float range.
