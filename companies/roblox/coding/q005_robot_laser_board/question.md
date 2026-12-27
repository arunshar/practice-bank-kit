# q005: Longest safe straight move for a robot on a board with lasers

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Difficulty:** medium. **Roles:** SWE. **Level:** intern and new grad. **Round:** CodeSignal online assessment, one of two questions in 50 minutes. **Reported:** Aug, Sep and Oct 2026 (last asked 3 Oct 2026). **Mentions:** 3. **Source:** a reported Roblox interview (Oct 2026).

## Problem

A robot stands on a rectangular board with `num_rows` rows and `num_cols` columns. Rows and columns are numbered from 1. The robot starts at `(cur_row, cur_col)`.

The list `laser_coordinates` holds one `[row, col]` pair per laser. A laser makes every cell in its row unsafe, and it also makes every cell in its column unsafe.

The robot picks one direction out of up, down, left and right. It then moves in that direction one cell at a time and never turns. It stops before it would enter an unsafe cell or leave the board. The start cell does not count as a step.

The start cell is protected. The robot survives there even when a laser covers that cell. The protection covers only that one cell.

Write a function that returns the largest number of steps the robot can take over the four directions.

```python
def solution(num_rows: int, num_cols: int, cur_row: int, cur_col: int,
             laser_coordinates: Sequence[Sequence[int]]) -> int: ...
```

The reported signature is `int solution(int numRows, int numCols, int curRow, int curCol, int[][] laserCoordinates)`. This bank uses the same order of arguments with Python names.

## Examples

Example 1 comes from the source. Examples 2 to 5 are mine.

| # | num_rows | num_cols | cur_row | cur_col | laser_coordinates | Output |
|---|---|---|---|---|---|---|
| 1 | 8 | 8 | 5 | 3 | `[[1, 6], [2, 8]]` | 3 |
| 2 | 4 | 7 | 2 | 3 | `[]` | 4 |
| 3 | 6 | 6 | 3 | 3 | `[[3, 6]]` | 3 |
| 4 | 5 | 5 | 3 | 3 | `[[3, 3]]` | 0 |
| 5 | 1 | 1 | 1 | 1 | `[]` | 0 |

- **Example 1:** Rows 1 and 2 are unsafe, and so are columns 6 and 8. The robot can take 2 steps up, 3 steps down, 2 steps left or 2 steps right.
- **Example 3:** The laser covers the start row, so the robot cannot move left or right. It can take 2 steps up or 3 steps down.
- **Example 4:** The laser sits on the start cell, so its row and its column are both unsafe. No first step is safe.

## Constraints

- The source gives no numeric limits for the coordinate form.
- One report says that the best possible running time is not required. Any solution within O(num_rows * num_cols * number of lasers) passes.
- The text grid form in the Variants section states 1 <= R, C <= 2000.

## Variants

1. **Safe start (intern and new grad version):** The input promises that no laser covers the start cell. `solution` handles this form without a change.
2. **Unprotected start:** The start has no protection. If a laser covers the start row or the start column, the robot has no safe move and the answer is 0. Write `max_safe_steps_unprotected` with the same arguments.
3. **Text grid with walls:** The board is a list of strings. `S` is the start, `#` is a wall, `L` is a laser and `.` is an empty cell. There is exactly one `S`, and the start is protected. The robot also stops before a wall. Write `max_safe_steps_grid(grid)`. The source says that it reconstructed this statement from a short post, so the details are not confirmed.
4. **Text input for the grid:** The first line holds `R C`, and R grid rows follow. Write `max_safe_steps_from_text(text)`, which returns the number that the program would print.

Both grid examples below come from the source.

| Input | Output |
|---|---|
| `3 5` then `.....`, `..S..`, `.....` | 2 |
| `4 5` then `.....`, `.S#..`, `..L..`, `.....` | 1 |

## Follow-ups

The source lists no follow-up questions. It only advises you to ask which start rule applies before you write code. The follow-ups below are mine.

1. Which question about the start cell must you ask before coding, and how does each answer change the result?
2. The board and the lasers stay fixed, and many start cells arrive. How do you answer all of them quickly? Write `max_safe_steps_many(num_rows, num_cols, laser_coordinates, starts)`.
3. What changes when a wall stops a laser beam?
4. What changes when the robot may turn, and you want the number of cells it can reach?
5. How would you test this in the time that the assessment leaves you?

## Assumptions

- **Start rule:** The base problem uses the protected start, because it also covers the safe start version.
- **Protection:** Only the start cell is protected. Its neighbors on an unsafe start row or column stay unsafe.
- **Zero steps:** Staying in place is allowed, so the answer is 0 when no direction has a safe first step.
- **Touching rule:** A line next to the start gives 0 steps in that direction. A line on the board edge stops the robot one cell before the edge.
- **Lasers on the board:** Every laser must lie on the board. The list may be empty, and it may hold repeated lasers.
- **Laser on the start:** The coordinate form allows a laser on the start cell. The grid form cannot show this case.
- **Walls and beams:** A wall does not stop a laser beam. The source says that a laser covers its whole row and column.
- **Grid coordinates:** The grid forms take no coordinates, so the numbering of rows does not matter there.
- **Bad input:** The functions raise `ValueError` for a board side below 1, a start or laser off the board, and a laser entry that does not have two numbers. The grid forms also raise it for an empty grid, rows of different lengths, an unknown character, a number of `S` cells other than one, and a header that does not match the rows.
- **Line format:** The header and each grid row stand on their own lines. Spaces, tabs and blank lines around the content are ignored.
- **Header digits:** The two header numbers use only the ASCII digits 0 to 9.
