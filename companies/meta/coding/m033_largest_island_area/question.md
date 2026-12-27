# m033: Largest island area in a grid

**Metadata:** kind coding | topic graph traversal, topological order and union-find | difficulty medium | roles SWE, MLE, Infra Eng | level not stated | round not stated (listed as a 40-minute question) | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a short summary card was available. It names this problem as the public LeetCode 695 and calls it a warm-up on grids. The details below follow the standard form of that problem, and my own choices are marked.

## Problem

You receive a rectangular grid in which every cell is 1 (land) or 0 (water). Two land cells are joined when they share a side. An island is a group of land cells in which you can walk from any cell to any other through joined cells, and it is as large as possible. The area of an island is the number of cells in it.

Write `max_area_of_island(grid)`, which returns the area of the largest island. Return 0 when the grid has no land.

## Examples

The source shows no examples. All of these are mine.

| `grid` | Result | Reason |
|---|---|---|
| `[[1, 1, 0], [0, 1, 0], [1, 0, 1]]` | 3 | The three cells at the top left form one island. The two cells in the last row touch it only at corners. |
| `[[1, 0], [0, 1]]` | 1 | Cells that touch only at a corner are not joined. |
| `[[1, 1, 1], [1, 0, 1], [1, 1, 1]]` | 8 | The ring is one island, and the water inside it does not count. |
| `[[1, 1, 0, 1], [0, 0, 0, 1]]` | 2 | Two islands tie, and only the area is returned. |
| `[[0, 0], [0, 0]]` | 0 | There is no land. |
| `[[1]]` | 1 | One land cell is an island. |
| `[]` | 0 | An empty grid has no land. |

## Constraints

- The source states no limits.
- My target is up to $10^6$ cells, with a running time that grows linearly in the number of cells.
- A single island may cover the whole grid, and the code must handle that case in standard Python.

## Variants

The source pairs this question with the nearest-gate distance problem, which is entry m032 in this bank. It gives no other variant. The four variants below are mine.

1. **Corners also join cells:** Write `max_area_eight_way(grid)`. Two land cells are now joined when they share a side or a corner.
2. **Return the island:** Write `largest_island_cells(grid)`, which returns the `(row, column)` pairs of a largest island in sorted order.
3. **Change one cell:** Write `max_area_after_one_flip(grid)`. You may turn at most one water cell into land. Return the largest area that you can reach.
4. **Rows arrive one at a time:** Write `max_area_from_rows(rows)`. The rows come from an iterable that you can read only once, and the whole grid does not fit in memory. A few rows do fit.

| Call | Result |
|---|---|
| `max_area_eight_way([[1, 0], [0, 1]])` | 2 |
| `largest_island_cells([[0, 1], [1, 1]])` | `[(0, 1), (1, 0), (1, 1)]` |
| `max_area_after_one_flip([[1, 0], [0, 1]])` | 3 |
| `max_area_after_one_flip([[1, 1], [1, 1]])` | 4 |
| `max_area_from_rows(iter([[1, 0, 1], [1, 1, 1]]))` | 5 |

## Follow-ups

The source gives none. These are mine.

1. What happens to a recursive version on a large island?
2. May you change the input grid, and what does that save?
3. Land cells are added one at a time, and the answer is needed after each one. Write `max_area_after_additions(rows, cols, positions)`, which starts from an all-water grid and returns the list of answers.
4. The grid is far too large for one machine. How do you split the work?
5. How would you test this function?

## Assumptions

- **Joining rule:** Cells join through a shared side only, except in `max_area_eight_way`. The grid does not wrap around at its edges.
- **Cell values:** Each cell must equal the number 0 or 1. Any other value raises `ValueError`, and this includes the strings `"0"` and `"1"`.
- **Shape:** Rows of different lengths raise `ValueError`. A grid with no rows, or with rows of length zero, has the answer 0.
- **Ties:** `largest_island_cells` returns the tied island whose smallest `(row, column)` pair comes first. It returns an empty list when there is no land.
- **One flip:** Flipping is optional. An all-water grid with at least one cell gives 1, an all-land grid gives its full area, and an empty grid gives 0.
- **Rows from an iterable:** `max_area_from_rows` raises `ValueError` when it reaches a bad row, so it may already have read earlier rows.
- **Additions:** Positions are zero-based. A position outside the grid, a negative index included, raises `ValueError`. Adding a cell that is already land changes nothing, and the current answer is still reported. Negative grid sizes raise `ValueError`.
- **Input:** No function changes the grid that it receives.
