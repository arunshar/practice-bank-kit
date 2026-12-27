# s101: Rotting oranges

**Metadata:** kind coding, topic shortest paths and grid search, role not shown, level not shown, round not shown, reported month not shown, 1 mention.

**Source:** a reported Microsoft interview. Only the title was available. The rules below follow the widely known form of this problem, so confirm each one with the interviewer.

## Problem

A crate is a grid with `m` rows and `n` columns. Each cell holds one of three values:

- `0` means that the cell is empty.
- `1` means that the cell holds a fresh orange.
- `2` means that the cell holds a rotten orange.

Rot moves once per minute. In each minute, every fresh orange that has a rotten orange directly above, below, left or right of it becomes rotten. A rotten orange stays rotten, and an empty cell stays empty.

Write `minutes_until_all_rotten(grid)`, which returns the number of minutes until no fresh orange is left. Return `-1` when at least one orange stays fresh forever.

## Examples

The source shows no examples. All six examples below are mine.

**Example 1:** this grid gives `6`. The orange at the right end of the middle row rots last.

```text
2 1 1 0
0 1 0 1
1 1 1 1
```

**Example 2:** `[[2,1,1,1,2]]` gives `2`. Rot arrives from both ends, and the middle orange rots in minute 2.

**Example 3:** `[[2,1],[1,1]]` gives `2`. The lower right orange touches the rotten one only at a corner, so it needs a second minute.

**Example 4:** `[[2,1,0,1]]` gives `-1`, because the empty cell protects the last orange.

**Example 5:** `[[0,2]]` gives `0`, because no orange is fresh at the start.

**Example 6:** `[[1]]` gives `-1`, because no rotten orange exists.

## Constraints

- Every cell is the integer 0, 1 or 2.
- All rows have the same length.
- The source shows no limits on `m` and `n`. The tests use grids of up to 90,000 cells.

## Variants

The source shows no variants. Both variants below are mine.

1. **The minute of each orange:** Write `rot_minutes(grid)`, which returns a table of the same shape. A cell holds the minute in which its orange becomes rotten, and an orange that is rotten at the start gets 0. An orange that stays fresh gets the constant `NEVER`, which is -1. An empty cell gets the constant `NO_ORANGE`, which is -2. Example 4 gives `[[0,1,-2,-1]]`.
2. **A huge crate with few oranges:** Write `minutes_from_cells(fresh_cells, rotten_cells)`. Each input lists `(row, col)` pairs, and every cell that is not listed is empty. Coordinates can be larger than a billion. The answer follows the same rules as the base problem. Fresh `[(0,1),(0,2)]` with rotten `[(0,0)]` gives `2`.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. Can you solve it without extra memory that grows with the grid?
2. How many minutes can the process take at most?
3. What changes if rot also moves along diagonals, or if an orange needs `K` rotten neighbors?
4. What changes if each orange has its own number of minutes to rot after rot first reaches it?
5. How would you find which oranges survive, and the fewest of them that must be rotten at the start for everything to spoil?
6. The grid is too large for one machine. What do you do?

## Assumptions

- **Same-minute changes:** All changes in one minute happen at the same moment. An orange that rots in this minute affects its neighbors from the next minute.
- **Neighbors:** Only cells that share a side are neighbors. Cells that touch at a corner are not, and the borders do not wrap around.
- **Several rotten neighbors:** Two rotten neighbors have the same effect as one.
- **Nothing fresh at the start:** The answer is 0, even when no rotten orange exists.
- **Fresh but no rotten:** The answer is -1.
- **Empty input:** `[]` and `[[]]` return 0.
- **Cell values:** Any value other than the integers 0, 1 and 2 raises `ValueError`. Booleans and strings are not valid.
- **Shape:** Rows of different lengths raise `ValueError`.
- **Input safety:** The functions do not change the grid.
- **Variant 2:** A pair that repeats inside one list counts once. A pair in both lists, a negative coordinate, or an entry that is not a pair of integers raises `ValueError`.
