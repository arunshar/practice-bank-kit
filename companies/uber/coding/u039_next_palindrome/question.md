# u039: Smallest palindrome at or above a number

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SDE | **Level:** not given | **Round:** technical phone screen | **Reported month:** Sep 2026 (the post covers an interview from Apr to Jun 2026) | **Mentions:** 1 | **Difficulty:** untagged

This is a reported Uber interview (Sep 2026). The candidate wrote two short paragraphs, and the full statement on the page was rebuilt from them. The page links the question to LeetCode 564, but the task is simpler than that problem. The candidate reports a pass.

## Problem

You receive a whole number, zero or larger, as a string of decimal digits `n`. A number is a palindrome when its digits read the same from left to right and from right to left.

Return the smallest palindrome that is not below `n`, also as a string. When `n` is a palindrome already, the answer is `n` itself.

Try to work without turning the whole string into an integer.

Write `smallest_palindrome_at_least(n)`.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 8 were written for this bank.

| # | `n` | Result | Origin |
|---|---|---|---|
| 1 | `"123"` | `"131"` | source |
| 2 | `"12932"` | `"13031"` | source |
| 3 | `"808"` | `"808"` | source |
| 4 | `"0"` | `"0"` | bank |
| 5 | `"10"` | `"11"` | bank |
| 6 | `"1000"` | `"1001"` | bank |
| 7 | `"1992"` | `"2002"` | bank |
| 8 | `"999"` | `"999"` | bank |

## Constraints

- `1 <= len(n) <= 18`
- `n` holds only the digits 0 to 9.
- `n` has no leading zeros, except that `"0"` itself is allowed.

These limits come from the source.

## Variants

Variant 1 is the original problem that the source names. Variant 2 follows the candidate's own wording. Variants 3 and 4 were added for practice.

1. **Closest palindrome (LeetCode 564):** Return the palindrome nearest to `n` on either side, not counting `n` itself. When two are equally near, return the smaller one. Write `closest_palindrome(n)`. For example, `"123"` gives `"121"`, and `"1"` gives `"0"`.
2. **Strictly larger, or stay put (candidate's wording):** The candidate says that only larger numbers counted, and that the current number came back when there was none. Without an upper limit there is always a larger palindrome, so this bank adds one. Write `next_palindrome_within(n, limit)`. It returns the smallest palindrome that is above `n` and at most `limit`, or `n` when there is none. For example, `("123", "130")` gives `"123"`, and `("123", "131")` gives `"131"`.
3. **Strictly larger (bank):** Write `next_palindrome(n)`, which returns the smallest palindrome above `n`. For example, `"808"` gives `"818"`, and `"999"` gives `"1001"`.
4. **Strictly smaller (bank):** Write `previous_palindrome(n)`, which returns the largest palindrome below `n`, or `None` when there is none. For example, `"1000"` gives `"999"`, and `"0"` gives `None`.

## Follow-ups

The source lists no separate follow-up questions. It says only that the interviewer pointed out bugs, which the candidate then fixed. These likely follow-ups were added for practice.

1. How would you test this function, and which inputs break a first draft?
2. When can the answer have more digits than the input?
3. Why does the task ask you not to convert the string to an integer?
4. How do you list every palindrome between two numbers?
5. How do you count the palindromes between two numbers without listing them?
6. What changes in another base, such as binary?

## Assumptions

- **Palindromic input:** The base function returns `n` unchanged. The rebuilt statement says this and example 3 shows it. The candidate's own words say "larger", so confirm the rule in the interview. Variants 2 and 3 cover the strict reading.
- **Zero:** `"0"` is a palindrome, and so is every other single digit.
- **Leading zeros:** An input such as `"012"` raises `ValueError`. No result has a leading zero except `"0"`.
- **Bad input:** An empty string, a sign, a space, a decimal point or a digit outside the ten ASCII digits raises `ValueError`. A value that is not a string raises `ValueError` too.
- **Length:** The code accepts strings longer than 18 digits, because nothing in the task depends on that limit.
- **Tie in variant 1:** The smaller palindrome wins, as in LeetCode 564. `"10"` is 1 away from both 9 and 11, so the answer is `"9"`.
- **Input equal to a palindrome in variant 1:** `n` itself does not count, so `"11"` gives `"9"`.
- **Limit in variant 2:** `limit` is inclusive and follows the same format rules as `n`. When `limit` is at or below `n`, the result is `n`.
