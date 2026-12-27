# m068: Dot product of two sparse vectors

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE, MLE | level new grad | round onsite coding and ML coding | reported Aug 2026 | mentions 1

**Source:** a reported Meta interview (Aug 2026). One report gives a full statement, one example, limits and two spoken follow-ups. By its own timeline, that interview took place in October 2025. This was the second question of the third coding round, after a range-sum question on a binary search tree. A second source is an ML coding row in a trend guide. Only its title and keywords were available, and they mention sparse vectors and matrix multiplication.

## Problem

Two integer vectors `nums1` and `nums2` have the same length, and most of their entries are zero. Their dot product is the sum of `nums1[i] * nums2[i]` over every position `i`.

Design a class that stores one such vector and can compute its dot product with another. Once both vectors are stored, the computation should visit nonzero entries only.

Write a class `SparseVector` with two operations:

- `SparseVector(nums)` builds the stored form from a list of integers.
- `v.dot_product(w)` returns the dot product of two `SparseVector` objects.

## Examples

The first row comes from the source. The remaining rows are mine.

| `nums1` | `nums2` | Result | Reason |
|---|---|---|---|
| `[1, 0, 0, 2, 3]` | `[0, 3, 0, 4, 0]` | 8 | Only position 3 is nonzero in both, and 2 times 4 is 8. |
| `[0, 1, 0, 0]` | `[5, 0, 0, 7]` | 0 | No position is nonzero in both. |
| `[-2, 0, 3]` | `[4, 9, 5]` | 7 | The sum is -8 + 0 + 15. |
| `[0, 0]` | `[0, 0]` | 0 | Both vectors are all zeros. |
| `[6]` | `[-7]` | -42 | The vectors have one position. |

## Constraints

These limits come from the source:

- Both vectors have the same length, from 1 to $10^5$.
- Every value is between $-10^4$ and $10^4$.

## Variants

1. **Tuples only (source, asked aloud):** You may store tuples, but you may not use a hash map. Write a class `TupleVector(length, pairs)`, where `pairs` holds `(index, value)` tuples in any order. Give it a `from_dense(nums)` constructor, a `pairs` property and a `dot_product` method. The class contract is mine.
2. **One dense vector (source, asked aloud):** One vector is very sparse and the other is not. Add `v.dot_product_dense(nums)` to `SparseVector`, where `nums` is an ordinary list. The method name is mine.
3. **Matrix product (source title only, contract mine):** Write `multiply_matrices(a, b)` for two mostly zero matrices given as lists of rows. It returns the ordinary matrix product as a list of rows. For `[[1, 0, 0], [-1, 0, 3]]` and `[[7, 0, 0], [0, 0, 0], [0, 0, 1]]`, the result is `[[7, 0, 0], [-7, 0, 3]]` (my example).

## Follow-ups

These two come from the source, and the candidate answered them aloud:

1. One vector is very sparse and the other is not. How do you proceed?
2. What do you do if you can use tuples but not hash maps?

These four are mine:

3. When is the sparse form worse than a plain list?
4. How do you support changing one entry between queries?
5. One query vector must be scored against millions of stored sparse vectors. What changes?
6. What could go wrong with number sizes in C++ or Java?

## Assumptions

- **Unequal lengths:** The source promises equal lengths. My code raises `ValueError` when they differ.
- **Zero-length rule:** The source starts at length 1. My vector classes also accept length 0, and the dot product is then 0.
- **No shared position:** The dot product is 0 when no position is nonzero in both vectors.
- **Pairs:** Each index must be a plain integer from 0 to `length - 1` and may appear once. A negative, too large, repeated or non-integer index raises `ValueError`. `True` and `False` do not count as integers here.
- **Zero values in pairs:** A pair whose value is 0 is legal, and the class drops it. Its index is still checked, and it still counts as a repeat.
- **Length:** A `length` that is negative or not a plain integer raises `ValueError`.
- **Pairs property:** It returns a tuple of `(index, value)` tuples in increasing index order.
- **Later changes:** A stored vector does not change when the caller later edits the original list.
- **Values:** They are Python integers, and the code does not check their range. Floats are out of scope because rounding depends on the order of addition.
- **Matrices:** Each matrix needs at least one row and one column, and all its rows must have equal length. The column count of `a` must equal the row count of `b`. Any other shape raises `ValueError`.
