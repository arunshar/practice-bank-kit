# o038: Maximum-score grid path with limited jumps

**Kind:** coding. **Topic:** dynamic programming on 1-D arrays and grids. **Roles:** SWE. **Level:** not stated. **Round:** phone screen. **Reported month:** Jul 2026. **Mentions:** 1 (single report). **Difficulty:** hard.

**Source:** a reported OpenAI interview (Jul 2026). The full page gives the moves, the four parts, one board and two legal paths on it. It gives no best score, no size limits and no function signatures. The page lists the stage as a phone screen, while the title of its one linked report speaks of an onsite. I chose those details, and Assumptions marks each choice.

## Problem

You are given a rectangular grid of integers called `board`, a start column `p` and a jump budget `K`. A path starts at cell `(0, p)` and ends when it stands on a cell of the last row.

From cell `(r, c)` there are two kinds of move:

- **Step:** go down one row, to `(r + 1, c - 1)`, `(r + 1, c)` or `(r + 1, c + 1)`.
- **Jump:** go down two rows in the same column, to `(r + 2, c)`. The path does not visit the cell in between. One path may use at most `K` jumps.

Every move must land inside the board. In a board with `N` rows, a jump from row `N - 3` to the last row is legal. The score of a path is the sum of the values of the cells that it visits, including the first and the last cell.

**Part 1, the score:** Return the largest score of any path.

**Part 2, a path:** Return one path that reaches the largest score, as a list of `(row, column)` pairs. Any best path is accepted.

**Part 3, the count:** Return how many different paths reach the largest score, modulo $10^9 + 7$.

**Part 4, two bonuses:** The score of a path gains two extra rules.

1. Each pair of cells that are visited one after the other and hold equal values adds `X`.
2. Each group of three cells that are visited one after the other and hold strictly increasing values adds `Y`.

Write these functions. The arguments after `K` belong to part 4 and to the variants, so ignore them at first.

```python
def best_score(board, p, K, X=0, Y=0, jump_offsets=(0,), jump_earns_bonus=True) -> int: ...
def best_path(board, p, K, X=0, Y=0, jump_offsets=(0,), jump_earns_bonus=True) -> list: ...
def count_best_paths(board, p, K, X=0, Y=0, jump_offsets=(0,), jump_earns_bonus=True) -> int: ...
```

## Examples

**Example 1:** The board, `p`, `K` and the two paths come from the source.

```text
board = [[1, 2, 3, 4],
         [5, 6, 1, 2],
         [7, 8, 9, 1],
         [3, 2, 5, 6]]
p = 1, K = 1
```

One legal path is `(0,1), (1,1), (2,2), (3,3)`. A legal path with a jump is `(0,1), (2,1), (3,2)`.

The source gives no results for this board. I computed the ones below.

| `X` | `Y` | Best score | A best path (values) |
|---|---|---|---|
| 0 | 0 | 23 | 2, 6, 9, 6. It is the only best path, so the count is 1. |
| 0 | 10 | 33 | The same path, where 2, 6, 9 earns `Y` once |
| 30 | 10 | 40 | 2, 1, 1, 6, where the two ones earn `X` |

The other examples are mine.

**Example 2:**

```text
board = [[ 1,  2,  3],
         [-5, -9, -4],
         [ 6,  0,  7],
         [-1, -8, -2],
         [ 4,  5,  9]]
p = 1
```

| `K` | Result | A best path (values) |
|---|---|---|
| 0 | 12 | 2, -4, 7, -2, 9 |
| 1 | 14 | 2, -4, 7, then a jump to 9 |
| 2 | 14 | The same path is still best. Two jumps would give 2, 0, 5, which is only 7. |

With `K = 1`, `best_path` returns `[(0, 1), (1, 2), (2, 2), (4, 2)]`.

**Example 3:** `best_score([[4, -7, 6]], 1, 3)` returns -7, because the start cell is already in the last row.

**Example 4:** `best_score([[1], [-5]], 0, 1)` returns -4. A jump would leave the board, so the path must step onto -5.

