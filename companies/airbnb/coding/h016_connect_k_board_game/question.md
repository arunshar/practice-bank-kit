# h016: Connect-4 style drop-disc game

- **Kind:** coding
- **Topic:** object design, grid, simulation
- **Roles:** SWE
- **Level:** untagged
- **Round:** tech screen and phone screen, 45 minutes
- **Reported month:** May 2026 (last asked 24 May 2026)
- **Mentions:** 2 related discussions on the listing card, and 1 report in the trend window
- **Difficulty:** easy, with low frequency
- **Source:** a reported Airbnb interview (May 2026)

The source gives short requirement notes and no worked examples. The method names, the four states, the variants and the follow-up about an AI player come from the source. The examples and the constraints below were written for this bank.

## Problem

Build a board game for two players, X and O, who take turns. On a turn, a player picks a column, and the disc falls to the lowest empty cell of that column. A player wins by getting `K` of their own discs next to each other in one straight line. The line can be horizontal, vertical or on either diagonal. Classic Connect-4 has 6 rows, 7 columns and `K = 4`, and your code must accept any board size and any `K`.

Support these operations:

- `make_move(player, column)` plays a disc for the player. It raises an error when the column is full.
- After every move, the game decides whether the player who just moved has won.
- The game reports its state, which is one of `IN_PROGRESS`, `PLAYER_X_WINS`, `PLAYER_O_WINS` or `DRAW`. A draw means that the board is full and nobody has won.

The interviewer grades the class design first. The source expects three parts with separate jobs: `Board`, `Game` and `Player`. It also names three methods to prepare: `Board.drop(column, color)`, `Board.winning_run_through(r, c, k)` and `Game.play(column)`. In `play`, the game itself knows whose turn it is.

Write your own tests as well. The source lists five of them: a horizontal win, a vertical win, a diagonal win, a move into a full column, and a draw.

## Examples

All of these examples were written for this bank. X moves first, columns count from 0 at the left, and the rows are printed from top to bottom.

**Example 1:** The board is 6 x 7 with `K = 4`, and the moves are `3, 4, 3, 4, 3, 4, 3`. The state is `IN_PROGRESS` after six moves and `PLAYER_X_WINS` after the seventh.

```
.......
.......
...X...
...XO..
...XO..
...XO..
```

**Example 2:** The board is 6 x 7 with `K = 4`, and the moves are `0, 0, 1, 1, 3, 3, 2`. The last disc fills the gap between columns 1 and 3 on the bottom row, so the state is `PLAYER_X_WINS`.

**Example 3:** The board is 4 x 5 with `K = 3`, and the moves are `1, 0, 2, 1, 4, 2, 4, 2`. O completes a rising diagonal with the last move, so the state is `PLAYER_O_WINS`.

```
.....
..O..
.OO.X
OXX.X
```

**Example 4:** The board is 2 x 2 with `K = 3`, and the moves are `0, 1, 0, 1`. The state is `DRAW` after the fourth move.

**Example 5:** The board is 2 x 3 with `K = 3`, and the moves are `0, 0`. Column 0 is now full. The call `make_move(X, 0)` raises an error, the board stays the same, and it is still X's turn.

## Constraints

The source states no limits. This bank uses the following ones.

- The numbers of rows and columns and `K` are positive integers.
- `K` may be larger than one or both board dimensions.
- The check after a move should not get slower when the board grows and `K` stays the same.

## Variants

The source says that these versions have been seen, so ask which rules apply before you write code. It gives only their names and a few words each.

1. **Gravity off:** The disc stays in the exact cell that the player picks.
2. **More than two players:** N players take turns in a fixed order.
3. **Othello-style flipping:** A new disc also recolors opposing discs that it traps.

## Follow-ups

1. How would you add an AI player? (From the source.)
2. What should happen when `K` does not fit on the board? (From the source, as a point to clarify.)
3. How would you extend the game without building a general framework for all board games? (Based on a warning in the source.)
4. How would you support undo? (Added for this bank.)

## Assumptions

- **Coordinates:** Row 0 is the top row and column 0 is the left column.
- **First move:** X moves first, and the turn passes after every legal move.
- **Out of turn:** The source does not cover this case. `make_move` raises an error when the given player is not next, or is not in the game.
- **After the end:** Every move after a win or a draw raises an error.
- **Bad column:** An index below 0, an index past the last column, a boolean or a value that is not an integer raises an error. A negative index never counts from the right.
- **Failed move:** A move that raises an error changes neither the board nor the turn.
- **Error type:** All move errors are `InvalidMoveError`, a subclass of `ValueError`. Bad sizes, a bad `K` and bad players raise `ValueError`.
- **Longer lines:** A line with more than `K` discs also wins.
- **Broken lines:** An empty cell or another player's disc breaks a line. Lines do not wrap around the edges.
- **Win and full board together:** A move that fills the last cell and completes a line is a win.
- **Smallest K:** With `K = 1`, the first move wins.
- **K that does not fit:** The game accepts it, nobody can win, and a full board is a draw. This happens only when `K` is larger than both dimensions.
- **Draw timing:** The game declares a draw only when the board is full, even if no win was possible earlier.
- **Return value:** `play` and `make_move` return the new state.
- **More players:** The state for a player with mark `Z` is `PLAYER_Z_WINS`. A mark is one character, and it is not blank or `.`.
- **Gravity off:** The caller also gives a row. An occupied cell raises an error, and a missing row does too. With gravity on, a move that gives a row raises an error.
- **Flip rule:** After a disc lands, look in each of the eight directions. A run of other players' discs that starts next to the new disc is recolored when another disc of the mover closes its far end. The board edge and an empty cell do not close a run.
- **Flip details:** A move that flips nothing is still legal. Recolored discs do not move, and they do not trap further discs. `K` in a line still wins, and the line may consist of recolored discs.
- **AI player:** `best_move(game, depth)` returns the best column for the current player, looking `depth` moves ahead. Both sides are assumed to play their best. A faster win beats a slower win, and a slower loss beats a faster loss. A draw and a position that is still undecided after `depth` moves both count as neutral. Equal moves are decided by the distance to the center, and then by the lower column. The function covers the standard two-player game only. It raises `ValueError` for any other kind of game, for a finished game and for a `depth` below 1.
