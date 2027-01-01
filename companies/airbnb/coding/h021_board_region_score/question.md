# h021: Board score from connected areas and crowns

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** tech screen or phone screen, 45 minutes | **Reported:** Mar 2026 (last asked 29 Mar 2026), also Feb 2026 | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Airbnb interview (Mar 2026). The source gives the tile format, the connection rule, the score rule, the 5 by 5 board of Example 1 and the text-parsing follow-up. It prints no answer for that board, no signature and no limits. Everything else is marked as ours.

## Problem

You receive a board with $R$ rows and $C$ columns. Each cell holds a tile written as two characters. The first character is the area type, and the second is the number of crowns on the tile. For example, `G2` is a tile of type `G` with 2 crowns.

Two cells are connected when they share one of their four sides and have the same area type. A region is a group of cells in which you can walk from any cell to any other through connected cells, and it is as large as possible.

A region scores its number of cells times the total number of crowns in it. The board score is the sum of the scores of all regions.

Write `board_score(board)`, which returns the board score.

The interviewer asks you to write the test cases yourself. The source suggests an empty board, one region that covers the whole board, and several regions with mixed crown counts.

## Examples

**Example 1 (the board is from the source, and the answer is ours):**

```
[["G1","G2","W0","W1","S1"],
 ["G2","G3","W0","W1","S1"],
 ["S2","S3","S1","G1","S1"],
 ["G1","G2","W0","W1","S1"],
 ["G1","G2","W0","W1","S1"]]
```

| Region | Cells | Crowns | Score |
|---|---|---|---|
| `G` at the top left | 4 | 8 | 32 |
| `W` at the top | 4 | 2 | 8 |
| `S` in the last column | 5 | 5 | 25 |
| `S` in the middle row | 3 | 6 | 18 |
| `G` in the middle row | 1 | 1 | 1 |
| `G` at the bottom left | 4 | 6 | 24 |
| `W` at the bottom | 4 | 2 | 8 |

The board score is 116.

**Example 2 (ours):**

```
G2 G0 W1
F0 G1 W0
F3 F0 G1
```

| Region | Cells | Crowns | Score |
|---|---|---|---|
| `G` at the top left | 3 | 3 | 9 |
| `W` | 2 | 1 | 2 |
| `F` | 3 | 3 | 9 |
| `G` at the bottom right | 1 | 1 | 1 |

The board score is 21. The two `G` regions touch only at a corner, so they stay separate.

**More examples (ours):**

| `board` | Result | Reason |
|---|---|---|
| `[["G2"]]` | 2 | One cell times 2 crowns is 2. |
| `[["G0", "G0"], ["G0", "G0"]]` | 0 | A region without crowns scores 0. |
| `[["G1", "W1", "G1"]]` | 3 | The two `G` tiles are not connected, so there are three regions. |
| `[["G1", "G1", "G1"]]` | 9 | One region has 3 cells and 3 crowns. |
| `[]` | 0 | An empty board has no regions. |

## Constraints

- Each tile has exactly two characters, so a tile has 0 to 9 crowns. The source describes a tile as one letter and one digit, and it says to ask whether a crown count can be above 9. Follow-up 5 covers that case.
- The source states no board size. Our target is up to $10^6$ cells.
- One region may cover the whole board, and the code must handle that case in standard Python.

## Variants

The source reports the first one as a follow-up. The others are ours.

1. **Read the board from text (reported):** The interviewer gives you the board as one string, and its layout may be broken. Write `parse_board(text)`, which returns the board as a list of rows. The source does not say how the text is broken, so the rules in the Assumptions section are ours.
2. **Report every region:** Write `region_report(board)`. It returns one tuple `(area_type, cells, crowns, score)` per region.
3. **Corners also connect:** Write `board_score_eight_way(board)`. Cells of the same type are also connected when they share only a corner.
4. **Rows arrive one at a time:** Write `board_score_from_rows(rows)`. The rows come from an iterable that you can read only once, and the whole board does not fit in memory. A few rows do fit.
5. **Tiles are placed one at a time:** Write `scores_after_placements(rows, cols, placements)`. The board starts empty, each placement is `(row, col, tile)`, and the function returns the list of board scores after each placement.

Each of these strings gives `[["G1", "W0"], ["G2", "W3"]]` in `parse_board`:

- `[["G1", "W0"], ["G2", "W3"]]`
- `[[G1 'W0',], ["G2" W3]`, where quotes, a comma and a bracket are missing or extra
- `G1W0;G2W3`
- two lines, `G1 W0` and `G2 W3`

The strings `G1 G` and `G1 G12` raise `ValueError`. Two lines `G1 W0` and `G2` also raise `ValueError`, because the second row is short.

| Call | Result |
|---|---|
| `region_report([["G1", "W0"], ["G2", "W3"]])` | `[("G", 2, 3, 6), ("W", 2, 3, 6)]` |
| `board_score_eight_way` on the board of Example 2 | 27 |
| `board_score_from_rows(iter([["G1", "W1", "G1"], ["G0", "G0", "G0"]]))` | 11 |
| `scores_after_placements(1, 3, [(0, 0, "G1"), (0, 2, "G2"), (0, 1, "G0")])` | `[1, 3, 9]` |

## Follow-ups

The reported follow-up is variant 1. The source also says to clarify the case in item 5. The other items are ours.

1. What happens to a recursive version on a large region?
2. How large can the score get, and does it fit in a 32-bit integer?
3. A tile that is already on the board changes its type or its crowns. How do you update the score?
4. The board is far too large for one machine. How do you split the work?
5. Some tiles now have 10 or more crowns. What changes?
6. How would you test this function?

## Assumptions

- **Connection rule:** Only shared sides connect cells, except in `board_score_eight_way`. The board does not wrap around at its edges.
- **Area type:** It is any single character, and upper and lower case are different types. The code does not assume a fixed list of types.
- **Crown count:** It must be one of the ten ASCII digits `0` to `9`. Other Unicode digits raise `ValueError`.
- **Bad tiles:** A tile that is not a string of exactly two characters raises `ValueError`.
- **Shape:** Rows of different lengths raise `ValueError`. A board with no rows, or with rows of length zero, scores 0.
- **Written boards:** In `parse_board`, a line break, a semicolon and a closing bracket end a row, and empty rows are skipped. Spaces, tabs, commas, quotes and opening brackets only separate tiles. Tiles may also be written with nothing between them. A tile in text is one letter from A to Z or a to z and one digit from 0 to 9. Any other text raises `ValueError`, and so do rows of different lengths. The error names the row, counted from 1 without the empty rows. Text without tiles gives an empty board.
- **Report order:** `region_report` lists regions by their first cell, reading the board row by row from the top left. An empty board gives an empty list. Regions that score 0 are listed too.
- **Rows from an iterable:** `board_score_from_rows` raises `ValueError` when it reaches a bad row, so it may already have read earlier rows.
- **Placements:** Positions are zero-based. A position outside the board, a negative index included, raises `ValueError`. Placing a tile on a filled cell raises `ValueError`. Negative board sizes raise `ValueError`. Empty cells score nothing and connect nothing.
- **Input:** No function changes the board that it receives.
