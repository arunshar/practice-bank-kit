# g123: Rotate a matrix of any shape by 90 degrees

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level new grad for the rectangle follow-up, otherwise not stated | round onsite coding (40 minutes) | reported Mar 2026 (the page gives no last-asked date) | mentions 1 | difficulty medium

**Source note:** This is a reported Google interview (Mar 2026). The page labels the frequency as a single report. It describes the task as LC 48 extended to rectangles. The square case starts from the answer in the apple bank (p054).

## Problem

You are given a matrix with $m$ rows and $n$ columns, where $m$ and $n$ may differ. Turn it 90 degrees clockwise. The result has $n$ rows and $m$ columns.

Write these two functions.

1. `rotated_clockwise(matrix)` works for any shape. It returns the result as a new matrix and leaves the input alone.
2. `rotate_square_in_place(matrix)` handles the case $m = n$. It changes the given matrix, returns nothing, and may use only a constant amount of extra memory.

## Examples

Example 1 comes from the source. The others are mine.

**Example 1:** `[[1,2,3],[4,5,6]]` has 2 rows and 3 columns. The result is `[[4,1],[5,2],[6,3]]`, with 3 rows and 2 columns.

**Example 2:** A square matrix is changed in place.

```text
before:  1 2 3      after:  7 4 1
         4 5 6              8 5 2
         7 8 9              9 6 3
```

**Example 3:** The single row `[[1,2,3]]` becomes the single column `[[1],[2],[3]]`.

## Constraints

- The source states no limits. For practice, assume up to 1,000 rows and 1,000 columns.
- The cells can hold any values, and values can repeat.

## Variants

The first variant is the source's harder version of the task. It was the follow-up for a new grad candidate.

1. **A rectangle without a second matrix:** The matrix is now one flat list, stored row by row. Write `rotate_flat_in_place(cells, rows, cols)`. Afterwards the same list must hold the turned matrix, row by row, with `cols` rows and `rows` columns. Use only a constant amount of extra memory. Then write `rotate_flat_fast(cells, rows, cols)`, which must be faster and may use up to one extra byte per cell.
   - Example: `[1,2,3,4,5,6]` with 2 rows and 3 columns becomes `[4,1,5,2,6,3]`.

## Follow-ups

Follow-ups 1 to 4 come from the source. Follow-up 5 is mine.

1. Explain in about 60 seconds why the in-place rectangle is harder than the in-place square, and which trade-offs you would accept.
2. Turn the matrix by any multiple of 90 degrees. Write `rotated_quarter_turns(matrix, turns)`, where a negative number turns the other way.
3. Mirror the matrix across an axis. Write `reflected(matrix, axis)`. The names of the axes are in Assumptions.
4. Turn only one square part inside a bigger matrix. All other cells keep their values. Write `rotate_window_in_place(matrix, top, left, size)`.
   - Example: the window at row 1 and column 2 with size 2 changes `[[1,2,3,4],[5,6,7,8],[9,10,11,12]]` into `[[1,2,3,4],[5,6,11,7],[9,10,12,8]]`.
5. The matrix is so large that a simple loop runs slowly or does not fit in memory. What do you change?

## Assumptions

- **Empty input:** `[]` is accepted and stays `[]`. A matrix with rows but no cells, such as `[[]]`, raises `ValueError`.
- **Uneven rows:** Rows of different lengths raise `ValueError`.
- **Not square:** `rotate_square_in_place` raises `ValueError` for a rectangle and leaves it unchanged.
- **Row objects:** The in-place functions write into the existing row lists. No two rows may be the same list object, and the code does not check this.
- **Flat list:** `rows` and `cols` must be positive integers whose product is the length of the list. Anything else raises `ValueError`.
- **Turns:** `turns` must be an integer. Zero turns returns a copy.
- **Axis names:** `"vertical"` is a vertical mirror line, so left and right swap. `"horizontal"` is a horizontal line, so top and bottom swap. `"main diagonal"` swaps rows with columns. `"anti-diagonal"` mirrors across the line from the top right to the bottom left. Any other name raises `ValueError`.
- **Window:** The source gives no shape for the window. I assume a square, because a turned rectangle would not fit its old place. A window that does not fit in the matrix raises `ValueError`, and nothing changes.
- **Limits:** The code does not enforce the practice limits on the size.
