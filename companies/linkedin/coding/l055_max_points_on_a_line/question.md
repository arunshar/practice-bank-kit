# l055: Most points on one straight line

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Difficulty:** untagged | **Mentions:** 1, because it appears once in a list of titles

**Source:** a reported LinkedIn interview (month untagged). Only a title was available. The statement, examples, limits, variants and follow-ups below were all written for this bank. They follow the standard form of the problem, which is LeetCode 149.

## Problem

You are given a list of different points in the plane, and each point is a pair of integers `(x, y)`. Choose one straight line that passes through as many of the points as possible. Return how many of the points lie on that line.

The line may have any direction, including vertical. The points on it do not have to be next to each other, and they may appear anywhere in the list.

Write `max_points_on_line(points)`, which returns the count.

## Examples

The source shows no examples. All of these were written for this bank.

| points | answer | reason |
|---|---|---|
| `[(0, 0), (2, 1), (4, 2), (1, 3)]` | 3 | The first three points satisfy $x = 2y$. |
| `[(1, 5), (1, -2), (3, 0), (1, 9), (4, 4)]` | 3 | Three points lie on the vertical line $x = 1$. |
| `[(0, 3), (1, 2), (2, 1), (3, 0), (0, 0), (1, 1)]` | 4 | The first four points satisfy $x + y = 3$. |
| `[(0, 0), (1, 0), (0, 1), (1, 1)]` | 2 | No three corners of a square share a line. |
| `[(7, -7)]` | 1 | A line can pass through the only point. |
| `[]` | 0 | There are no points to count. |

## Constraints

The source states no limits. This bank uses the following ones.

- Coordinates are integers of any size and may be negative. The answer must be exact.
- The points are all different in the base problem, and they come in no special order.
- The code should handle 1,000 points in about a second.

## Variants

All three variants were added in this bank.

1. **Repeated points:** The same point may appear several times, and every copy counts. Write `max_points_with_repeats(points)`. For example, `[(1, 1), (1, 1), (2, 2), (5, 0)]` gives 3.
2. **Report the points:** Return the points on a best line and not only their number. Write `indices_on_best_line(points)`, which returns 0-based indices in ascending order. For example, `[(5, 0), (0, 0), (1, 1), (2, 2)]` gives `[1, 2, 3]`.
3. **Points arrive one at a time:** Write the class `LineTracker` with the methods `add(point)` and `best()`. After any arrival, `best()` returns the answer for all points so far.

## Follow-ups

All of these were added in this bank.

1. **Decimal slopes:** What could go wrong if you store each slope as a floating-point number?
2. **Faster:** Can the worst-case time of your best solution be improved, or is there a reason to stop?
3. **A very popular line:** Suppose you know that at least one fifth of a huge set of points lies on one line. How would you find that line quickly?
4. **Noisy data:** The points are now measurements, so they lie near a line and not exactly on it. What changes?
5. **Many machines:** How would you spread the work over many workers?
6. **Three dimensions:** What changes for points `(x, y, z)`? What changes if you want the most points on one plane?

## Assumptions

- **Meaning of the title:** Only the title was seen, so the standard form is assumed. The answer is a count and not a line.
- **Few points:** An empty list gives 0, one point gives 1, and two different points give 2.
- **Touching rule:** A point counts only when it lies exactly on the line. The line is infinite in both directions.
- **Zero length:** Two equal points do not define a direction. The base problem, `indices_on_best_line` and `LineTracker` therefore raise `ValueError` for a repeated point. Only `max_points_with_repeats` accepts copies. If all of its points are equal, the answer is the number of copies.
- **Ties:** Several lines may reach the maximum. The count is the same for all of them. `indices_on_best_line` returns the list of indices that comes first in dictionary order.
- **Small index lists:** `indices_on_best_line` returns `[]` for no points and `[0]` for one point.
- **Invalid input:** A point must be a tuple or a list that holds exactly two integers. Anything else raises `ValueError`, and a Boolean or a float counts as invalid.
- **Rejected arrivals:** When `add` raises `ValueError`, the tracker stays unchanged. Before any arrival, `best()` returns 0.
- **Side effects:** The functions do not change the input list.
