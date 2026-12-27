# m037: Answer whether an island of a given size exists

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Aug 2026). Only a short written summary was available, and it shows no examples. The class names, the examples and every item marked "mine" below are my own additions.

## Problem

You get a grid of 0s and 1s. A 1 is land and a 0 is water. An island is a group of land cells that connect to each other through neighboring land cells, and it is as large as it can be. Its size is the number of cells in it.

Write a class `IslandSizes(grid, directions=4)` with one method:

- `isSizeExist(size)` returns `True` when at least one island has exactly `size` cells, and `False` otherwise.

The grid is fixed after construction, and the caller sends many size queries to the same object. The `directions` parameter belongs to the first variant, so you can ignore it at first.

## Examples

The source gives no examples. All of these are mine, and they use four directions.

Grid A:

```
1 1 0 0 1
1 0 0 1 0
0 0 1 0 0
0 0 0 0 1
```

| Grid | Query | Answer | Reason |
| --- | --- | --- | --- |
| A | 3 | `True` | The top-left island has 3 cells. |
| A | 1 | `True` | Four islands have 1 cell each. |
| A | 2 | `False` | No whole island has 2 cells. |
| A | 4 | `False` | No island is that large. |
| A | 0 | `False` | An island has at least one cell. |
| `[[1]]` | 1 | `True` | The only cell is an island. |
| `[[0,0],[0,0]]` | 1 | `False` | The grid has no land. |
| `[]` | 1 | `False` | The grid has no cells. |

## Constraints

- The source states no size limits, so ask for them. The tests here use grids of up to 40,000 cells, and one island can fill the whole grid.
- The same object receives many queries. One test sends 20,000 queries to a grid of 200 by 200.
- The grid may be rectangular, and it may be empty.
- The caller's grid must stay unchanged.

## Variants

1. **Diagonal neighbors:** The source leaves the neighbor rule open and says to ask about it. Pass `directions=8` to let cells that touch at a corner connect. In grid A, `isSizeExist(3)` stays `True`, and there are now two islands of size 3 and one of size 1.
2. **Count (mine):** `count_of_size(size)` returns how many islands have exactly `size` cells.
3. **Range (mine):** `exists_between(low, high)` returns `True` when some island has a size from `low` to `high`, with both ends included.
4. **Land that appears over time (mine):** Write a class `GrowingIslands(rows, cols, directions=4)` that starts as all water. `add_land(row, col)` turns one cell into land and returns `True` when the cell was water before. `isSizeExist(size)` answers for the current grid, and the two calls may come in any order.

## Follow-ups

The source gives no follow-ups. These are my own guesses at natural next questions.

1. What happens to your code when one island has a million cells?
2. What would you change if only one query ever arrived?
3. The only island has 3 cells and the query is 2. Which mistake in the code would return `True`?
4. How much memory does your object need between queries in the worst case?
5. The grid is too large for memory and arrives one row at a time. What do you keep?
6. Cells can change from water to land and also from land to water. What do you do?
7. Many threads send queries at once, and the grid is replaced from time to time. How do you keep the answers correct?

## Assumptions

- **Neighbor rule:** Four directions (up, down, left, right) are the default, as in the public island-counting problem LeetCode 200. Any value other than 4 or 8 raises `ValueError`.
- **Touching rule:** Two land cells that share only a corner are separate with four directions and connected with eight. The grid does not wrap around at its edges.
- **Exact match:** `isSizeExist` tests for equality. A smaller part of a larger island does not count.
- **Zero and negative sizes:** The answer is `False` and the count is 0, because every island has at least one cell.
- **Size type:** A size or range end that is not an `int` raises `TypeError`, and so does a `bool`.
- **Range ends:** Both ends are included, so `exists_between(3, 3)` equals `isSizeExist(3)`. When `low > high` the range is empty and the answer is `False`.
- **Empty grid:** `[]` and `[[]]` are valid and hold no islands.
- **Bad grid:** Rows of different lengths, or a cell that does not equal 0 or 1, raise `ValueError`. The text `"1"` is a bad cell.
- **Snapshot:** The answers describe the grid at construction time. A later edit to the caller's list changes nothing.
- **Growing grid:** Adding land to a land cell changes nothing and returns `False`. A row or column outside the grid, including a negative one, raises `ValueError`. So does a negative grid dimension.
