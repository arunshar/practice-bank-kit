# b032: Longest palindromic substring, then Manacher's algorithm

**Kind:** coding. **Topic:** dynamic programming on sequences, knapsack and intervals. **Roles:** SWE. **Level:** untagged. **Round:** phone screen and onsite coding (60 min). **Difficulty:** medium. **Reported month:** Aug 2026. **Mentions:** 2.

**Source:** a reported ByteDance interview (Aug 2026). Two source items were merged, a question page and a listing card. Both state the task in a sentence or two. The month comes from the listing card.

## Problem

You receive a string `s`. A palindrome is a string that reads the same from left to right and from right to left. Return a contiguous piece of `s` that is a palindrome and is as long as possible.

Solve it first with any correct method. The interviewer then asks for Manacher's algorithm, which is the first follow-up below.

The report gives no function signature, so you may agree on one with the interviewer. The tests of this bank use these names:

- `longest_palindrome(s)` returns the piece.
- `longest_palindrome_manacher(s)` returns the same piece and answers the first follow-up.

## Examples

The sources show no example. All of these examples are mine:

| `s` | Answer | Reason |
|---|---|---|
| `xnoony` | `noon` | The longest palindrome has an even length. |
| `racecar` | `racecar` | The whole string is a palindrome. |
| `abacdc` | `aba` | The piece `cdc` has the same length, and the leftmost piece wins. |
| `abcd` | `a` | Every single character is a palindrome. |
| `aaaa` | `aaaa` | All characters are equal. |
| `abb` | `bb` | The answer can touch the end of the string. |
| `Abba` | `bb` | Upper case and lower case are different characters. |
| (empty) | (empty) | There is no character to pick. |

## Constraints

- The sources give no length limit and no character set. Ask about both.
- The sources do not say which piece to return on a tie, and they do not say what to return for the empty string. The Assumptions section states my choices.

## Variants

The sources show no variant. They do mention a table version as one way to solve the base problem. I wrote all five variants below for practice, and the tests cover them:

1. **Table version:** `longest_palindrome_dp(s)` solves the base problem with a recurrence and a table.
2. **Every longest piece:** `longest_palindrome_starts(s)` returns the greatest length and the list of all start indexes that reach it, in increasing order.
3. **Count:** `count_palindromic_substrings(s)` returns the number of non-empty palindromic pieces. Equal text at two positions counts twice.
4. **Many range queries:** `PalindromeChecker(s).is_palindrome(left, right)` says whether `s[left:right]` is a palindrome. The end `right` is exclusive. Each query must take constant time after the setup.
5. **Text in chunks:** `PalindromeStream` has a method `feed(chunk)` that returns the greatest length so far, and a method `best()` that returns the piece.

## Follow-ups

This follow-up comes from the sources:

1. Replace your solution with Manacher's algorithm, which runs in linear time. The tests also use `palindrome_radii(items)`. It returns a list of $2n+1$ numbers for a sequence of $n$ items. Entry $c$ is the length of the longest palindrome whose start plus exclusive end equals $c$, and it is 0 when only the empty piece fits.

Question 2 comes from the practice advice of the sources. I wrote the others as likely next questions:

2. Manacher's algorithm has a loop inside a loop. Why is the total time linear?
3. What happens when the separator character also appears in the input?
4. Can you beat quadratic time without Manacher's algorithm?
5. How do you keep the answer current when characters arrive one at a time?
6. What changes when you may skip characters, so that the answer is a subsequence?
7. What does "character" mean for Unicode text, such as an accented letter or an emoji?

## Assumptions

1. The functions take a Python `str` and return a `str`. The piece itself is returned, and its length is not returned separately.
2. The empty string gives the empty string.
3. A single character is a palindrome of length 1, so every non-empty input has an answer of length at least 1.
4. When several longest pieces exist, the leftmost one wins. This rule holds for the base functions and for `PalindromeStream.best()`.
5. Two characters are equal only when their Unicode code points are equal. The comparison is case sensitive, and spaces and punctuation count like letters.
6. Any character may appear in the input. That includes `#`, `^` and `$`, which many versions of Manacher's algorithm reserve.
7. `longest_palindrome_starts("")` gives `(0, [])`. Longest pieces may overlap, and each start index is listed once.
8. The count uses positions and leaves out empty pieces, so the empty string gives 0.
9. An empty range is a palindrome in a range query. A query raises `ValueError` unless `0 <= left <= right <= len(s)`, so a negative index is never read from the end.
10. A chunk of the stream may be empty, and a palindrome may cross chunk borders. An empty chunk leaves the answer unchanged.
