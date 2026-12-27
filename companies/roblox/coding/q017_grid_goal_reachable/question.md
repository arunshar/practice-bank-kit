# q017: Can the goal cell be reached on a grid with obstacles

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen with the ads team, 45 minutes | **Reported month:** not stated | **Difficulty:** not stated, medium by this bank's estimate | **Mentions:** 1

**Source:** a reported Roblox interview (month not stated). Only a two-sentence listing summary was available. It gives the task and says that a complexity discussion is expected. The signature, the input format, the examples and the edge rules below are mine. The answer is adapted from the Apple bank (p053), which asks for the shortest path on the same kind of grid.

## Problem

A grid has `m` rows and `n` columns. Some cells are free, and the others hold obstacles. You are given a start cell and a goal cell.

One move takes you from a cell to the next cell up, down, left or right. You may not leave the grid, and you may not enter an obstacle.

Write `can_reach(grid, start, goal) -> bool`. It returns `True` when some sequence of moves leads from the start to the goal, and `False` otherwise. The value `0` marks a free cell and `1` marks an obstacle. A cell is a pair `(row, column)` that counts from 0.

Be ready to state and defend the time and the space complexity.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** Going from `(0,0)` to `(2,0)` gives `True`, because the wall has a gap on the right.

```text
0 0 0
1 1 0
0 0 0
```

**Example 2:** Going from `(0,0)` to `(2,0)` gives `False`, because the wall has no gap.

```text
0 0 0
1 1 1
0 0 0
```

**Example 3:** Going from `(0,0)` to `(1,1)` gives `False`, because the two free cells touch only at a corner.

```text
0 1
1 0
```

**Example 4:** On the grid `[[0]]`, going from `(0,0)` to `(0,0)` gives `True`. On the grid `[[1]]` it gives `False`.

## Constraints

- The source gives no limits.
- This bank assumes `1 <= m, n <= 1000`, so a grid can hold a million cells.

## Variants

The source reports no variants. These three are mine.

1. **Eight directions:** A move may also go to a corner neighbor. Every function here takes an optional argument `diagonal`, and so does the class. Example 3 then gives `True`.
2. **Return a route:** Write `find_route(grid, start, goal)`, which returns the cells of a route with the fewest moves, both ends included. It returns an empty list when no route exists. Example 1 has one shortest route, and it has 7 cells: `(0,0) (0,1) (0,2) (1,2) (2,2) (2,1) (2,0)`.
3. **Many queries while obstacles disappear:** Write a class `GridQueries(grid)` with `can_reach(start, goal)` and `open_cell(cell)`. Both ends may change from query to query. In Example 2, `can_reach((0,0), (2,0))` is `False` at first, and it is `True` after `open_cell((1,1))`.

## Follow-ups

Follow-up 1 comes from the source. The others are mine.

1. What are the time and space complexities, and what drives each one?
2. Would you change your method if the interviewer asked for the shortest route?
3. Can you use less extra memory?
4. What happens on a very large grid with a long winding route?
5. How do you answer many queries on the same grid?
6. What changes when free cells can become blocked again?
7. What changes when some cells cost more to enter than others?

## Assumptions

- **Directions:** The base problem uses four directions. The source does not say.
- **Blocked ends:** A blocked start or goal gives `False`, even when they are the same cell. The source does not say.
- **Same cell:** When the start equals the goal and the cell is free, the answer is `True` with zero moves. `find_route` then returns that one cell.
- **Corners:** Cells that touch only at a corner are not neighbors with four directions. With `diagonal=True`, a move may pass between two obstacles that touch at that corner.
- **Several shortest routes:** `find_route` may return any route with the fewest moves.
- **Opening a cell:** An opened cell stays free. `open_cell` returns `True` when the cell was blocked and `False` when it was already free.
- **Validation:** `ValueError` is raised for an empty grid, a grid or a row that is not a list or tuple, rows of different lengths, or a cell value other than the integers 0 and 1. Booleans are rejected. A start, goal or opened cell must be a pair of integers inside the grid, and a negative index raises `ValueError`.
- **Large input:** The code does not enforce the assumed limit of 1000 per side.
- **Input safety:** No function changes the caller's grid.
