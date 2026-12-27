# t004: Generalized tic-tac-toe with an automatic player

- **Kind:** coding
- **Topic:** simulation, grid, object design
- **Roles:** SWE
- **Level:** intern variant and experienced hire
- **Round:** onsite coding, 60 minutes
- **Reported month:** Oct 2026
- **Mentions:** 11
- **Difficulty:** medium
- **Source:** a reported Databricks interview (Oct 2026)

The base task, both computer-player variants and the first three follow-ups come from the source. The later practice items and every example marked "ours" were written for this bank.

## Problem

Write a class `TicTacToe` for a two-player game on a board with `M` rows and `N` columns. The board does not have to be square. A player wins with `K` connected marks.

- `TicTacToe(M, N, K)` creates an empty board.
- `move(i, j)` puts the current player's mark at row `i` and column `j`, and then prints the board. If this move wins, it also prints `Player 1 won` or `Player 2 won`.
- `move` returns `1` or `2` when that player has just won. It returns `0` while the game continues.

Player 1 starts and uses X. Player 2 uses O. The players take turns, so the caller never says whose turn it is. The connected marks can lie in a row, a column, a diagonal that goes down to the right, or a diagonal that goes up to the right.

You may assume that every move is valid. The source says that some interviewers name the method `play` instead of `move`.

## Examples

**Example 1 (source):** `TicTacToe(3, 4, 3)`. The source shows the board after every move. The blank lines between boards are left out here.

| Call | Player | Returned value |
|---|---|---|
| `move(0, 0)` | 1 | `0` |
| `move(0, 1)` | 2 | `0` |
| `move(1, 0)` | 1 | `0` |
| `move(1, 1)` | 2 | `0` |
| `move(2, 0)` | 1 | `1` |

The last call prints this text:

```text
Board:
| X | O |   |   |
| X | O |   |   |
| X |   |   |   |
Player 1 won
```

**Example 2 (ours):** `TicTacToe(2, 2, 2)`. The calls `move(0, 0)`, `move(0, 1)` and `move(1, 1)` return `0`, `0` and `1`, because player 1 owns a diagonal.

**Example 3 (ours):** `TicTacToe(2, 4, 4)`. Player 1 can win only along a row, because each column has two cells.

## Constraints

- $2 \le M, N \le 100$.
- $K \ge 2$, and $K$ is not larger than the board size.
- The players are `1` and `2`.
- `i` and `j` are inside the board and start at 0.
- Speed is not the main goal. Correct rules and clean code matter more.

## Variants

1. **Automatic player (source):** The constructor becomes `TicTacToe(M, N, K, is_ai)`. The source calls the last parameter `isAI`.
   - When `is_ai` is true, player 2 is the computer. It moves at once, inside the same `move` call, after each human move.
   - The computer must pick an empty cell.
   - The game ends with a win or a draw. A full board with no winner prints `Draw`.
   - The computer takes a cell that wins now. If there is none, it blocks a cell where the human could win on the next turn. Otherwise it picks a random empty cell.
   - The source reports this variant for experienced hires too.
2. **Random computer player (source, intern level):** The computer only picks its cell by calling a random number API. The source gives this variant in one short sentence.

**Example for variant 1 (source):** `TicTacToe(3, 3, 3, True)`.

| Human call | Computer's reply | Printed line about the reply |
|---|---|---|
| `move(0, 0)` | `(1, 1)`, which is a random choice | `AI plays at (1, 1)` |
| `move(0, 1)` | `(0, 2)`, which stops the top row | `AI blocks at (0, 2)` |

The source prints `AI (Player 2) is thinking...` before each of these lines. After the second reply the board looks like this:

```text
Board:
| X | X | O |
|   | O |   |
|   |   |   |
```

The source's sample program then calls `move(0, 2)` for the human, although the computer already owns that cell. Assumption 5 covers this case.

**Names that the tests use for the variants:**

