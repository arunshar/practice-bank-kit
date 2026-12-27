# c029: Closest two points in a plane

**Kind:** coding | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** experienced hire with a Master's tag | **Round:** technical phone screen | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Aug 2026). One full report was readable, and one row in a trend guide describes the same interview. The round opened with detailed questions about the candidate's projects, and the coding problem followed. The candidate gave a simple solution first and then had to improve it. The candidate found the project questions harder than the coding, but a commenter rated this problem as extremely hard.

## Problem

You receive `n` points in a plane. Each point has integer coordinates `x` and `y`. Choose two different entries of the list and measure the straight-line distance between them. Find the smallest distance that any such choice can give.

Return the square of that distance, so the answer stays an exact integer:

`(x1 - x2)^2 + (y1 - y2)^2`

Two entries may hold the same coordinates. They still count as two points, so the answer is then 0. Several pairs may share the smallest distance, and this does not matter because you report only the value.

Your solution must run in `O(n log n)` time. A solution that checks every pair is not accepted.

Write these functions:

| Function | Purpose |
|---|---|
| `smallest_squared_distance(points)` | Return the answer for a list of `(x, y)` pairs. |
| `answer_from_text(text)` | Read the text format below and return the answer as text. |
| `closest_pair_indices(points)` | Return which two points are closest (a practice variant). |

**Text format:** The first line holds `n`. Each of the next `n` lines holds one point as `x y`. The output is one integer.

## Examples

The first two examples come from the source.

| Points | Answer | Reason |
|---|---|---|
| `(0, 0), (3, 4), (1, 1), (10, 10)` | 2 | `(0, 0)` and `(1, 1)` are closest. |
| `(1, 2), (1, 2), (5, 6)` | 0 | The first two entries are equal. |

As text, the first example is `"4\n0 0\n3 4\n1 1\n10 10\n"`, and its output is `"2"`.

The next three examples are mine.

| Points | Answer | Reason |
|---|---|---|
| `(-10^9, -10^9), (10^9, 10^9)` | 8 * 10^18 | This is the largest answer that the limits allow. |
| `(5, 0), (5, 9), (5, 4), (5, 20)` | 16 | All points share one `x`, and `(5, 0)` and `(5, 4)` are closest. |
| `(0, 0), (4, 100), (5, 0), (9, 100), (6, 3)` | 10 | `(5, 0)` and `(6, 3)` are closest. |

## Constraints

These limits come from the source.

- `2 <= n <= 200,000`
- `-10^9 <= x, y <= 10^9`
- The required time is `O(n log n)`.

## Variants

The source shows no variants. The second item is my addition for practice.

- **Full program:** The source states the input and output as text, so `answer_from_text` covers that form.
- **Report the pair:** `closest_pair_indices(points)` returns the positions `(i, j)` of two closest points, with `i < j`. The time limit stays the same.

## Follow-ups

The source shows no follow-up questions. These are mine, and an interviewer could ask any of them.

1. Prove that your running time still holds when all points share the same `x` value.
2. What happens to your running time when many points are equal?
3. Which integer type do you need in C++, and how close is the largest value to its limit?
4. Can you beat `O(n log n)`? Say which operations you allow.
5. The points now arrive one at a time, and you must know the answer after each arrival. What do you change?
6. The points now have three coordinates. What still works?
7. The coordinates are now floating-point numbers. What changes?

## Assumptions

1. "Different points" means different positions in the list. Equal coordinates at two positions give 0.
2. Fewer than two points have no answer, so the functions raise `ValueError`.
3. Each point is a pair of integers. A wrong number of coordinates, a float or a boolean raises `ValueError`.
4. The functions accept coordinates outside the stated limits, because Python integers do not overflow.
5. Ties do not affect `smallest_squared_distance`. For `closest_pair_indices`, any pair at the smallest distance is correct, as long as `i < j`.
6. The functions do not change the input list.
7. The text reader accepts any whitespace between numbers. A number is an optional minus sign followed by ASCII digits. A wrong count, a missing number, an extra number or any other token raises `ValueError`.
8. The text answer has no trailing newline.
