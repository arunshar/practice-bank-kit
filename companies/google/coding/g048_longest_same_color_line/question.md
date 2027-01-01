# g048: Longest same-color straight line in a grid

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE, level not stated, round phone screen, reported Sep 2026, mentions 1. The source is a reported Google interview (Sep 2026).

## Problem

You receive a rectangular grid where every cell holds a color, such as R, G or B. A line is a set of consecutive cells that runs straight in one of four directions: along a row, down a column, along the down-right diagonal, or along the down-left diagonal. Every cell on the line must have the same color. Return the number of cells on the longest such line.

The line must stay straight. A path that turns, or a connected blob of one color, does not count.

## Example

The grid has four rows:

```
R R R G
R R B B
G R R R
B G B R
```

**Expected output:** 4.

**Why:** The down-right diagonal from (0, 0) to (3, 3) holds R, R, R, R. No row, column or other diagonal holds four equal colors in a row.

## Variants

1. Return the start cell and end cell of one longest line as well as its length.
2. Report the longest straight run for each color, or for one given color.
3. The grid arrives one row at a time as a stream, and you may keep only O(cols) memory.
4. Contrast variant: find the largest connected same-color region, where paths may turn (4-connected or 8-connected).

## Follow-ups

1. Reduce the extra space from O(rows * cols) to O(cols).
2. Return the coordinates of the line, and explain how you break ties.
3. Test the code against a brute-force straight scan on small grids, including one row, one column, alternating colors and both diagonals. The report suggests finishing the coded DP within about 15 minutes.
4. Say what the function returns for an empty grid.
5. Explain how the answer differs from a connected-region search.

## Assumptions

- **Grid shape:** The grid is rectangular, so every row has the same length. The base function and the streaming version raise `ValueError` on ragged input. The other variant functions do not check for it.
- **Colors:** A color is any value that supports equality, such as a string or an integer. The number of distinct colors does not matter.
- **Directions:** The four directions above cover every straight line, because a line read backward is the same line. Lines do not wrap around the grid edges.
- **Empty grid:** A grid with no rows, or with rows of length zero, returns 0.
- **Single cell:** Any non-empty grid returns at least 1, because one cell is a line of length 1.
- **Ties:** When several lines share the longest length, any one may be reported. The reference code keeps the first one it finds while scanning end cells in row-major order.
- **Time limit:** The source does not state grid sizes. The plan targets O(rows * cols) time, which handles grids with millions of cells.
