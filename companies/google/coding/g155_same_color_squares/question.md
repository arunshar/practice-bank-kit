# g155: Count the same-color squares in a grid

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE, level not stated, round coding, 40 minutes, frequency low, last asked date not stated, mentions 2, difficulty medium.

**Source:** a reported Google interview question. Only a short summary was available. The source gives the title, the time, the difficulty, two related discussions and that summary. The summary calls the question a variant of LC 221 that counts all square sub-grids of one color, or finds the largest side. Everything else here is my own completion, including the function names, the examples and the limits.

## Problem

You get a rectangular grid, and every cell holds a color. A square sub-grid is a block of $k$ neighboring rows and $k$ neighboring columns, for some $k \ge 1$. It counts when all of its $k^2$ cells have the same color.

- **Part 1:** `count_same_color_squares(grid) -> int` returns the number of square sub-grids of one color, over all sizes and all colors.
- **Part 2:** `largest_same_color_square(grid) -> int` returns the side of the largest such square.

The source joins the two parts with the word "or", so an interviewer may ask for only one of them. Two squares are different when they have a different position or a different size, so every single cell counts as one square.

## Examples

The source shows no examples. All of these are mine. Each string is one row, and each letter is one color.

| # | grid | count | largest side | why |
|---|---|---|---|---|
| 1 | `RRB`, `RRB`, `BBB` | 10 | 2 | Nine single cells, and the block of four R cells |
| 2 | `GGG`, `GGG`, `GGG` | 14 | 3 | Nine squares of side 1, four of side 2 and one of side 3 |
| 3 | `RB`, `BR` | 4 | 1 | Only the single cells count |
| 4 | `BR`, `RR` | 4 | 1 | Three equal cells do not make a square |
| 5 | `AAAA` | 4 | 1 | One row has no room for a larger square |

## Constraints

- The source gives no limits. I design for grids of up to $10^6$ cells.
- The number of different colors is not limited.

## Variants

1. **Count by size (mine):** Write `counts_by_side(grid)`. It returns a list whose first entry is the number of one-color squares of side 1, whose second entry is the number of side 2, and so on. The list ends at the largest side that occurs.
2. **Rectangles (mine):** Write `count_same_color_rectangles(grid)`. It counts every rectangular sub-grid of one color, and squares are included.

## Follow-ups

These are all mine, for practice.

1. The rows arrive one at a time, and the grid does not fit in memory. Can your functions still give the answer?
2. Return the position of one largest square as well as its side.
3. Only one given color counts. What changes?
4. How large can the count get, and does it fit in a 32-bit integer?

**Example for variant 1 (mine):** The grid in Example 2 gives `[9, 4, 1]`.

**Example for variant 2 (mine):** The grid in Example 1 gives 20.

## Assumptions

- **Colors:** A color is any value that supports an equality test, such as a letter or an integer.
- **Grid form:** The grid is any iterable of rows, and each row is a string or a list. This allows follow-up 1.
- **Empty grid:** A grid with no rows, or with rows of length 0, gives 0. `counts_by_side` gives `[]`.
- **Uneven rows:** Rows of different lengths raise `ValueError`.
