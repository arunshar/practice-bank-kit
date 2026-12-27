# w015: Count islands and total coastline

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Role:** SWE | **Level:** not stated | **Round:** early coding screen | **Reported:** Sep 2026 (the interview was in Apr to Jun 2026) | **Difficulty:** not stated | **Mentions:** 1

**Source:** a reported Waymo interview (Sep 2026). The candidate's own account gives only one line, which says that the question was an island variant about boundaries with water. The full statement, limits and sample come from a practice version on the same page, so the real wording may have differed. It combines two known problems, Number of Islands (LeetCode 200) and Island Perimeter (LeetCode 463).

## Problem

You are given a map as `m` strings of length `n`. The character `1` is a land cell and the character `0` is a water cell.

Two land cells belong to the same island when you can walk from one to the other over land, moving up, down, left or right. Two cells that meet only at a corner are not connected by that contact.

Every cell is a unit square with four sides. A side of a land cell is part of the coastline when the cell across it is water, or when the side lies on the outer border of the map. Each such side adds 1 to the coastline length.

Write `count_islands_and_coastline(grid)`. It returns a pair with the number of islands and the total coastline length of all islands together.

Also write `solve_text(text)` for the text format. The first line of the input holds `m` and `n`, and the next `m` lines hold the rows. The output is one line with the island count, one space, and the coastline length.

## Examples

**Example 1 (from the source, with a corrected answer):**

```
Input:
3 4
1100
1001
0011

Output:
2 16
```

The source prints `2 14` and says that the right island has a coastline of 6. That does not follow from its own rule. Each island is an L shape of three cells with a coastline of 8, so the total is 16. The solution file shows the count.

I wrote the examples below.

**Example 2 (mine):** All of the cells are water, so the answer is `0 0`.

```
2 3
000
000
```

**Example 3 (mine):** The two land cells touch only at a corner, so the answer is `2 8`.

```
2 2
10
01
```

**Example 4 (mine):** The land surrounds one water cell. The outer sides give 12 and the inner sides give 4, so the answer is `1 16`.

```
3 3
111
101
111
```

## Constraints

- The source states `1 <= m, n <= 1000`.
- The grid holds at most `10^6` cells.
- The source states no time limit. For practice, finish a full 1000 x 1000 grid in a few seconds of Python, and do not fail on one very long, winding island.

## Variants

The source reports no variants beyond the problem above. I added these three for practice.

- **Variant 1 (mine):** Write `island_coastlines(grid)`. It returns a list with the coastline length of each island. Order the islands by their first land cell, reading the map row by row from the top and left to right.
- **Variant 2 (mine):** Write `sea_coastline(grid)`. It returns the total coastline without lake shores. Everything outside the map is sea. A water cell is sea when it can reach the outside by moving up, down, left or right over water, and all other water is lake. Only sides that face the sea or the outside count.
- **Variant 3 (mine):** Write `count_islands_and_coastline_from_rows(rows)`. The rows arrive one at a time from an iterator that you can read only once. The map may have far too many rows to store, so keep only an amount of data that depends on the width.

## Follow-ups

The source reports no follow-ups. I added these questions for practice.

1. Should the shore of an inland lake count, and what changes if it should not?
2. What changes if corner contact also joins land cells into one island?
3. What is the simplest solution if only the coastline length is needed?
4. Water cells turn into land one at a time. How do you keep both numbers up to date?
5. The map is split into tiles on many machines. How do you combine the results?

## Assumptions

- **Sample answer:** The source's `2 14` is a mistake, and I use `2 16`. The written rule decides.
- **Lakes:** The source does not discuss lakes. Its rule counts any side that faces water, so lake shores count in the base problem. Variant 2 leaves them out.
- **Corner contact:** Corner contact never joins land in any function here. In Variant 2 it does not join water either, so water that meets the sea only at a corner is lake.
- **Island in a lake:** It counts as an island. In Variant 2 its sides that face the lake add 0.
- **Map border:** A land side on the border counts 1. A corner cell of the map has at least two such sides.
- **No land:** The base answer is `(0, 0)`, Variant 1 returns an empty list, and Variant 2 returns 0.
- **Bad grid:** A map with no rows, an empty row, rows of different lengths, a row that is not a string, or any character other than the ASCII `0` and `1` raises `ValueError`. A single string passed in place of the list of rows raises `ValueError` too.
- **Bad text:** The sizes must be positive and use ASCII digits, and the rows must match them. Anything else raises `ValueError`. Extra blank lines and spaces around a line are ignored.
- **Upper limits:** The code does not reject maps above the stated limits.
- **Output:** `solve_text` returns the line without a trailing newline.
