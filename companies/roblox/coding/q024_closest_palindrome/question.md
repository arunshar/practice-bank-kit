# q024: Closest palindrome to a number

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Roblox interview. Only a one-line summary was available. The input is an integer written as a string. The task is to find the palindrome closest to it, and the input itself is not a valid answer. The listing links the question to LeetCode 564. It shows no signature, example, limit, tie rule, variant or follow-up. The rules below follow the standard form of that problem, and I filled the remaining gaps.

## Problem

You receive a whole number, zero or larger, as a string of decimal digits `n`. A number is a palindrome when its digits read the same from left to right and from right to left.

Find the palindrome that is nearest to `n` and is not `n` itself. The distance between two numbers is the absolute value of their difference. When two palindromes are equally near, choose the smaller one. Return the answer as a string.

Write `closest_palindrome(n)`.

## Examples

The source gives no example. Examples 1 and 2 are the known examples of the standard problem, and I wrote the others.

| # | `n` | Result | What it covers |
|---|---|---|---|
| 1 | `"123"` | `"121"` | 121 is 2 away and 131 is 8 away |
| 2 | `"1"` | `"0"` | 0 and 2 are both 1 away, so the smaller one wins |
| 3 | `"128"` | `"131"` | the answer is above `n` |
| 4 | `"33"` | `"22"` | `n` is a palindrome, and 22 and 44 tie |
| 5 | `"1000"` | `"999"` | the answer has fewer digits, and 1001 ties |
| 6 | `"999"` | `"1001"` | the answer has more digits |
| 7 | `"1992"` | `"1991"` | 1991 is 1 away and 2002 is 10 away |
| 8 | `"0"` | `"1"` | nothing is below zero |

## Constraints

The source states no limits. These follow the standard problem, except that I also allow `"0"`.

- `1 <= len(n) <= 18`
- `n` holds only the digits 0 to 9.
- `n` has no leading zeros, except that `"0"` itself is allowed.

## Variants

The summary describes none. These are mine.

1. **Strictly larger:** Write `next_palindrome(n)`, which returns the smallest palindrome above `n`. For example, `"808"` gives `"818"`, and `"999"` gives `"1001"`.
2. **Strictly smaller:** Write `previous_palindrome(n)`, which returns the largest palindrome below `n`, or `None` when there is none. For example, `"1000"` gives `"999"`, and `"0"` gives `None`.
3. **At or above:** Write `smallest_palindrome_at_least(n)`. Here `n` itself counts. For example, `"808"` gives `"808"`, and `"123"` gives `"131"`.
4. **Report ties:** Write `closest_palindromes(n)`, which returns a list. It holds both palindromes, smaller first, when they are equally near, and one palindrome otherwise. For example, `"10"` gives `["9", "11"]`, and `"123"` gives `["121"]`.

## Follow-ups

The source shows none. These are mine.

1. How would you test this function, and which inputs break a first draft?
2. For which inputs does the answer have a different number of digits than `n`?
3. What changes in a language with fixed-width numbers, or when the string has 10,000 digits?
4. How would you return the `k` nearest palindromes?
5. What changes in another base, such as binary?
6. What if `n` can be negative?

## Assumptions

- **Tie rule:** The smaller palindrome wins. The summary does not say this, so confirm it in the interview. The rule comes from the standard problem.
- **Input that is a palindrome:** `n` itself does not count, because the summary asks for a different integer. `"11"` gives `"9"`.
- **Zero and single digits:** `"0"` and every other single digit are palindromes.
- **Negative numbers:** The input is never negative, and no negative number counts as a palindrome. `"0"` therefore gives `"1"`.
- **Return type:** The answer is a string without leading zeros, except for `"0"` itself.
- **Bad input:** An empty string, a leading zero such as `"012"`, a sign, a space, a decimal point or a character outside the ten ASCII digits raises `ValueError`. A value that is not a string raises `ValueError` too.
- **Length:** The code accepts strings longer than 18 digits, because nothing in the task depends on that limit.
