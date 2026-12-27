# p094: Smallest rectangle around the black pixels (LC 302)

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** technical phone screen, round 1 of 2 | **Difficulty:** untagged | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Sep 2026). The report gives only the problem number. The statement below is the standard form of that problem, restated from general knowledge.

## Problem

An image is a grid with `m` rows and `n` columns. Each cell is `"0"` (white) or `"1"` (black). All black cells form one region, where each step goes up, down, left or right.

You get the grid and the row and column of one black cell. Return the area of the smallest upright rectangle that contains every black cell. The solution should read fewer than `m * n` cells when the grid is large.

Write `min_area(image, row, col)`.

## Examples

None of these examples appears in the report. Example 1 belongs to the standard form of the problem. Examples 2 and 3 are mine.

**Example 1:** The rows are `["0010", "0110", "0100"]` and the known cell is `(0, 2)`. The black cells use rows 0 to 2 and columns 1 to 2, so the area is 3 * 2 = 6.

**Example 2:** The rows are `["000", "010", "000"]` and the known cell is `(1, 1)`. The area is 1.

**Example 3:** The rows are `["111", "101", "111"]` and the known cell is `(2, 0)`. The white cell in the middle does not matter, so the area is 9.

## Constraints

The report gives no limits. The standard form, from memory, uses 1 to 100 rows and columns. Aim for a solution that also handles a grid of 2000 by 2000. That goal is mine.

## Variants

The report gives no variant. I added one for practice:

- **Concurrent image (mine):** Write `LiveImage(rows, cols)` with `set_pixel(row, col, black)` and `bounding_box()`. Many threads call both methods. The second method returns `(top, bottom, left, right)` with inclusive edges, or `None` when no cell is black. The black cells need not be connected here.

A second Sep 2026 report describes a task close to this problem number with heavy concurrent reads and writes. The question shown with that report is a tree codec, so it is filed under p022.

## Follow-ups

The report gives no follow-up. These three are mine:

1. What goes wrong if the black cells form two regions?
2. How do you find the box when no black cell is given?
3. The image is stored row by row on a disk. Which part of your solution becomes slow?

## Assumptions

- **Trust:** The function trusts that the region is connected, because a full check would read every cell.
- **Bad input:** An empty grid, a position outside the grid or a known cell that is not black raises `ValueError`. Negative positions count as outside.
- **Rows:** Each row is a string or a list of `"0"` and `"1"`, and all rows have the same length.
- **Live image:** A size below 1 raises `ValueError`, and a position outside the grid raises `IndexError`. Setting a cell to the color it already has changes nothing.
