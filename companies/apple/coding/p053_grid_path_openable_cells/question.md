# p053: Shortest grid path when blocked cells can open

**Metadata:** kind coding, topic shortest paths and grid search, role SWE, level senior in the report, round onsite coding on the question page, difficulty medium on the page and easy according to the candidate, reported May 2026, 1 mention, reported frequency single report.

**Source:** a reported Apple interview (May 2026). The heading of the report calls the interview a phone screen, while the question page calls the round onsite coding. The page gave a short statement, and the report gave the input format and the limits. The source gave no hint, no solution and no test cases.

## Problem

A grid has `m` rows and `n` columns. The value `0` marks an open cell, and the value `1` marks a blocked cell.

You stand on a start cell `(sr, sc)` and want to reach a target cell `(tr, tc)`. One move takes you to the next cell up, down, left or right. You may not leave the grid, and you may not enter a blocked cell.

Write `shortest_steps(grid, start, target)`, which returns the smallest number of moves. Return `-1` when no route exists.

The report also gives a text format. The first line holds `m n`, the next `m` lines hold the rows, and the last line holds `sr sc tr tc`. Write `shortest_steps_from_text(text)` for that format.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** Moving from `(0,0)` to `(2,0)` takes `6` moves, because the only gap in the wall is on the right.

```text
0 0 0
1 1 0
0 0 0
```

**Example 2:** Moving from `(0,0)` to `(1,1)` gives `-1`, because the two open cells touch only at a corner.

```text
0 1
1 0
```

**Example 3:** When the start and the target are the same open cell, the answer is `0`.

**Example 4:** The text `"2 2\n01\n10\n0 0 1 1"` is Example 2 in the text format, so it gives `-1`.

## Constraints

- `1 <= m, n <= 2000`.
- One query should take about $O(mn)$ time.

## Variants

The source says that blocked cells may be converted to open ones, and that the wording was left loose on purpose. Variants 1 and 2 are its two readings. The source names 4 or 8 directions as a point to clarify, and variant 3 covers it. Variant 4 is mine.

1. **The route clears cells:** You may open up to `max_clears` blocked cells along your route. Write `shortest_steps_with_clearing(grid, start, target, max_clears)`. In the grid below, going from `(0,0)` to `(0,4)` gives `-1`, `8`, `4` and `4` for limits 0, 1, 2 and 3. The example is mine.

   ```text
   0 1 1 0 0
   0 1 0 1 0
   0 0 0 1 0
   ```

2. **Cells open over time:** Blocked cells become open one after another, and path queries arrive between the changes. This bank fixes the start cell and lets the target change. Write a class `OpeningGrid(grid, start)` with `open_cell(cell)` and `steps_to(target)`. In the same grid, `steps_to((0,4))` is `-1` at first. It is `8` after `(1,3)` opens, still `8` after `(0,1)` opens, and `4` after `(0,2)` opens.
3. **Eight directions:** A move may also go to a corner neighbor. Every function except the text one takes an optional argument `diagonal`, and so does the class. Example 2 then gives `1`.
4. **Fewest clears:** The number of moves no longer matters. Write `fewest_clears(grid, start, target)`, which returns the smallest number of blocked cells that must open so that a route exists. The grid in variant 1 gives `1`.

## Follow-ups

Follow-ups 1 and 2 come from the source. Follow-ups 3 to 6 are mine.

1. What is the shortest path when you may clear obstacles?
2. Cells may change from blocked to open many times, and shortest-path queries repeat. How do you make the queries fast? Compare computing each answer from scratch with updating earlier results.
3. What changes when both the start and the target differ from query to query?
4. What changes when an open cell can become blocked again?
5. How do you return the route itself?
6. How do you speed up a single query on a very large grid?

## Assumptions

- **Length:** The length is the number of moves. The number of cells on the route is one more.
- **Same cell:** If the start equals the target and the cell is open, the answer is 0.
- **Blocked ends:** In the base problem and in variant 2, a blocked start or target gives -1, even when they are the same cell.
- **Clearing the ends:** In variants 1 and 4, a blocked start or target costs one clear. If they are the same blocked cell, it costs one clear in total.
- **Clearing cost:** Clearing takes no move. A limit of 0 gives the base problem.
- **Limit:** `max_clears` must be an integer of at least 0. Anything else raises `ValueError`. A limit larger than the grid is allowed.
- **Corners:** Cells that touch only at a corner are not neighbors with four directions. With `diagonal=True`, a move may pass between two blocked cells that touch at that corner.
- **Opening a cell:** An opened cell stays open. `open_cell` returns `True` when the cell was blocked and `False` when it was already open.
- **Opening the start:** In variant 2 the start may be blocked at first, and routes exist only after it opens.
- **Validation:** A grid or row that is not a list or tuple, an empty grid, rows of different lengths, or a cell value other than the integers 0 and 1 raises `ValueError`. Booleans are rejected. A cell must be a pair of integers inside the grid, and anything else raises `ValueError`.
- **Text format:** The marks of a row may be packed or separated by spaces, and blank lines are ignored. Numbers use ASCII digits. Any other form raises `ValueError`.
- **Large input:** The code does not enforce the limit of 2000 per side.
- **Input safety:** No function changes the caller's grid.
