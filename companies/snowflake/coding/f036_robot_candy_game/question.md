# f036: Frontend grid game: robot eats candies

**Metadata:** kind coding, topic shortest paths and grid search, role SWE (frontend), level untagged, round 60 min phone screen, difficulty untagged, reported month untagged (a trend guide of May 2026 counts it), 1 mention, reported frequency single report.

**Source:** a reported Snowflake interview. Only a short summary was available. It says that this is a frontend phone screen, that the game is written in JavaScript, that a robot moves around a grid and eats candies, and that the grid scaffolding and helper functions are given. Every other rule below is a study choice made for this bank.

## Problem

Build a small browser game on a grid. One cell holds a robot, and some other cells hold candies. The player moves the robot one cell at a time. When the robot enters a cell with a candy, it eats the candy and the score goes up by one. The game is over when no candy is left.

In the study form, some cells may also be walls. A move into a wall or off the grid does nothing.

Do the task in two parts.

1. **Game rules in Python:** Write these parts, which the tests check.
   - `CandyGame(rows, cols, robot, candies, walls)` holds one game. It has the read-only values `robot`, `candies`, `score`, `moves` and `is_over`.
   - `game.move(direction)` takes `"U"`, `"D"`, `"L"` or `"R"` and returns whether the robot moved.
   - `game.render()` returns the grid as a list of strings.
   - `parse_game(lines)` builds a game from such a list.
   - `play_commands(lines, commands)` plays a string of moves and returns `(score, moves, final drawing)`.
2. **Page in JavaScript:** Draw the grid, move the robot with the arrow keys, and show the score and the end of the game.

A drawing uses `R` for the robot, `C` for a candy, `#` for a wall and `.` for an empty cell.

## Examples

The source shows no examples. All of these are ours.

**Example 1:** a full game.

```text
lines    = ["R.C",
            ".#.",
            "C.."]
commands = "RRDDLL"
result   = (2, 6, ["...", ".#.", "R.."])
```

**Example 2:** blocked moves, on the same drawing.

```text
commands = "UDRU"
result   = (0, 2, ["R.C", ".#.", "C.."])
```

The first `U` hits the edge and the `R` hits the wall, so only `D` and the last `U` count.

**Example 3:** variants 1 and 2, on the same drawing.

```text
nearest_candy_route -> "RR"
autoplay            -> "RRDDLL"
```

**Example 4:** variants 2 and 3.

```text
lines = ["C...C.R..C"]
length of autoplay     -> 15
fewest_moves_to_finish -> 12
```

**Example 5:** a candy behind a wall.

```text
lines = ["CR#C"]
autoplay               -> "L", and the game is not over
fewest_moves_to_finish -> None
```

## Constraints

The source gives no limits. These limits are ours.

- The grid has at least one row and one column, and at most 200 of each.
- There is exactly one robot.
- `fewest_moves_to_finish` accepts at most 12 remaining candies.

## Variants

The source describes no variants. One tag on the listing suggests that the robot may have to find candies without a player. That reading is not confirmed. These variants are ours and prepare for it.

1. **Nearest candy:** `nearest_candy_route(game)` returns a shortest string of moves to the nearest candy, or `None` when no candy can be reached.
2. **Automatic play:** `autoplay(game)` sends the robot to its nearest candy again and again until it can eat no more. It returns all moves made.
3. **Fewest moves:** `fewest_moves_to_finish(game)` returns the smallest number of moves that eats every candy, or `None` when some candy cannot be reached.

## Follow-ups

The source shows no follow-ups. These are likely ones, written for practice.

1. How would you avoid redrawing the whole grid after each move?
2. How would you make the robot keep moving in its last direction on a timer?
3. How would you add an undo button?
4. How would you add a new candy at a random empty cell each time one is eaten?
5. How would you test the game without a browser?
6. How would you make the game usable with a keyboard and a screen reader, and on a phone?
7. What changes when the player can also click a cell to send the robot there?

## Assumptions

- **Controls:** One arrow key press is one attempted move. Diagonal moves do not exist.
- **Blocked move:** The robot stays, `move` returns `False`, and the move is not counted.
- **Score:** Each candy is worth one point.
- **End:** The game is over when no candy is left. A game that starts with no candy is over at once. Later moves return `False` and change nothing.
- **Bad direction:** Any text except the four capital letters raises `ValueError`, even after the game is over. The page ignores other keys.
- **Cells:** A cell is `(row, column)`, counted from 0 at the top left. A cell outside the grid raises `ValueError`, and this includes negative indices.
- **Shared cells:** The robot, the candies and the walls start on different cells. A repeated cell raises `ValueError`.
- **Bad drawing:** An empty drawing, rows of different lengths, an unknown character, or a robot count other than one raises `ValueError`.
- **Equally near candies:** The candy with the smallest `(row, column)` wins.
- **Equally short routes:** At the first move where two routes differ, `U` beats `D`, `D` beats `L`, and `L` beats `R`.
- **Planning with no candy left:** The nearest route is `None`, automatic play returns an empty string, and the fewest moves is 0.
- **Side effects:** `autoplay` plays the game that it gets. The other two planning functions leave the game unchanged.
- **Given helpers:** The source does not list them, so this entry writes its own.
