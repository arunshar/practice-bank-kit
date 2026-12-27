# d018: Fewest deletions for valid parentheses

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE | level untagged | round onsite coding, length untagged, tagged easy | reported month Aug 2026 | mentions 1, a single report

**Source:** a reported DoorDash interview (Aug 2026). The source gives the task, three examples and one follow-up on positions. It also says that the interviewer asks what the counting version has to remember. The function names, limits and other items marked as mine are my additions.

## Problem

You receive a string made only of `(` and `)`. You may delete characters, and the characters that stay keep their order. Find the smallest number of deletions that leaves a valid string.

A string is valid when each `(` can be paired with a later `)`, each `)` can be paired with an earlier `(`, and no character is used twice. The empty string is valid.

Write `min_deletions(text)`, which returns that number.

## Examples

The first three examples come from the source. The reasons and the last three rows are mine.

| `text` | Result | Reason |
|---|---|---|
| `")("` | `2` | The two characters are in the wrong order, so neither can stay. |
| `")(()())("` | `2` | The first and last characters go, and `(()())` stays. |
| `")()"` | `1` | The first character goes, and `()` stays. |
| `""` | `0` | The empty string is valid already. |
| `"(())"` | `0` | The string is valid already. |
| `"((("` | `3` | There is no `)` to pair with, so all three go. |

## Constraints

The source gives no limits. These are my working limits.

- The string has 0 to 1,000,000 characters.
- Any character other than `(` and `)` is an input error.

## Variants

The source shows no variants. This one is mine.

1. **Three kinds of brackets:** Write `min_deletions_mixed(text)` for a string of `()[]{}`. A pair must use the same kind, and pairs may nest but may not cross. Assume at most 200 characters.
   - My example: `"([)]"` gives `2`.
   - My example: `"(]"` gives `2`.
   - My example: `"([}])"` gives `1`.

## Follow-ups

The first two come from the source. The others are likely ones that I added.

1. Return the positions to delete as well as the count. Write `positions_to_delete(text)`. A small helper `remove_positions(text, positions)` then returns the string that is left.
2. Does the counting version need to remember any single character?
3. Several sets of positions can be smallest. Which one do you return, and how would you list them all?
4. Can you return the positions with only a constant amount of memory besides the output?
5. The string arrives in chunks, or it is split across many machines. What changes?
6. What changes if you may also insert characters?

## Assumptions

1. **Empty input:** The empty string is valid, so the count is `0` and the position list is empty.
2. **Bad characters:** Any character outside the stated set raises `ValueError`. This includes spaces, letters and full-width parentheses.
3. **Positions:** They count from 0 in the original string, and the list is in increasing order without repeats.
4. **Tie rule:** Every smallest set deletes the same number of `(` and the same number of `)`. Among the smallest sets, I return the one whose deleted `(` are as early as possible and whose deleted `)` are as late as possible. For example, `"())"` gives `[2]` and `"(()"` gives `[0]`.
5. **Helper input:** `remove_positions` accepts positions in any order. It raises `ValueError` for a negative position, a position past the end, or a repeated position. It accepts any string.
6. **Touching pairs:** `"()()"` is valid, because pairs may stand side by side.