**Example 5, the count:** A 3 by 2 board of zeros with `p = 0` gives 4 best paths without jumps and 5 with one jump.

**Example 6, the bonuses:**

| Call | Result | Reason |
|---|---|---|
| `best_score([[1, 0], [5, 1], [0, 1]], 0, 0)` | 7 | The values 1, 5, 1 |
| `best_score([[1, 0], [5, 1], [0, 1]], 0, 0, X=10)` | 23 | The values 1, 1, 1 hold two equal pairs |
| `best_score([[1], [2], [3], [4]], 0, 0, Y=100)` | 210 | 1, 2, 3 and 2, 3, 4 each earn `Y` |
| `best_score([[1], [-5], [1]], 0, 1, X=3)` | 5 | The jump puts the two ones next to each other on the path |

## Constraints

- The source gives no size limits. I use up to 200 rows, 200 columns and 10 jumps as a working size.
- The board has at least one row and one column, and all rows have the same length. Values may be negative.
- `0 <= p < number of columns`, and `K >= 0`.

## Variants

The source reports no variants. All five of these are the bank's own practice variants.

1. **Bonuses for steps only:** With `jump_earns_bonus=False`, a pair or a triple that contains a jump adds nothing. In the last row of Example 6 the result becomes 2.
2. **The first best path:** Write `first_best_path` with the same arguments as `best_path`. When several paths are best, it returns the list that comes first in Python list order.
3. **Wider jumps:** `jump_offsets` lists the column changes that a jump may make. With `(-1, 0, 1)` a jump from `(r, c)` can land on `(r + 2, c - 1)`, `(r + 2, c)` or `(r + 2, c + 1)`. In Example 2 the result becomes 16 for one jump and 18 for two jumps.
4. **Exactly K jumps:** Write `best_score_exact_jumps(board, p, K)`. The path must use exactly `K` jumps. Return `None` when no such path exists. Example 2 gives 12, 14 and 7 for 0, 1 and 2 jumps, and `None` for 3.
5. **Bonus for equal neighbors on the board:** Write `best_score_neighbor_bonus(board, p, K, bonus)`. Each visited cell adds `bonus` once for every cell directly above, below, left or right of it that holds the same value. That neighbor does not have to be on the path. For `[[2, 2], [2, 0]]`, `p = 0`, no jumps and bonus 1, the result is 7.

## Follow-ups

The source reports none beyond the four parts. These are mine.

1. How much memory do you need when only the score is wanted?
2. What changes if the bonus depends on the direction, such as a reward for two steps in the same direction?
3. What changes if `Y` needs four increasing values in a row, or any number `L`?
4. What changes if the path may start in any column?

## Assumptions

- **What counts as consecutive:** The source speaks of cells that are visited consecutively, and it does not say whether a jump breaks the link. I follow the order of the path, so a pair or a triple that contains a jump counts. Ask the interviewer, because variant 1 gives other results.
- **Overlap:** Every pair and every triple counts on its own. Three equal values in a row earn `X` twice, and four increasing values in a row earn `Y` twice.
- **Parts 2 and 3 with bonuses:** The path and the count use the same score as part 1, so they also accept `X` and `Y`.
- **Skipped cell:** A jump does not collect the cell that it passes over.
- **At most K:** Unused jumps have no value and no cost. A budget larger than the board can use is allowed.
- **Same path:** Two paths are the same exactly when they visit the same list of cells.
- **Tie rule of `first_best_path`:** It compares the lists cell by cell, first by row and then by column. A step therefore comes before a jump, and a move to the left comes before a move to the right.
- **Modulus:** Only the count is reduced. Scores are exact integers.
- **Bonuses:** `X` and `Y` may be any integers, including zero and negative numbers. The default of zero switches a bonus off.
- **Jump offsets:** They are distinct integers in any order. An empty collection means that no jump is possible.
- **Invalid input:** All functions raise `ValueError` for an empty or ragged board, a value that is not an integer (a boolean counts as not an integer), a start column outside the board, a negative jump budget, a bonus that is not an integer, or repeated jump offsets. A negative start column is an error and never means "from the right".
- **Input:** The functions do not change the board.
