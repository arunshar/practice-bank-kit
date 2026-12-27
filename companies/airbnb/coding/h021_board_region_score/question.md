# h021: Board score from connected areas and crowns

**Metadata:** kind coding | topic graph traversal, topological order and union-find | difficulty medium (my estimate, because the listing hides it) | roles SWE | level not stated | round not stated (listed as a 45-minute question) | reported month not stated | mentions 2 | frequency low

**Source:** a reported Airbnb interview (month not stated). Only a short summary card was available. It gives the tile format, the meaning of a region and the score rule. It shows no signature, no full board, no limits and no follow-ups. Everything beyond the card is marked as mine.

## Problem

You receive a board with $R$ rows and $C$ columns. Each cell holds a tile written as two characters. The first character is the area type, and the second is the number of crowns on the tile. For example, `G2` is a tile of type `G` with 2 crowns.

Two neighboring cells are connected when they share a side and have the same area type. A region is a group of cells in which you can walk from any cell to any other through connected cells, and it is as large as possible.

A region scores its number of cells times the total number of crowns in it. The board score is the sum of the scores of all regions.

Write `board_score(board)`, which returns the board score.

## Examples

The source gives only the single tile `G2`, which has type `G` and 2 crowns. All of the boards below are mine.

**Example 1:**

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

**More examples:**

| `board` | Result | Reason |
|---|---|---|
| `[["G2"]]` | 2 | One cell times 2 crowns is 2. |
| `[["G0", "G0"], ["G0", "G0"]]` | 0 | A region without crowns scores 0. |
| `[["G1", "W1", "G1"]]` | 3 | The two `G` tiles are not connected, so there are three regions. |
| `[["G1", "G1", "G1"]]` | 9 | One region has 3 cells and 3 crowns. |
| `[]` | 0 | An empty board has no regions. |

## Constraints

- Each tile has exactly two characters, so a tile has 0 to 9 crowns. This follows from the source.
- The source states no board size. My target is up to $10^6$ cells.
- One region may cover the whole board, and the code must handle that case in standard Python.

## Variants

The source gives none. These are mine.

1. **Report every region:** Write `region_report(board)`. It returns one tuple `(area_type, cells, crowns, score)` per region.
2. **Corners also connect:** Write `board_score_eight_way(board)`. Cells of the same type are also connected when they share only a corner.
3. **Rows arrive one at a time:** Write `board_score_from_rows(rows)`. The rows come from an iterable that you can read only once, and the whole board does not fit in memory. A few rows do fit.
4. **Tiles are placed one at a time:** Write `scores_after_placements(rows, cols, placements)`. The board starts empty, each placement is `(row, col, tile)`, and the function returns the list of board scores after each placement.

| Call | Result |
|---|---|
| `region_report([["G1", "W0"], ["G2", "W3"]])` | `[("G", 2, 3, 6), ("W", 2, 3, 6)]` |
| `board_score_eight_way` on the board of Example 1 | 27 |
| `board_score_from_rows(iter([["G1", "W1", "G1"], ["G0", "G0", "G0"]]))` | 11 |
| `scores_after_placements(1, 3, [(0, 0, "G1"), (0, 2, "G2"), (0, 1, "G0")])` | `[1, 3, 9]` |

## Follow-ups

The source gives none. These are mine.

1. What happens to a recursive version on a large region?
2. How large can the score get, and does it fit in a 32-bit integer?
3. A tile that is already on the board changes its type or its crowns. How do you update the score?
4. The board is far too large for one machine. How do you split the work?
5. Some tiles now have 10 or more crowns. What changes?
6. How would you test this function?

## Assumptions

- **Connection rule:** The card says only that a region is connected. I use shared sides, except in `board_score_eight_way`. The board does not wrap around at its edges.
- **Area type:** It is any single character, and upper and lower case are different types. The code does not assume a fixed list of types.
- **Crown count:** It must be one of the ten ASCII digits `0` to `9`. Other Unicode digits raise `ValueError`.
- **Bad tiles:** A tile that is not a string of exactly two characters raises `ValueError`.
- **Shape:** Rows of different lengths raise `ValueError`. A board with no rows, or with rows of length zero, scores 0.
- **Report order:** `region_report` lists regions by their first cell, reading the board row by row from the top left. An empty board gives an empty list. Regions that score 0 are listed too.
- **Rows from an iterable:** `board_score_from_rows` raises `ValueError` when it reaches a bad row, so it may already have read earlier rows.
- **Placements:** Positions are zero-based. A position outside the board, a negative index included, raises `ValueError`. Placing a tile on a filled cell raises `ValueError`. Negative board sizes raise `ValueError`. Empty cells score nothing and connect nothing.
- **Input:** No function changes the board that it receives.
