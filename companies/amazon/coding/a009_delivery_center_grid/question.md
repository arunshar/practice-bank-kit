# a009: Smallest worst-case distance after adding one delivery center

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | level untagged | round online assessment (OA) | reported Aug 2026 | mentions 4 | difficulty hard | frequency medium, marked as new

**Source:** This is a reported Amazon interview (Aug 2026). The full question page was available.

## Problem

A city is drawn as a grid with `n` rows and `m` columns. A cell that holds `1` has a delivery center, and a cell that holds `0` is empty.

The distance between cells `(r1, c1)` and `(r2, c2)` is the Chebyshev distance `max(|r1 - r2|, |c1 - c2|)`. Every empty cell is served by its nearest center. The inconvenience of the grid is the largest of these nearest-center distances over all empty cells.

You may turn at most one `0` into a `1`. Return the smallest inconvenience that you can reach.

Write `min_inconvenience(grid) -> int`.

## Examples

Example 1 comes from the source. Examples 2 to 5 are mine.

| # | grid | output | why |
|---|---|---|---|
| 1 | `[[0,0,0,1],[0,0,0,1]]` | `1` | A center at `(0, 0)` leaves every cell within distance 1. |
| 2 | `[[0,0,0,0,0]]` | `2` | There is no center at first, and the middle cell is the best place. |
| 3 | `[[1,1],[1,1]]` | `0` | The grid has no empty cell. |
| 4 | `[[1,0,0,0,0,0,0]]` | `2` | A center at column 4 serves columns 2 to 6 within distance 2. |
| 5 | a 5 x 5 grid whose only `1` is at `(2, 2)` | `2` | All four corners are at distance 2, and one new center cannot fix them all. |

## Constraints

- `1 <= n, m <= 500`.
- Every cell is `0` or `1`.
- The source stresses that efficiency is the hard part at the 500 x 500 size.

## Variants

The source shows no variants. These two are mine, and both are coded.

1. **Return the cell:** Write `best_placement(grid)`, which returns the smallest inconvenience and one cell that reaches it.
2. **Manhattan distance:** Write `min_inconvenience_manhattan(grid)`, where the distance is `|r1 - r2| + |c1 - c2|`. The output for Example 1 becomes `2`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. What changes if you may add two centers, or `k` centers?
2. What changes if some cells are walls and the distance is a walking distance?
3. How would you handle a grid that is too large for the memory of one machine?
4. How would you test this when you cannot run the code against an official answer?

## Assumptions

- **No empty cell:** The result is `0` when no empty cell remains after the change. The source does not define this case, so `0` is my choice.
- **No center at first:** Every distance is unbounded, so a center has to be added. The result then depends only on the grid size.
- **At most one change:** Leaving the grid as it is counts as a legal move.
- **Limit rule:** A cell at a distance exactly equal to the limit is served within the limit.
- **Cell that is returned:** `best_placement` returns `None` for the cell when the unchanged grid already reaches the best value. Otherwise it returns the valid cell with the smallest row, and then the smallest column.
- **Bad input:** An empty grid, an empty row, rows of different lengths, or a cell that is not the integer `0` or `1` raises `ValueError`. The booleans `True` and `False` are also rejected.
- **Size:** The code does not enforce the upper limit of 500.
- **Side effects:** The input grid is not changed.
