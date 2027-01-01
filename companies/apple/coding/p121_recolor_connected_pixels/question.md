# p121: Recolor the connected area around one pixel

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** easy | **Reported:** Apr 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement with two examples and the limits. It shows no variant and no follow-up.

## Problem

An image is a grid of integers with `m` rows and `n` columns. The number `image[r][c]` is the color of the pixel in row `r` and column `c`. You also get a start pixel `(sr, sc)` and a new color `color`.

The start pixel is connected to another pixel when you can walk from one to the other with steps up, down, left and right. Every pixel on the way, including the last one, must have the same original color as the start pixel.

Recolor the start pixel and every pixel connected to it with `color`, and return the changed image.

Write `recolor_area(image, sr, sc, color)`.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

**Example 1:** The start is row 1, column 1, and the new color is 2. The pixel in the bottom right corner keeps its color 1, because it touches the recolored area only at a corner.

```text
before     after
1 1 1      2 2 2
1 1 0      2 2 0
1 0 1      2 0 1
```

**Example 2:** The start is row 0, column 0, and the new color is 0. The start pixel already has that color, so nothing changes.

```text
before     after
0 0 0      0 0 0
0 0 0      0 0 0
```

**Example 3:** The start is row 0, column 0, and the new color is 7. The other pixel of color 5 cannot be reached, so it stays 5.

```text
before     after
5 3 5      7 3 5
```

**Example 4:** The start is row 0, column 2, and the new color is 4. The area already touches pixels of color 4, and those pixels stay 4.

```text
before     after
4 9 9      4 4 4
4 4 9      4 4 4
9 4 9      9 4 4
```

## Constraints

These come from the source.

- `1 <= m, n <= 50`, where `m` is the number of rows and `n` is the length of each row.
- `0 <= image[r][c], color < 2^16`.
- `0 <= sr < m` and `0 <= sc < n`.

I add one practice goal. The code should also handle an image with one million pixels of one color.

## Variants

The source shows none. These three are my own practice extensions.

1. **Corner steps:** Pixels that touch at a corner are also connected. Write `recolor_area_with_corners(image, sr, sc, color)`.
2. **Tolerance:** Colors are gray levels. A pixel matches when its color differs from the start pixel's original color by at most `tolerance`. Write `recolor_area_with_tolerance(image, sr, sc, color, tolerance)`.
3. **Preview:** Show which pixels would change, and leave the image alone. Write `cells_to_recolor(image, sr, sc, color)`. It returns a sorted list of `(row, column)` pairs under the rules of the main problem.

## Follow-ups

The source shows none. These are my own practice questions.

1. What happens to a recursive solution on an image of one color?
2. Does the order in which you visit the pixels matter?
3. How would you use less working memory on a large image?
4. How would you support undo?
5. What changes when the image does not fit in memory?
6. The user recolors many very large areas in a row. Can you make one call cheaper?
7. How would you test this function?

## Assumptions

- **In place or copy:** The source says only that the modified image is returned. The code changes the given grid and returns the same object. A caller who needs the old image copies it first.
- **Same color:** When the new color equals the start pixel's color, the main function, the corner variant and the preview change nothing. The preview then returns an empty list.
- **Edges:** The image does not wrap around. The left edge is not next to the right edge.
- **Bad input:** All functions raise `ValueError` for an empty image, an empty first row, rows of different lengths, or a start outside the image. A negative row or column is outside the image. The image is unchanged after an error.
- **Types:** Colors, positions and the tolerance are integers, and the code does not check their types. It also does not check the color range or the limit of 50, so negative colors and larger images work.
- **Row storage:** Each row is its own list. Two rows never share one list object.
- **Tolerance edge:** A difference exactly equal to `tolerance` counts as a match. A tolerance of 0 behaves like the main problem. A negative tolerance raises `ValueError`.
- **Tolerance reference:** Every pixel is compared with the start pixel's original color and not with its neighbor. The match therefore does not drift along a slow gradient.
- **Tolerance and same color:** Nearby shades in the area still change when the new color equals the start pixel's color, because they differ from the new color.
