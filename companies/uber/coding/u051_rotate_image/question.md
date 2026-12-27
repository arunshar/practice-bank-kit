# u051: Rotate a square image in place

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not tagged, round phone screen (60 min), difficulty medium, reported Jun 2026 (last asked 16 Jun 2026), 1 mention (a single report).

**Source:** a reported Uber interview (Jun 2026). The page held a short summary with a few requirements and notes. It names the well-known problem Rotate Image (LeetCode 48). It showed no worked example, no signature and no size limits. The answer builds on the same question in the Apple bank (p054).

## Problem

A square image is stored as an `n` by `n` matrix, where each cell holds one pixel. Turn the image 90 degrees clockwise.

Write `rotate_clockwise(matrix)`. It must change the given matrix directly and return nothing. You may keep a temporary value or two, but you may not build a second `n` by `n` matrix. Every original element must appear exactly once in the result.

## Examples

The source shows no examples. It only suggests that you test sides 1, 2 and 3. All three examples below are mine.

**Example 1:**

```text
before:  1 2 3      after:  7 4 1
         4 5 6              8 5 2
         7 8 9              9 6 3
```

**Example 2:** `[[1,2],[3,4]]` becomes `[[3,1],[4,2]]`.

**Example 3:** `[[5]]` stays `[[5]]`.

## Constraints

- The number of rows is `n`, and every row has `n` cells. This comes from the source.
- The source gives no limit on `n` or on the cell values. Ask for both.

## Variants

Variant 1 follows from the source, which asks candidates to know two ways to do the turn. Variants 2 to 5 were not reported at Uber. They come from the Apple bank and are extra practice.

1. **Write each cell at most once:** Write `rotate_clockwise_single_write(matrix)`. It gives the same result as `rotate_clockwise`, also in place, but it may assign to each cell at most once.
2. **Counter-clockwise:** Write `rotate_counterclockwise(matrix)`, which turns the matrix 90 degrees the other way, again in place. For example, `[[1,2,3],[4,5,6],[7,8,9]]` becomes `[[3,6,9],[2,5,8],[1,4,7]]`.
3. **Any angle:** Write `rotate_by_angle(matrix, angle, background=0.0, expand=False)`. The Assumptions section gives its rules. For example, turn `[[0,0,0],[0,8,0],[0,0,0]]` by 45 degrees with background `-1`. The corners become `-1`, the center stays `8`, and the other four cells become about `0.686`.
4. **Rectangular input:** An `m` by `n` image becomes an `n` by `m` image. Write `rotated_rectangle(matrix)`, which returns the clockwise result as a new matrix. For example, `[[1,2,3],[4,5,6]]` becomes `[[4,1],[5,2],[6,3]]`.
5. **Image too large for memory:** Write `rotate_in_pieces(read_piece, rows, cols, piece_size)`. The caller supplies `read_piece(top, left, height, width)`, which loads one rectangle of the input. Return an iterator of `(top, left, piece)` results that together form the clockwise output.

## Follow-ups

Follow-ups 1 to 3 are built from the notes on the source page. The source reports no follow-up that an interviewer asked. Follow-ups 4 to 10 are extra practice, mostly from the Apple bank.

1. What exactly does "in place" allow here?
2. Can you do the turn in a second way, where each cell is written at most once?
3. Trace one odd side and one even side. Which cells move in each case?
4. How do you turn the matrix 90 degrees counter-clockwise in place?
5. How do you rotate by any angle? Cover how you represent the output, how you choose pixel values, where the center is, and whether you crop or enlarge.
6. How does the 90 degree turn relate to the general rotation matrix?
7. In the any-angle version, why not loop over the input pixels and write each one to its rotated position?
8. What changes when the matrix is not square?
9. What do you do when the image is far too large for memory, such as 100,000 by 100,000 pixels?
10. How would you turn the image by `k` quarter turns, where `k` can be large or negative?

## Assumptions

- **Signature:** The source names no function, so the names and signatures here are my choice.
- **Size and values:** Any `n` is accepted. The in-place functions accept cells of any type, because they only move them.
- **Extra space:** A constant number of temporary values is allowed. A copy of the matrix is not.
- **Shape:** The in-place functions raise `ValueError` for a matrix that is not square, and they leave it unchanged.
- **Empty input:** The source does not mention it. Here `[]` is accepted and stays `[]`. A matrix with rows but no cells, such as `[[]]`, raises `ValueError`.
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
