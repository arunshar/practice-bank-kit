# b068: Largest number below N from allowed digits

**Metadata:** kind coding | topic backtracking and recursion | role SWE | level untagged | round 60 minute slot | reported month not shown | mentions 1 | difficulty hard

**Source:** This is a reported ByteDance interview (month not shown). Only a short summary with one example was available. This problem has no single standard form, so the Assumptions section fills each gap with a stated choice.

## Problem

You receive an integer `N` and a set `A` of decimal digits. You can use each digit of `A` as many times as you like, and you do not have to use all of them.

Build the largest integer that is strictly smaller than `N` and whose decimal digits all belong to `A`. The answer can have fewer digits than `N`.

The summary did not say what to return when no such number exists. This bank returns `-1`.

## Examples

The first example comes from the source. All of the others were written for this bank.

| `N` | `A` | Answer | Reason |
|---|---|---|---|
| `23415` | `{2, 4, 9}` | `22999` | Source example. No valid number lies between `22999` and `23415`. |
| `4429` | `{2, 4, 9}` | `4424` | No valid number lies between `4424` and `4429`. |
| `4422` | `{2, 4, 9}` | `4299` | No valid number lies between `4299` and `4422`. |
| `2212` | `{2, 4, 9}` | `999` | No four-digit answer exists, so the answer is shorter. |
| `999` | `{9}` | `99` | The answer must be strictly smaller than `N`. |
| `100` | `{0, 1}` | `11` | A leading zero is not allowed. |
| `1000` | `{0}` | `0` | Zero is the only number that can be written. |
| `7` | `{7}` | `-1` | No valid number is below 7. |

## Constraints

The source gave no limits. These limits were chosen for this bank.

- `N` is a non-negative integer.
- `A` holds from 0 to 10 digits, and each one is from 0 to 9.
- Aim for time linear in the number of digits of `N`. A loop that counts down from `N` is too slow for large values.

## Variants

The source listed no variant. These six are natural changes to the problem and were added for this bank.

1. **Digit string:** `N` arrives as a string with up to hundreds of thousands of digits. Return a string, or `None` when no answer exists.
2. **At most N:** The answer can also be equal to `N`.
3. **Smallest number above N:** Return the smallest valid number that is strictly larger than `N`.
4. **Limited digits:** `A` becomes a list of digit tiles, and each tile can be used at most once. Repeated digits are separate tiles.
5. **Signed numbers:** Both `N` and the answer can be negative, and a minus sign is free to use.
6. **Count them:** Return how many valid non-negative numbers are strictly smaller than `N`.

## Follow-ups

The source listed no follow-up. An interviewer could reasonably ask these questions, which were written for this bank.

1. The problem looks like it needs backtracking. Why is one pass enough?
2. How would you list the `k` largest valid numbers below `N`, or jump straight to the `k`-th one?
3. What changes if the numbers are written in base `B`?
4. What would you change to answer many queries with the same digit set?
5. How would you test this function?

## Assumptions

- **No answer:** The base function returns `-1`. Variant 1 and variant 5 return `None`, because variant 5 can have `-1` as a real answer.
- **Strictness:** A number equal to `N` does not count in the base problem. It counts only in variant 2.
- **Leading zeros:** A number with two or more digits cannot start with 0. The number zero is written as the single digit `0`, so it is valid only when 0 is in `A`.
- **Range of N:** `N = 0` is allowed and has the answer `-1`. A negative `N` raises `ValueError`, except in variant 5. The answer is non-negative, except in variant 5.
- **Type of N:** `N` is an integer in the base problem and a digit string in variant 1.
- **Digit string format:** The string holds ASCII digits only and has no leading zero, except for `"0"` itself. Any other string raises `ValueError`.
- **Digit set:** The order and repeats of `A` do not matter, except in variant 4. An empty set is allowed and gives no answer. An entry that is not an integer from 0 to 9 raises `ValueError`.
- **Booleans:** `True` and `False` are rejected as digits and as `N`, although Python treats them as integers.
- **Variant 3:** The answer is `-1` only when `A` has no nonzero digit.
- **Variant 5:** Zero has no sign, so `-0` is the same number as `0`.
- **Variant 6:** The count covers the range from 0 to `N - 1`, and it includes 0 only when 0 is in `A`.
