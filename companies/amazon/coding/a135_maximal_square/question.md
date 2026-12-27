# a135: Maximal Square

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** no month given | **Mentions:** 1 (a default count) | **Difficulty:** not stated

**Source:** a reported Amazon interview (no month given). Only the title was available. The statement below is the standard form of the problem with that title, written in my own words. The same problem is LeetCode 221.

## Problem

You get a grid with `m` rows and `n` columns. Each cell holds the character `"0"` or the character `"1"`.

A square is a block of cells that touch each other, with equal height and width, and with sides parallel to the grid. Find the largest square whose cells are all `"1"`.

Write `maximal_square(grid)`, which returns the area of that square. The area is the number of cells in it. Return 0 when the grid holds no `"1"`.

## Examples

The source shows no examples. All of these are mine or come from the standard form of the problem. Each row of a grid is written as a string.

| `grid` | Result | Reason |
|---|---|---|
| `["10100", "10111", "11111", "10010"]` | `4` | A 2 by 2 square fits in rows 1 and 2, but no 3 by 3 square does. |
| `["01", "10"]` | `1` | The two `"1"` cells touch only at a corner. |
| `["0"]` | `0` | There is no `"1"`. |
| `["111", "111", "111"]` | `9` | The whole grid is the square. |
| `["11111"]` | `1` | One row can hold only a 1 by 1 square. |
| `["111", "101", "111"]` | `1` | The hole in the middle breaks every larger square. |

## Constraints

The source states no limits. I chose these.

- `m` and `n` are between 0 and 300.
- Every row has the same length.
- Every cell is the character `"0"` or `"1"`.

## Variants

The source lists no variants. These five are mine, for practice.

1. **Where it is:** Return `(top, left, side)` for the largest square, or `None` when there is no `"1"`. Among equal squares, choose the smallest `top`, then the smallest `left`. Write `locate_maximal_square(grid)`. The first example gives `(1, 2, 2)`.
2. **How many squares:** Count every all-`"1"` square of every size. Squares may overlap. Write `count_squares(grid)`. The first example gives `15`.
3. **Some zeros allowed:** Return the area of the largest square that holds at most `max_zeros` cells equal to `"0"`. Write `maximal_square_with_zeros(grid, max_zeros)`. The first example gives `4` with `max_zeros = 1` and `9` with `max_zeros = 2`.
4. **Largest rectangle:** Drop the rule that height equals width. Return the area of the largest all-`"1"` rectangle. Write `maximal_rectangle(grid)`. The first example gives `6`.
5. **Rows arrive one at a time:** The rows come from an iterator that you can read only once, and there may be too many to store. Return the same area as the base problem. Write `maximal_square_stream(rows)`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. Can you prove that your method is correct?
2. The grid is very wide and short, or very tall and narrow. How little extra memory can you use?
3. The grid is fixed, and many queries each ask for the largest square inside a given sub-rectangle. What do you precompute?
4. How would you use several cores?
5. How would you test this without a known answer key?

## Assumptions

- **Statement:** The interview used the standard form, because only the title was available.
- **Cell type:** Cells are characters. The integers `0` and `1` raise `ValueError`, and so does any other value.
- **Row type:** A row can be a string or a list of single characters.
- **Empty input:** A grid with no rows, or with rows of length zero, has area 0. Its location is `None` and its square count is 0.
- **Uneven rows:** Rows of different lengths raise `ValueError`.
- **Orientation:** Tilted squares do not count.
- **Touching:** Cells that meet only at a corner do not form a square by themselves.
- **Ties:** The base problem returns only an area, so ties do not matter. The location variant takes the smallest `top`, then the smallest `left`.
- **Allowed zeros:** `max_zeros` must be an integer of at least 0. Negative numbers, booleans and other types raise `ValueError`. The limit is inclusive.
- **Zeros in the area:** In variant 3, the area counts the zero cells inside the square too.
- **Input safety:** No function changes the grid.
