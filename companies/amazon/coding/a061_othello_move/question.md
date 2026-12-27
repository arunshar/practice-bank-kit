# a061: Apply one Othello move

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level untagged | round online assessment (OA) | reported Sep 2026 | mentions 1 | difficulty medium | frequency single report

**Source:** This is a reported Amazon interview (Sep 2026). The full question page was available, but it is short. It gives no board encoding, no function signature, no size limits and no examples.

**Timing:** The report says that time is tight. An AI-assisted repository debugging task, a Work Simulation and Leadership Principles questions come after this problem.

## Problem

You are given an Othello board and one move. The move names a square and the player who moves.

The player puts a new piece on the square. Look outward from that square along each of the eight directions (horizontal, vertical and diagonal). A direction captures when one or more opponent pieces come first, with no gap, and the next square after them holds a piece of the moving player. Every opponent piece in such a run changes to the moving player's color.

Return the board after the move. If the move is illegal, return the board exactly as it was. A move that captures nothing is illegal.

Write `apply_move(board, position, player) -> list[list[str]]`. In this bank, `B` is a black piece, `W` is a white piece and `.` is an empty square. The position is `(row, column)`, counted from zero at the top left.

## Examples

The source shows no examples. All of these are mine. Each board is written row by row, with `/` between rows. In the code, each row is a list of one-character strings.

| # | board | move | output | why |
|---|---|---|---|---|
| 1 | `.WWB` | B at (0, 0) | `BBBB` | Two white pieces lie between two black ones. |
| 2 | `B.B.B/.WWW./BW.WB/.WWW./B.B.B` | B at (2, 2) | `B.B.B/.BBB./BBBBB/.BBB./B.B.B` | All eight directions capture one piece. |
| 3 | `.WWW` | B at (0, 0) | `.WWW` | The run reaches the edge and no black piece closes it. |
| 4 | `.W.B` | B at (0, 0) | `.W.B` | An empty square breaks the run. |
| 5 | `BW.WW` | B at (0, 2) | `BBBWW` | The left run is captured, and the right run stays white. |
| 6 | `.WB/.W./.B.` | B at (0, 0) | `BBB/.W./.B.` | The piece at (0, 1) flips. That flip does not capture (1, 1). |
| 7 | `BWWB` | B at (0, 1) | `BWWB` | The square is occupied. |
| 8 | `.WB` | B at (0, -3) | `.WB` | The position is off the board. |

Example 9 is the standard 8 x 8 opening, with white on (3, 3) and (4, 4), and black on (3, 4) and (4, 3). Black plays (2, 3). The piece at (3, 3) turns black, and nothing else flips.

## Constraints

- The source gives no limits. A standard Othello board is 8 x 8.
- This bank accepts any rectangular board with at least one row and one column.

## Variants

The source shows no variants. These three are mine, and all are coded.

1. **List the captures:** Write `captured_squares(board, position, player)`. It returns the squares that the move would flip, in row order and then column order. An illegal move gives an empty list.
2. **List the legal moves:** Write `legal_moves(board, player)`. It returns every square where the player may move, in the same order.
3. **Decide who moves next:** Write `next_player(board, last_player)`. The opponent of `last_player` moves next if they have a legal move. Otherwise `last_player` moves again if they have one. The result is `None` when neither player can move, because the game is over.

## Follow-ups

The source shows no follow-ups. These are mine.

1. How would you support undo?
2. What does it cost to find every legal move on the board, and can you do better than testing each square on its own?
3. How would you speed this up for a game engine that looks at millions of 8 x 8 positions?
4. What changes if the board is very large and you must apply a long list of moves?
5. How would you test this quickly in a timed assessment?

## Assumptions

- **Encoding:** The board is a list of rows, and each cell is `B`, `W` or `.`. The source leaves the encoding open.
- **Illegal move:** A move is illegal when the square is off the board, when it is occupied, or when no direction captures. The source tells the candidate to ask about these three cases. All three return an unchanged board here, and none of them raises an error.
- **Negative positions:** A negative row or column is off the board. It never counts from the end.
- **Zero-length run:** A piece of the same player directly next to the new piece captures nothing in that direction.
- **Closing piece:** The closing piece must already be on the board. The edge of the board does not close a run.
- **No chain reaction:** Only runs that start next to the new piece flip. A flipped piece does not capture anything itself.
- **Side effects:** The input board is never changed. The result is a new list of new rows, even for an illegal move.
- **Turn order:** The function trusts the given player. It does not check whose turn it is or whether real play could reach the board.
- **Bad input:** An empty board, an empty row, rows of different lengths, an unknown cell value, an unknown player, or a position that is not a pair of integers raises `ValueError`. The booleans `True` and `False` are not accepted as integers.
