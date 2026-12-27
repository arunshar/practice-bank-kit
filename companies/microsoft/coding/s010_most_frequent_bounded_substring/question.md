# s010: Maximum occurrences of a substring under length and distinct-character limits

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** SWE II. **Round:** online assessment on HackerRank, as one of two coding questions. **Difficulty:** medium. **Reported month:** Sep 2026 and Oct 2026. **Mentions:** 2.

**Source:** reported Microsoft interviews (Sep 2026 and Oct 2026). The source identifies the task as LeetCode 1297 with renamed parameters. It gives a short summary of the rules, two limits and one example, so the exact assessment text was not available. The trend guide says that this question came in a pair with s009.

## Problem

You receive a string `s` and three integers: `min_length`, `max_length` and `max_unique`.

A substring is a contiguous piece of `s`. A substring qualifies when both of these rules hold:

- Its length is at least `min_length` and at most `max_length`.
- It contains at most `max_unique` different characters.

Count how many times each qualifying substring occurs in `s`. Return the largest of these counts. Return 0 when no substring qualifies.

Occurrences may overlap. For example, `aba` occurs twice in `ababa`.

Function name that the tests of this bank use: `max_occurrences(s, min_length, max_length, max_unique)`.

## Examples

This example comes from the source. The source calls the character limit unrestricted and gives no number for it, so the value 4 is my choice. No piece of length 4 can hold more than 4 different characters.

| `s` | `min_length` | `max_length` | `max_unique` | Answer | Reason |
|---|---|---|---|---|---|
| `abcde` | 2 | 4 | 4 | 1 | Every qualifying piece occurs once. |

These examples are mine:

| `s` | `min_length` | `max_length` | `max_unique` | Answer | Reason |
|---|---|---|---|---|---|
| `abcabxab` | 2 | 3 | 2 | 3 | The piece `ab` starts at indices 0, 3 and 6. |
| `abababa` | 3 | 3 | 2 | 3 | The piece `aba` starts at 0, 2 and 4, and overlaps count. |
| `aaaa` | 1 | 3 | 1 | 4 | The piece `a` occurs four times. |
| `xyzxyz` | 3 | 3 | 2 | 0 | Every piece of length 3 has three different characters. |
| `abc` | 4 | 6 | 3 | 0 | The string is shorter than `min_length`. |

## Constraints

- The length of `s` is at most $10^5$ (from the source).
- `max_length` is at most 26 (from the source).
- The source does not state the character set of the Microsoft version. The public base problem uses lowercase English letters.

## Variants

The source describes one variant, which is the public form of the same problem:

1. **Public parameter names:** `max_freq(s, max_letters, min_size, max_size)` has the same task. Only the names and the order of the parameters differ.

I added these four for practice, and the tests cover them:

2. **Return the piece too:** `most_frequent_substring(s, min_length, max_length, max_unique)` returns the pair `(piece, count)`. When several pieces share the highest count, the shortest one wins. If a tie remains, the piece whose first occurrence is leftmost wins. The result is `("", 0)` when nothing qualifies.
3. **Prefer the longest piece:** `longest_most_frequent_substring(s, min_length, max_length, max_unique)` returns the longest qualifying piece among those with the highest count. If a tie remains, the piece whose first occurrence is leftmost wins. The result is `""` when nothing qualifies.
4. **Occurrences may not overlap:** `max_disjoint_occurrences(s, min_length, max_length, max_unique)` counts, for each qualifying piece, the largest number of its occurrences that share no index. It returns the highest such number.
5. **Exactly this many different characters:** `max_occurrences_exact_unique(s, min_length, max_length, exact_unique)` changes the second rule. A piece qualifies only when it has exactly `exact_unique` different characters.

## Follow-ups

The source shows no follow-up and says that company-specific ones are not known. I wrote these as likely next questions:

1. Can you prove that your method gives the right answer for every allowed length?
2. The limit of 26 on the length is removed, and `min_length` can be close to the length of `s`. What changes? The tests call `max_occurrences_large_lengths(s, min_length, max_length, max_unique)`, which has the same contract.
3. Which changes to the rules would break your method?
4. The text arrives as a stream and never ends. How do you keep the answer current?
5. The text is split across many machines. How do you count correctly?
6. Would you replace the stored pieces with a numeric hash to save memory?

## Assumptions

1. Occurrences may overlap. The source says this only for the public base problem, and I apply it to the Microsoft version too.
2. The answer is 0 when nothing qualifies. This covers an empty string, a string shorter than `min_length`, and `max_unique = 0`.
3. Both length limits are inclusive, and the limit on different characters is inclusive too.
4. The input must satisfy `1 <= min_length <= max_length`, and the character limit must be at least 0. Any other value raises `ValueError`, even for an empty string. The empty piece is therefore never counted.
5. `max_length` may be larger than the length of `s`. The code also accepts values above 26.
6. "Unrestricted" means that `max_unique` is at least `max_length`. There is no special value for it.
7. Any character is allowed, because the character set is not known. Two characters are equal only when their code points are equal, so the comparison is case sensitive.
8. In the version without overlaps, two occurrences may touch. In `abab`, the two copies of `ab` both count.
