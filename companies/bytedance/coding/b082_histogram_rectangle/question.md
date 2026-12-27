# b082: Largest rectangle in a histogram

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** new grad | **Round:** phone screen (60-minute slot, second problem after a sliding-window warmup) | **Reported month:** not shown | **Mentions:** 1 | **Difficulty:** hard

This is a reported ByteDance interview (month not shown). Only a one-line summary of the question was available. It asks for the largest rectangular area inside a histogram that is given as an array of bar heights. The source tags the question with stack and complexity analysis, and the same title also appears in its list of coding problems. Every other detail below follows the standard form of this problem (LeetCode 84) or is this bank's choice.

## Problem

A histogram is drawn as a row of bars that stand side by side on a flat ground line, with no gaps between them. You receive an integer array `heights`, where `heights[i]` is the height of bar `i`. Each bar is 1 unit wide, and no height is negative.

Place one rectangle, with sides parallel to the axes, so that it stays entirely inside the bars. It covers some run of neighboring bars, so its height cannot exceed the shortest bar in that run.

Return the largest area that such a rectangle can have.

## Examples

The source shows no example. All of these were written for this bank.

| # | `heights` | Result | Best rectangle |
|---|---|---|---|
| 1 | `[3, 1, 4, 5, 4, 2]` | `12` | height 4 over bars 2 to 4 |
| 2 | `[6, 2, 6, 2, 6]` | `10` | height 2 over all five bars |
| 3 | `[1, 2, 3, 4, 5]` | `9` | height 3 over bars 2 to 4 |
| 4 | `[2, 2, 2]` | `6` | height 2 over all three bars |
| 5 | `[4, 0, 4]` | `4` | height 4 over bar 0, or over bar 2 |
| 6 | `[]` | `0` | there is no bar |

## Constraints

- The source gives no limits.
- For practice, assume `0 <= len(heights) <= 100000` and `0 <= heights[i] <= 10000`. These limits are this bank's choice.
- Heights can repeat, and a height can be zero.

## Variants

The source reports no variant. These three were added for practice.

1. **Report the rectangle:** Return `(area, start, end, height)` for one best rectangle. It covers bars `start` to `end - 1`. For `[3, 1, 4, 5, 4, 2]` the result is `(12, 2, 5, 4)`.
2. **Bars with different widths:** A second array `widths` gives the positive width of each bar. For `heights = [2, 3, 1]` and `widths = [4, 1, 10]` the result is `15`.
3. **Binary matrix:** You receive a matrix of zeros and ones. Return the area of the largest axis-aligned rectangle that contains only ones. For `[[0, 1, 1, 0], [1, 1, 1, 1], [1, 1, 1, 1]]` the result is `8`.

## Follow-ups

The source reports no follow-up, but complexity analysis is one of its tags, so expect the first one. All five were added for practice.

1. Your code has a loop inside a loop. Why is it linear?
2. What happens when neighboring bars have equal heights? Does your pop rule still find the right width?
3. Bars arrive one at a time. How do you answer a query for the best area so far?
4. The array is too large for one machine. How do you split the work?
5. What changes if you need the largest square and not the largest rectangle?

## Assumptions

The source leaves all of these points open.

- **Empty array:** The result is `0`.
- **Zero height:** A bar of height 0 is valid. A rectangle of positive height cannot cross it. An array of zeros gives `0`.
- **Negative height:** Any negative height raises `ValueError`, wherever it appears.
- **Touching bars:** Neighboring bars share an edge with no gap, so a rectangle can span them.
- **Ties:** The base problem returns only the area, so ties do not matter. Variant 1 returns the smallest `start` among the best rectangles, and then the smallest `end`.
- **Zero area in Variant 1:** If the best area is 0, the result is `(0, 0, 0, 0)`, which describes an empty range.
- **Widths in Variant 2:** Each width must be at least 1. A zero or negative width raises `ValueError`, and so does a `widths` array whose length differs from `heights`.
- **Matrix in Variant 3:** Cells are the integers 0 and 1. Any other value raises `ValueError`, and so do rows of different lengths. A matrix with no rows or no columns gives `0`.
- **Value type:** Heights and widths are integers, so floating-point values such as NaN are out of scope.
- **Input safety:** No function changes its input.
- **Slow version:** The tests also call `largest_rectangle_area_brute(heights)`. It returns the same area, and it may take quadratic time.
