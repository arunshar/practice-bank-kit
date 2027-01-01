# w079: Place the divider of a two-column table to make it shortest

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | level not stated | round phone screen, 45 minutes | reported month Nov 2025 | mentions 1 | difficulty medium | frequency label: single report

**Source:** a reported Waymo interview (Nov 2025). The source states the task and its rules in words. It gives no sample data and no full function signatures.

## Problem

A table has two columns of text and a fixed total width `W`. Each column is given as a list of words. One divider splits the width, so a divider at position `w` gives the left column a width of `w` and the right column a width of `W - w`.

Each column breaks its own text into lines. It puts as many words as fit on a line and then starts the next line. Words keep their order, and no word is ever cut. The height of a column is its number of lines.

Every word must fit in its column. Position `w` is therefore legal only when `w` is at least the longest word on the left and `W - w` is at least the longest word on the right.

Return the legal position that gives the shortest table. The height of the table is the height of its taller column.

| Call | What it returns |
|---|---|
| `wrap(words, width)` | The number of lines that the words fill. The source names this helper and its result. |
| `best_divider(left, right, total_width)` | The best divider position, or `None` when no position is legal. This name is the bank's choice. |

## Examples

The source gives no example data. All examples here were made for this bank.

**Example 1:** The left words are `the quick brown fox jumps over the lazy dog`, the right words are `a bird sings`, and `W = 20`. The legal positions are 5 to 15.

| Position | Left lines | Right lines | Table height |
|---|---|---|---|
| 5, 6, 7 | 9 | 1 | 9 |
| 8 | 7 | 1 | 7 |
| 9, 10, 11 | 5 | 2 | 5 |
| 12, 13, 14 | 4 | 2 | 4 |
| 15 | 3 | 3 | 3 |

`best_divider` returns `15`.

**Example 2 (tie):** The left words are `aa bb cc dd ee ff`, the right words are `ggg hhh iii jjj`, and `W = 14`. Positions 5, 6 and 7 all give height 3, and no position gives less. The answer is the smallest of them, `5`.

**Example 3 (a column with one word):** The left column is `header`, the right column is `one two six ten`, and `W = 20`. The answer is `6`.

**Example 4 (legal range):** The left column is `alphabet` and the right column is `soup`. With `W = 11` the answer is `None`, and with `W = 12` it is `8`.

## Constraints

The source gives no numeric limits. This bank uses these sizes for practice:

- The two columns hold up to 100,000 words together for `best_divider`, and `W` is at most $10^9$.
- The sum variant uses up to 2,000 words together.
- Widths and positions are integers, and one character takes one unit of width.

## Variants

1. **Sum of heights:** The source says that the goal may also be the smallest sum of the two heights, and that you should ask which one is meant. Write `best_divider_sum(left, right, total_width)` with the same rules for ties and for `None`. In Example 1 it returns `12`, where the sum is 4 + 2 = 6. For `a b c d` against `y z` with `W = 4`, the sums at positions 1, 2 and 3 are 5, 6 and 4, so the answer is `3`.
2. **More than two columns (this bank's own practice variant):** Write `column_widths(columns, total_width)`. It finds the smallest possible height of the tallest column. It returns the narrowest width for each column that reaches this height, or `None` when the longest words do not fit side by side. For the two columns of Example 1 and `W = 20` it returns `[15, 5]`.

## Follow-ups

The source lists no separate follow-up questions. It names the two discussion points in items 1 and 2. The other questions are ours.

1. Does the space after the last word of a line count toward the width?
2. What do you do when a word is longer than the width that its column would get?
3. What happens when the divider itself takes up space?
4. What changes with a proportional font, where each word has a width in pixels?
5. The user edits one word at a time. Do you have to start again?

## Assumptions

Each point is a choice made by this bank, because the source does not state it.

- **Spaces:** One space separates two words on a line, and no space follows the last word.
- **Ties:** When several positions give the same best value, the answer is the smallest position.
- **Divider:** The divider takes no width.
- **Empty column:** A column without words has height 0 and needs width 0.
- **Total width:** It is an integer of 0 or more. Anything else raises `ValueError`.
- **Words:** A column is a list of non-empty strings, and a word's width is its number of characters. Another value in the list, or one plain string in place of the list, raises `ValueError`.
- **Too narrow for `wrap`:** `wrap` raises `ValueError` when a word is longer than `width`.
