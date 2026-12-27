# s021: Palindrome number, then the next greater palindrome

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** Hiring Event coding round, 45 min | **Reported month:** untagged | **Mentions:** 2 | **Difficulty:** medium

**Source:** reported Microsoft interviews (undated). Only a short listing summary was available. It gives the two tasks and the rule against strings in part 1. The function names, the limits and every example below are mine. The trend guide says that this question did not reappear from May to October 2026.

## Problem

This round has two parts. A number is a palindrome when its decimal digits read the same from left to right and from right to left.

**Part 1:** You receive an integer `x`. Decide whether it is a palindrome. You may not convert the number to a string.

```text
is_palindrome_number(x: int) -> bool
```

**Part 2:** You receive an integer `x`. Return the smallest palindrome that is strictly greater than `x`. When `x` is a palindrome itself, the answer is still a larger number.

```text
next_greater_palindrome(x: int) -> int
```

## Examples

The source shows no examples. All of these are mine.

| `x` | `is_palindrome_number(x)` | `next_greater_palindrome(x)` |
|---|---|---|
| `0` | `True` | `1` |
| `9` | `True` | `11` |
| `10` | `False` | `11` |
| `121` | `True` | `131` |
| `123` | `False` | `131` |
| `1000` | `False` | `1001` |
| `1221` | `True` | `1331` |
| `1992` | `False` | `2002` |
| `999` | `True` | `1001` |
| `-121` | `False` | `0` |

## Constraints

The source gives no limits. These are my working limits:

- `x` fits in a signed 64-bit integer, so it has at most 19 digits.
- A solution to part 2 that checks one number after another is too slow at that size.
- The functions have no effect other than their return value.

## Variants

The source shows no variants. These two are mine, and both are natural extensions.

1. **Very long numbers:** The number arrives as a string of digits that may be far longer than any machine integer. Write `next_greater_palindrome_digits(digits: str) -> str`. It returns the smallest palindrome strictly greater than the number, also as a string. For example, `"1992"` gives `"2002"`, and `"999"` gives `"1001"`.
2. **The other direction:** Write `previous_smaller_palindrome(x: int) -> Optional[int]`. It returns the largest palindrome strictly below `x`, or `None` when there is none. For example, `1000` gives `999`, `121` gives `111`, and `0` gives `None`.

## Follow-ups

The source shows no follow-ups. These are mine, and an interviewer could reasonably ask them.

1. What could go wrong in both parts in a language with fixed 32-bit or 64-bit integers?
2. When does the answer to part 2 have more digits than the input?
3. How would you find the palindrome closest to `x` on either side?
4. How would you list every palindrome between two numbers?
5. What changes in another base, such as binary?
6. How would you test part 2?

## Assumptions

- **Negative numbers in part 1:** A negative number is not a palindrome, because the minus sign has no partner. The source does not state this, and it is the usual rule.
- **Negative numbers in part 2:** The smallest palindrome of all is `0`, so every negative `x` gives `0`.
- **Zero and single digits:** Each number from `0` to `9` is a palindrome.
- **Trailing zeros:** Numbers have no leading zeros, so `10` is not a palindrome, and neither is any other positive number that ends in `0`.
- **Strictly greater:** A palindromic `x` never returns itself in part 2.
- **String rule:** The source bans string conversion in part 1 only. The integer code here avoids it in part 2 as well. Variant 1 has string input, so the ban does not apply there.
- **Size:** The Python functions also accept integers beyond 64 bits.
- **Wrong type:** The integer functions raise `TypeError` for a value that is not an `int`, and also for a `bool`.
- **Bad digit strings:** Variant 1 raises `ValueError` for an empty string, a sign, a space, a leading zero (except `"0"` itself) or any character outside the ten ASCII digits. It raises `TypeError` when the input is not a string.
