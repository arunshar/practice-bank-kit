# b030: Tic-tac-toe game-over check on an n by n board

- **Kind:** coding
- **Topic:** grid, simulation, complexity analysis, testing
- **Roles:** SWE, including e-commerce and USDS
- **Level:** untagged
- **Round:** phone screen and onsite coding
- **Reported month:** Sep to Oct 2026
- **Mentions:** 2
- **Difficulty:** untagged
- **Source:** a reported ByteDance interview (Sep to Oct 2026)

The base task, the class variant and the constant-time follow-up come from the source. Only part of the source was available. Its solution and its follow-up details were missing, and it says that the wording of the function is approximate. The examples, the limits and the practice items below were written for this bank, and each one is labeled.

## Problem

You get the current state of an `n x n` tic-tac-toe board. Write a function `game_over(board)` that returns a boolean. The report calls it `GameOver(board)`.

Return `True` in either of these cases:

1. One player owns every cell of a row, a column or one of the two main diagonals.
2. The board is full, even if nobody has won.

Return `False` while the game can continue.

The function receives the whole board. You do not need a class or a `move()` method for this part, and you do not return the winner. You must also write and run tests that cover each situation. In one report, an e-commerce first round was held in Chinese and went straight to the coding, with no resume talk and no questions on fundamentals.

In this bank, a cell holds `"X"`, `"O"` or an empty value. An empty value is `""`, `" "` or `None`.

## Examples

The source gives no examples. All of these were written for this bank. Each string is one row, and a space is an empty cell.

| Board | Output | Reason |
|---|---|---|
| `["   ", "   ", "   "]` | `False` | The board is empty. |
| `["XXX", "OO ", "   "]` | `True` | X owns the top row. |
| `["OX ", "OX ", "O X"]` | `True` | O owns the left column. |
| `["XO ", "OX ", "  X"]` | `True` | X owns the main diagonal. |
| `["XXO", " O ", "O X"]` | `True` | O owns the other diagonal. |
| `["XOX", "XOO", "OXX"]` | `True` | The board is full, and the game is a draw. |
| `["XOX", "XOO", "OX "]` | `False` | One cell is empty, and nobody has won. |
| `[" "]` | `False` | The only cell is empty. |
| `["X"]` | `True` | One mark fills a line of length 1. |

## Constraints

The source says only that the board is `n x n`, and it uses $n \ge 1$ for practice. It does not confirm the cell encoding or promise valid input. This bank uses these limits:

- $1 \le n \le 1000$.
- Two players use the marks `"X"` and `"O"`.
- A line must be complete to win, so a player needs $n$ marks in a line.

## Variants

1. **Stateful class (from the source):** The first round of a USDS onsite asked directly for the move-based design, which matches LeetCode 348. It was the second of two problems, after Merge Intervals (b004), and the round moved fast. The source advises having the counter design ready, without writing the board scan first. Write a class `TicTacToe(n)` with `move(row, col, player)`. The players are `1` and `2`. The method returns the winner, or `0` when nobody has won yet. Also write `is_over()`, which is true after a win or a draw, and keep the same winner value in an attribute `winner`.
2. **Known last move (from a contract that the source suggests comparing):** You still get a raw board. You also know the last move and the number of filled cells, and you know that the game was not over before that move. Write `game_over_after_move(board, row, col, filled)`.

This example for variant 1 was written for this bank. It uses `n = 3`.

| Move | Returned value |
|---|---|
| `move(0, 0, 1)` | `0` |
| `move(0, 2, 2)` | `0` |
| `move(2, 2, 1)` | `0` |
| `move(1, 1, 2)` | `0` |
| `move(2, 0, 1)` | `0` |
| `move(1, 0, 2)` | `0` |
| `move(2, 1, 1)` | `1`, because player 1 owns the bottom row |

## Follow-ups

The first three come from the source. The last three were written for this bank.

1. **Constant time:** Can you improve the time complexity toward a constant-time check? The source does not say which operation the bound applies to or whether you may keep state, so ask first.
2. **Three contracts:** Compare the time and space of three versions. The first gets only a raw board. The second also gets the last move and the filled count. The third keeps state between moves.
3. **Testing:** Which tests would you run for the scan, and which for the class?
4. **Undo:** Add `undo()` to the class, which takes back the last move and returns it as `(row, col, player)`. It raises `ValueError` when there is no move to take back.
5. **Early draw:** Can you report a draw before the board is full, when no line can be won any more? Write `no_line_can_be_won(board)`.
6. **K in a row:** A player now needs only $k$ marks in a row, as in Gomoku. Write `wins_k_in_row(board, row, col, k)` for the last move at `(row, col)`.

## Assumptions

1. **Cell encoding:** `"X"` and `"O"` are the only marks. `""`, `" "` and `None` are empty. `game_over` and `no_line_can_be_won` raise `ValueError` for any other value, such as `"x"`, `"."` or `0`.
2. **Row type:** A row can be a list, a tuple or a string with one character per cell.
3. **Shape:** A board that is empty or not square raises `ValueError`.
4. **Unreachable positions:** `game_over` does not check whether real play could reach the board. It does not compare the number of X and O marks. If both players own a line, it returns `True`.
5. **Tie rule:** A full board is over in every case. If the last cell also completes a line, that is a win and not a draw, so the class returns the winner.
6. **Smallest board:** When $n = 1$, the first move wins.
7. **Turn order:** The class does not force the players to alternate. The caller owns that rule.
8. **Illegal moves:** A move raises `ValueError` if the cell is outside the board, the cell is taken, the player is not `1` or `2`, or the game is over. The state does not change. The source does not define a repeated move on the same cell.
9. **Indices:** Rows and columns start at 0. Negative indices are rejected. A boolean or a float is not accepted as an index, a player or a board size. Every refused value raises `ValueError`. That includes a board size below 1, a filled count outside 1 to $n^2$, a $k$ outside 1 to $n$, and a last move that points to an empty cell.
10. **Trusted facts in variant 2:** The board already contains the last mark. The function trusts the filled count and the promise about the earlier state, because checking them would cost $O(n^2)$. It checks the shape, the ranges and the marked cell, but it does not check the marks in other cells.
11. **Early draw:** `no_line_can_be_won` ignores whose turn it is and how many moves are left. It returns `True` only when every line already holds both marks.
12. **K in a row:** A run of $k$ or more marks wins, with $1 \le k \le n$. Runs can lie on any diagonal, not only on the two main ones. The function does not check for a draw.
