# q010: Count pairs of integers that are digit rotations of each other

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** intern | **Round:** online assessment on CodeSignal, two questions in 50 minutes | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Roblox interview (Aug 2026). A full question page and a short listing card were available. The answer is reused from the ByteDance bank (b038) and changed to fit this report.

## Problem

You receive an array `a` of integers. To rotate a number, cut some digits off one end of its decimal form and attach them, in the same order, to the other end. Two numbers form a cyclic pair when they have the same number of digits and a rotation of one gives the other.

Count the index pairs `(i, j)` with `i < j` where `a[i]` and `a[j]` form a cyclic pair. Each such pair counts once.

The assessment names the function `solution(A)`. This entry calls it `count_rotation_pairs(a) -> int`, because the file is already named `solution`.

The report adds a speed requirement. Checking every pair of numbers was too slow for the hidden tests. The expected running time is linear in the total number of digits in the input.

## Examples

This example is the only one in the source:

| a | result | reason |
|---|---|---|
| `[1001, 1100, 110, 11]` | `1` | Only 1001 and 1100 match. The numbers 110 and 11 look alike, but they have three and two digits. |

These examples are mine:

| a | result | what it covers |
|---|---|---|
| `[]` | `0` | an empty array |
| `[7]` | `0` | one element cannot form a pair |
| `[7, 7, 7]` | `3` | equal values at different positions |
| `[1, 10, 100]` | `0` | different digit counts |
| `[1212, 2121, 1212]` | `3` | a repeating digit pattern, where each pair counts once |
| `[1002, 2100, 210, 21]` | `1` | zeros inside a number, where only 1002 and 2100 match |
| `[123, 321]` | `0` | a reversal is not a rotation here |
| `[0, 0, 10]` | `1` | zero is a number with one digit |

## Constraints

- The source shows no limit on the array length or on the values.
- This entry assumes up to 100000 numbers and values of at least 0.

## Variants

The source shows no variant. These three are mine, for extra practice:

1. **Different values only:** Write `count_distinct_value_pairs(a) -> int`. It counts pairs of two different values that form a cyclic pair. Each pair of values counts once, however often the values appear. The source's wording asks for "distinct" pairs, so this is the other way to read it. The source example gives `1`, and `[13, 13, 31, 31]` also gives `1`.
2. **Return the groups:** Write `rotation_groups(a) -> list[list[int]]`. It returns the positions of the numbers that are rotations of each other. Leave out groups with one member, keep positions in increasing order, and order the groups by their first position. The source example gives `[[0, 1]]`.
3. **Very long numbers:** Write `count_rotation_pairs_long(numerals) -> int`. Each number arrives as a decimal string that can have 100000 digits. The work must stay linear in the total number of digits.

## Follow-ups

The source shows no follow-up question. These are mine:

1. How large can the answer be, and is the 32-bit `int` return type of the assessment large enough?
2. Can you avoid strings and use only integer arithmetic? The tests call `count_rotation_pairs_no_text(a) -> int`.
3. How would you handle numbers that arrive one at a time, with the current count needed after each one? The tests use a class `RotationPairCounter`. Its method `add(value)` returns the total so far, and its attribute `pairs` holds the same total.
4. How would you split the work when the array does not fit on one machine?
5. Which cases would you test before you submit, given that hidden tests decide the result?

## Assumptions

- **Distinct pairs:** The source counts index pairs. Two positions that hold the same value therefore form a pair, because rotating by zero digits is allowed. Variant 1 covers the other reading.
- **Own position:** A number is never paired with its own position.
- **Empty array:** The result is `0`.
- **Zero:** The value 0 is allowed and has one digit. It matches only another 0.
- **Negative numbers:** The source does not mention them. This entry raises `ValueError` for them.
- **Input types:** A value that is not an integer raises `ValueError`. A boolean counts as a non-integer here.
- **Zeros after a rotation:** A rotation keeps its full width. Rotating 110 can give the three digits 011. That is not the number 11, so 110 and 11 do not match.
- **Repeating patterns:** 1212 becomes 2121 by cutting one digit or three digits. The pair still counts once.
- **Very large integers:** Python's `str` refuses integers above its digit limit (4300 by default) with a `ValueError`. Longer numbers need variant 3.
- **Strings in variant 3:** Each string must be non-empty and hold only the ASCII digits 0 to 9. It must not start with 0, except for the string `"0"` itself. Anything else raises `ValueError`.
- **Input order:** No function changes its input.