- `TicTacToe(rows, cols, k, is_ai=False, ai_level="basic", rng=None)`, where `ai_level` is `"random"`, `"basic"` or `"perfect"`. `rng` is a `random.Random`, so that a test can repeat a game.
- The attributes `board` (a list of rows with `0`, `1` and `2`), `current_player` and `game_over`.
- `find_winning_cell(board, k, player)` returns the first empty cell, row by row, where `player` wins at once. It returns `None` when there is none.
- `choose_random_cell(board, rng)` and `choose_basic_cell(board, k, player, rng)` return the computer's cell as `(row, col)`.

The source also lists this question under names such as "Design Tic-Tac-Toe", "Implement Tic-Tac-Toe with a Random AI" and "Tic-Tac-Toe Game Simulator with an Optional AI Opponent". It gives no separate rules for those names.

## Follow-ups

The first three come from the source.

1. **Early draw:** Can you detect a draw before the board is full? Write `win_still_possible(board, k)`.
2. **Large board:** How do you handle a 1000 x 1000 board? Write `LargeTicTacToe(rows, cols, k)` with the same `move`, plus `cell(i, j)`, which returns the mark in a cell. It does not print the board.
3. **Stronger computer player:** How do you make the computer play better? Write `best_move(board, k, player)` for tiny boards, and use it when `ai_level` is `"perfect"`.
4. **Faster computer turn (ours):** The basic computer looks at the whole board on every turn. Can it do less work?
5. **Testing (ours):** Which tests would you write first, and how do you test a computer player that makes random choices?

## Assumptions

1. **Draw value:** The source's base task lists only `0`, `1` and `2`. Its code for the automatic player prints `Draw` and returns `-1`. This bank does the same in every mode, through the constant `DRAW = -1`. A win on the last empty cell is a win and not a draw.
2. **Longer lines:** A line of more than `K` marks also wins. This can happen when one mark joins two shorter lines.
3. **Size of `K`:** The source does not say whether "board size" means the shorter or the longer side. It also names a `K` that does not fit as an edge case where nobody can win. This bank accepts every $K \ge 2$. If `K` is larger than both sides, the game can only end in a draw.
4. **Board size:** The class raises `ValueError` when `M`, `N` or `K` is below 2 or is not an integer. It does not enforce the upper limit of 100, because a follow-up asks for larger boards. The functions that take a raw board accept any non-empty rectangle.
5. **Invalid moves:** The source promises valid moves. This bank still raises `ValueError` for a cell outside the board or a cell that is taken. The state stays the same and nothing is printed. A negative index is rejected.
6. **Moves after the end:** The source's sample code prints a message and returns `0`. This bank raises `ValueError`, because `0` means that the game continues.
7. **Return value with a computer player:** `move` returns the state after the computer's reply. It returns `2` when the reply wins. If the human's own move ends the game, the computer does not reply.
8. **Several good cells:** The basic computer takes the first winning cell, or the first blocking cell, row by row. When the human has two winning cells, it can block only one of them.
9. **Random choice:** Every empty cell has the same chance.
10. **Printed text:** Each board starts with a line `Board:`. Each cell takes three characters between `|` signs, as in the source's code. The first source example has wider spaces, and this bank does not copy them. The tests ignore blank lines.
11. **The words "plays" and "blocks":** The program prints `AI blocks at` when the cell stops an immediate human win and does not win for the computer. Otherwise it prints `AI plays at`.
12. **Early draw:** `win_still_possible` returns `False` only when every group of `K` cells in a line holds both marks. It ignores whose turn it is and how many moves are left. The game itself still ends only on a win or a full board.
13. **Best move:** A win is better than a draw, and a draw is better than a loss. A faster win and a slower loss are better. Any cell with the best result is accepted. The function raises `ValueError` when the board is full or has more than 12 empty cells. It expects a board that nobody has won yet, and it does not check this. The `"perfect"` level needs $M \cdot N \le 12$.
