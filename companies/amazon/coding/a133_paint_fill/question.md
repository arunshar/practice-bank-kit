# a133: Paint fill in a drawing program

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: not stated | level: not stated | round: not stated | reported month: not stated | mentions: 1 (a default count) | difficulty: not stated

**Source:** a reported Amazon interview (month not stated). Only the title was available. The problem below is the standard form of this exercise. The source gave no statement, example, limit, variant or follow-up.

## Problem

A drawing program stores a picture as a grid with $m$ rows and $n$ columns. Each cell holds one integer, which is the color of that pixel.

The user picks the paint bucket tool, chooses a new color and clicks on one cell. The program must recolor the clicked cell. It must also recolor every cell that the user can reach from it by walking up, down, left or right over cells that all have the color the clicked cell had before the click. Cells that touch only at a corner are not connected by that touch.

Implement `paint_fill(image, row, col, new_color)`. It changes `image` itself and returns that same grid. Rows and columns are counted from 0.

## Examples

All of these examples are mine, because the source showed none.

**Example 1:** The click is at row 1, column 1, and the new color is 2.

```text
before     after
1 1 1      2 2 2
1 1 0      2 2 0
1 0 1      2 0 1
```

The cell at row 2, column 2 stays 1. It touches the painted area only at a corner.

**Example 2:** The click is at row 0, column 0, and the new color is 0. The picture does not change, because the clicked cell already has color 0.

```text
before     after
0 0 0      0 0 0
0 1 1      0 1 1
```

**Example 3:** The click is at row 0, column 0, and the new color is 7. The other cell of color 5 cannot be reached, so it stays 5.

```text
before     after
5 3 5      7 3 5
```

**Example 4:** The click is at row 0, column 2, and the new color is 4. The painted area already touches cells of color 4, and those cells stay 4.

```text
before     after
4 9 9      4 4 4
4 4 9      4 4 4
9 4 9      9 4 4
```

## Constraints

The source gave no limits. These are the limits I chose for practice.

- $m \ge 1$ and $n \ge 1$, and all rows have the same length.
- The grid can hold one million cells, and all of them can have the same color.
- Colors are integers of any sign.
- The clicked cell must lie inside the grid.

## Variants

The source listed no variants. These are common extensions that I added for practice.

1. **Corner steps:** Cells that touch at a corner are also connected. Implement `paint_fill_with_corners(image, row, col, new_color)`.
2. **Tolerance:** Colors are gray levels, and a cell matches when its color differs from the clicked cell's old color by at most `tolerance`. Implement `paint_fill_with_tolerance(image, row, col, new_color, tolerance)`.
3. **Preview:** The program must show which cells a click would change, and it must leave the picture alone. Implement `cells_to_paint(image, row, col, new_color)`, which returns a sorted list of `(row, col)` pairs under the rules of the main problem.

## Follow-ups

The source listed no follow-ups. These are likely ones that I added for practice.

1. What happens to a recursive solution on a large picture of one color?
2. How would you use less working memory on a large picture?
3. How would you support undo?
4. What changes when the picture does not fit in memory?
5. The user clicks many times, and most clicks land in very large areas. Can you make a click cheaper?
6. How would you test this function?

## Assumptions

- **In place or copy:** The function changes the given grid and returns the same object. A caller who needs the old picture copies it first.
- **Same color:** The main function, the corner variant and the preview do nothing when the new color equals the clicked cell's color. The preview then returns an empty list.
- **Touching rule:** Only a shared side connects two cells, except in the corner variant.
- **Edges:** The picture does not wrap around. The left edge is not next to the right edge.
- **Bad input:** The functions raise `ValueError` for an empty grid, an empty first row, rows of different lengths, or a click outside the grid. A negative row or column is outside the grid. The picture is unchanged after an error.
- **Row storage:** Each row is its own mutable list. Two rows never share one list object.
- **Tolerance tie:** A difference exactly equal to `tolerance` counts as a match. A tolerance of 0 behaves like the main problem. A negative tolerance raises `ValueError`.
- **Tolerance reference:** Every cell is compared with the clicked cell's old color. It is not compared with its neighbor, so the match does not drift along a slow gradient.
- **Tolerance and same color:** Nearby shades in the area still change when the new color equals the clicked cell's color, because they differ from the new color.
