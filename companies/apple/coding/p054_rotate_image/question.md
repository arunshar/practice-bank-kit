# p054: Rotate a square image in place

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not tagged, round phone screen, difficulty medium, reported May 2026, 1 mention (a single report).

**Source:** a reported Apple interview (May 2026). The question page gave the full base problem and two follow-ups.

## Problem

A square image is stored as an `n` by `n` matrix of integers, where each cell holds one pixel. Turn the image 90 degrees clockwise.

Write `rotate_clockwise(matrix)`. It must change the given matrix directly and return nothing. You may not build a second matrix.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:**

```text
before:  1 2 3      after:  7 4 1
         4 5 6              8 5 2
         7 8 9              9 6 3
```

**Example 2:** `[[1,2],[3,4]]` becomes `[[3,1],[4,2]]`.

**Example 3:** `[[5]]` stays `[[5]]`.

## Constraints

- The number of rows is `n`, and every row has `n` cells.
- `1 <= n <= 20`
- `-1000 <= matrix[i][j] <= 1000`

## Variants

1. **Counter-clockwise (from the source):** Write `rotate_counterclockwise(matrix)`, which turns the same kind of matrix 90 degrees the other way, again in place. The source example turns `[[1,2,3],[4,5,6],[7,8,9]]` into `[[3,6,9],[2,5,8],[1,4,7]]`.
2. **Any angle (from the source, as an open discussion):** The source expects you to clarify the task before you write code. This bank fixes one version, `rotate_by_angle(matrix, angle, background=0.0, expand=False)`, and the Assumptions section gives its rules. My example turns `[[0,0,0],[0,8,0],[0,0,0]]` by 45 degrees with background `-1`. The corners become `-1`, the center stays `8`, and the other four cells become about `0.686`.
3. **Rectangular input (from the source, as a discussion topic):** An `m` by `n` image becomes an `n` by `m` image. Write `rotated_rectangle(matrix)`, which returns the clockwise result as a new matrix. My example turns `[[1,2,3],[4,5,6]]` into `[[4,1],[5,2],[6,3]]`.
4. **Image too large for memory (from the source, as a discussion topic):** The source mentions an image of 100,000 by 100,000 pixels. The function below is my own way to make this testable. Write `rotate_in_pieces(read_piece, rows, cols, piece_size)`. The caller supplies `read_piece(top, left, height, width)`, which loads one rectangle of the input. Return an iterator of `(top, left, piece)` results that together form the clockwise output.

## Follow-ups

Follow-ups 1 to 6 come from the source. Follow-ups 7 and 8 are mine.

1. How do you turn the matrix 90 degrees counter-clockwise in place?
2. How do you rotate by any angle? Cover how you represent the output, how you choose pixel values, where the center is, and whether you crop or enlarge.
3. How does the 90 degree turn relate to the general rotation matrix?
4. Why not loop over the input pixels and write each one to its rotated position?
5. What changes when the matrix is not square?
6. What do you do when the image is far too large for memory?
7. Can you do the 90 degree turn in one pass, where each cell is written only once?
8. How would you turn the image by `k` quarter turns, where `k` can be large or negative?

## Assumptions

- **Any size:** The code does not enforce the limits on `n` or on the cell values.
- **Shape:** The in-place functions raise `ValueError` for a matrix that is not square, and they leave it unchanged.
- **Empty input:** The constraints exclude it, but `[]` is accepted and stays `[]`. A matrix with rows but no cells, such as `[[]]`, raises `ValueError`.
- **Row objects:** Each row list object keeps its place in the matrix, so other references to a row stay valid. No two rows may be the same list object, and the code does not check this.
- **Rectangle:** The input does not change. Rows of different lengths raise `ValueError`.
- **Angle direction:** The angle is in radians. A positive angle turns the image clockwise as you see it, with row 0 at the top.
- **Angle center:** The image turns about its center, which is `((n-1)/2, (n-1)/2)` in cell coordinates. The center of the output is defined in the same way.
- **Angle values:** The rotation carries one point of the original image onto each output cell. The output value blends the four original cells around that point (bilinear interpolation).
- **Angle border:** A point exactly on the line through the outermost cell centers counts as inside. A point beyond that line gives `background`.
- **Rounding:** A computed position within `1e-9` of a whole number counts as that whole number. Quarter turns are therefore exact for images of ordinary size.
- **Angle output size:** With `expand=False`, the output is `n` by `n`. With `expand=True`, its side is `n * (|cos| + |sin|)`, rounded up to a whole number.
- **Angle input:** Cells, angle and background must be finite numbers that fit in a float. Anything else, booleans included, raises `ValueError`.
- **Pieces:** No request is taller or wider than `piece_size`, and pieces at the edges may be smaller. Each input cell is requested once, and the results may come in any order.
- **Piece errors:** A size that is not a positive integer raises `ValueError` at the call. A rectangle of the wrong shape from `read_piece` raises `ValueError` during iteration.
