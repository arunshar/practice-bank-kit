# p130: Longest substring with no repeated character

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Mar 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Mar 2026). The question page gives a full statement and labels the frequency as a single report. It shows no function name, no variant and no follow-up. The answer is reused from the bytedance bank (b012).

## Problem

You receive a string `s`. Find the longest contiguous piece of `s` in which no character occurs twice, and return the length of that piece.

A piece must be contiguous. You cannot skip characters in the middle to avoid a repeat.

The function name in this bank is `longest_unique_length(s)`.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| Example | `s` | Answer | Reason |
|---|---|---|---|
| 1 | `zxyzxyz` | 3 | The piece `xyz` has three different characters. The pieces `zxy` and `yzx` have the same length. |
| 2 | `xxxx` | 1 | Any two neighbors are equal. |
| 3 | (empty) | 0 | There is no character to pick. |
| 4 | (one space) | 1 | A space is a character. |
| 5 | `pwwkew` | 3 | The piece `wke` works. The letters `pwke` are not contiguous in `s`, so they do not count. |
| 6 | `abba` | 2 | The best pieces are `ab` and `ba`. |
| 7 | `dvdf` | 3 | The best piece is `vdf`. |
| 8 | `tmmzuxt` | 5 | The best piece is `mzuxt`. |
| 9 | `aA` | 2 | Upper case and lower case are different characters. |

## Constraints

- 0 <= len(s) <= 1000, so the empty string is a legal input.
- `s` may hold printable ASCII characters, which include the space.
- The tests of this bank also use texts of up to 100,000 characters. That goal is mine.

## Variants

The source shows none. These five are my own practice extensions, and the tests cover them:

1. **Second version:** `longest_unique_length_alt(s)` solves the base problem with a different way to maintain the state.
2. **ASCII only with a fixed amount of memory:** `longest_unique_length_ascii(s)` accepts only the 128 ASCII characters and uses extra memory that does not grow with the input or with the number of different characters.
3. **Return the piece:** `longest_unique_substring(s)` returns the text of the longest piece. The leftmost piece wins a tie.
4. **At most k copies:** `longest_at_most_k_copies(s, k)` returns the length of the longest piece in which no character occurs more than `k` times. The base problem is the case `k = 1`.
5. **Program form:** `answer_for_line(line)` returns the base answer for one raw line of program input, which may still end with a line break.

## Follow-ups

The source shows none. I wrote these as likely next questions:

1. How do you return the piece itself, and which one do you return on a tie?
2. What changes when each character may occur up to `k` times?
3. The text arrives in chunks and does not fit in memory. How do you keep the answer current? The tests use a class `LongestUniqueStream` whose method `feed(chunk)` returns the best length so far.
4. What does "character" mean for Unicode text, such as an accented letter or an emoji?
5. Can you use only a constant number of extra variables, with no map and no table?
6. The string is very large and you have many machines. How do you split the work?

## Assumptions

1. The function takes a Python `str` and returns an `int`.
2. The empty string gives 0.
3. Two characters are equal only when their Unicode code points are equal. The comparison is therefore case sensitive, and spaces and punctuation count like letters.
4. The functions accept any `str`, including texts outside the stated limits. Only `longest_unique_length_ascii` restricts the input, and it raises `ValueError` for a character outside ASCII.
5. `answer_for_line` removes one line ending, which is `\n` or `\r\n`. It keeps leading and trailing spaces, because a space is a printable character. A line break anywhere else raises `ValueError`, because the input is then more than one line. A `\r` counts as a line break here.
6. A tie does not change the length. When the text is returned, the leftmost longest piece wins. The empty string returns the empty string.
7. Two equal neighbors can never share a piece. The next piece may start at the second one of the pair.
8. For the version with `k` copies, `k = 0` gives 0 because only the empty piece is legal. A negative `k` raises `ValueError`.
9. In the stream version, a chunk may be empty and a piece may cross chunk borders. An empty chunk leaves the answer unchanged.
