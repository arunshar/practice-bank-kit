# o038: Maximum-score grid path with limited jumps

**Kind:** coding. **Topic:** dynamic programming on 1-D arrays and grids. **Roles:** SWE. **Level:** not stated. **Round:** not stated. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** hard.

**Source:** a reported OpenAI interview (month not shown). Only a short summary was available. It names the integer grid, the starting column in the top row, the limit of K two-row jumps, the goal and three further parts. It gives no signature, no examples, no size limits, no list of normal moves and no bonus rule. I chose those details, and they are listed under Assumptions.

## Problem

You are given a rectangular grid of integers, which may be negative. A path starts in the top row at column `start_col` and ends when it stands on a cell of the bottom row.

From cell `(r, c)` there are two kinds of move:

- **Step:** go down one row, to `(r + 1, c - 1)`, `(r + 1, c)` or `(r + 1, c + 1)`.
- **Jump:** go down two rows in the same column, to `(r + 2, c)`. The path does not visit the cell in between. One path may use at most `max_jumps` jumps.

Every move must land inside the grid. The score of a path is the sum of the values of the cells that it visits, including the first and the last cell.

Write this function:

```python
def best_score(grid, start_col, max_jumps, bonus=0, jump_offsets=(0,)) -> int: ...
```

Return the largest score of any path. The last two arguments belong to later parts, so ignore them at first.

## Examples

The source gives no examples. All of these are mine.

**Example 1:**

```text
grid = [[ 1,  2,  3],
        [-5, -9, -4],
        [ 6,  0,  7],
        [-1, -8, -2],
        [ 4,  5,  9]]
start_col = 1
```

| `max_jumps` | Result | A best path (values) |
|---|---|---|
| 0 | 12 | 2, -4, 7, -2, 9 |
| 1 | 14 | 2, -4, 7, then a jump to 9 |
| 2 | 14 | The same path is still best. Two jumps would give 2, 0, 5, which is only 7. |

**Example 2:** `best_score([[4, -7, 6]], 1, 3)` returns -7, because the start cell is already in the bottom row.

**Example 3:** `best_score([[1], [-5]], 0, 1)` returns -4. A jump would leave the grid, so the path must step onto -5.

## Constraints

- The source gives no size limits. I use up to 200 rows, 200 columns and 10 jumps as a working size.
- The grid has at least one row and one column, and all rows have the same length.
- `0 <= start_col < number of columns`, and `max_jumps >= 0`.

## Variants

The source reports no variants. These three are mine.

1. **Wider jumps:** `jump_offsets` lists the column changes that a jump may make. With `(-1, 0, 1)` a jump from `(r, c)` can land on `(r + 2, c - 1)`, `(r + 2, c)` or `(r + 2, c + 1)`. In Example 1 the result becomes 16 for one jump and 18 for two jumps.
2. **Exactly K jumps:** Write `best_score_exact_jumps(grid, start_col, jumps)`. The path must use exactly `jumps` jumps. Return `None` when no such path exists. Example 1 gives 12, 14 and 7 for 0, 1 and 2 jumps, and `None` for 3.
3. **Bonus for equal neighbors in the grid:** Write `best_score_neighbor_bonus(grid, start_col, max_jumps, bonus)`. Each visited cell adds `bonus` once for every cell directly above, below, left or right of it that holds the same value. That neighbor does not have to be on the path. For `[[2, 2], [2, 0]]`, start column 0, no jumps and bonus 1, the result is 7.

## Follow-ups

The first three come from the source. The source names the bonus only in general words, so the exact rule in part 3 is mine. Questions 4 to 6 are also mine.

1. **Return a best path:** Write `best_path(grid, start_col, max_jumps, bonus=0, jump_offsets=(0,))`. Return the visited cells as a list of `(row, column)` pairs. When several paths are best, return the list that comes first in Python list order. Example 1 with one jump gives `[(0, 1), (1, 2), (2, 2), (4, 2)]`.
2. **Count the best paths:** Write `count_best_paths(grid, start_col, max_jumps, bonus=0, jump_offsets=(0,))`. Return how many different paths reach the best score, modulo $10^9 + 7$. A 3 by 2 grid of zeros with start column 0 gives 4 without jumps and 5 with one jump.
3. **Adjacency bonus:** Each step between two cells that hold equal values adds `bonus` to the score. A jump never earns the bonus, because its two cells do not touch. For `[[1, 0], [5, 1], [0, 1]]`, start column 0 and no jumps, the best score is 7 without a bonus and 23 with a bonus of 10.
4. How much memory do you need when only the score is wanted?
5. What changes if the bonus depends on the previous move, such as a reward for two steps in the same direction?
6. What changes if the path may start in any column?

## Assumptions

- **Normal moves:** The source does not list them. A step goes down one row to the same column or a neighboring column. There is no sideways move, no upward move and no wrap-around at the edges.
- **Landing column of a jump:** The source does not state it. The base problem keeps the same column, and Variant 1 widens it.
- **Skipped cell:** A jump does not collect the cell that it passes over.
- **End of the path:** The path must land on the bottom row. A jump from the row just above the bottom is illegal.
- **At most K:** Unused jumps have no value and no cost. A limit larger than the grid can use is allowed.
- **Same path:** Two paths are the same exactly when they visit the same list of cells.
- **Tie rule:** `best_path` compares the lists cell by cell, first by row and then by column. A step therefore comes before a jump, and a move to the left comes before a move to the right.
- **Modulus:** Only the count is reduced. Scores are exact integers.
- **Bonus:** It may be any integer, including zero and negative numbers. The default of zero switches it off.
- **Jump offsets:** They are distinct integers in any order. An empty collection means that no jump is possible.
- **Invalid input:** All functions raise `ValueError` for an empty or ragged grid, a value that is not an integer (a boolean counts as not an integer), a start column outside the grid, a negative jump limit, a bonus that is not an integer, or repeated jump offsets. A negative start column is an error and never means "from the right".
- **Input:** The functions do not change the grid.
