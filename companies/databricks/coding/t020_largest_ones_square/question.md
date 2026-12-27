# t020: Largest square and rectangle of ones

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** untagged | **Round:** not shown | **Reported month:** not shown | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Databricks interview (month not shown). Only a one-sentence summary was available. It asks for the area of the largest all-ones square in a binary matrix, and then for the extension to the largest all-ones rectangle. Every other detail below follows the standard form of the two problems (LeetCode 221 and LeetCode 85) or is this bank's choice. The answer is adapted from the amazon bank (a135).

## Problem

You get a binary matrix `grid` with `m` rows and `n` columns. Each cell is a 0 or a 1.

**Part 1:** A square is a block of neighboring cells with equal height and width, and its sides are parallel to the grid. Find the largest square whose cells are all 1. Write `maximal_square(grid)`, which returns the area of that square.

**Part 2:** Now drop the rule that height equals width. Find the largest rectangle whose cells are all 1. Write `maximal_rectangle(grid)`, which returns the area of that rectangle.

The area is the number of cells in the shape. Both functions return 0 when the grid holds no 1.

## Examples

The source shows no examples. All of these are mine or come from the standard form of the problem. Each row of a grid is written as a string.

| `grid` | Square | Rectangle | Reason |
|---|---|---|---|
| `["10100", "10111", "11111", "10010"]` | `4` | `6` | Rows 1 and 2 hold a 2 by 2 square and a 2 by 3 rectangle. |
| `["01", "10"]` | `1` | `1` | The two ones touch only at a corner. |
| `["0"]` | `0` | `0` | There is no 1. |
| `["111", "111", "111"]` | `9` | `9` | The whole grid is both shapes. |
| `["11111"]` | `1` | `5` | One row can hold only a 1 by 1 square, but the whole row is a rectangle. |
| `["111", "101", "111"]` | `1` | `3` | The 0 in the middle lies in every 2 by 2 square. |
| `["110", "110", "110", "001"]` | `4` | `6` | The rectangle is 3 rows high and 2 columns wide. |

The integer form `[[0, 1], [1, 0]]` means the same grid as `["01", "10"]`.

## Constraints

The source states no limits. I chose these.

- `m` and `n` are between 0 and 300.
- Every row has the same length.
- Every cell is the integer 0 or 1, or the character `"0"` or `"1"`.

## Variants

The source lists no variant beyond Part 2. These five are mine, for practice.

1. **Where the square is:** Return `(top, left, side)` for the largest square, or `None` when there is no 1. Among equal squares, choose the smallest `top`, then the smallest `left`. Write `locate_maximal_square(grid)`. The first example gives `(1, 2, 2)`.
2. **How many squares:** Count every all-ones square of every size. Squares may overlap. Write `count_squares(grid)`. The first example gives `15`.
3. **Some zeros allowed:** Return the area of the largest square that holds at most `max_zeros` cells equal to 0. Write `maximal_square_with_zeros(grid, max_zeros)`. The first example gives `4` with `max_zeros = 1` and `9` with `max_zeros = 2`.
4. **Where the rectangle is:** Return `(top, left, height, width)` for the largest rectangle, or `None` when there is no 1. Among equal areas, choose the smallest `top`, then the smallest `left`, then the smallest `height`. Write `locate_maximal_rectangle(grid)`. The first example gives `(1, 2, 2, 3)`.
5. **Rows arrive one at a time:** The rows come from an iterator that you can read only once, and there may be too many to store. Return the same area as Part 1. Write `maximal_square_stream(rows)`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. Can you prove that your method for the square is correct?
2. The grid is very wide and short, or very tall and narrow. How little extra memory can you use?
3. The grid is fixed, and many queries each ask for the largest square inside a given sub-rectangle. What do you precompute?
4. How would you use several cores?
5. How would you test this without a known answer key?
6. Can you reuse your method for the square, unchanged, to solve the rectangle? Why or why not?
7. What is the running time of your rectangle code, and why?

## Assumptions

- **Statement:** The interview used the standard form, because only a one-sentence summary was available.
- **Cell type:** The summary does not say whether cells are integers or characters, so both forms work. Any other value raises `ValueError`, and that includes booleans, floats and non-ASCII digits.
- **Row type:** A row can be a string, a list of integers or a list of single characters.
- **Size limits:** The code does not enforce the upper limit of 300, because it works for larger grids too.
- **Empty input:** A grid with no rows, or with rows of length zero, has area 0 for both shapes. Its locations are `None` and its square count is 0.
- **Uneven rows:** Rows of different lengths raise `ValueError`.
- **Orientation:** Tilted shapes do not count.
- **Square as a rectangle:** A square is also a rectangle, so Part 2 may return the area of a square.
- **Touching:** Cells that meet only at a corner do not form a larger square or rectangle by themselves.
- **Ties:** Parts 1 and 2 return only an area, so ties do not matter. The square location takes the smallest `top`, then the smallest `left`. The rectangle location uses the same order and then takes the smallest `height`.
- **Allowed zeros:** `max_zeros` must be an integer of at least 0. Negative numbers, booleans and other types raise `ValueError`. The limit is inclusive.
- **Zeros in the area:** In variant 3, the area counts the zero cells inside the square too.
- **Input safety:** No function changes the grid.
