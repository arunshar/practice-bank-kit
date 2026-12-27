# t023: Minimum knight moves on an N x N board

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** not shown | **Level:** untagged | **Round:** not shown | **Reported month:** not shown | **Mentions:** 1 (title only, so 1 by default) | **Difficulty:** untagged

**Source:** a reported Databricks interview (month not shown). Only the title was available. The statement below is the standard form of the problem, and every other detail is this bank's choice.

## Problem

A chess board has `n` rows and `n` columns. A knight stands on the cell `start`, and you want it to reach the cell `target`. No other piece is on the board.

One knight move shifts the knight by two cells along one axis and by one cell along the other axis. The knight has at most eight moves from any cell, and it may never leave the board.

Write `min_knight_moves(n, start, target)`. It returns the smallest number of moves that takes the knight from `start` to `target`. It returns `-1` when no sequence of moves reaches `target`.

A cell is a pair `(row, column)`, and both numbers run from `0` to `n - 1`.

## Examples

The source shows no examples. All of these are mine, and a program checked each one.

| `n` | `start` | `target` | Result | Reason |
|---|---|---|---|---|
| `8` | `(0, 0)` | `(1, 2)` | `1` | This is a single knight move. |
| `8` | `(0, 0)` | `(7, 7)` | `6` | These are opposite corners of a normal chess board. |
| `8` | `(3, 3)` | `(3, 4)` | `3` | A neighboring cell takes three moves. |
| `8` | `(3, 3)` | `(4, 4)` | `2` | One route goes through `(5, 2)`. |
| `8` | `(0, 0)` | `(1, 1)` | `4` | The corner blocks both two-move routes, because they leave the board. |
| `8` | `(5, 5)` | `(5, 5)` | `0` | The knight is already there. |
| `3` | `(0, 0)` | `(2, 2)` | `4` | The knight walks around the edge of the small board. |
| `3` | `(0, 0)` | `(1, 1)` | `-1` | No move enters or leaves the center of a 3 x 3 board. |
| `2` | `(0, 0)` | `(1, 1)` | `-1` | A knight has no legal move on a 2 x 2 board. |

## Constraints

The source states no limits. I chose these.

- `1 <= n <= 1000` for the base problem.
- `start` and `target` lie on the board, and they may be the same cell.

## Variants

The source lists no variants. These five are mine, for practice.

1. **Show the route:** Return the cells of one shortest route, with `start` first and `target` last. Return `None` when there is no route. Any shortest route is accepted. Write `shortest_knight_path(n, start, target)`.
2. **Blocked cells:** Some cells are blocked, and the knight may not land on them. It may jump over them. Write `min_knight_moves_blocked(n, start, target, blocked)`. With `n = 3`, `start = (0, 0)`, `target = (2, 1)` and `blocked = [(2, 1)]`, the result is `-1`. With `blocked = [(1, 2)]` and `target = (2, 2)` on the same board, the result is still `4`, because the knight goes around the other way.
3. **Every target at once:** Return an `n` by `n` table that holds the answer for each target cell, with `-1` for cells that cannot be reached. Write `knight_distance_table(n, start)`. For `n = 3` and `start = (0, 0)`, the table is `[[0, 3, 2], [3, -1, 1], [2, 1, 4]]`.
4. **Endless board:** The board has no edges, and coordinates may be negative. Coordinates can be as large as `10**18` in size. Write `min_knight_moves_unbounded(start, target)`. From `(0, 0)` to `(1, 1)`, the result is `2`.
5. **Huge board:** The board has edges again, but `n` can be as large as `10**18`. Write `min_knight_moves_huge_board(n, start, target)`. For opposite corners with `n = 10**18`, the result is `666666666666666666`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. Can you prove that your method returns the smallest number of moves?
2. For which `n` can the answer be `-1` on an empty board?
3. How would you look at fewer cells when `start` and `target` are far apart?
4. The board is fixed, and many queries arrive. What do you precompute?
5. What changes when each landing cell has its own cost?
6. What changes when the piece moves by `(p, q)` cells and no longer by `(1, 2)`?
7. The board has blocked cells and does not fit on one machine. How would you compute the distances?
8. How would you test the code without an answer key?

## Assumptions

- **Statement:** The interview used the standard form, because only the title was available.
- **Index base:** Rows and columns start at 0. The source does not show the base. Shifting both cells by one does not change the answer.
- **Input form:** A cell is a tuple or a list of two integers.
- **Unreachable target:** The result is `-1`, and the route is `None`.
- **Same cell:** When `start` equals `target`, the result is `0` for every `n`, and the route is `[start]`.
- **Bad input:** `ValueError` is raised when `n` is not an integer of at least 1, when a cell is not a pair of integers, or when a cell is off the board. A negative index is off the board. Booleans and floats are not accepted as integers.
- **Size limit:** The code does not enforce the upper limit of 1000.
- **Ties:** Several shortest routes can exist, and any of them is correct.
- **Blocked start or target:** The result is `-1` when `start` or `target` is blocked, even when they are the same cell.
- **Blocked list:** It may repeat a cell. A blocked cell that is off the board raises `ValueError`.
- **Jumping:** Only the landing cell matters. The cells that the knight passes over do not.
- **Input safety:** No function changes its arguments.
