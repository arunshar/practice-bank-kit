# u031: Fill dashes with an adjacent letter

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: L4 backend | round: phone screen, 60 minutes | reported month: May 2026 | mentions: 1 | difficulty: medium

**Source:** a reported Uber interview (May 2026). The source gives a short list of requirements and one follow-up. It gives no signature, no examples and no size limits, so those parts were written for this bank.

## Problem

You get a rectangular grid of characters. Each cell holds either a dash `-` or a letter.

Replace every dash with a letter from a neighboring cell. A neighbor is one step up, down, left or right, so a corner does not count. When a dash has several letters next to it, you may pick any of them.

Only the letters in the original grid count. A dash that you have already filled does not become a source for the next dash.

Write `fill_adjacent(grid)`. It returns a new grid as a list of rows, and it does not change the input. A dash with no letter next to it stays a dash.

## Examples

The source shows no examples. All of these are mine.

| Input | Output | Reason |
|---|---|---|
| `[["a", "-"], ["-", "b"]]` | `[["a", "a"], ["a", "b"]]` is one valid answer | Both dashes touch `a` and `b`, so either letter is fine in each. |
| `[["-", "c", "-"]]` | `[["c", "c", "c"]]` | Each dash touches only `c`. |
| `[["a", "-", "-"]]` | `[["a", "a", "-"]]` | The last dash touches only another dash, so it stays. |
| `[["a", "-"], ["-", "-"]]` | `[["a", "a"], ["a", "-"]]` | The letter `a` touches the last dash only at a corner. |

## Constraints

- The source gives no size limits. I use up to $10^6$ cells as a working size.
- All rows have the same length.
- Each cell is one character, either `-` or a letter.

## Variants

1. **Nearest letter at any distance:** The title on the source page speaks of the nearest letter, and its notes warn about dashes with no letter beside them. Write `fill_nearest(grid)`. It fills each dash with an original letter at the smallest Manhattan distance, and any such letter is fine on a tie. For `[["a", "-", "-"]]` the result is `[["a", "a", "a"]]`.
2. **Nearest letter with the tie rule:** Write `fill_nearest_smallest(grid)`. Among the letters at the smallest distance, it takes the alphabetically smallest one. For `[["b", "-", "-", "-", "a"]]` the result is `[["b", "b", "a", "a", "a"]]`.
3. **Rows arrive one at a time (mine):** Write `fill_rows_smallest(rows)`. The input is an iterable of rows that may be too long to store. Yield the filled rows in order under the rule of follow-up 1, and yield each row as early as you can.

## Follow-ups

The first follow-up comes from the source. The others were written for this bank.

1. When several letters touch a dash, use the alphabetically smallest one. Write `fill_adjacent_smallest(grid)`. For `[["b", "-", "a"]]` the result is `[["b", "a", "a"]]`.
2. Can you fill the grid in place, and how much extra memory do you need?
3. In the nearest-letter version, is it enough to keep the first letter that reaches a dash when the tie rule applies?
4. Some cells become walls that a letter cannot pass. What changes?
5. The grid does not fit in the memory of one machine. What do you do for the adjacent version and for the nearest version?

## Assumptions

- **Dash with no adjacent letter:** The source says to ask about this case. In `fill_adjacent`, `fill_adjacent_smallest` and `fill_rows_smallest` the dash stays. The two nearest versions fill it from farther away.
- **No letters at all:** Every function returns the dashes unchanged.
- **Original letters only:** A filled cell is never a source. This matters because the source asks for a letter at distance 1.
- **Tie rule:** Distance comes first, and the letter breaks a tie. A nearer `z` beats a farther `a`.
- **Alphabetical order:** Letters are compared with Python's `<` on single characters. Every ASCII uppercase letter therefore comes before every lowercase one, so `Z` is smaller than `a`. Case is kept in the output.
- **Letters:** A letter is one character for which `str.isalpha()` is true, so the alphabet is not limited to a to z.
- **Empty input:** `[]` and `[[]]` are valid and hold no cells. The result is an equal empty grid.
- **Bad input:** Rows of different lengths, or a cell that is neither a dash nor a single letter, raise `ValueError`. `fill_rows_smallest` raises when it reads the bad row, so it may already have yielded earlier rows.
