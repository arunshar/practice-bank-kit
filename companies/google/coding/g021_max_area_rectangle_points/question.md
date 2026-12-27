# g021: Maximum-area rectangle from planar points

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level L4 | round onsite coding (once a standalone round, once the second problem after a CPU scheduling question) | reported Sep 2026 | mentions 1

**Source:** a reported Google interview (Sep 2026). The difficulty was hard, with math and hash map tags. It is the classic minimum-area rotated rectangle problem with the goal changed to maximum.

## Problem

You receive a list of points in the plane. Find the largest area of any rectangle whose four corners all come from the list. The rectangle may be rotated, so its sides do not need to be parallel to the x-axis or the y-axis. Return 0 when no four points form a rectangle.

## Examples

The source gave no worked examples. The examples below are constructed for this bank, and the tests check each one.

| Points | Maximum area | Note |
|---|---|---|
| (1,2), (2,1), (1,0), (0,1) | 2.0 | A square tilted 45 degrees. |
| (0,1), (2,1), (1,1), (1,0), (2,0) | 1.0 | One unit square, and the other points are extras. |
| (0,3), (1,2), (3,1), (1,3), (2,1) | 0.0 | No four points form a rectangle. |
| (0,0), (2,0), (2,2), (0,2), (1,-1), (3,1), (-1,1), (1,3) | 8.0 | The axis square has area 4, and the tilted square has area 8. |
| (0,0), (2,1), (1,3), (-1,2) | 5.0 | A tilted rectangle with sides (2,1) and (-1,2). |

## Variants

- **Minimum area:** Return the smallest positive area instead. This is the original form of the problem.
- **Axis-aligned only:** Count only rectangles whose sides are parallel to the axes, and return the largest area.
- **Count:** Return how many distinct rectangles the points form.
- **Return corners:** Return the four corner points of one largest rectangle.
- **Floating-point input:** Coordinates are real numbers, so equality checks need a tolerance.

## Follow-ups

- The interviewer asked the candidate to start from an O(N^3) idea and then improve it. In the second reported onsite the interviewer expected a solution better than cubic.

## Assumptions

- **Coordinates:** Coordinates are integers, so every comparison can be exact. The solution notes cover floating-point input.
- **Duplicates:** Duplicate points may appear, and the code removes them first because a corner needs one point.
- **No rectangle:** The function returns 0.0 when no rectangle exists.
- **Degenerate shapes:** A rectangle must have positive area, so four collinear points do not count.
- **Return type:** The area is returned as a float. A helper also returns twice the area as an exact integer, which matters when the area exceeds $2^{53}$.
- **Size:** N is up to a few thousand, so an O(N^2 log N) algorithm with O(N^2) memory fits.
- **Ties:** Only the area value matters, so any largest rectangle is acceptable for the corners variant.
