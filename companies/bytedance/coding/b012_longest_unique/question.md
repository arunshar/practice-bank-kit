# b012: Longest substring with all distinct characters

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE, including USDS. **Level:** untagged. **Round:** phone screen and onsite coding. **Difficulty:** medium. **Reported month:** Sep 2026. **Mentions:** 2.

**Source:** a reported ByteDance interview (Sep 2026). Three source items were merged. One is a short listing card, one is a question page that leaves the contract open, and one is an experience report that gives the input format, the limits and the examples. The text of that experience report names other problems, so nobody has confirmed that this question was asked in that interview.

## Problem

You receive a string `s`. Find the longest contiguous piece of `s` in which every character occurs only once, and return the length of that piece.

A piece must be contiguous. You cannot skip characters in the middle to avoid a repeat.

The experience report frames the task as a small program. The program reads one line that holds `s`, and it prints one integer. The question page gives no function signature, so you may agree on one with the interviewer.

Function names that the tests of this bank use:

- `longest_unique_length(s)` returns the length.
- `answer_for_line(line)` returns the length for one raw input line, which may still end with a line break.

## Examples

These three examples come from the experience report:

| `s` | Answer | Reason |
|---|---|---|
| `abcabcbb` | 3 | The piece `abc` has three different characters. |
| `bbbbb` | 1 | Any two neighbors are equal. |
| `pwwkew` | 3 | The piece `wke` works. The letters `pwke` are not contiguous in `s`, so they do not count. |

These examples are mine:

| `s` | Answer | Reason |
|---|---|---|
| (empty) | 0 | There is no character to pick. |
| (one space) | 1 | A space is a character. |
| `abba` | 2 | The best pieces are `ab` and `ba`. |
| `dvdf` | 3 | The best piece is `vdf`. |
| `tmmzuxt` | 5 | The best piece is `mzuxt`. |
| `aA` | 2 | Upper case and lower case are different characters. |

## Constraints

- The experience report gives a length from 0 to $10^5$, so the empty string is a legal input.
- The experience report allows any printable ASCII character, which includes the space.
- The question page and the listing card give no limits and no character set. Ask about both.

## Variants

The sources show no variant. I added these four for practice, and the tests cover them:

1. **Second version:** `longest_unique_length_alt(s)` solves the base problem with a different way to maintain the state. The question page advises candidates to practice two versions.
2. **ASCII only with a fixed amount of memory:** `longest_unique_length_ascii(s)` accepts only the 128 ASCII characters and uses extra memory that does not grow with the input or with the number of different characters.
3. **Return the piece:** `longest_unique_substring(s)` returns the text of the longest piece. The leftmost piece wins a tie.
4. **At most k copies:** `longest_at_most_k_copies(s, k)` returns the length of the longest piece in which no character occurs more than `k` times. The base problem is the case `k = 1`.

## Follow-ups

The sources show no follow-up. I wrote these as likely next questions:

1. How do you return the piece itself, and which one do you return on a tie?
2. What changes when each character may occur up to `k` times?
3. The text arrives in chunks and does not fit in memory. How do you keep the answer current? The tests use a class `LongestUniqueStream` whose method `feed(chunk)` returns the best length so far.
4. What does "character" mean for Unicode text, such as an accented letter or an emoji?
5. Can you use only a constant number of extra variables, with no map and no table?
6. The string is very large and you have many machines. How do you split the work?

## Round notes

- **Shared hour:** In a USDS first round, this problem came in the same hour as the course prerequisites problem that returns an order (b002). The source advises finishing this one quickly, so that time is left for the second problem.

## Assumptions

1. The function takes a Python `str` and returns an `int`. The program form reads one line and prints that integer.
2. The empty string gives 0.
3. Two characters are equal only when their Unicode code points are equal. The comparison is therefore case sensitive, and spaces and punctuation count like letters.
4. The base functions accept any `str`, because the character set in the interview is not known. Only `longest_unique_length_ascii` restricts the input, and it raises `ValueError` for a character outside ASCII.
5. `answer_for_line` removes one line ending, which is `\n` or `\r\n`. It keeps leading and trailing spaces, because a space is a printable character. A line break anywhere else raises `ValueError`, because the input is then more than one line.
6. A tie does not change the length. When the text is returned, the leftmost longest piece wins. The empty string returns the empty string.
7. Two equal neighbors can never share a piece. The next piece starts at the second one of the pair.
8. For the version with `k` copies, `k = 0` gives 0 because only the empty piece is legal. A negative `k` raises `ValueError`.
9. In the stream version, a chunk may be empty and a piece may cross chunk borders. An empty chunk leaves the answer unchanged.
