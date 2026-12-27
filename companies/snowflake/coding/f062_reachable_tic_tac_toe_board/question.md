# f062: Valid tic-tac-toe state, extended

- **Kind:** coding
- **Topic:** array, simulation, math
- **Roles:** SWE
- **Level:** untagged
- **Round:** a 45-minute coding round, with no stage named
- **Reported month:** untagged (a trend guide dated 2 May 2026 counts it once)
- **Mentions:** 1
- **Difficulty:** medium
- **Source:** a reported Snowflake interview (month untagged)

Only a short summary was available. It says that the question extends LeetCode 794, that the board is 3 by 3 or a larger N by N, and that the task is to decide whether legal play can reach the board. The detailed rules below follow the standard form of LeetCode 794. This bank wrote the function names, all the examples, the limits, the variants and the assumptions.

## Problem

You get a snapshot of an `n x n` tic-tac-toe board. Write `is_reachable(board)`, which returns `True` when at least one legal game passes through exactly this board, and `False` otherwise.

A legal game follows these rules:

1. The board starts empty, and X makes the first move.
2. X and O take turns. Each move puts one mark in an empty cell.
3. A player wins by owning every cell of a row, a column or one of the two main diagonals.
4. Play stops at once when a player wins or when the board is full.

The game does not have to be finished on the given board. The board is a list of `n` rows. Each row is a string of `n` characters, where `"X"` and `"O"` are marks and a space is an empty cell.

First solve the 3 by 3 board, and then make sure that your answer still holds for a larger board.

## Examples

The source gives no examples. All of these were written for this bank.

| Board | Output | Reason |
|---|---|---|
| `["   ", "   ", "   "]` | `True` | No move has been made. |
| `["O  ", "   ", "   "]` | `False` | X makes the first move. |
| `["XOX", " X ", "   "]` | `False` | X has three marks and O has one. |
| `["XOX", "O O", "XOX"]` | `True` | Nobody has won, and it is X's turn. |
| `["XXX", "   ", "OOO"]` | `False` | Play stops at the first win. |
| `["XXX", "OO ", "   "]` | `True` | X has just won. |
| `["XXX", "OO ", "O  "]` | `False` | O moved after X had won. |
| `["OOO", "XX ", "X  "]` | `True` | O has just won. |
| `["OOO", "XX ", "XX "]` | `False` | X moved after O had won. |
| `["XXX", "XOO", "XOO"]` | `True` | X has just won with the last mark on the board. |
| `["XOOX", "OXXO", "OXXO", "X   "]` | `True` | X has just won on a 4 by 4 board. |
| `["XOOX", "OXXO", "OXXO", "XO X"]` | `False` | No legal game reaches this board. Work out why. |
| `["XXXXX", "XOOO ", "XOOO ", "XOO  ", "X    "]` | `True` | X has just won on a 5 by 5 board. |
| `["XXXXX", "XXXXX", "OOOO ", "OOOO ", "O    "]` | `False` | No legal game reaches this board. Work out why. |

## Constraints

The source gives no limits. This bank uses these:

- $1 \le n \le 1000$.
- Every cell is `"X"`, `"O"` or a space.
- A malformed board raises `ValueError`.

## Variants

Both variants were written for this bank.

1. **K in a row:** A player now wins with `k` or more adjacent marks in a row, a column or any diagonal, including the short diagonals. Write `is_reachable_k(board, k)` with $1 \le k \le n$. With `k = n` it must agree with the base problem. For example, `["XXXXX", "OO OO", "     ", "     ", "     "]` gives `True` for `k = 3` and `False` for `k = 2`.
2. **Show the game:** Write `legal_move_order(board, k=None)`. It returns the moves of one legal game that ends on the board, as `(row, col)` pairs in playing order, or `None` when there is no such game. `None` for `k` means `k = n`.

## Follow-ups

The source records no follow-ups for this question. The May 2026 guide says that constant space, streaming input and multi-threading are common follow-ups across coding rounds, so the first three practice them. The other two were written for this bank.

1. **Constant space:** Write `is_reachable_constant_space(board)`, which gives the same answer without extra storage that grows with `n`.
2. **Streaming input:** The rows arrive one at a time, and you cannot go back. Write `is_reachable_stream(rows)`.
3. **Multi-threading:** How would you split the check of one very large board across workers?
4. **Unknown first player:** What changes if either player may start?
5. **Tests:** Which test cases would you write, and how would you check the function without trusting your own reasoning?

## Assumptions

1. **Win length:** On an `n x n` board, a player needs a full line of `n` marks. The source does not state this, so confirm it first. Variant 1 covers the other reading.
2. **First player:** X makes the first move.
3. **Stopping rule:** The board where a player has just won is reachable. A board with any later move is not.
4. **Several lines at once:** A player may own more than one line, provided that a legal game can produce it.
5. **Unfinished games:** Empty, partial, won and drawn boards are all acceptable snapshots.
6. **Smallest board:** When $n = 1$, `["X"]` and `[" "]` are reachable, and `["O"]` is not.
7. **Bad input:** An empty board, a board that is not square and any other mark raise `ValueError`. Lowercase marks, `"."` and `None` count as unknown marks. An unreachable board is valid input and returns `False`.
8. **Row type:** A row can be a string, or a list or tuple of single characters. The functions do not change the board.
9. **Win length input:** `k` must be a plain integer from 1 to `n`. A boolean, a float or a string raises `ValueError`. Only `legal_move_order` also accepts `None`. When `k = 1`, the first mark wins.
10. **Long runs:** In variant 1, a run longer than `k` is still one win, provided that a legal game can produce it.
11. **Move order:** Any legal order is correct. The empty board returns an empty list.
12. **Stream length:** The first row sets `n`. Fewer or more than `n` rows raise `ValueError`, and the function stops reading at the first extra row.
