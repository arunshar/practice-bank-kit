# b074: Longest zigzag path in a grid

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE (TikTok Ads team), level untagged, round phone screen (60 minutes), reported month Jun 2026, difficulty medium, mentions 1.

**Source:** a reported ByteDance interview (Jun 2026). This is a single report. The full question page gives the grid, the four directions, the strict alternation, the free choice of the first direction, the rule for equal neighbours and the length in cells. It gives no example, no size limit, no revisit rule, no variant and no follow-up.

**Pacing:** The report says that the resume talk at the start of this screen is long. One candidate ran out of time while debugging a loop, although the approach was right. Aim to have working code in under 20 minutes.

## Problem

You are given a grid of integers with $m$ rows and $n$ columns. A path starts at any cell and moves one step up, down, left or right at a time. It visits each cell at most once.

Compare each cell on the path with the cell before it. The value must go up on one step, down on the next step, up again on the step after that, and so on. The first step may go up or down.

Write `longest_zigzag(grid)`, which returns the number of cells on the longest such path.

## Examples

The source gives no example. All of these are our own, and the tests check each one.

| Grid | Answer | One longest path |
|---|---|---|
| `[[1, 3, 2], [4, 2, 5], [3, 6, 1]]` | 9 | `1, 3, 2, 5, 1, 6, 2, 4, 3` covers every cell. |
| `[[1, 2, 3], [6, 5, 4], [7, 8, 9]]` | 6 | `7, 8, 5, 6, 1, 2` starts at the bottom left. |
| `[[1, 2], [4, 3]]` | 4 | `3, 4, 1, 2` starts at the bottom right. |
| `[[0, 2], [1, 1]]` | 4 | `1, 0, 2, 1` starts at the bottom left. |
| `[[1, 5, 2], [1, 1, 6], [1, 1, 3]]` | 5 | `1, 5, 2, 6, 3` follows the top row and the right column. |
| `[[1, 2, 3]]` | 2 | `1, 2` is as long as possible, because the values rise twice in a row. |
| `[[2, 2], [2, 2]]` | 1 | Equal neighbours cannot be joined. |
| `[]` | 0 | The grid has no cells. |

## Constraints

- The source gives no size limits. Ask for them first, because they decide the method.
- Moves go up, down, left and right only.
- Our exact solution is meant for small grids. Most random 8 by 8 grids take well under a second, but the slowest of twenty in our timing run took 15.7 seconds.

## Variants

The source lists no variant. These five are our own, and they cover the readings that an interviewer may have in mind.

1. **Right and down only:** The path may move only right or down. Return its greatest length with `longest_zigzag_right_down(grid)`.
   - Example: the first grid in the table gives 5.
2. **Revisits allowed:** A path may use a cell more than once. Return the greatest length with `longest_zigzag_with_revisits(grid)`, or `None` when there is no limit.
   - Example: `[[1, 2]]` gives `None`, and `[[2, 2], [2, 2]]` gives 1.
3. **Fixed start:** The path must begin at a given cell. The function is `longest_zigzag_from(grid, start)`.
   - Example: in the second grid of the table, the start `(0, 0)` gives 5 and the start `(2, 0)` gives 6.
4. **Return the path:** Return the cells of one longest path with `longest_zigzag_path(grid)`.
5. **Walls:** Some cells are blocked. This variant is for discussion and has no code.

## Follow-ups

The source lists no follow-up. Questions 1 to 6 are our own. Questions 7 and 8 come from the preparation advice on the source.

1. Can you cache the result for each pair (cell, last direction)?
2. Which extra rule would make that cache correct?
3. Is there a polynomial algorithm for the base problem?
4. How is this different from the longest increasing path in a grid?
5. What changes if equal neighbours are allowed, or if the length counts moves?
6. What would you deliver for a grid with 1000 rows and 1000 columns?
7. Coding time is short, at under 20 minutes. What do you write first?
8. Trace `[[1, 2, 3], [6, 5, 4], [7, 8, 9]]` by hand. What is the longest path when the first step rises, and when it falls?

## Assumptions

- **Revisits:** The source does not say whether a cell can be used twice. This is an assumption and not a confirmed rule. The base problem uses each cell at most once, because with revisits two unequal neighbours can alternate forever.
- **Suggested method:** The report also describes a method, and the source suggests another. Read about both in `solution.md` after your attempt.
- **Length:** The source asks for the number of cells. The number of moves is one less.
- **Tie rule:** The source says that equal neighbours break the path. Two equal values are therefore never consecutive on a path.
- **Short paths:** One cell alone is a valid path of length 1. Two unequal neighbours form a valid path of length 2.
- **First direction:** The first step may rise or fall.
- **Touching rule:** Cells that share only a corner are not neighbours, and opposite edges of the grid do not connect.
- **Grid form:** All rows have the same length, and a ragged grid raises `ValueError`. A grid with no cells gives 0 and an empty path.
- **Values:** Cells are Python integers of any size and sign. Any other value raises `ValueError`, including `True`, `1.0`, `None` and digit strings.
- **Start cell:** Indices count from 0. A negative or too large index raises `ValueError`.
- **Several best paths:** Any longest path is accepted.
