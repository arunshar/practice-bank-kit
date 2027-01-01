# w077: Digit display that reads the same after a half turn

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Jan 2026 (last asked 23 Jan 2026, and the linked report is from Mar 2026) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** easy

**Source:** a reported Waymo interview (Jan 2026). The source gives the input, the output, two sets of digit shapes, a common follow-up and some notes. It shows no examples and no limits. It says that the task is the same as LeetCode 246 (Strobogrammatic Number).

## Problem

A display shows a row of digits from 0 to 9. You get the digits from left to right. Someone turns the whole display by 180 degrees. Decide whether it still shows the same sequence of digits.

The answer depends on the shapes of the digits. The main problem uses the printed shapes:

- 0, 1 and 8 look the same after the turn.
- 6 becomes 9, and 9 becomes 6.
- 2, 3, 4, 5 and 7 are not digits after the turn.

Write `reads_same(digits)`. It takes a list of integers or a string of digits, and it returns `True` or `False`.

## Examples

The source shows no examples. All of these are mine. The last column belongs to variant 1.

| Digits | Printed shapes | Reason | Seven segments |
|---|---|---|---|
| `[6, 9]` | `True` | The 6 and the 9 change shape and also change places. | `True` |
| `[6, 6]` | `False` | The turned display shows 99. | `False` |
| `[1, 6, 0, 9, 1]` | `True` | The display still shows 16091. | `False` |
| `[8, 0, 8]` | `True` | Every digit keeps its shape. | `True` |
| `[2, 5, 2]` | `False` | A printed 2 is not a digit after the turn. | `True` |
| `[9]` | `False` | The turned display shows 6. | `False` |
| `[1]` | `True` | A printed 1 keeps its shape. | `False` |
| `[0, 0]` | `True` | Zeros at the front are fine on a display. | `True` |
| `[]` | `True` | An empty display does not change. | `True` |

## Constraints

The source states no limits. I chose these.

- The display has between 0 and 100000 digits.
- In variant 2, `n` is at most 12.
- In variant 3, `limit` is at most $10^{18}$.

## Variants

The first two come from the notes in the source. The third one is my practice addition.

1. **Real LED segments:** Each digit is drawn with the seven segments `a` (top), `b` (upper right), `c` (lower right), `d` (bottom), `e` (lower left), `f` (upper left) and `g` (middle). The answer is `True` only when exactly the same segments are lit after the turn. Write `turned_digits(glyphs)`, which returns what each digit becomes, and `reads_same_on_segments(digits, glyphs)`. The argument `glyphs` maps a digit to its lit segments, and the usual drawing is given as `STANDARD_GLYPHS`. For that drawing, 2 and 5 keep their shape, and a 1 moves to the other side of its cell.
2. **List the numbers:** The source calls this a common follow-up. Write `numbers_of_length(n)` for the printed shapes. It returns every number with `n` digits that reads the same, as strings in increasing order. A number does not start with 0, except for the number 0 itself. For `n = 2` the result is `["11", "69", "88", "96"]`.
3. **Count the numbers:** Write `count_up_to(limit)`. It returns how many numbers from 0 to `limit` read the same with the printed shapes. For a limit of 100 the result is 7.

## Follow-ups

The first two come from the notes in the source. The others are mine.

1. Which question do you ask about the digit shapes before you write code?
2. The input may be a list of integers or a string. What can go wrong?
3. How many numbers does variant 2 return, and what does the listing cost?
4. The display shows a clock such as `hh:mm`. What changes?
5. How would you change the check for a mirror in place of a half turn?

## Assumptions

- **Empty display:** It counts as unchanged, so the result is `True`.
- **Zeros at the front:** They are allowed on a display. They are not allowed in variants 2 and 3, because those are about numbers.
- **Invalid input:** An item that is not a digit from 0 to 9 raises `ValueError`, even when other digits already decide the answer. This covers a `bool`, a float and a digit character from another script. In variants 2 and 3, an argument that is not an integer or is too small raises `ValueError`. The smallest `n` is 1, and the smallest `limit` is 0.
- **Glyphs:** A segment letter outside `a` to `g`, and two digits with the same segments, raise `ValueError`. A digit that `glyphs` does not hold makes the result `False`.
- **Strict segments:** In variant 1, a 1 that moved to the left side of its cell does not count as the same display. Ask the interviewer, because a person could still read it as 1.
