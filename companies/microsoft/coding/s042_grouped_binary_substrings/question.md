# s042: Count substrings with equal grouped zeros and ones

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE intern | **Level:** untagged | **Round:** online assessment, 75 minutes, one of two questions | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** easy

This comes from a reported Microsoft interview (Sep 2026). The candidate said that the task is LeetCode 696 with no change except the name shown in the assessment. The paired question was s041.

## Problem

You receive a string `s` that holds only the characters `0` and `1`. Return how many contiguous substrings meet both of these rules:

1. The substring has as many `0` characters as `1` characters.
2. All of its `0` characters sit next to each other, and all of its `1` characters sit next to each other.

Two substrings at different positions count as two, even when their text is the same.

Implement `count_grouped_substrings(s: str) -> int`.

## Examples

The source gave no worked examples. All of these are mine, and the tests check each one.

| Input | Output | Reason |
|---|---|---|
| `"0011"` | 2 | The substrings are `01` and `0011`. |
| `"00110011"` | 6 | The substrings are `0011`, `01`, `1100`, `10`, `0011` and `01`. Repeats count again. |
| `"10101"` | 4 | The substrings are `10`, `01`, `10` and `01`. |
| `"0001"` | 1 | Only `01` qualifies. |
| `"0110"` | 2 | `01` and `10` qualify. The whole string is balanced, but its zeros are split. |
| `"0"` | 0 | One character cannot be balanced. |
| `"1111"` | 0 | There is no zero. |

## Constraints

- The source gave no size limits. Plan for a string of $10^5$ characters or more, so a slow solution may fail hidden tests.
- The source mentions the empty string only as an input that a caller might allow.

## Variants

The source listed no variants. These two are mine, for extra practice.

1. **Input in pieces:** The string arrives as a sequence of text chunks, and it is too long to hold in memory. Implement `count_grouped_substrings_in_chunks(chunks: Iterable[str]) -> int`. A qualifying substring may cross chunk borders.
2. **Distinct texts:** Count each different qualifying text once, wherever it occurs. Implement `count_distinct_grouped_substrings(s: str) -> int`. For `"00110011"` the answer is 4, from `01`, `0011`, `10` and `1100`.

## Follow-ups

The source listed no interviewer follow-ups. It suggested two practice points, which are the first two below. The other two are mine.

1. Can you solve it without storing extra data that grows with the input, and when is the last part of the string counted?
2. How would you check your answer on short strings, and which edge cases would you choose?
3. What changes if the string may hold any characters, and a qualifying substring is a block of one character followed by an equally long block of a different one?
4. What changes if the zeros and ones no longer have to be grouped, and only the equal count matters?

## Assumptions

- The empty string is allowed and returns 0.
- The empty substring never counts, although it holds zero of each character.
- Either character may come first, so `01` and `10` both qualify.
- Any character other than the ASCII `0` and `1` raises `ValueError`. This includes spaces and non-ASCII digits.
- Overlapping and nested substrings all count, because each start and end pair is a separate occurrence.
- In the chunk variant, empty chunks are allowed and change nothing. An empty sequence of chunks returns 0.
