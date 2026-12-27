# u060: Largest square of ones

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** untagged (the report gives a Master's degree, not a level) | **Round:** onsite coding 1, as a change to an earlier problem | **Reported month:** May 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Uber interview (May 2026). The candidate wrote only one sentence about this question: the first problem repeated the candidate's phone interview question, and the interviewer then changed it to ask for the area of the largest square. The source page then attached the full standard problem below, with limits and examples. It is equivalent to LeetCode 221. The exact rule used in the room is not known, and Variant 1 covers the other likely reading.

## Problem

You get a grid with `m` rows and `n` columns. Each cell holds the character `"0"` or the character `"1"`.

A square is a block of neighboring cells with equal height and width, and its sides are parallel to the grid. Find the largest square whose cells are all `"1"`.

Write `maximal_square(grid)`, which returns the area of that square. The area is the number of cells in it. Return 0 when the grid holds no `"1"`.

The source page reads the grid from text. The first line holds `m` and `n`, and each of the next `m` lines holds `n` characters. The output is one integer. Write `maximal_square_text(text)`, which takes that whole text and returns the integer.

## Examples

The first two examples come from the source page. The others are mine. Each row of a grid is written as a string.

| `grid` | Result | Reason |
|---|---|---|
| `["10100", "10111", "11111", "10010"]` | `4` | A 2 by 2 square fits in rows 1 and 2, but no 3 by 3 square does. |
| `["00", "00"]` | `0` | There is no `"1"`. |
| `["01", "10"]` | `1` | The two `"1"` cells touch only at a corner. |
| `["111", "111", "111"]` | `9` | The whole grid is the square. |
| `["11111"]` | `1` | One row can hold only a 1 by 1 square. |
| `["111", "101", "111"]` | `1` | The center `"0"` lies in every 2 by 2 square. |

As text, the first example is `"4 5\n10100\n10111\n11111\n10010"`, and the second is `"2 2\n00\n00"`.

## Constraints

- `1 <= m, n <= 300`
- Every cell is the character `"0"` or `"1"`.

## Variants

The source page lists no variants. All six are mine, for practice.

1. **Bounded spread:** The grid now holds integers, and you also get an integer `limit`. A square is valid when its largest value minus its smallest value is at most `limit`. Return the area of the largest valid square. Write `largest_bounded_square(values, limit)`. For `[[1, 2, 9], [2, 3, 8], [7, 3, 2]]`, the result is `1` with `limit = 1`, `4` with `limit = 2`, and `9` with `limit = 8`. This is question u007 moved from an array to a grid. The candidate's nickname for the earlier problem seems to point to u007, so the interviewer may have asked this form. That link is my reading and is not confirmed.
2. **Where it is:** Return `(top, left, side)` for the largest square of ones, or `None` when there is no `"1"`. Among equal squares, choose the smallest `top`, then the smallest `left`. Write `locate_maximal_square(grid)`. The first example gives `(1, 2, 2)`.
3. **How many squares:** Count every all-`"1"` square of every size. Squares may overlap. Write `count_squares(grid)`. The first example gives `15`.
4. **Some zeros allowed:** Return the area of the largest square that holds at most `max_zeros` cells equal to `"0"`. Write `maximal_square_with_zeros(grid, max_zeros)`. The first example gives `4` with `max_zeros = 1` and `9` with `max_zeros = 2`.
5. **Largest rectangle:** Drop the rule that height equals width. Return the area of the largest all-`"1"` rectangle. Write `maximal_rectangle(grid)`. The first example gives `6`.
6. **Rows arrive one at a time:** The rows come from an iterator that you can read only once, and there may be too many to store. Return the same area as the base problem. Write `maximal_square_stream(rows)`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. Can you prove that your method is correct?
2. The grid is very wide and short, or very tall and narrow. How little extra memory can you use?
3. The grid is fixed, and many queries each ask for the largest square inside a given sub-rectangle. What do you precompute?
4. How would you use several cores?
5. How would you test this without a known answer key?
6. The rule changes from "all ones" to "values within a limit". Which part of your method still works, and which part does not?

## Assumptions

- **Statement:** The base problem is the standard form that the source page chose. The candidate's own sentence does not confirm the all-ones rule.
- **Cell type:** Cells are characters. The integers `0` and `1` raise `ValueError` in the base problem, and so does any other value.
- **Row type:** A row can be a string or a list of single characters.
- **Size limits:** The code does not enforce the upper limit of 300, because it works for larger grids too.
- **Empty input:** The limits exclude an empty grid. The grid functions still accept one and give area 0, location `None` and count 0.
- **Uneven rows:** Rows of different lengths raise `ValueError`.
- **Text format:** Extra spaces and blank lines are ignored. The two sizes are positive and use the digits 0 to 9 only. A missing size, a wrong number of rows or a wrong row length raises `ValueError`.
- **Orientation:** Tilted squares do not count.
- **Touching:** Cells that meet only at a corner do not form a square by themselves.
- **Ties:** The base problem returns only an area, so ties do not matter. The location variant takes the smallest `top`, then the smallest `left`.
- **Spread limit:** `limit` is an integer of at least 0, and a spread equal to `limit` is valid. Cell values are integers of any sign. Booleans and other types raise `ValueError`.
- **One cell:** A single cell has spread 0, so any nonempty integer grid has an answer of at least 1 in Variant 1.
- **Allowed zeros:** `max_zeros` must be an integer of at least 0. Negative numbers, booleans and other types raise `ValueError`. The limit is inclusive.
- **Zeros in the area:** In Variant 4, the area counts the zero cells inside the square too.
- **Input safety:** No function changes the grid.
