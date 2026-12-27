# b038: Count pairs of numbers that are digit rotations

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** summer intern | **Round:** online assessment | **Reported month:** Sep 2026 (the assessment was in late Aug 2026) | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Sep 2026). A full question page and a short listing card were available.

## Problem

You receive an array `a` of positive integers. To rotate a number, cut some digits off its right end and place them, in the same order, in front of the digits that remain. Cutting zero digits is allowed, so every number is a rotation of itself.

Count the index pairs `(i, j)` with `i < j` where `a[i]` and `a[j]` have the same number of digits and each one is a rotation of the other. Pairs are counted by position. Two positions that hold the same value therefore form a pair.

Write `count_rotation_pairs(a) -> int`.

## Examples

This example comes from the source:

| a | result | pairs of positions |
|---|---|---|
| `[13, 5604, 31, 2, 13, 4560, 546, 654, 456]` | `5` | (0, 2), (0, 4), (2, 4), (1, 5), (6, 7) |

The source also explains two pairs that do not count in this array:

- 546 and 456 do not match. The only rotations of 546 are 546, 654 and 465.
- 4560 and 456 do not match, because one has four digits and the other has three.

These examples are mine:

| a | result | what it covers |
|---|---|---|
| `[7]` | `0` | one element cannot form a pair |
| `[7, 7, 7]` | `3` | equal values at different positions |
| `[1, 10, 100]` | `0` | different digit counts |
| `[1212, 2121, 1212]` | `3` | a repeating digit pattern, where each pair counts once |
| `[1002, 2100, 210, 21]` | `1` | zeros inside a number, where only 1002 and 2100 match |
| `[123, 321]` | `0` | a reversal is not a rotation here |

## Constraints

- $1 \le$ `len(a)` $\le 100000$
- $1 \le$ `a[i]` $\le 1000000000$

## Variants

The source shows no variant. These three are mine, for extra practice:

1. **Return the groups:** Write `rotation_groups(a) -> list[list[int]]`. It returns the positions of the numbers that are rotations of each other. Leave out groups with one member, keep positions in increasing order, and order the groups by their first position. The source example gives `[[0, 2, 4], [1, 5], [6, 7]]`.
2. **Different values only:** Write `count_distinct_value_pairs(a) -> int`. It counts pairs of two different values that are rotations of each other, and each pair of values counts once however often the values appear. The source example gives `3`, for 13 with 31, 5604 with 4560, and 546 with 654.
3. **Very long numbers:** Write `count_rotation_pairs_long(numerals) -> int`. Each number arrives as a decimal string that can have 100000 digits. The work per number must be linear in its number of digits.

## Follow-ups

The source shows no follow-up question. These are mine, and the first one builds on a warning in the source's notes:

1. How large can the answer be, and which type would you use in C++ or Java?
2. Can you avoid strings and use only integer arithmetic?
3. How would you handle numbers that arrive one at a time, with the current count needed after each one? The tests use a class `RotationPairCounter`. Its method `add(value)` returns the total so far, and its attribute `pairs` holds the same total.
4. How would you split the work when the array does not fit on one machine?
5. Which tests would you write?

## Assumptions

- **Empty array:** The constraints exclude it, but this entry returns `0`.
- **Input checks:** A value that is not an integer, or is below 1, raises `ValueError`. A boolean counts as a non-integer here.
- **Upper limits:** The code does not reject a longer array or a larger value, because the method stays correct. Python's `str` refuses integers above its digit limit (4300 by default) with a `ValueError`, so longer numbers need variant 3.
- **Zeros after a rotation:** A rotation is a row of digits with a fixed width. Rotating 4560 once gives the four digits 0456. That is not the number 456, so 4560 and 456 do not match.
- **Equal values:** They match by the zero-digit rotation, and each pair of positions counts once. A number is never paired with its own position.
- **Repeating patterns:** 1212 becomes 2121 by cutting one digit or three digits. The pair still counts once.
- **Strings in variant 3:** Each string must hold only the ASCII digits 0 to 9, must not be empty, and must not start with 0. Anything else raises `ValueError`.
- **Input order:** No function changes its input.
