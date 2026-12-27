# u023: Minesweeper click update (LC 529)

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, first coding round | **Reported:** Aug 2026 (last asked 10 Aug 2026) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Uber interview (Aug 2026). The full statement was available. The report was posted in Aug 2026, and its own tag places the interview between Apr and Jun 2026. It names LC 302 for this round, while the question pages show Minesweeper (LC 529), so the asked problem is not confirmed. The report and the question page both say that a simpler step came first, and its content was not given.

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

The report page also gives a text format. The first line holds `m n`, the next `m` lines hold the rows, and the last line holds `clickRow clickCol`. The output is the updated board with one row per line. Write `reveal_click_from_text(text)` for that format.

## Examples

**Example 1 (from the source):** The click is on the bottom left cell. The cell above the mine stays `E`.

```text
Input
4 5
EEEEE
EEMEE
EEEEE
EEEEE
3 0

Output
B1E1B
B1M1B
B111B
BBBBB
```

The other examples were written for this bank. A slash separates two rows.

```text
Board                    Click    Result
EEM                      (0, 0)   B1M
EEEE/EEEE/EEEE/EEEM      (0, 0)   BBBB/BBBB/BB11/BB1M
EEEE/EEEE/EEEE/EEEM      (2, 2)   EEEE/EEEE/EE1E/EEEM
EEEE/EEEE/EEEE/EEEM      (3, 3)   EEEE/EEEE/EEEE/EEEX
EEMEE                    (0, 0)   B1MEE
```

In the last example, the two cells on the right stay hidden, because the opening stops at the `1` beside the mine.

## Constraints

These limits come from the source.

- The board has 1 to 50 rows and 1 to 50 columns.
- Each input cell is `M` or `E`.
- The click is inside the board.

## Variants

The source gives one alternative, which is the problem number in the first variant. The others were written for this bank.

1. **The problem that the report names (LC 302):** The page gives only the number, so this is the standard form from general knowledge. An image is a grid of `"0"` (white) and `"1"` (black). All black cells form one region, where each step goes up, down, left or right. You get the image and one black cell. Write `min_area(image, row, col)`, which returns the area of the smallest upright rectangle that holds every black cell. It should read fewer than `m * n` cells when the image is large. For the rows `0010`, `0110`, `0100` and the cell `(0, 2)`, the area is 6.
2. **A possible warm-up:** The real warm-up is unknown, and this is only a guess. Write `count_adjacent_mines(board, cell)`, which returns the number of mines around one cell. For `EEM`, the cell `(0, 1)` gives 1.
3. **Opening in steps:** Write `reveal_steps(board, click)` for an interface that animates the opening. It returns a list of steps, and each step is a sorted list of cells. The first step holds the clicked cell. Each later step holds the cells that open because they touch a blank cell of the step before. For `EEEM` with a click on `(0, 0)`, the steps are `[(0, 0)]`, `[(0, 1)]` and `[(0, 2)]`.
4. **A whole game:** Write `play_clicks(board, clicks)`, which applies clicks in order and returns the final board and a status. The status is `"lost"` after a mine is hit, `"won"` when no hidden empty cell is left, and `"playing"` otherwise. For `EEMEE`, the clicks `(0, 0), (0, 4)` give `B1M1B` and `"won"`. The clicks `(0, 0), (0, 2), (0, 4)` give `B1XEE` and `"lost"`.
5. **Flags:** The player has marked some cells with flags. Write `reveal_click_with_flags(board, click, flags)`. A flagged cell never opens. For `EEE`, a click on `(0, 0)` with a flag on `(0, 1)` gives `BEE`.
6. **Fewest clicks:** Write `min_clicks_to_win(board)` for a new board that holds only `M` and `E`. Return the smallest number of clicks that opens every empty cell without hitting a mine. The answer is 1 for `EEM`, and it is 2 for both `EEMEE` and `EME`.

## Follow-ups

The first two come from the preparation notes in the source. The others were written for this bank.

1. How does the simpler first step connect to the main task?
2. Can you write both a breadth-first and a depth-first version, and does the order change the result?
3. What happens to a recursive version on the largest board?
4. How would you serve many clicks on one large board?
5. How would you store a board that is very large and has few mines?
6. How would you make sure that the first click never hits a mine?
7. In an online game, what should the server send to the player after a click?
8. How would you test this function?

## Assumptions

- **Which problem:** The base problem is Minesweeper, because both question pages describe it in full. LC 302 is variant 1, because the report itself names it.
- **Input board:** The function returns a new board and leaves the input unchanged. A change in place is also common.
- **Click format:** The click is a pair of integers in the order row, column, counted from 0. A negative index, an index past the end, a boolean or a wrong length raises `ValueError`.
- **Partly revealed boards:** The source allows only `M` and `E` in the input. `reveal_click` also accepts `B`, `X` and the digits `1` to `8`, so that a game can continue.
- **Click on a revealed cell:** The source excludes this case. Here it changes nothing, and the function returns an equal copy.
- **Touching:** Cells that share only a corner are neighbors, both for the count and for the spread. A cell is not its own neighbor, and the board does not wrap around at the edges.
- **Hit mines:** A cell with `X` still counts as a mine for its neighbors. The base function still applies a click to a board that has an `X`.
- **Revealed cells in the way:** The spread enters only cells that hold `E`. It does not continue through a `B` that was there before the click.
- **Trusted numbers:** The function does not check that the digits already on the board are correct.
- **Malformed board:** A board or a row that is not a sequence, an empty board, an empty row, rows of different lengths or any symbol outside the table raises `ValueError`. The digits `0` and `9` and non-ASCII digits are outside the table.
- **Board size:** The code does not enforce the limit of 50, and larger boards work.
- **Text format:** Any whitespace separates the parts, and the output has no newline at the end. A missing or extra part, a row of the wrong length, a cell other than `M` or `E`, or a number that is not written in the digits `0` to `9` raises `ValueError`.
- **Variant 1:** The function trusts that the region is connected, because a full check would read every cell. An empty image, rows of different lengths, or a position that is not a black cell inside the image raises `ValueError`.
- **Variant 2:** The cell itself is never counted, even when it holds a mine. A mine that was hit counts.
- **Variant 3:** A click on a mine gives one step with that cell. A click on a revealed cell gives an empty list.
- **Variant 4:** A board that already has an `X` starts as `"lost"`. A board with no `X` and no `E` starts as `"won"`, even when it holds only mines. Clicks after the end change nothing, but a click outside the board raises `ValueError` wherever it is in the list.
- **Variant 5:** A click on a flagged cell changes nothing. Flags do not change any count, and a wrong flag also blocks its cell. A flag on a revealed cell has no effect.
- **Variant 6:** A board of only mines needs 0 clicks. A board with any revealed cell raises `ValueError`.
