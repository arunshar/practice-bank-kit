# m025: Shortest route through a binary matrix, with the route printed

**Kind:** coding | **Topic:** shortest paths and grid search | **Difficulty:** medium | **Roles:** SWE | **Level:** E4 | **Round:** phone screen (45 minutes) | **Reported:** Aug 2026, Sep 2026 | **Mentions:** 2

**Source:** a reported Meta interview (Aug and Sep 2026). Only a short written summary was available. It names the public problem LeetCode 1091 as the starting point and shows no examples, so the function names, the print format and the examples below are mine.

## Problem

You get a matrix of 0s and 1s. A 0 is an open cell and a 1 is a blocked cell. You start in the top-left cell and want to reach the bottom-right cell through open cells only. A move goes to any of the eight cells that touch the current one, corners included.

The round has three steps:

1. **Explain:** Describe both breadth-first search and depth-first search on this matrix. The interviewer then picks the one that you implement.
2. **Length:** Write `shortest_path_length(grid, directions=8, count="cells")`. It returns the number of cells on a shortest route, with both ends counted, or -1 when no route exists.
3. **Route:** Write `shortest_route(grid, directions=8)`. It returns the cells of one shortest route in order, as (row, column) pairs counted from 0, or `None` when no route exists. Then write `format_route(route)`, which returns the text to print, such as `(0,0) -> (1,1)`. For `None` it returns `no route`.

The two optional parameters belong to the variants below, so you can ignore them at first.

## Examples

The source gives no examples. All of these are mine, and they use eight directions.

| Grid | Length | One shortest route |
| --- | --- | --- |
| `[[0]]` | 1 | `(0,0)` |
| `[[0,1],[1,0]]` | 2 | `(0,0) -> (1,1)` |
| `[[0,0,0],[1,1,0],[0,0,0]]` | 4 | `(0,0) -> (0,1) -> (1,2) -> (2,2)` |
| `[[0,0,0,0],[1,1,1,0],[0,0,0,0],[0,1,1,1],[0,0,0,0]]` | 10 | `(0,0) -> (0,1) -> (0,2) -> (1,3) -> (2,2) -> (2,1) -> (3,0) -> (4,1) -> (4,2) -> (4,3)` |
| `[[0,1,0],[1,1,0],[0,0,0]]` | -1 | `no route` |
| `[[0,0],[0,1]]` | -1 | `no route` |
| `[[1]]` | -1 | `no route` |
| `[]` | -1 | `no route` |

## Constraints

- No report states a size limit. The public version of the problem uses a square matrix with up to 100 rows, so ask for the real limit.
- The matrix may be rectangular here.
- The caller's matrix must stay unchanged.
- In an E4 screen this can be the second of two medium problems in 45 minutes, after a warm-up on string parsing. Plan for about 20 minutes.

## Variants

1. **Four directions:** Only up, down, left and right are allowed. Pass `directions=4`. The source says to confirm this rule.
2. **Count moves:** The length is the number of moves, which is one less than the number of cells. Pass `count="moves"`. The source says to confirm this rule too.
3. **Depth-first choice:** The interviewer picks depth-first search and asks for any route. Write `any_route(grid, directions=8)`, which returns some route without a repeated cell, or `None`. The route does not have to be shortest.
4. **Tight memory (the size limit is mine):** Write `shortest_route_low_memory(grid, directions=8)`. It has the same contract as `shortest_route`. On an open matrix of 300 by 300, its extra memory must stay under 2 MB as measured by Python's `tracemalloc`.

## Follow-ups

The source names the first two. The rest are my own guesses at natural next questions.

1. Print the route, but do not keep a whole path in every queue entry. How do you rebuild it with less memory?
2. Why does one of the two searches guarantee a shortest route while the other does not?
3. How much memory does the version with a path in every entry use, compared with yours?
4. Can you go below one byte of bookkeeping per cell?
5. What changes if entering a cell has a cost?
6. The matrix is very large and the two ends are known. How do you explore fewer cells?
7. What changes if a diagonal move may not squeeze between two blocked cells?

## Assumptions

1. **Directions:** The default is eight, as in the public problem. Only the values 4 and 8 are legal, and any other value raises `ValueError`.
2. **Length:** The default counts cells, so a single open cell gives 1. With `count="moves"` it gives 0. A missing route gives -1 in both modes. Any other mode raises `ValueError`.
3. **Diagonal squeeze:** A diagonal move is legal even when both cells beside it are blocked, so `[[0,1],[1,0]]` has a route.
4. **Blocked ends:** If the first or the last cell is blocked, there is no route.
5. **Empty matrix:** `[]` and rows of length zero have no start cell, so the answer is -1 or `None`.
6. **Bad input:** Rows of different lengths and any entry that is not equal to 0 or 1 raise `ValueError`, even when an end is blocked. The strings `"0"` and `"1"` are bad entries. `True` and `False` equal 1 and 0 in Python, so they are accepted.
7. **Ties:** Any shortest route is correct.
8. **Print format:** Cells look like `(row,column)` without spaces and are joined by ` -> `. An empty route or a negative coordinate raises `ValueError`. The formatter does not check that the cells touch.
9. **Shortest or any:** The title in the source says shortest, while its one-line summary only says to find a path. I require a shortest route everywhere except in `any_route`.
