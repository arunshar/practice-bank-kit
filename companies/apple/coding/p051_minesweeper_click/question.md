# p051: Minesweeper: apply one click (LC 529)

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** senior | **Round:** virtual onsite round 3, coding | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Apple interview (Jun 2026). Only the problem number was available. The report says that the round held two problems, this one and LC 114 (see p050), and that it was pure coding. The wording, limits, examples, variants and follow-ups below were written for this bank from general knowledge of the standard problem.

## Problem

You are writing the part of a Minesweeper game that reacts to one click. The board is a grid of one-character cells:

| Symbol | Meaning |
|---|---|
| `M` | a mine that is still hidden |
| `E` | an empty cell that is still hidden |
| `B` | a revealed empty cell with no mine around it |
| `1` to `8` | a revealed empty cell with that many mines around it |
| `X` | a mine that the player has hit |

The neighbors of a cell are the cells that touch it by a side or by a corner, so a cell has at most 8 of them.

You are given a board and a click `(row, column)` on a hidden cell. Apply these rules:

1. A click on `M` turns that cell into `X`. Nothing else changes.
2. A click on `E` with at least one mine around it turns that cell into its count. Nothing else changes.
3. A click on `E` with no mine around it turns that cell into `B`. Each hidden empty neighbor is then revealed by rules 2 and 3, and this repeats until no more cells open.

Return the board after the click.

Write `reveal_click(board, click)`.

## Examples

None of these examples comes from the report. All were written for this bank. A slash separates two rows.

```text
Board                    Click    Result
EEM                      (0, 0)   B1M
EEEE/EEEE/EEEE/EEEM      (0, 0)   BBBB/BBBB/BB11/BB1M
EEEE/EEEE/EEEE/EEEM      (2, 2)   EEEE/EEEE/EE1E/EEEM
EEEE/EEEE/EEEE/EEEM      (3, 3)   EEEE/EEEE/EEEE/EEEX
EEMEE                    (0, 0)   B1MEE
```

In the last example, the two cells on the right stay hidden because the mine separates them from the click.

## Constraints

- The board has from 1 to 50 rows and from 1 to 50 columns.
- Every row has the same length.
- The click is on a cell that holds `M` or `E`.

These are the limits of the standard problem. The report does not state any.

## Variants

The report gives no variant. These three were written for this bank.

1. **A whole game:** Write `play_clicks(board, clicks)`, which applies clicks in order and returns the final board and a status. The status is `"lost"` after a mine is hit, `"won"` when no hidden empty cell is left, and `"playing"` otherwise. For `EEMEE`, the clicks `(0, 0), (0, 4)` give `B1M1B` and `"won"`. The clicks `(0, 0), (0, 2), (0, 4)` give `B1XEE` and `"lost"`.
2. **Flags:** The player has marked some cells with flags. Write `reveal_click_with_flags(board, click, flags)`. A flagged cell never opens. For `EEE`, a click on `(0, 0)` with a flag on `(0, 1)` gives `BEE`.
3. **Fewest clicks:** Write `min_clicks_to_win(board)` for a new board that holds only `M` and `E`. Return the smallest number of clicks that opens every empty cell without hitting a mine. The answer is 1 for `EEM`, and it is 2 for both `EEMEE` and `EME`.

## Follow-ups

The report gives no follow-up. These were written for this bank.

1. Would you use a depth-first or a breadth-first order, and does it change the result?
2. What happens to a recursive version on the largest board?
3. How would you serve many clicks on one large board?
4. How would you store a board that is very large and has few mines?
5. How would you make sure that the first click never hits a mine?
6. In an online game, what should the server send to the player after a click?
7. How would you test this function?

## Assumptions

- **Input board:** The function returns a new board and leaves the input unchanged. The standard problem also accepts a change in place.
- **Click format:** The click is a pair of integers in the order row, column, counted from 0. A negative index, an index past the end, a boolean or a wrong length raises `ValueError`.
- **Click on a revealed cell:** The standard problem excludes this case. Here it changes nothing, and the function returns an equal copy.
- **Touching:** Cells that share only a corner are neighbors, both for the count and for the spread. A cell is not its own neighbor, and the board does not wrap around at the edges.
- **Hit mines:** A cell with `X` still counts as a mine for its neighbors. The base function still applies a click to a board that has an `X`.
- **Revealed cells in the way:** The spread enters only cells that hold `E`. It does not continue through a `B` that was there before the click.
- **Trusted numbers:** The function does not check that the digits already on the board are correct.
- **Malformed board:** A board or a row that is not a sequence, an empty board, an empty row, rows of different lengths or any symbol outside the table raises `ValueError`. The digits `0` and `9` and non-ASCII digits are outside the table.
- **Variant 1:** A board that already has an `X` starts as `"lost"`. A board with no `X` and no `E` starts as `"won"`, even when it holds only mines. Clicks after the end change nothing, but a click outside the board raises `ValueError` wherever it is in the list.
- **Variant 2:** A click on a flagged cell changes nothing. Flags do not change any count, and a wrong flag also blocks its cell. A flag on a revealed cell has no effect.
- **Variant 3:** A board of only mines needs 0 clicks. A board with any revealed cell raises `ValueError`.
