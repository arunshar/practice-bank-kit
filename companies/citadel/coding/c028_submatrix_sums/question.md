# c028: Matrix pass that keeps the border, then sums of k by k blocks

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE intern | level intern (Master's student) | round onsite first round, interview 2 | reported Aug 2026 | mentions 1

**Source:** a reported Citadel interview (Aug 2026). Only a short summary was available. It gives one sentence for each of the first two tasks, and it has no examples and no limits. The source also names a method for the second task, and only solution.md states it. The exact update rule, the function names, the examples and the variants below are practice choices made for this bank.

## Problem

You get one matrix of integers and a chain of tasks that build on each other. The interviewer planned three tasks, and the candidate reached only the second.

**Task 1:** Walk over the matrix and change its cells, but leave the first row, the last row, the first column and the last column exactly as they were. In this bank the change is a function `rule` that takes the old value of a cell and returns the new one. Write `apply_to_inner(matrix, rule)`, which edits the matrix in place.

**Task 2:** You also get a size `k`. Return the sum of every k by k block of neighbouring cells in the matrix. Write `block_sums(matrix, k)`. Entry `[r][c]` of the result is the sum of the block whose top left cell is `(r, c)`. The input must stay unchanged.

The two tasks are independent calls here. Task 2 takes whatever matrix it is given.

## Examples

The source shows no examples. These examples were written for this bank, and they all use this matrix:

```
 2  -1   0   3
 4   5   1  -2
 7   0  -3   6
```

| Call | Result |
|---|---|
| `apply_to_inner(matrix, rule)` where the rule doubles a value | the middle row becomes `4 10 2 -2`, and the other rows stay the same |
| `block_sums(matrix, 1)` | a copy of the matrix |
| `block_sums(matrix, 2)` | `[[10, 5, 2], [16, 3, 2]]` |
| `block_sums(matrix, 3)` | `[[15, 9]]` |
| `block_sums(matrix, 4)` | `[]`, because no 4 by 4 block fits |

For `k = 2`, the first entry is 2 + (-1) + 4 + 5 = 10.

## Constraints

The source states no limits. Practice with these limits, which were chosen for this bank:

- The matrix has `m` rows and `n` columns, with `1 <= m, n <= 1000`. It need not be square.
- Cells are integers and can be negative.
- `k` is an integer of at least 1, and it can be larger than the matrix.
- Aim for a running time that does not grow with `k`.

## Variants

The source reports no variants. All of these are practice additions.

1. **Write the sums back:** `replace_with_block_sums(matrix, k)` takes an odd `k`. In place, each cell becomes the sum of the k by k block centred on it, measured on the original values. A cell whose centred block does not fit stays unchanged. With `k = 3` this leaves exactly the border unchanged, so it joins task 1 and task 2. In the example matrix with `k = 3`, the middle row becomes `4 15 9 -2`.
2. **Blocks that do not overlap:** `tile_sums(matrix, k)` cuts the matrix into side by side k by k tiles from the top left corner. Leftover rows and columns that cannot fill a tile are ignored. The example with `k = 2` gives `[[10, 2]]`.
3. **Largest block:** `largest_block(matrix, k)` returns `(total, row, column)` for the block with the largest sum. The example with `k = 2` gives `(16, 1, 0)`.
4. **Rows arrive one at a time:** `block_sum_rows(rows, k)` reads rows from an iterable and yields each row of the task 2 result as soon as it is known. The full matrix may not fit in memory.
5. **Any rectangle, many queries:** `RectangleSums(matrix)` is built once. Its method `total(top, left, bottom, right)` returns the sum of a rectangle, with all four edges included. In the example, `total(0, 1, 1, 3)` is 6.

## Follow-ups

The report says that a third task existed, but the candidate did not reach it, so its content is unknown. These practice follow-ups are additions:

1. What would you guess the third task was, and how does your code adapt to it?
2. How does task 1 change when the new value of a cell depends on its neighbours?
3. What can go wrong with the sums in C++ or with floating-point cells?
4. Cells now change between rectangle queries. What do you do?
5. The matrix is very large. How do you make the block sums fast on real hardware?

## Assumptions

- **Update rule:** The report does not state one. The rule here depends only on the old value of the same cell, and it is called once per inner cell, row by row from left to right.
- **Thin matrices:** A matrix with fewer than 3 rows or fewer than 3 columns has no inner cells, so task 1 changes nothing.
- **Which blocks count:** Task 2 covers every position, so blocks overlap. Two blocks that only touch along an edge share no cells. Variant 2 covers the other reading.
- **Block too large:** If `k` is larger than the number of rows or columns, task 2 and variant 2 return `[]`, variant 3 returns `None`, and variants 1 and 4 change or yield nothing.
- **Exact fit:** If `k` equals both dimensions, there is one block, which is the whole matrix.
- **Zero or negative size:** A `k` below 1, or a `k` that is not an integer (booleans included), raises `ValueError`. Variant 1 also raises `ValueError` for an even `k`, because an even block has no centre cell.
- **Matrix shape:** An empty matrix, an empty row or rows of different lengths raise `ValueError`. In variant 4 an iterable with no rows yields nothing, and a bad row raises `ValueError` when it is read.
- **Cell types:** Cells are taken to be integers, and the code does not check them.
- **Ties:** In variant 3, equal sums go to the smallest row, and then to the smallest column.
- **Rectangle edges:** In variant 5, an index that is negative, past the end or not an integer raises `ValueError`. So does a rectangle with `top > bottom` or `left > right`. A single cell is a valid rectangle, and an empty rectangle is not.
