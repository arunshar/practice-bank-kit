# w074: Copy a block inside a 2-D array with constant extra memory

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Jan 2026 (last asked 23 Jan 2026, and the linked report is from Mar 2026) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Jan 2026). The source gives the inputs, the rules and some notes. It shows no examples and no limits. Its summary speaks of a target that does not overlap the source, but its rules allow overlap and call that the interesting case. This entry follows the rules.

## Problem

You get a 2-D array, a source block and a target position in the same array.

- The source block is `(r0, c0, height, width)`. Its top left cell is `(r0, c0)`.
- The target is given by its top left cell `(dr, dc)`. It has the same height and width.

Copy the source block to the target. After the copy, the target must hold the values that the source held before the copy started. The two blocks may overlap.

You may use only constant extra memory. A temporary 2-D array is not allowed, and a temporary array for one row is not allowed either.

Write `copy_block(matrix, r0, c0, height, width, dr, dc)`. It edits `matrix` and returns nothing. Every cell outside the target keeps its value.

## Examples

The source shows no examples. All of these are mine, and each one starts from this array:

```
 1  2  3  4  5
 6  7  8  9 10
11 12 13 14 15
16 17 18 19 20
```

**Example 1, overlap down and to the right:** `copy_block(matrix, 0, 0, 2, 3, 1, 1)`

```
 1  2  3  4  5
 6  1  2  3 10
11  6  7  8 15
16 17 18 19 20
```

**Example 2, overlap up and to the right:** `copy_block(matrix, 1, 0, 2, 3, 0, 1)`

```
 1  6  7  8  5
 6 11 12 13 10
11 12 13 14 15
16 17 18 19 20
```

**Example 3, no overlap:** `copy_block(matrix, 0, 0, 2, 2, 2, 3)`

```
 1  2  3  4  5
 6  7  8  9 10
11 12 13  1  2
16 17 18  6  7
```

**Example 4, overlap within one row:** `copy_block(matrix, 1, 0, 1, 4, 1, 1)` turns the second row into `6 6 7 8 9`.

## Constraints

The source requires constant extra memory and a target with `dr + height <= rows` and `dc + width <= cols`. I chose the other limits.

- The array has between 0 and 2000 rows and between 0 and 2000 columns.
- A cell may hold any value.

## Variants

The first two come from the notes in the source. The others are practice additions from this bank.

1. **One dimension first:** Write `copy_range(values, start, length, target)` for a flat list. For `[1, 2, 3, 4, 5]`, the call `copy_range(values, 0, 4, 1)` gives `[1, 1, 2, 3, 4]`.
2. **Blocks partly outside:** Write `copy_block_clipped` with the same arguments as `copy_block`. Either corner may be any pair of integers. Copy only the cells whose old and new positions both exist. The call `copy_block_clipped(matrix, 0, 0, 2, 3, -1, 3)` changes only the first row, to `1 2 3 6 7`.
3. **Flat array:** Write `copy_block_flat(cells, cols, r0, c0, height, width, dr, dc)`. The array is one flat list, and cell `(r, c)` is at index `r * cols + c`.
4. **Move:** Write `move_block(..., fill=0)`. It copies the block and then writes `fill` into the old cells that the new block does not cover. Example 1 as a move gives the rows `0 0 0 4 5`, `0 1 2 3 10`, `11 6 7 8 15` and `16 17 18 19 20`.
5. **Move and lose nothing:** Write `move_block_keep_all(matrix, r0, c0, height, width, dr, dc)`. Let `d` be the move. An old cell `p` that the new block does not cover receives the original value of the first cell among `p + d`, `p + 2d` and so on that is outside the old block. The call `move_block_keep_all(matrix, 0, 0, 1, 3, 0, 1)` turns the first row into `4 1 2 3 5`. When the blocks do not overlap, the call swaps them.

## Follow-ups

The first two come from the notes in the source. The others are mine.

1. Which standard library function solves the same problem for plain memory, and how is it different from its close relative?
2. How do you show, for every direction of the move, that no value is overwritten before it is read?
3. The array is one flat block of memory in C or C++. How do you make the copy fast?
4. Can several threads share the work when the blocks overlap?
5. The array is on disk and does not fit in memory. How do you copy the block?

## Assumptions

- **Outside the array:** `copy_block` raises `ValueError` when a block is not fully inside, and it leaves the array unchanged. The source mentions both clipping and checking, so ask. Variant 2 clips.
- **Zero size:** A height or width of 0 is allowed when the corners pass the same bounds rule, and nothing changes. A corner may then lie just past the last row or column.
- **Same position:** A copy onto itself changes nothing.
- **Touching:** Two blocks that share only an edge or a corner do not overlap.
- **Invalid input:** Rows of different lengths, a negative size, and an argument that is not an integer raise `ValueError`. A `bool` is not accepted as an integer. In variant 3, `cols` must be at least 1 and must divide the number of cells.
- **Row objects:** Each row is its own list, and the function keeps the same row lists.
- **Constant memory:** A fixed number of indexes and loop objects is allowed.
