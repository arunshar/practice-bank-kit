# p114: Most water that two bars can hold

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Apr 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Apr 2026). The source gives a very short statement, two examples and the limits. The area formula below is my reading, and both source examples agree with it. The answer started from a copy in the microsoft bank (s077).

## Problem

You receive a list `heights` of non-negative integers. Each number is the height of one thin vertical bar. The bars stand on level ground, and neighboring bars are one unit apart.

Choose any two bars. Together with the ground they form a container. The water surface is level, so it can rise only to the top of the shorter bar. Bars that stand between the two chosen bars take up no space and do not matter.

For positions `i < j`, the container holds `(j - i) * min(heights[i], heights[j])` units of water.

The source gives no function name. In this bank you write `max_water(heights)`, which returns the largest amount that any two bars can hold.

## Examples

**From the source** (the reasons are mine):

| `heights` | Answer | Reason |
|---|---|---|
| `[1, 7, 2, 5, 4, 7, 3, 6]` | 36 | Bars 1 and 7 are 6 apart, and the shorter one has height 6. |
| `[2, 2, 2]` | 4 | Bars 0 and 2 are 2 apart, and both have height 2. |

**More examples (mine):**

| `heights` | Answer | Reason |
|---|---|---|
| `[2, 9, 1, 5, 8, 3]` | 24 | Bars 1 and 4 are 3 apart, and the shorter one has height 8. |
| `[4, 7, 2, 6, 3]` | 12 | Bars 0 and 4 hold 4 * 3. Two other pairs also hold 12. |
| `[5, 0, 0, 5]` | 15 | The empty positions in the middle do not matter. |
| `[1, 1]` | 1 | There is only one pair. |
| `[0, 5, 0]` | 0 | Every pair includes a bar of height 0. |

## Constraints

These limits come from the source:

- `2 <= len(heights) <= 1000`
- `0 <= heights[i] <= 1000`

For practice, aim for a method that also handles 100,000 bars. That larger limit is mine.

## Variants

The source shows none. This one is my own practice addition.

- **Return the bars:** Write `max_water_bars(heights)`, which returns the pair of indices `(i, j)` with `i < j` that holds the most water. When several pairs hold the same largest amount, return the pair that is farthest apart.

## Follow-ups

The source shows no follow-ups. These are my own practice questions.

1. What are the time and space costs, and can any correct algorithm do better?
2. How do you prove that your method never misses the best pair?
3. Do two bars of equal height need special care?
4. How does this differ from the problem of rain water trapped between bars?
5. Can you reduce the number of area computations further?

## Assumptions

- **Width:** The width of the container is the distance `j - i`. The bars have no thickness.
- **Too few bars:** The source promises at least two bars. A shorter list has no pair, so both functions raise `ValueError`.
- **Bad heights:** A negative height raises `ValueError`. The functions accept heights above 1000.
- **Zero heights:** A height of 0 is allowed, and any container that uses it holds 0.
- **Neighboring bars:** Two neighboring bars are 1 apart and form a valid container. A bar cannot pair with itself.
- **Ties:** `max_water` returns only the amount, so ties do not matter. `max_water_bars` returns the pair that is farthest apart. If every pair holds 0, that pair is the first and last bar.
- **Tilting:** The container cannot be tilted.
- **Input:** The functions do not change the input list.
