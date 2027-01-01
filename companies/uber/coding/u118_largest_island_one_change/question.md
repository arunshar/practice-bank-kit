# u118: Largest island after turning one water cell into land

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: untagged | round: online assessment | reported month: Jan 2026 (last asked 7 Jan 2026) | mentions: 1 | difficulty: hard | listed frequency: single report

**Source:** a reported Uber interview (Jan 2026). A full question page was available, and it lists no related reports. Parts of the answer are reused from the meta bank (m033).

## Problem

You receive an `n` by `n` grid. Every cell is 1 (land) or 0 (water). Two land cells are joined when they share a side. An island is a group of land cells in which you can walk from any cell to any other through joined cells, and it is as large as possible. The size of an island is the number of its cells.

You may turn at most one 0 into a 1. Choose the change that gives the biggest possible island, and return the number of cells in that island.

Write `largest_island(grid) -> int`.

## Examples

Examples 1 to 3 come from the source. The others are mine.

| # | `grid` | Result | Reason |
|---|---|---|---|
| 1 | `[[1,0],[0,1]]` | 3 | Changing either 0 joins the two single cells. |
| 2 | `[[1,1],[1,0]]` | 4 | Changing the last cell fills the grid. |
| 3 | `[[1,1],[1,1]]` | 4 | The grid has no 0, so nothing changes. |
| 4 | `[[0,0],[0,0]]` | 1 | One new land cell is an island. |
| 5 | `[[1,1,1],[1,0,1],[0,0,0]]` | 6 | The middle 0 touches the same island of 5 cells on three sides. |
| 6 | `[[1,1,0],[0,0,0],[0,1,1]]` | 5 | The middle 0 joins two islands of 2 cells. |

## Constraints

These come from the source.

- The grid has `n` rows and `n` columns, with `1 <= n <= 500`.
- Every cell is 0 or 1.

## Variants

The source gives no variants. These two are mine.

1. **Which cell:** Write `best_cell_to_change(grid)`. It returns the `(row, column)` of the 0 whose change gives the largest island, and `None` when the grid has no 0. The answers for examples 1 to 6 are `(0, 1)`, `(1, 1)`, `None`, `(0, 0)`, `(1, 1)` and `(1, 1)`.
2. **Corners also join cells:** Write `largest_island_with_corners(grid)`. Two land cells are now joined when they share a side or a corner. For `[[1,0,0],[0,0,0],[0,0,1]]` the answer is 3, and the base problem gives 2.

## Follow-ups

The first two come from the source's notes and tags. The others are mine.

1. What does it cost to measure the grid again for every 0?
2. The source tags this question with two different ways to group the cells. Describe the one that you did not use.
3. May you write into the input grid, and what does that save?
4. What happens to a recursive version on a grid of 250,000 land cells?
5. What changes when you may turn two cells into land?
6. The grid is too large for one machine. How do you split the work?

## Assumptions

- **At most one change:** Changing nothing is allowed.
- **Joining rule:** Cells join through a shared side only, except in the second variant. The grid does not wrap around at its edges.
- **Repeated contact:** An island that touches the changed cell on several sides counts once.
- **Ties for the cell:** `best_cell_to_change` returns the smallest `(row, column)` pair among the cells that give the largest island.
- **Shape:** The source promises a square grid. The code also accepts any rectangular grid. Rows of different lengths raise `ValueError`.
- **Empty grid:** A grid without cells is outside the source's limits. The size functions return 0 for it, and `best_cell_to_change` returns `None`.
- **Cell values:** Each cell must equal the number 0 or 1. Any other value raises `ValueError`, and this includes the strings `"0"` and `"1"`.
- **Size:** The code does not enforce the limit of 500.
- **Input:** No function changes the grid that it receives.
