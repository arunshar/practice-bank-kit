# p136: Count the ways a ball can leave a grid within a move limit

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Dec 2025 | **Mentions:** 1 | **Difficulty:** hard | **Frequency:** single report

**Source:** a reported Apple interview (Dec 2025). The source gives the task, two examples and the limits. It names the inputs but no function, and it lists no follow-ups.

## Problem

A ball lies on a cell of a grid with `m` rows and `n` columns. The first cell is row `startRow` and column `startColumn`, and both are counted from 0. In one move, the ball goes one cell up, down, left or right.

A move from a cell at the edge can push the ball outside, and the path then ends. The ball may make no more than `maxMove` moves. Count the different paths that end outside.

The number can be huge, so return it modulo $10^9 + 7$.

For practice, you write `count_exit_paths(m, n, max_move, start_row, start_column)`.

## Examples

The first two examples come from the source. The others are mine.

| `m` | `n` | `maxMove` | `startRow` | `startColumn` | Answer |
|---|---|---|---|---|---|
| 2 | 2 | 2 | 0 | 0 | 6 |
| 1 | 3 | 3 | 0 | 1 | 12 |
| 1 | 1 | 5 | 0 | 0 | 4 |
| 3 | 3 | 1 | 1 | 1 | 0 |
| 3 | 3 | 2 | 1 | 1 | 4 |
| 4 | 4 | 0 | 0 | 0 | 0 |

In the first example, two paths leave at once from the corner. Moving right first gives two more ways out, and moving down first gives another two. The total is 2 + 2 + 2 = 6.

## Constraints

From the source:

- `m` and `n` are between 1 and 50.
- `maxMove` is between 0 and 50.
- The first cell lies inside the grid.

## Variants

The source lists no variants. These three are mine.

1. **Every first cell:** Write `count_exit_paths_everywhere(m, n, max_move)`. It returns a table with `m` rows and `n` columns. Each entry is the answer for a ball that begins at that cell.
2. **Walls:** Write `count_exit_paths_with_walls(grid, max_move, start_row, start_column)`. The grid is a list of equally long strings, where `.` is a free cell and `#` is a wall. The ball cannot move onto a wall, and such a move does not exist. It is not a path and it is not counted.
3. **Huge move limit:** Write `count_exit_paths_huge_limit(m, n, max_move, start_row, start_column)`. The grid has at most 16 cells, but `max_move` can be as large as $10^{18}$.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How do you count only the paths that leave on exactly the last allowed move?
2. Each move picks one of the four directions with equal chance. What is the chance that the ball is out after at most `maxMove` moves?
3. Why is it safe to reduce modulo $10^9 + 7$ in every step?
4. What is the running time of a plain recursive solution, and how can you make it faster?
5. How much memory does your solution need? Can you lower it?

## Assumptions

- **End of a path:** A path ends at the moment the ball leaves the grid. The ball does not come back.
- **Different paths:** Two paths are different when their sequences of moves are different. From a corner, leaving upward and leaving sideways are two paths.
- **Repeated cells:** The ball may visit a cell more than once.
- **Bad input:** Every number must be an integer, and a boolean is refused. `ValueError` is raised when `m` or `n` is below 1, when `max_move` is below 0, or when the first cell is outside the grid.
- **Bad wall grid:** An empty grid, rows of different lengths, any character other than `.` and `#`, or a first cell on a wall raises `ValueError`.
- **Large input:** The code does not enforce the upper limits of 50. The function for a huge limit does not enforce 16 cells, but it gets slow quickly above that.
