# i013: Stack items into the shortest column

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer (SWE) and Machine Learning Engineer (MLE) | **Level:** not tagged | **Round:** phone screen, 60 minutes | **Reported month:** May and Jun 2026 | **Difficulty:** Medium | **Mentions:** 2

**Source:** reported Pinterest interviews (May and Jun 2026). One question page gives the rules, and a trend page gives only the title, keywords and count. The source has no worked examples and no function signature, so those parts are mine.

## Problem

Items such as pins or ads arrive one at a time. Each item has a height, which is a positive integer. The page has a fixed number of columns, and every column starts empty.

Put each item at the end of the column whose total height is smallest at that moment. When several columns share the smallest total, use the leftmost one. An item never moves after it is placed.

Start with two columns. Write `stack_two_columns(heights)`, which returns a `Layout` with two lists:

- `columns[i]` is the column index of item `i`.
- `totals[c]` is the final height of column `c`.

State the time and the extra space that your method uses. The source says that this discussion is graded.

## Examples

All examples are mine, because the source gives none.

| `heights` | Number of columns | `columns` | `totals` | Reason |
|---|---|---|---|---|
| `[3, 2, 2, 4, 1]` | 2 | `[0, 1, 1, 0, 1]` | `[7, 5]` | Before item 3 the totals are 3 and 4, so it goes left. |
| `[2, 2, 2, 2]` | 2 | `[0, 1, 0, 1]` | `[4, 4]` | Items 0 and 2 meet a tie, and both go left. |
| `[1, 1, 2]` | 2 | `[0, 1, 0]` | `[3, 1]` | Item 2 meets a tie at 1. |
| `[5, 3, 4, 2, 1, 6]` | 3 | `[0, 1, 2, 1, 2, 0]` | `[11, 5, 5]` | Item 5 meets a tie of three columns at 5. |
| `[]` | 2 | `[]` | `[0, 0]` | No item arrives. |

## Constraints

- Every height is a positive integer.
- Items must be placed in arrival order, and a choice cannot use the heights of later items.
- The source gives no limits on the number of items or columns. My tests go up to 100,000 items and 20,000 columns.

## Variants

1. **Any number of columns (from the source):** Write `stack_columns(heights, k)`, which follows the same rules with `k` columns and returns the same kind of `Layout`.
2. **Visible pins (from a candidate's comment):** The candidate was given a viewport as a start height and an end height, and had to return the pins that are visible in it. Write two functions:
   - `build_pins(heights, k)` returns one `Pin` per item in arrival order. A `Pin` holds `item`, `column`, `top`, `height` and `visible`, and `visible` starts as `False`.
   - `mark_visible(pins, start, end)` sets every `visible` flag for this viewport and returns the visible pins in arrival order.
3. **A live board with many viewports (mine):** Write a class `PinBoard(k)` with `add(height)`, `column_heights()` and `visible_items(start, end)`. Calls come in any order, and a viewport question should not look at every pin.

For the first example with two columns, the viewport from 2 to 4 shows items `[0, 2, 3]`. Item 1 ends at 2 and item 4 starts at 4, so neither is visible.

## Follow-ups

The first three come from the source, and the others are mine.

1. How does your method change for `k` columns, and what are its time and space costs?
2. When is the simple two-column version the better choice?
3. Which pins are visible in a given viewport?
4. The user scrolls all the time. How do you answer many viewport questions quickly?
5. Does this rule give the smallest possible height for the tallest column?
6. The user resizes the window, so the number of columns changes. What do you do?

## Assumptions

1. The source does not say what to return, so the functions return both the placement and the final totals.
2. Items and columns are numbered from 0, and column 0 is the leftmost.
3. There are no gaps between items. An item with top `t` and height `h` covers the range from `t` up to `t + h`.
4. The source does not define a partly visible pin. Here a pin is visible when a part of positive length lies inside the viewport, so a partly shown pin counts and a pin that only touches the edge does not.
5. A viewport with `start == end` shows nothing. A viewport may extend past the last pin.
6. A viewport with a negative `start`, or with `end < start`, raises `ValueError`.
7. A height that is not a positive integer raises `ValueError`, and so does a column count below 1. `True` and `False` are rejected too.
8. The number of columns may be larger than the number of items. The unused columns keep a total of 0.
