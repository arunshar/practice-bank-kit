# f005: Connect Four: does this move win

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level untagged, round phone screen and onsite coding (60 minutes), reported Nov 2026, mentions 4, difficulty medium. The source is a reported Snowflake interview (Nov 2026). The full question page was available, except for a collapsed panel on the approach. The source describes an online round of about 60 minutes with an editor that runs code, and AI help was not allowed.

## Problem

Two players, "a" and "b", take turns on a board with m rows and n columns. Every cell holds one character:

- "." means that the cell is empty.
- "a" means that the cell holds a piece of player A.
- "b" means that the cell holds a piece of player B.

You receive the board, a row `x`, a column `y` and the player who moves. Row and column numbers start at 0. Imagine that the player puts a piece on cell (x, y), and report whether that move wins.

The move wins when the new piece is part of 4 consecutive pieces of the same player on one straight line. The line may be horizontal, vertical, on the diagonal that goes down and right, or on the diagonal that goes down and left.

The move is invalid when the cell already holds a piece of either player. Return false in that case.

The source gives no function name for this version. This bank uses:

```python
def can_play_win(board: list[list[str]], x: int, y: int, player: str) -> bool
```

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are ours.

**Example 1:**

```
board = [["a","a","a","."],
         [".",".",".","."]]
x = 0, y = 3, player = "a"
output: true
```

The new piece completes four "a" cells in row 0.

**Example 2:**

```
board = [["a","b",".","."],
         ["b","a",".","."],
         [".",".",".","."],
         [".",".",".","."]]
x = 2, y = 2, player = "a"
output: false
```

The down-right diagonal holds only three "a" pieces after the move.

**Example 3:**

```
board = [["b","b",".","b"]]
x = 0, y = 2, player = "b"
output: true
```

The new piece joins pieces on both of its sides.

**Example 4:**

```
board = [["a","a","a","a"]]
x = 0, y = 0, player = "a"
output: false
```

The target cell is occupied, so the move is invalid.

**Example 5:**

```
board = [["a","a","a","a"],
         [".",".",".","."]]
x = 1, y = 0, player = "a"
output: false
```

Row 0 already holds a win, but the new piece is not part of it.

## Constraints

- 1 <= m, n <= 200.
- Each cell is ".", "a" or "b".
- `player` is "a" or "b".
- 0 <= x <= m - 1 and 0 <= y <= n - 1.

## Variants

1. **Numeric board (from the source):** The interface is `did_player_connect_four(board, row, col, player) -> bool`. A cell holds 0 when it is empty, 1 for player one and 2 for player two, and the players alternate. Report whether the move just made at (row, col) gives that player at least four consecutive pieces in any of the four directions. A win elsewhere on the board does not count. For example, player two has three adjacent pieces in a row and adds a fourth beside them, so the answer is True. This version was also asked in a phone screen that had a system design part. The source tells you to ask whether the board already contains the move, and it gives no rule for an occupied cell.
2. **Numeric board before the move (our name for the other reading):** `would_player_connect_four(board, row, col, player) -> bool` receives the board without the new piece.
3. **Any line length (our practice extension):** `can_play_win_k(board, x, y, player, k) -> bool` needs k consecutive pieces.
4. **Pieces that fall (our practice extension):** `drop_wins(board, y, player) -> bool` receives only a column. The piece falls to the lowest free cell above the pieces already in that column, as in the physical game.

## Follow-ups

1. How much time and memory does the check need? (From the source.)
2. How do Python's chained comparisons help with the boundary checks? (From the source.)
3. How would you test the function? (From the preparation advice in the source.)

## Assumptions

- **No gravity:** The base version places the piece exactly at (x, y), even when the cell below it is empty. The source does not mention falling pieces.
- **Four or more:** A line of five or more pieces also wins. The numeric version says "at least four", and we apply the same rule to the base version.
- **Only this move counts:** The winning line must contain the target cell.
- **Straight and unbroken:** An empty cell or an opponent piece ends the line. Lines do not wrap around the board edges.
- **Board is unchanged:** The function only imagines the move. The caller's board is the same after the call.
- **Occupied target in the base version:** The function returns False, even when the piece there belongs to the same player and already sits on a line of four.
- **Numeric version contract:** `did_player_connect_four` expects a board that already contains the move. It raises ValueError when the target cell does not hold that player's piece.
- **Numeric version before the move:** `would_player_connect_four` raises ValueError when the target is not empty, because the source gives no result for that case.
- **Falling pieces:** Row 0 is the top. A full column is an invalid move and returns False.
- **Line length:** `k` must be at least 1, and otherwise the function raises ValueError. With k = 1, every valid move wins.
- **Bad input:** An empty board, an unknown player, or a row or column outside the board raises ValueError. A negative index is never read from the end.
- **Trusted input:** All rows have the same length and all cells hold legal values. The functions do not scan the board to check this.
