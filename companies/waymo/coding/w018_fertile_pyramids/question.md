# w018: Count upright and inverted fertile pyramids

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Role:** SWE | **Level:** PhD tag | **Round:** a post about a phone screen that also mixes in onsite coding questions, so the exact round is unknown | **Reported:** Jul 2026 | **Difficulty:** not stated | **Mentions:** 1

**Source:** a reported Waymo interview (Jul 2026). The source page gives a full statement, an input format, limits and one example. The candidate's own text does not describe this problem. It only cites a problem by the number "LeetCode 202", and the page attaches this one, which matches LeetCode 2088. Nobody confirms that link, so treat the match as uncertain.

## Problem

A field is a grid with `m` rows and `n` columns. A cell holds `1` when its soil is fertile and `0` when it is not.

An **upright pyramid** starts from one cell at the top, called the apex. The row that lies `k` steps below the apex contributes `2k + 1` cells, centered on the apex column. So the rows have widths 1, 3, 5 and so on. The number of rows is the height.

An **inverted pyramid** is the same shape flipped top to bottom. Its apex is the lowest cell, and its rows get wider going up.

A pyramid counts only when both of these rules hold:

- Its height is at least 2.
- Every one of its cells lies inside the grid and is fertile.

Write `count_fertile_pyramids(grid)`, which returns the number of upright pyramids plus the number of inverted pyramids.

The source also gives a text format. The first line holds `m n`, and each of the next `m` lines holds one row of `n` values separated by spaces. The output is the answer alone. Write `parse_land(text)`, which returns the grid, and `solve(text)`, which returns the answer as a string.

## Examples

Example 1 comes from the source. I wrote the others.

**Example 1 (source):**

```
2 4
0 1 1 0
1 1 1 1
output = 2
```

Both pyramids are upright and have height 2. Their apexes are the two fertile cells of the top row.

**Example 2 (mine):** One inverted pyramid has its apex on the bottom row.

```
grid = [[1, 1, 1],
        [0, 1, 0]]
output = 1
```

**Example 3 (mine):** A tall pyramid contains smaller ones, and each one counts.

```
grid = [[0, 0, 1, 0, 0],
        [0, 1, 1, 1, 0],
        [1, 1, 1, 1, 1]]
output = 6
```

The top cell is the apex of two upright pyramids, with heights 2 and 3. The three fertile cells of the middle row are the apexes of one upright pyramid each. The center of the bottom row is the apex of one inverted pyramid.

**Example 4 (mine):** The cell under the apex is not fertile.

```
grid = [[0, 1, 0],
        [1, 0, 1]]
output = 0
```

**Example 5 (mine):** A field with two columns has no room for a row of width 3.

```
grid = [[1, 1],
        [1, 1],
        [1, 1]]
output = 0
```

## Constraints

- `1 <= m, n <= 1000`
- Each cell is `0` or `1`.

The source states no time limit. For practice, handle a full 1000 x 1000 grid in a few seconds of Python.

## Variants

The source reports no variants. I added these three for practice, and they are not part of the reported interview.

- **Variant 1 (mine):** Write `count_by_direction(grid)`. It returns the pair `(upright, inverted)`.
- **Variant 2 (mine):** Write `count_with_min_height(grid, min_height)`. It counts only the pyramids whose height is at least `min_height`, where `min_height` is an integer of at least 2.
- **Variant 3 (mine):** Write `count_from_rows(rows)`. The rows arrive one at a time from top to bottom, and you can read them only once. Return the same total as the base problem, and do not store the whole field.

## Follow-ups

The source reports no follow-ups. I added these questions for practice.

1. How would you return the tallest pyramid instead of the count?
2. How would you list every pyramid, and what does that cost?
3. One cell changes between fertile and not fertile. Can you update the count without starting over?
4. How would you use several cores or a GPU?
5. How large can the answer get, and does it fit in a 32-bit integer?

## Assumptions

- **What makes two pyramids different:** A pyramid is identified by its direction, its apex and its height. Pyramids may overlap or contain each other, and each one counts.
- **Single cells:** A single fertile cell has height 1 and does not count in either direction.
- **Touching the border:** A pyramid may touch the edge of the grid. No part of it may lie outside.
- **Bad grid:** A grid with no rows, a row with no cells, rows of different lengths, or a cell that is not the integer 0 or 1 raises `ValueError`. Booleans, floats and strings are rejected too.
- **Bad text:** `parse_land` skips blank lines. It raises `ValueError` when the first line is not two positive whole numbers in ASCII digits, when the number of rows or values is wrong, or when a value is not `0` or `1`.
- **Bad minimum height:** Variant 2 raises `ValueError` when `min_height` is below 2 or is not an integer. A minimum taller than the grid gives 0.
- **Row stream:** Variant 3 checks each row as it arrives. An empty stream raises `ValueError`.
- **Size limits:** The functions do not reject grids above the stated limits.
- **Input safety:** The functions leave the grid unchanged.
