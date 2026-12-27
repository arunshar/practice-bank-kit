# f034: Happy number check

**Metadata:** kind coding, topic two pointers and sliding window, role SWE, level not stated, round phone screen and onsite coding, difficulty easy, reported Jun 2026, 1 mention, reported frequency single report.

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available.

## Problem

Start with a positive integer. Add up the squares of its decimal digits, and use that sum as the next number. Keep doing this.

Some starts arrive at 1, and such a number is called happy. Every other start ends up going around a loop of values that does not contain 1, and such a number is not happy.

Write `is_happy(n)`, which returns `True` when `n` is happy and `False` when it is not.

`digit_square_sum(n)` does one replacement, and it is also part of the exercise.

## Examples

The first two examples come from the source. The other three are mine.

| Input | Output | Values along the way |
| --- | --- | --- |
| 19 | `True` | 19, 82, 68, 100, 1 |
| 2 | `False` | 2, 4, 16, 37, 58, 89, 145, 42, 20, 4, and so on |
| 1 | `True` | 1 |
| 7 | `True` | 7, 49, 97, 130, 10, 1 |
| 2147483647 | `False` | 2147483647, 260, 40, 16, and then the same loop as for 2 |

The source gives only the answer for input 2, and I added its values.

## Constraints

- $1 \le n \le 2^{31} - 1$. This limit comes from the source.

## Variants

The source lists no separate variant. Variant 1 is the source's follow-up written as a function, and variant 2 is my addition.

1. **Fixed memory:** Write `is_happy_fixed_memory(n)`. It gives the same answers as `is_happy`, but it may keep only a fixed number of integers.
2. **Very long numbers:** Write `is_happy_decimal(text)` for a number that arrives as a string of digits, perhaps a million of them.

## Follow-ups

The first one comes from the source. The others are mine.

1. Can you solve it with $O(1)$ extra space? The report says that the interviewer moves to this after the first version works, so be ready to code it.
2. How do you know that the process ends, and how much memory can your first version use?
3. What would you change if the function were called a very large number of times?
4. How would you test it?

## Assumptions

1. **Base:** Digits are decimal digits.
2. **The number 1:** It is happy, because the process is already at 1.
3. **Bad numbers:** Zero, negative numbers, floats, strings, `None`, `True` and `False` raise `ValueError`. This holds for every function that takes an integer.
4. **Upper limit:** The code accepts integers above $2^{31} - 1$ and still gives the right answer. The limit matters only for the size argument.
5. **Text format:** In variant 2, only the ten ASCII digits are allowed, and leading zeros are fine. An empty string, a sign, a space, a non-ASCII digit, a text with value zero or a non-string raises `ValueError`.
6. **Language:** The source shows Java. I use Python, because the reports say that candidates choose the language in most rounds.
