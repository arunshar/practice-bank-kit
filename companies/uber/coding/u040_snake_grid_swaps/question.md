# u040: Sort a numbered grid into snake order with adjacent swaps

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, infrastructure backend | **Level:** L5a | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** hard (the candidate's view)

**Source:** a reported Uber interview (Sep 2026). The full statement was available, but its hints and test cases were hidden. The candidate got no test cases in the interview, wrote their own, and found the time tight. The trend guide lists a phone screen question called "Moving Numbers Around" for the same month, and the report uses the same name.

## Problem

An `n` by `n` grid holds each integer from `1` to `n * n` exactly once. You want to rearrange it into snake order:

- Row 0 holds `1` to `n`, increasing from left to right.
- Row 1 holds `n + 1` to `2n`, increasing from right to left.
- Row 2 increases from left to right again, and the direction keeps alternating.

One move swaps the numbers in two cells that share an edge. Diagonal cells do not share an edge.

Return any list of moves that turns the grid into snake order. Write each move as the pair of values that trade places. The two values must be in adjacent cells at the moment of that move, after all earlier moves. The list does not have to be the shortest one.

Write `snake_order_swaps(grid)`.

The source also gives a text format. The first input line holds `n`, and the next `n` lines hold the rows. The first output line holds the number of swaps, and each later line holds one pair. Write `snake_order_swaps_from_text(text)` for that format.

## Examples

**Example 1 (from the source):**

```text
Input        Target
1 3 2        1 2 3
8 6 9        6 5 4
4 7 5        7 8 9
```

The report shows only the start of one answer: `[2, 3], [4, 8], [4, 6], ...`. These three moves are legal, and they lead to this grid:

```text
1 2 3
6 4 9
8 7 5
```

The solution page of the source also prints a full answer with 4 swaps: `(3, 2), (8, 6), (4, 5), (8, 7)`. That answer is wrong. After two moves, 4 is in the bottom left corner and 5 is in the bottom right corner, so they cannot trade places.

The other examples were written for this bank.

```text
Grid            One valid answer
1               []
1 2 / 4 3       []
2 1 / 4 3       [(1, 2)]
1 2 / 3 4       [(3, 4)]
```

## Constraints

These limits come from the source.

- `1 <= n <= 200`
- Every integer from `1` to `n * n` appears exactly once.
- Any legal list is accepted, whatever its length.

## Variants

The first variant follows the method that the candidate described. The others were written for this bank.

1. **Swaps along the snake only:** Number the cells in the order that the snake visits them. A move may now swap only two cells with consecutive numbers. Write `snake_line_swaps(grid)`, which returns the shortest list under this rule. Example 1 needs 12 swaps.
2. **Any target layout:** Write `swaps_to_target(grid, target)` for two rectangles of the same shape that hold the same distinct values. For `b a f / e d c` and the target `a b c / d e f`, any legal list is accepted.
3. **A length guarantee:** Write `snake_order_swaps_bounded(grid)`. Its list may be at most four times as long as the shortest list, for every grid.
4. **The exact minimum on a tiny grid:** Write `min_swap_count(grid)` for `n <= 3`. Example 1 gives 6.
5. **A checker:** Write `apply_swaps(grid, swaps)`, which returns the final grid and rejects an illegal swap. You need it to test the other functions, because many answers are valid.

## Follow-ups

The first one comes from the source. The others were written for this bank.

1. How would you reduce the total number of swaps?
2. How do you prove that your method always ends, and that a later move never undoes earlier progress?
3. How many swaps can your method produce when `n = 200`, and how would you keep the memory small?
4. Would a heap that orders the values by their distance to the target help?
5. How would you find the true minimum, and how far does that scale?
6. What changes if swaps that share no cell can run at the same time?
7. How would you test a function that has many correct answers?

## Assumptions

- **Order inside a pair:** The two orders mean the same swap, and both are accepted.
- **Return type:** Moves are tuples in a list. A grid that is already in snake order gives an empty list.
- **Input:** The functions do not change the input grid. Rows may be lists or tuples.
- **Adjacent:** Two cells are adjacent only when they share an edge. The end of one row and the start of the next row are not adjacent, and the grid does not wrap around.
- **Invalid grid:** An empty grid, a grid that is not square, a missing or repeated value, a value below 1 or above `n * n`, a boolean or a non-integer raises `ValueError`.
- **Size limit:** The code does not enforce `n <= 200`.
- **Text format:** Any whitespace separates the numbers, and the output has no newline at the end. A wrong count of values, a sign, or a character outside the digits `0` to `9` raises `ValueError`.
- **Variant 1:** The last cell of a row and the first cell that the snake visits in the next row are consecutive. They share a column, so they also share an edge.
- **Variant 2:** Values can be anything hashable, such as words. A different shape, a repeated value or a different set of values raises `ValueError`.
- **Variant 4:** A grid with `n > 3` raises `ValueError`.
- **Variant 5:** A swap that names a missing value, the same value twice, or two values that are not adjacent raises `ValueError`.
