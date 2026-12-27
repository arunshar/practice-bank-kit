# b008: Shortest window that covers a target string

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported ByteDance interview (Aug 2026). The report matches the problem to LeetCode 76. The report held a full question page, but it was brief and showed no example.

## Problem

You get two strings, `S` and `T`. Find the shortest contiguous piece of `S` that contains every character of `T`.

Repeated characters count. If `T` holds a character three times, then the piece must hold that character at least three times. The piece may hold extra characters, and the order of the characters does not matter.

Return the piece itself. You must also explain why your solution runs in time linear in $|S| + |T|$.

Write these two functions for the base problem:

- `min_window(s, t)` returns the text of the shortest piece.
- `min_window_span(s, t)` returns its `(start, end)` pair with both ends inclusive, or `None` when no piece works.

## Examples

The source shows no example. All three examples below are mine, and so is example 4 in the Variants section.

| # | S | T | Result | Reason |
|---|---|---|---|---|
| 1 | `bxaacbyab` | `aab` | `bxaa`, span `(0, 3)` | The piece needs two `a` and one `b`. `aacb` at `(2, 5)` has the same length, and the leftmost piece is returned. |
| 2 | `aab` | `bb` | `""`, span `None` | `S` holds only one `b`. |
| 3 | `aAbB` | `AB` | `AbB` | Upper case and lower case are different characters. |

## Constraints

- The source gives no size limits.
- The running time must be linear in $|S| + |T|$.

## Variants

Example 4 (mine) is `S = "abbaab"`, `T = "aab"` and `k = 2`. The two readings of the `k` rule give different answers for it.

1. **All ties:** Return every piece that ties for the shortest length. Write `all_min_windows(s, t)`, which returns a list of inclusive `(start, end)` pairs ordered by start. Example 1 gives `[(0, 3), (2, 5)]`.
2. **At least k copies, replacing the counts:** Each distinct character of `T` must appear at least `k` times, and the counts in `T` are ignored. Write `min_windows_each_k(s, t, k)`, which returns all tied spans. Example 4 gives `[(0, 3), (1, 4), (2, 5)]`.
3. **At least k copies, multiplying the counts:** The piece must cover `k` full copies of `T`. Write `min_windows_scaled_k(s, t, k)`, which returns all tied spans. Example 4 gives `[]`, because `S` holds only three `a` and the rule needs four.
4. **No hash table (my coded form of the third follow-up):** Write `min_window_ascii(s, t)`, which returns the same text as `min_window` when both strings are ASCII. It raises `ValueError` when either string holds any other character.

The source reports the `k` rule in one form only, and it does not say which of the two readings is meant.

## Follow-ups

The source reports these three follow-ups:

1. Change the rule so that each required character must appear at least `k` times.
2. Return every window that ties for the shortest length.
3. Are hash-table operations really constant time?

The source also asks for the linear-time argument as part of the base problem.

## Assumptions

- **No window:** `min_window` returns `""`, `min_window_span` returns `None`, and the list functions return `[]`. The source does not state this rule.
- **Empty T:** The functions report no window, so they return the same values as above. A zero-length window would cover an empty `T`, but it has no inclusive `(start, end)` pair. The text answer is `""` under both views.
- **Empty S:** No window exists.
- **Tie rule for the base form:** The leftmost shortest window is returned.
- **All ties:** Each position is reported, so equal text at two positions gives two spans. Tied windows may overlap or touch.
- **Span form:** Both ends are inclusive, so a window of one character has `start == end`.
- **Characters:** Two characters are equal only when their Unicode code points are equal. Case matters, and no normalization is done.
- **Threshold:** Exactly `k` copies is enough. A `k` below 1 raises `ValueError`.
- **Alphabet:** The source names no alphabet, so the main functions accept any character. Only `min_window_ascii` restricts it to code points 0 to 127.
