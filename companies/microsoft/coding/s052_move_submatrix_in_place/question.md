# s052: Move a sub-matrix to a new position in place

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not tagged | round not named, 45 minutes | reported month not tagged | mentions 1 | difficulty medium

**Source:** a reported Microsoft interview (month not tagged). Only a short listing summary was available. It states the task, the in-place rule and the need to handle overlap. The signature, the fill rule, the examples, the limits, the variants and the follow-ups below were written for this bank.

## Problem

You get a large matrix and the position of a smaller rectangular block inside it. Move the block to a new position in the same matrix. The new position may overlap the old one, and the result must still be correct.

Write `move_block(matrix, top, left, height, width, new_top, new_left, fill=0)`.

- The block has `height` rows and `width` columns, and its top left cell is `(top, left)`.
- After the call, the top left cell of the block is at `(new_top, new_left)`. Every value of the block keeps its place relative to that corner.
- Each old cell that the moved block does not cover becomes `fill`.
- Every other cell outside the new position keeps its value.
- The function edits `matrix` and returns nothing.

## Examples

The source shows no examples. These examples were written for this bank, and each one starts from this matrix:

```
 1  2  3  4  5
 6  7  8  9 10
11 12 13 14 15
16 17 18 19 20
```

**Example 1, the positions overlap:** `move_block(matrix, 0, 0, 2, 3, 1, 1)`

```
 0  0  0  4  5
 0  1  2  3 10
11  6  7  8 15
16 17 18 19 20
```

**Example 2, the positions are apart:** `move_block(matrix, 0, 0, 2, 2, 2, 3)`

```
 0  0  3  4  5
 0  0  8  9 10
11 12 13  1  2
16 17 18  6  7
```

**Example 3, a move within one row:** `move_block(matrix, 1, 1, 1, 4, 1, 0, -1)`

```
 1  2  3  4  5
 7  8  9 10 -1
11 12 13 14 15
16 17 18 19 20
```

## Constraints

The source gives no limits beyond a large matrix and an in-place edit. Practice with these limits, which were chosen for this bank:

- The matrix has up to 2,000 rows and 2,000 columns.
- The extra memory must not grow with the area of the block.
- A cell may hold any value.

## Variants

The source shows none. These variants were written for this bank.

1. **Copy:** `copy_block(matrix, top, left, height, width, new_top, new_left)` leaves the old cells alone unless the copy covers them. Example 1 as a copy gives the rows `1 2 3 4 5`, `6 1 2 3 10`, `11 6 7 8 15` and `16 17 18 19 20`.
2. **Target partly outside:** `move_block_clipped` takes the same arguments as `move_block`, and the new corner may be any pair of integers. Values that land outside the matrix are lost. The call `move_block_clipped(matrix, 0, 0, 2, 3, -1, 3)` gives the rows `0 0 0 6 7`, `0 0 0 9 10`, `11 12 13 14 15` and `16 17 18 19 20`.
3. **Lose nothing:** `move_block_keep_all(matrix, top, left, height, width, new_top, new_left)` puts the values that the block would overwrite into the cells that it leaves. Let `d` be the move. A vacated cell `p` receives the original value of the first cell among `p + d`, `p + 2d` and so on that is outside the old block. The call `move_block_keep_all(matrix, 0, 0, 1, 3, 0, 1)` turns the first row into `4 1 2 3 5`. When the two positions do not overlap, the call swaps the two blocks.

## Follow-ups

The source shows none. These follow-ups were written for this bank.

1. How do you convince me that no value is overwritten before it is read?
2. The matrix is one flat row-major array in C or C++. What changes, and how do you make it fast?
3. Can several threads share the work when the two positions overlap?
4. The matrix is stored on disk and does not fit in memory. How do you move the block?
5. A user drags the block through many positions. How do you avoid moving the data each time?

## Assumptions

- **Vacated cells:** The source does not say what they hold. This bank writes `fill`, which is 0 by default.
- **Overwritten cells:** The moved block wins, and the old values under it are lost. Variant 3 changes this rule.
- **Target outside the matrix:** The source does not cover this case. `move_block` raises `ValueError` and leaves the matrix unchanged. Variant 2 changes this rule.
- **Bad source block:** A negative index, a negative size or a block that is not fully inside raises `ValueError`.
- **Zero size:** A height or width of 0 is allowed when the corners pass the same bounds rule, and nothing changes. A corner may then sit just past the last row or column.
- **Same position:** A move to the current position changes nothing, and no cell becomes `fill`.
- **Touching:** Two positions that share only an edge or a corner do not overlap.
- **Shape:** Rows of different lengths raise `ValueError`. An empty matrix is valid, and only a zero-size block fits in it.
- **Row objects:** Each row is its own list, and the function keeps the same row lists. Coordinates are integers.
- **Position format:** The source speaks of coordinates without giving a format. This bank uses a zero-based corner with a height and a width.
