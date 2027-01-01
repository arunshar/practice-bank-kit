# g118: Most coins collected by tokens that move three cells right on a line

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level early career and new grad, round online assessment (one of two problems), last asked May 2026, mentions 5, difficulty medium.

**Source:** a reported Google interview (May 2026). The mention count is the number of related discussions listed on the page. It is not a count of separate confirmed reports. All five discussions date from December 2025, and the page gives May 2026 as the last time it was asked. The page rates the frequency as medium. The 90 minutes on the page cover both problems. The other problem is probably g116, because its page describes a 90 minute assessment with a coin board. The assessment shows 2 basic test cases and runs no hidden tests, so you must add your own.

## Problem

A game board is one row of cells, given as a string.

- `.` is an empty cell.
- `T` is a cell with a token.
- `C` is a cell with a coin.

In one move, you pick any token and move it exactly 3 cells to the right. A token never moves left. You may move the same token as often as you like.

A token collects a coin when it lands on the cell of that coin. It does not collect coins that it jumps over. Each coin counts one time, because it leaves the board when a token lands on it. Landing on another token is not allowed.

Return the largest number of coins that can be collected with any sequence of legal moves.

The function to write is `max_coins(board: str) -> int`. The name is mine.

## Examples

Example 1 comes from the source. The others are mine.

| # | board | output | reason |
|---|---|---|---|
| 1 | `T..C..C..` | 2 | The token lands on the first coin and then on the second. |
| 2 | `T..T..C` | 1 | The second token takes the coin. |
| 3 | `T..C..T..C` | 2 | Each token takes the coin on its right. |
| 4 | `TC..C` | 0 | The token can only land on index 3, which is empty. |
| 5 | `C..T` | 0 | The coin is to the left of the token. |
| 6 | `TT.CC.C` | 3 | The first token takes the coins at indexes 3 and 6, and the second takes the coin at index 4. |

## Constraints

- The board has at most 100 cells.
- The board holds only `.`, `T` and `C`.

## Variants

The source asks you to check whether the real question adds another limit, such as a limit on the number of moves. It does not describe such a version. The function below is mine, for practice.

1. **Limited moves:** You may make at most `moves` moves in total, over all tokens. Write `max_coins_with_budget(board, moves)`. For `TT.....C.C..C`, the answers for 0 to 6 moves are 0, 0, 1, 1, 2, 2 and 3.

## Follow-ups

The source shows no follow-ups. It advises you to test several tokens that compete for the same coins, blocked tokens and a board without tokens. These questions are mine, for practice.

1. Each move covers `step` cells in place of 3. Write `max_coins_any_step(board, step)`.
2. Return a shortest list of moves that collects the largest number of coins. Write `collecting_moves(board)`. Each entry is the index of the token just before it moves. Example 1 gives `[0, 3]`.
3. Can a token that is stuck behind another token ever cost you a coin?
4. What changes if a move may go 3 cells to the left or to the right?

## Assumptions

- **Right end:** A move past the last cell is not legal. The source does not state this. Allowing it would not change any answer here, because a token that leaves the board collects nothing more.
- **Empty board:** The answer is 0, and the list of moves is empty.
- **Bad input:** A character other than `.`, `T` and `C` raises `ValueError`. The length limit is not checked.
- **Numbers:** `step` is an integer of at least 1, and `moves` is an integer of at least 0. Other values raise `ValueError`.
- **Several shortest lists:** Any shortest legal list is a correct answer to follow-up 2. The tests play the moves and check the coins and the length.
