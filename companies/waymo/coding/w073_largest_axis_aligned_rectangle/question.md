# w073: Largest axis-aligned rectangle with corners in a point set

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Apr 2026 (last asked 24 Apr 2026) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** hard

**Source:** a reported Waymo interview (Apr 2026). The source gives a short statement, the empty rule and some notes. It shows no examples and no limits. It calls the task a version of LeetCode 939 (Minimum Area Rectangle) that asks for the largest area.

## Problem

You receive a list of points `(x, y)` with integer coordinates. Consider every rectangle with these two properties:

- Its sides are parallel to the x-axis and the y-axis.
- All four of its corners are points in the list.

Return the largest area of such a rectangle. Return 0 when there is none.

Write `max_rectangle_area(points)`.

## Examples

The source shows no examples. All of these are mine.

| Points | Largest area | Reason |
|---|---|---|
| `(0,0) (0,3) (4,0) (4,3)` | `12` | The four points form one rectangle, 4 wide and 3 high. |
| `(0,0) (0,1) (0,2) (1,0) (1,2) (5,0) (5,1)` | `5` | One rectangle has area 2, and the wider one from x = 0 to x = 5 has area 5. |
| `(1,1) (1,5) (1,9) (3,1) (3,9) (6,5) (6,9)` | `20` | The rectangle from x = 1 to x = 6 and y = 5 to y = 9 beats the one with area 16. |
| `(1,1) (1,3) (3,1) (3,2)` | `0` | The corner (3,3) is missing. |
| `(0,1) (1,0) (2,1) (1,2)` | `0` | The only rectangle is tilted. |
| no points | `0` | Nothing can be built. |

## Constraints

The source states no numeric limits. I chose these.

- There are between 0 and 10000 points, and points may repeat. Variant 4 has at most 1000 points.
- Each coordinate is an integer of any size and may be negative.

## Variants

The first variant is the known problem that the source names. The others are my practice additions.

1. **Smallest area:** Write `min_rectangle_area(points)`. It returns the smallest positive area, or 0 when there is no rectangle. The third example gives `16`.
2. **Return the rectangle:** Write `largest_rectangle(points)`. It returns `(x_low, y_low, x_high, y_high)`, or `None` when there is no rectangle. Among equal areas, return the smallest tuple. The third example gives `(1, 5, 6, 9)`.
3. **Smaller worst case:** Write `max_rectangle_area_fast(points)`. It returns the same value as the base function. Its worst-case time must grow more slowly than the square of the number of points.
4. **Tilted rectangles count too:** Write `max_tilted_rectangle_area(points)`. The sides may have any direction. The fifth example gives `2`.

## Follow-ups

The first two come from the notes in the source. The others are mine.

1. What does your method cost, and which properties of the input decide it? Why is that acceptable on practical inputs?
2. Do rectangles with zero width or zero height count?
3. Can you skip some work early without changing the answer?
4. Points arrive one at a time, and you must report the largest area after each one. What do you store?
5. The coordinates are floating-point numbers from a sensor. What changes?

## Assumptions

- **Zero area:** A rectangle needs positive width and positive height. Ask the interviewer, because the source says to confirm this.
- **Repeats:** A repeated point counts once.
- **Other points:** Points inside a rectangle or on its sides do not matter.
- **Input form:** Each point is a tuple or a list of two integers. A point of any other form raises `ValueError`, and a `bool` is not accepted as an integer. The input is not changed.
- **Result:** The area is an exact integer.
