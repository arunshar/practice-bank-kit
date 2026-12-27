# f093: Total area of the inland lakes in a grid

**Metadata:** kind coding | topic shortest paths and grid search | difficulty not shown | roles not shown | level not shown | round not stated | reported Dec 2026 | mentions 1 (single report)

**Source:** a reported Snowflake interview (Dec 2026). The full statement and one example were visible. The hint and solution panels were closed. The month is the date of a linked interview guide.

## Problem

You get a grid with `R` rows and `C` columns. The character `1` marks a land cell and `0` marks a water cell.

You can move between water cells by stepping up, down, left or right. Water that can reach the edge of the grid this way is open sea. All other water is shut in by land, and it forms inland lakes.

Return the total area of the inland lakes. The area is the number of water cells that belong to any lake.

Write `enclosed_water_area(grid)`. The argument `grid` is a list of `R` strings, and each string has length `C`.

Also write `solve(text)`, which takes the raw input and returns the same number. The first line of the input holds `R C`. Then `R` lines follow, one for each row.

## Examples

Example 1 is from the source, which shows it twice. The other examples are mine.

**Example 1 (source):**

```
3 3
111
101
111
```

The answer is `1`.

| `grid` | Answer | Reason |
|---|---|---|
| `["11111", "10101", "11111"]` | 2 | There are two lakes of one cell each. |
| `["11111", "10001", "10101", "10001", "11111"]` | 8 | One lake surrounds a land cell. |
| `["101", "101", "111"]` | 0 | The water reaches the top edge. |
| `["0111", "1011", "1101", "1111"]` | 2 | The two inner water cells touch the edge water only at corners. |
| `["000", "000", "000"]` | 0 | All the water is open sea. |

## Constraints

- $R \le 1000$ and $C \le 1000$, as the source states.
- The source gives no lower limit. In the raw input, $R \ge 1$ and $C \ge 1$.
- Every row holds only the characters `0` and `1`.

## Variants

The source shows no variants. All of these are mine. The source lists the closed islands count as a similar public problem, and variant 1 is closest to it.

1. **How many lakes:** Write `count_inland_lakes(grid)`. It returns the number of separate lakes. For the second row of the table above the result is 1, and for the first row it is 2.
2. **Each lake:** Write `inland_lake_areas(grid)`. It returns the area of every lake, largest first. A grid with no lake gives `[]`.
3. **Corners connect:** Write `enclosed_water_area_diagonal(grid)`. Water can now also move diagonally to a cell that shares a corner. For `["0111", "1011", "1101", "1111"]` the result is 0.
4. **Rows arrive one at a time:** Write `enclosed_water_area_by_rows(rows)`. The argument is an iterable of row strings that you can read only once. The number of rows is not known in advance. Your extra memory may grow with the width of a row, but not with the number of rows. The rules are those of the base problem.

## Follow-ups

The source shows no follow-ups. These are the ones that I would expect.

1. The grid can hold $10^6$ cells. What can go wrong in Python?
2. You may change the grid. How much extra memory can you save?
3. The grid does not fit in memory. What do you do?
4. Land cells turn into water one at a time. How do you keep the total up to date?
5. What changes when water cells turn into land one at a time?
6. The grid is split into tiles on many machines. How do you combine the results?

## Assumptions

- **Moves:** Water connects through the four sides, as the source states. Two water cells that touch only at a corner are not connected. Variant 3 changes this.
- **Edge:** Every water cell in the first or last row or column is open sea. So is all water connected to it. Touching the edge with one cell is enough.
- **Outside the grid:** Nothing outside the grid is land. A grid with fewer than 3 rows or fewer than 3 columns therefore has no lake.
- **Empty grid:** `[]` and rows of length zero hold no cells. The grid functions return 0 or `[]` for them.
- **Bad grid:** Rows of different lengths, a row that is not a string, or a character other than the ASCII `0` and `1` raise `ValueError`. A single string in place of the list of rows also raises `ValueError`.
- **Bad raw input:** `R` and `C` must be positive integers written with ASCII digits. The first line holds only `R` and `C`, and each row is on its own line. The number of rows must equal `R`, and each row must have length `C`. Otherwise `solve` raises `ValueError`. Extra blank lines and spaces around lines are ignored.
- **Input is kept:** No function changes the grid that it receives.
