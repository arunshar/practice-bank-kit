# s056: Multiply two large integers given as strings

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** Hiring Event coding round (45 min) | **Reported month:** untagged | **Difficulty:** medium | **Mentions:** 1 (single report)

**Source:** a reported Microsoft interview (month not shown). Only a title and a short summary were available. The title names LeetCode 43. The summary gives the task, the ban on big integer types, and the fact that a complexity follow-up is expected. This file fills in the exact rules from the common form of the problem and lists each choice under Assumptions.

## Problem

You receive two non-negative whole numbers, `a` and `b`. Each one is a string of decimal digits, and it may be far too long for a machine integer.

Write `multiply_strings(a, b)` that returns the exact product as a string of decimal digits. The result has no extra zeros at the front, and a product of zero is the single character `"0"`.

You may not use a big integer type or library, and you may not turn a whole input into one number. Arithmetic on small numbers that fit in a machine word is fine.

## Examples

The source shows no example. All examples in this file were written for this bank.

| `a` | `b` | Result | What it shows |
|---|---|---|---|
| `"2"` | `"3"` | `"6"` | one digit each |
| `"123"` | `"456"` | `"56088"` | several digits with carries |
| `"99"` | `"99"` | `"9801"` | the longest result for two digits by two digits |
| `"10"` | `"10"` | `"100"` | a shorter result for the same input lengths |
| `"0"` | `"98765"` | `"0"` | a zero input |
| `"007"` | `"08"` | `"56"` | zeros at the front of the inputs |

## Constraints

- The source gives no limits. This bank uses lengths from 1 to about 1,000 digits for the base problem.
- The two lengths may differ.
- Every intermediate number must fit in a 64-bit integer, so that the method would also work in C++, C# or Java.

## Variants

The source lists none. This bank adds two that an interviewer could reasonably ask for.

1. **Signed inputs:** `multiply_signed(a, b)` accepts an optional single `-` at the front of each number. The result carries a `-` only when it is negative.
2. **Very long inputs:** `multiply_large(a, b)` follows the same rules as `multiply_strings`, but the inputs can have tens of thousands of digits. It should do clearly less work than the base method at that size.

## Follow-ups

The first one comes from the source. The others were written for this bank.

1. What are the time and space costs of your solution, in terms of both lengths?
2. Can you do better when the numbers are very long?
3. How would you make the simple method faster without changing its growth rate?
4. How large can an intermediate value get, and can it overflow?
5. How would you test this without a big integer type?

## Assumptions

- **Signs:** The source does not say whether signs can appear. The base function accepts digits only, and it raises `ValueError` for a sign. The signed variant handles `-`.
- **Plus sign:** Both functions reject a leading `+`.
- **Leading zeros:** Inputs may have them, and the result never does. `"000"` means zero.
- **Negative zero:** The signed variant accepts `"-0"` as zero, and it never returns `"-0"`.
- **Bad input:** An empty string, a lone `-`, a space, a decimal point or a non-string value raises `ValueError`. Only the ten ASCII digits count as digits.
- **Zero with bad input:** Both inputs are checked before any work, so `"0"` times `"x"` raises `ValueError`.
- **Small conversions:** Turning one digit or a short fixed-size group of digits into a number is allowed.
