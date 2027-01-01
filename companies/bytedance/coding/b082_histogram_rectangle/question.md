# b082: Largest rectangle in a histogram

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** new grad | **Round:** phone screen or onsite coding, 60 minutes (the report had it second in a phone screen, after a sliding-window warmup) | **Reported month:** Jan 2026 | **Mentions:** 1 (a single report) | **Difficulty:** hard

**Source:** a reported ByteDance interview (Jan 2026). The full question page was available. It gives the signature, the width of 1 for each bar, two test inputs and the demands of the interviewer. It gives no limits and no rule for an empty array. Those points follow the standard form of this problem (LeetCode 84) or are this bank's choice.

## Problem

A histogram is drawn as a row of bars that stand side by side on a flat ground line, with no gaps between them. You receive an integer array `heights`, where `heights[i]` is the height of bar `i`. Each bar is 1 unit wide, and no height is negative.

Place one rectangle, with sides parallel to the axes, so that it stays entirely inside the bars. It covers some run of neighboring bars, so its height cannot exceed the shortest bar in that run.

Return the largest area that such a rectangle can have. Write `largest_rectangle_area(heights) -> int`. The source calls it `largestRectangleArea(heights)`. It shows a Python signature and also mentions a C++ vector, so the round may use either language.

The interviewer also expects two things in speech:

- an analysis of the running time of your solution
- a reason for the data structure that you chose

The source says that interviewers reward a brute force first and an improvement after it.

## Examples

Examples 7 and 8 use inputs from the source. The source states the result 3 for example 7. It gives example 8 only as a case to trace by hand, so this bank computed the result 10. The other examples were written for this bank.

| # | `heights` | Result | Best rectangle |
|---|---|---|---|
| 1 | `[3, 1, 4, 5, 4, 2]` | `12` | height 4 over bars 2 to 4 |
| 2 | `[6, 2, 6, 2, 6]` | `10` | height 2 over all five bars |
| 3 | `[1, 2, 3, 4, 5]` | `9` | height 3 over bars 2 to 4 |
| 4 | `[2, 2, 2]` | `6` | height 2 over all three bars |
| 5 | `[4, 0, 4]` | `4` | height 4 over bar 0, or over bar 2 |
| 6 | `[]` | `0` | there is no bar |
| 7 | `[2, 1, 2]` (source) | `3` | height 1 over all three bars |
| 8 | `[2, 1, 5, 6, 2, 3]` (source) | `10` | height 5 over bars 2 and 3 |

## Constraints

- The source gives no limits.
- For practice, assume `0 <= len(heights) <= 100000` and `0 <= heights[i] <= 10000`. These limits are this bank's choice.
- Heights can repeat, and a height can be zero.

## Variants

The third one is a follow-up that the source tells you to prepare. The first two were added for practice.

1. **Report the rectangle:** Return `(area, start, end, height)` for one best rectangle. It covers bars `start` to `end - 1`. For `[3, 1, 4, 5, 4, 2]` the result is `(12, 2, 5, 4)`.
2. **Bars with different widths:** A second array `widths` gives the positive width of each bar. For `heights = [2, 3, 1]` and `widths = [4, 1, 10]` the result is `15`.
3. **Binary matrix (follow-up named by the source):** You receive a matrix of zeros and ones. Return the area of the largest axis-aligned rectangle that contains only ones. For `[[0, 1, 1, 0], [1, 1, 1, 1], [1, 1, 1, 1]]` the result is `8`.

## Follow-ups

The interviewer in the report expects the points in questions 1 and 6. Variant 3 is the follow-up that the source names. Questions 2 to 5 were added for practice.

1. **Reported demand:** What is the running time of your solution? If your code has a loop inside a loop, why is the total still that small?
2. What happens when neighboring bars have equal heights? Does your method still find the right width?
3. Bars arrive one at a time. How do you answer a query for the best area so far?
4. The array is too large for one machine. How do you split the work?
5. What changes if you need the largest square and not the largest rectangle?
6. **Reported demand:** Why did you choose this data structure, and what else could do the job?

## Assumptions

The source states the width of 1 and the integer result. It leaves all of these points open.

- **Empty array:** The result is `0`.
- **Zero height:** A bar of height 0 is valid. A rectangle of positive height cannot cross it. An array of zeros gives `0`.
- **Negative height:** Any negative height raises `ValueError`, wherever it appears.
- **Touching bars:** Neighboring bars share an edge with no gap, so a rectangle can span them.
- **Ties:** The base problem returns only the area, so ties do not matter. Variant 1 returns the smallest `start` among the best rectangles, and then the smallest `end`.
- **Zero area in Variant 1:** If the best area is 0, the result is `(0, 0, 0, 0)`, which describes an empty range.
- **Widths in Variant 2:** Each width must be at least 1. A zero or negative width raises `ValueError`, and so does a `widths` array whose length differs from `heights`.
- **Matrix in Variant 3:** Cells are the integers 0 and 1. Any other value raises `ValueError`, including `True`, `1.0` and the string `"1"`, and so do rows of different lengths. A matrix with no rows or no columns gives `0`.
- **Value type:** Heights and widths are integers, so floating-point values such as NaN are out of scope.
- **Input safety:** No function changes its input.
- **Slow version:** The tests also call `largest_rectangle_area_brute(heights)`. It returns the same area, and it may take quadratic time. Write it first, as the source advises.
