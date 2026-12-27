# m081: Longest substring with exactly N distinct characters

**Metadata:** kind coding | topic two pointers and sliding window | difficulty medium | roles not stated | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only the title was available. The statement, the examples, the variants and the follow-ups below are mine, and they follow the standard form of this problem.

## Problem

You receive a string `text` and an integer `n`. A substring is a run of neighboring characters. Find the longest substring that contains exactly `n` different characters. Each of those characters may repeat any number of times.

Write `longest_substring_exactly(text, n)`. It returns the substring itself. When two or more substrings share the greatest length, return the one that starts first. When no substring has exactly `n` different characters, return `None`.

## Examples

The source gives no examples. All of these are mine.

| `text` | `n` | Result | Reason |
|---|---|---|---|
| `"eceba"` | 2 | `"ece"` | It holds `e` and `c`. No longer substring has exactly two different characters. |
| `"aabbcc"` | 2 | `"aabb"` | `"bbcc"` has the same length, but it starts later. |
| `"aabbcc"` | 3 | `"aabbcc"` | The whole string works. |
| `"aabbcc"` | 4 | `None` | The string has only three different characters. |
| `"abaccc"` | 1 | `"ccc"` | The run of `c` is the longest run of one character. |
| `"abc"` | 0 | `""` | Only the empty substring has zero different characters. |
| `""` | 1 | `None` | An empty string has no character to use. |

## Constraints

- The source gives no limits. I use up to $2 \times 10^5$ characters as a working size.
- The string may hold any characters, and it is not limited to lowercase letters.
- `n` is zero or more, and it may be larger than the length of `text`.

## Variants

All four variants are mine.

1. **At most n:** Write `longest_substring_at_most(text, n)`. It returns the longest substring with `n` or fewer different characters, and the first one on a tie. For `"aabbcc"` and `n = 4`, the result is `"aabbcc"`.
2. **All ties:** Write `all_longest_starts(text, n)`. It returns the start index of every longest substring with exactly `n` different characters, in increasing order. For `"aabbcc"` and `n = 2`, the result is `[0, 2]`.
3. **Count them:** Write `count_substrings_exactly(text, n)`. It counts the non-empty substrings with exactly `n` different characters, and it counts by position. For `"abcab"` and `n = 2`, the result is 4.
4. **Characters from a stream:** Write `longest_length_from_stream(chars, n)`. The characters arrive one at a time, and you may not store the whole text. Return the length of the longest substring with exactly `n` different characters, or `None` when there is none.

## Follow-ups

All of these are mine.

1. How does the answer for "exactly n" relate to the answer for "at most n"?
2. How would you find the shortest substring with exactly `n` different characters?
3. What changes if you must answer every `n` from 1 to `m` for the same text?
4. What changes if a character means what a reader sees on the screen, such as an accented letter or an emoji?
5. Which tests would you propose?

## Assumptions

- **Return type:** The base function returns the substring. The title does not say whether the interviewer wants the substring or its length, so confirm this first.
- **No match:** The result is `None`. This keeps "no such substring" apart from the empty string.
- **Zero-length rule:** For `n = 0` the longest functions return `""`, or the length 0 for a stream, even when the text is empty.
- **Tie rule:** The substring with the smallest start index wins.
- **All ties:** The result is an empty list when no substring works. For `n = 0`, every position from 0 to `len(text)` is the start of an empty substring, so the result lists all of them.
- **Counting:** The count leaves out empty substrings, so `n = 0` gives 0. Two substrings at different positions count separately, even when they hold the same characters.
- **Meaning of a character:** One character is one Python code point. Uppercase and lowercase differ, and spaces count.
- **Bad n:** A negative `n`, a bool or any other value that is not an integer raises `ValueError`.
- **Bad text:** A `text` that is not a string raises `ValueError`. A stream item that is not a one-character string also raises `ValueError`.
