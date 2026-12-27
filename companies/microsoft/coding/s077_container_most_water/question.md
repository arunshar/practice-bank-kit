# s077: Container with most water

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** 62 | **Round:** virtual onsite, one of three technical rounds | **Reported month:** Aug 2026 | **Difficulty:** medium (bank estimate, untagged in the source) | **Mentions:** 1

**Source:** a reported Microsoft interview (Aug 2026). Only the public problem number was available. The report gives no statement, no examples and no limits. The statement below is the standard form of that well-known problem, written in my own words from general knowledge.

**Round context:** each technical round had about 15 minutes of behavioral questions and 30 minutes of coding with complexity analysis. The report lists this problem next to three sum (s078) in the same round, so plan to finish it in about 10 to 15 minutes.

## Problem

You receive a list `heights` of non-negative integers. Picture a vertical line at each position `i` on the x-axis, which runs from the ground up to height `heights[i]`. Neighboring lines are one unit apart.

Choose two different lines. Together with the ground they form a flat container. The water surface is level, so it can rise only to the top of the shorter line. Lines that stand between the two chosen lines take up no space and do not matter.

The area held by lines `i < j` is `(j - i) * min(heights[i], heights[j])`.

Write `max_water(heights)`, which returns the largest area that any two lines can hold.

## Examples

The source shows no examples. All of these are mine.

| `heights` | Answer | Reason |
|---|---|---|
| `[2, 9, 1, 5, 8, 3]` | 24 | Lines 1 and 4 are 3 apart, and the shorter one has height 8. |
| `[4, 7, 2, 6, 3]` | 12 | Lines 0 and 4 hold 4 * 3. Two other pairs also hold 12. |
| `[5, 0, 0, 5]` | 15 | The empty positions in the middle do not matter. |
| `[1, 1]` | 1 | There is only one pair. |
| `[0, 5, 0]` | 0 | Every pair includes a line of height 0. |

## Constraints

The source gives no limits. These are the ones I assume.

- `2 <= len(heights) <= 100_000`
- `0 <= heights[i] <= 10_000`

## Variants

The source shows none. This one is my own practice addition.

- **Return the lines:** write `max_water_lines(heights)`, which returns the pair of indices `(i, j)` with `i < j` that holds the most water. When several pairs hold the same largest area, return the pair that is farthest apart.

## Follow-ups

The report says only that complexity analysis was part of every technical round. The first item reflects that, and the others are my own practice additions.

1. What are the time and space costs, and can any correct algorithm do better?
2. How do you prove that your method never misses the best pair?
3. Do two lines of equal height need special care?
4. How does this differ from the problem of rain water trapped between bars?
5. Can you reduce the number of area computations further?

## Assumptions

- **Statement:** the standard public problem is what the interviewer asked, because the report gives only its number.
- **Too few lines:** a list with fewer than two lines has no pair, so both functions raise `ValueError`.
- **Bad heights:** a negative height raises `ValueError`.
- **Zero heights:** a height of 0 is allowed, and any container that uses it holds 0.
- **Touching lines:** two neighboring lines are 1 apart and form a valid container. A line cannot pair with itself.
- **Ties:** `max_water` returns only the area, so ties do not matter. `max_water_lines` returns the pair that is farthest apart. If every pair holds 0, that pair is the first and last line.
- **Tilting:** the container cannot be tilted.
- **Input:** the functions do not change the input list.
