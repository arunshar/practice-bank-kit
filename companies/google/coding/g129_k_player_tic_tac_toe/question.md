# g129: Tic-tac-toe for K players where three marks in a row win

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level not stated on the page, round technical phone screen (45 minutes), last asked May 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (May 2026). The page marks the frequency as a single report. Its tags are object-oriented design, grid and simulation.

## Problem

Design tic-tac-toe for $K$ players on a square board with $n$ rows and $n$ columns.

- The players take turns. Each turn puts one mark on an empty cell.
- A player wins at once when three of their marks are next to each other in a straight line. The line can be a row, a column or a diagonal. The number three stays the same for every board size.
- After each move, return the status of the game. The source gives two sample texts, `Game Over` and `<player> won`.

The interviewer wants you to discuss the design and its time cost before you write code.

Write the class `TicTacToe(players, size, target=3, exact=False)` with these methods. The source gives no names, so they are mine.

| Method | Result |
|---|---|
| `move(row, col)` | the status after the move of the next player |
| `is_over()` | `True` after a win or when the board is full |
| `winner()` | the number of the winner, or `None` |
| `next_player()` | the number of the player whose turn it is, or `None` after the end |
| `mark_at(row, col)` | the number of the player who owns the cell, or `None` |
| `can_still_be_won()` | the answer to follow-up 3 |

The status is `"Player 2 won"` for a win of player 2, `"Game Over"` for a full board without a winner, and `"In progress"` otherwise. The last text is mine. The constants `GAME_OVER` and `IN_PROGRESS` hold the two fixed texts.

## Examples

The source shows no game. All three examples are mine.

**Example 1, three players on a 4 x 4 board:** The moves are numbered in the order of play.

| Move | Player | Cell | Status |
|---|---|---|---|
| 1 | 1 | (0, 0) | `In progress` |
| 2 | 2 | (1, 0) | `In progress` |
| 3 | 3 | (3, 3) | `In progress` |
| 4 | 1 | (0, 1) | `In progress` |
| 5 | 2 | (1, 1) | `In progress` |
| 6 | 3 | (2, 0) | `In progress` |
| 7 | 1 | (0, 2) | `Player 1 won` |

**Example 2, a full board:** Two players fill a 3 x 3 board in the order (0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0), (2, 2). Nobody gets three in a row, so the last call returns `Game Over`.

**Example 3, a longer line:** On a 5 x 5 board, player 1 owns (0, 0), (0, 1), (0, 3) and (0, 4). The next mark of player 1 goes to (0, 2) and makes a line of five. Player 1 wins under the normal rule. With `exact=True`, the game goes on.

## Constraints

The source gives no limits on $K$ or $n$. For practice, assume that $n$ can be very large. The cost of one move must not grow with the board.

## Variants

Both come from the points that the source tells you to raise.

1. **Another winning length:** `target` marks in a line win.
2. **Exactly three or at least three:** With `exact=True`, a line wins only when it holds exactly `target` marks.

## Follow-ups

The source shows no follow-up questions. These are mine.

1. How does the cost of a move change when the winning length is large? Can you avoid that cost?
2. How do you store a board with $10^9$ rows and columns?
3. Can you tell early that nobody can win any more? Write `can_still_be_won()`.
4. Several clients send moves over a network. What changes in the interface?

## Assumptions

- **Players:** They have the numbers 1 to $K$. Player 1 starts, and the turn goes around in this order. There are at least two players.
- **Who moves:** The caller gives only the cell. The object knows whose turn it is.
- **Meaning of `Game Over`:** The source does not say when it appears. Here it means that the board is full and nobody has won.
- **Longer lines:** A line of more than three marks also wins by default. It can appear when one mark joins two shorter lines.
- **Several lines at once:** One move can finish several lines. The result is the same single win. Under the exact rule, one line of the right length is enough.
- **Last cell:** A move that fills the board and also makes a line is a win.
- **Bad moves:** A cell outside the board, a taken cell, a value that is not an integer, or a move after the end raises `ValueError`. The game does not change, and the same player is still to move.
- **Small boards:** A size of 1 or 2 is legal. Nobody can win there with three in a row, so the game ends with `Game Over`.
- **Bad settings:** `players` below 2, `size` below 1 or `target` below 2 raises `ValueError`.
- **Early end:** `can_still_be_won()` asks whether any order of legal moves leads to a win, even if the players must help each other. It returns `False` after the end. The game itself still runs until the board is full.
