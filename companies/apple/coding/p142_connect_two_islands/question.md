# p142: Fewest water cells to flip to join two islands

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Nov 2025 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2025). The question page gives a short statement with two examples. It shows no variant and no follow-up.

## Problem

You receive a square grid of 0 and 1. A 1 is land and a 0 is water. An island is a group of land cells that are connected to each other, and it is as large as possible. The grid holds exactly two islands.

You may flip water cells to land. Return the smallest number of cells that you must flip so that the two islands become one.

Write `fewest_flips(grid) -> int`.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

| # | `grid` | Result | Reason |
|---|---|---|---|
| 1 | `[[0,1],[1,0]]` | 1 | The islands touch only at a corner, so one flip is still needed. |
| 2 | `[[0,1,0],[0,0,0],[0,0,1]]` | 2 | Two flips form a path, such as (1,1) and (1,2). |
| 3 | `[[1,1,1,1,1],[1,0,0,0,1],[1,0,1,0,1],[1,0,0,0,1],[1,1,1,1,1]]` | 1 | One island surrounds the other. |
| 4 | `[[1,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,1]]` | 5 | The islands are in opposite corners. |

## Constraints

These come from the source.

- The grid has `n` rows and `n` columns, with `2 <= n <= 100`.
- The grid holds exactly two islands.

## Variants

The source shows none. These four are my own practice extensions.

- **A, corners count:** Cells also connect through their corners, for islands and for flipped cells. Write it as `fewest_flips(grid, diagonal=True)`. Example 2 then gives 1. Example 1 is no longer valid, because its two cells are already one island.
- **B, show the cells:** Write `cheapest_bridge(grid)`. It returns the number of flips and one list of cells that achieves it, as a path from one island to the other. For `[[1,0,0,1]]` the result is `(2, [(0,1), (0,2)])`.
- **C, prices:** Each water cell has its own price, and some cells must stay water. Write `cheapest_bridge(grid, costs)`, where `costs[r][c]` is an integer of at least 0, or `None` for a cell that must stay water. It returns the lowest total price and the cells, or `None` when the islands cannot be joined. For `[[1,0,1],[0,0,0]]` with prices `[[0,9,0],[2,2,2]]` the result is `(6, [(1,0), (1,1), (1,2)])`.
- **D, many islands:** The grid holds two or more islands. Write `closest_islands(grid)`. It returns the fewest flips that join some two of them. For `[[1,0,0,1,0,1]]` the result is 1.

## Follow-ups

The source shows none. These are my own practice questions.

1. Your first version uses recursion and crashes on a large grid. Why, and how do you fix it?
2. Is there a formula for the answer that uses only the coordinates of the land cells? When does it stop working?
3. The two islands exchange their roles. Do the answer and the cost of your method stay the same?
4. The grid holds many islands, and all of them must become one. How does the problem change?
5. The grid has billions of cells and does not fit in memory. What do you do?
6. How would you test this function?

## Assumptions

- **Connection:** The page does not say which neighbors count. Its first example returns 1 for two cells that touch at a corner, so cells connect only through their four sides.
- **Shape:** The source uses a square. The code also accepts a rectangle, and it has no upper limit on the size.
- **Bad input:** Rows of different lengths, a cell that is not the integer 0 or 1, and a wrong number of islands raise `ValueError`. Variant D needs at least two islands.
- **Ties:** If several sets of cells are equally cheap, `cheapest_bridge` may return any of them.
- **Prices:** The price of a land cell is ignored. `costs` must have the shape of the grid, and a negative or non-integer price on a water cell raises `ValueError`.
- The input stays unchanged.
