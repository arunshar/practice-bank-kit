# q014: Tic-tac-toe board of any size in React

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium (untagged, and the reporter found it fairly hard) | **Roles:** SWE, frontend | **Level:** untagged | **Round:** technical phone screen on CodeSignal | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Roblox interview (Aug 2026). The page showed a short statement and one example, and its hint and test case panels were closed. The reporter remembered long and detailed requirements and had little time left for this part, so the real prompt probably says more. The source asks only for the React component. The Python model, its signatures and the variants are mine, so that you can practice the logic with tests.

## Problem

Write a React component that shows a tic-tac-toe board. The parent chooses the board size.

- A prop named `size` sets the size, and the component draws a grid of `size` rows and `size` columns.
- The two players are `X` and `O`, and `X` makes the first move.
- A click on an empty cell writes the mark of the current player there. Then it is the other player's turn.
- A click on a filled cell changes nothing. The mark stays, and the turn stays.
- The page shows whose turn it is, in the form `Current player: X`.

The source says that the reporter's memory did not cover wins, draws, a reset button or the length of a winning line on larger boards. It tells you not to add these rules on your own. Ask the interviewer about them.

**Python practice model:** The class below replaces the component, and a method call replaces a mouse click.

- `TicTacToeBoard(size=3)` holds one game.
- `size() -> int` returns the board size.
- `click(row, col) -> bool` handles one click and returns `True` when it placed a mark.
- `cell(row, col) -> str` returns `"X"`, `"O"` or `""`.
- `rows() -> list[list[str]]` returns a copy of all cells, from top to bottom.
- `current_player() -> str` returns `"X"` or `"O"`.
- `status_text() -> str` returns the line that the page shows.
- `set_size(size) -> None` acts like a new value of the `size` prop.

Practice the React component as well, because the interview asked for it.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:** `size = 3`

| Click | Cell after the click | Status line |
|---|---|---|
| none yet | all nine cells are empty | `Current player: X` |
| top left, `(0, 0)` | `X` | `Current player: O` |
| center, `(1, 1)` | `O` | `Current player: X` |
| top left again, `(0, 0)` | `X` | `Current player: X` |

**Example 2:** `size = 1`

| Click | `click` returns | Cell | Status line |
|---|---|---|---|
| `(0, 0)` | `True` | `X` | `Current player: O` |
| `(0, 0)` | `False` | `X` | `Current player: O` |

**Example 3:** The base problem has no win rule. With `size = 3`, the clicks `(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)` give X the whole top row. The status line is `Current player: O`, and a click on `(2, 2)` still places an `O`.

## Constraints

- `size` can be any positive integer. The source gives no upper limit.
- The source allows $O(size^2)$ space to create and draw the board.
- The source gives no time limit for a click.
- The Python model raises `ValueError` for a size that is not a positive integer and for a cell outside the board. A rejected call changes nothing.

## Variants

The source reports no variants. These two are mine. Each class has all the methods of `TicTacToeBoard`.

- **Variant 1:** Add wins and draws with `WinningBoard(size=3, to_win=None)`. A player wins with `to_win` equal marks next to each other in a row, a column or any diagonal. When `to_win` is `None`, a player needs `size` marks. Add `winner() -> str` and `is_over() -> bool`. The status line becomes `Winner: X`, `Winner: O` or `Draw` at the end, and later clicks change nothing. For example, take `size = 5`, `to_win = 3` and the clicks `(1, 1), (0, 0), (1, 3), (0, 1), (1, 2)`. X wins with the last click.
- **Variant 2:** Add `undo() -> bool`, `redo() -> bool` and `reset() -> None` with `HistoryBoard(size=3)`. The first two return `False` when there is nothing to do. For example, click `(0, 0)` and `(1, 1)`, and then call `undo()`. Cell `(1, 1)` is empty, and it is O's turn. A call to `redo()` brings the `O` back.

## Follow-ups

The source lists no interviewer follow-ups. These likely ones are mine.

1. Two clicks arrive before the page is drawn again. How do you make sure that the mark and the turn stay correct?
2. What should happen when the `size` prop changes during a game?
3. What becomes slow when `size` is 200 or 1000, and what would you do?
4. How would you make the board work for keyboard and screen reader users?
5. How would you test the component?
6. How would you support three or more players?
7. How would two people play on two different computers?

## Assumptions

- **Missing rules:** The base problem has no win, no draw and no reset. Players continue until every cell is filled.
- **Full board:** The status line still names the next player, because the source defines no end of the game.
- **Default size:** The size is 3 when the parent gives none.
- **Size change:** A new size starts an empty game with X to move. The solution in the source does the same. A call with the present size keeps the game.
- **Indices:** Rows and columns start at 0. A negative index, a boolean or a float raises `ValueError`.
- **Bad size:** The source does not cover it. The Python model raises `ValueError`, and the React code throws a `RangeError`.
- **Variant 1, long lines:** A run of more than `to_win` marks also wins.
- **Variant 1, last cell:** A mark that fills the board and completes a line is a win and not a draw.
- **Variant 1, limits:** `to_win` is a whole number from 1 to `size`. With `to_win = 1`, the first click wins. A new size that is smaller than a given `to_win` raises `ValueError` and keeps the old game.
- **Variant 1, after the end:** `current_player()` returns `""`, and `click` returns `False`. A cell outside the board still raises `ValueError`.
- **Variant 1, draw:** The game is a draw only when the board is full.
- **Variant 2, redo:** A click that places a mark clears the redo list. A click on a filled cell does not.
- **Variant 2, reset:** `reset()` and a new size clear the history, so `undo()` cannot bring the old game back.
