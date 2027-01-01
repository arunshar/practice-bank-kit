# p145: Rain water held between bars of different heights

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** hard | **Reported frequency:** single report | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement, two examples and constraints. It shows no variant and no follow-up.

## Problem

A row of `n` bars stands side by side, and every bar is 1 wide. The list `heights` holds the height of each bar, and no height is negative. Rain falls until no more water can stay. Water runs off freely at both ends of the row.

Return the total amount of water that stays between the bars. One unit is a square of 1 by 1.

For practice, write `trapped_water(heights) -> int`.

## Examples

Examples 1 and 2 come from the source. The others are mine.

**Example 1:** `heights = [0,1,0,2,1,0,1,3,2,1,2,1]` gives `6`. The source also lists the water above each bar: `0, 0, 1, 0, 1, 2, 1, 0, 0, 1, 0, 0`.

**Example 2:** `heights = [4,2,0,3,2,5]` gives `9`.

**Example 3:** `heights = [3,0,2]` gives `2`. The lower end bar sets the water level.

**Example 4:** `heights = [1,2,3]` gives `0`. Nothing on the right holds the water back.

**Example 5:** `heights = [2,0,2,0,2]` gives `4`.

## Constraints

These limits come from the source.

- `n` is the length of `heights`, and `1 <= n <= 20,000`.
- `0 <= heights[i] <= 100,000`.

## Variants

The source shows no variant. All four are my own practice additions.

1. **Water above each bar:** Return a list with the amount of water above every bar. Write `water_by_column(heights)`. Example 1 shows such a list.
2. **Totals while the row grows:** The bars arrive one at a time, from left to right. After each new bar, report the total for the row as it stands. Write `totals_after_each_bar(heights)`, which returns one total per bar. For `[3,0,2,5]` the answer is `[0,0,2,4]`.
3. **Bars of different widths:** Bar `i` has the width `widths[i]`, which is a positive integer. Write `trapped_water_with_widths(heights, widths)`. For heights `[2,0,1]` and widths `[1,3,1]` the answer is `3`.
4. **Rain on a grid:** The input is now a rectangle of cells, and each cell has a height. Water moves between cells that share a side, and it runs off at the outer edge. Write `trapped_water_grid(grid)`. For `[[5,5,5],[5,1,5],[5,5,3]]` the answer is `4`, because the center cell touches no cell lower than 5.

## Follow-ups

The source shows no follow-up. These are my own practice questions.

1. Can you solve the base problem with a constant amount of extra memory? Why is that method correct?
2. The bars arrive as a stream that you can read only once. How much memory do you need?
3. Could the total overflow a 32-bit signed integer in Java or C++?
4. The row is split across many machines. How do you compute the total?
5. Some heights are negative, such as a hole in the ground. What changes?

## Assumptions

- **Empty row:** The source starts at one bar. My functions also accept an empty list, and the total is then 0.
- **Equal heights:** Two bars of equal height hold water between them up to that height. A flat row holds nothing.
- **Bad input:** A negative height raises `ValueError`. So do lists of different lengths, a width below 1 and a grid whose rows differ in length. The code does not check the upper limits.
- **Grid corners:** Water does not leak through a corner where two cells touch only at a point.
- **Empty grid:** A grid with no rows, or with rows of length 0, holds 0.
- **Input stays the same:** The functions do not change their arguments.
