# s094: Add two large numbers given as strings

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged, filed here under Software Engineer | **Level:** not stated | **Round:** not stated | **Reported month:** not stated | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (no month shown). Only a title was available, and it says to add two large numbers. It does not say that the inputs are strings. The statement, the rules, the examples, the variants and the follow-ups in this file follow the standard form of the problem and were written for this bank. The answer builds on the signed addition entry in the ByteDance bank.

## Problem

Write `add_large(a, b) -> str`. Each argument is a string that holds one non-negative decimal integer. The function returns the sum as a decimal string.

- Every character of an input is a digit from `0` to `9`.
- The numbers can be far too long for a 64-bit integer.
- The code must not turn a whole input into a built-in number, and it must not use a big-integer library.
- An input may have extra leading zeros, and they do not change its value.
- The result has no extra leading zeros, and zero is written as `0`.

## Examples

The source shows no example. All of these are mine.

| `a` | `b` | Output | What it checks |
|---|---|---|---|
| `"123"` | `"456"` | `"579"` | no carry |
| `"958"` | `"67"` | `"1025"` | different lengths and a new top digit |
| `"999"` | `"1"` | `"1000"` | a carry through every column |
| `"0"` | `"0"` | `"0"` | zero |
| `"00012"` | `"8"` | `"20"` | extra leading zeros in an input |
| `"9223372036854775807"` | `"1"` | `"9223372036854775808"` | one more than the largest signed 64-bit integer |

## Constraints

- The source gives no limits. Expect inputs with many thousands of digits.
- Converting one character to its digit value is allowed. Converting a whole input is not.

## Variants

The source reports no variants. These four are mine, and `solution.py` has code for each one.

1. **Signed numbers:** Write `add_signed(a, b)`. An input may now start with `-`, and the result is never `-0`. For example, `"-123"` and `"456"` give `"333"`, `"1000"` and `"-1"` give `"999"`, and `"5"` and `"-5"` give `"0"`.
2. **Subtraction:** Write `subtract_signed(a, b)`, which returns `a - b` under the rules of variant 1.
3. **Blocks of digits:** Write `add_signed_blocks(a, b, block_digits=9)`. It gives the same answers as variant 1 but handles `block_digits` digits per step. Here a block of digits may be converted to a machine integer. An input that fits in one block is then converted whole, so ask whether that is allowed.
4. **Many numbers:** Write `sum_signed(numbers)`, which adds a whole collection of signed numbers. The time should grow linearly with the total length of the inputs.

## Follow-ups

The source reports no follow-ups. These are mine.

1. Python integers have no size limit. Why not return `str(int(a) + int(b))`?
2. The two numbers arrive as linked lists of digits. What changes?
3. The numbers do not fit in memory, and their digits arrive with the most significant digit first. What changes?
4. How would you support another base, or decimal fractions such as `12.75`?
5. How would you multiply two such numbers?
6. What changes in C++, C# or Java?

## Assumptions

The title leaves almost everything open. This entry makes the following choices.

- **Input type:** Both arguments are Python strings. Any other type raises `ValueError`.
- **Sign:** The base problem takes non-negative integers only, so `-` raises `ValueError` there. Variants 1 to 4 allow one leading `-`. A leading `+` raises `ValueError` everywhere.
- **Zero length:** An empty string raises `ValueError`, and so does a lone `-`. It is not treated as zero.
- **Other characters:** Spaces, a decimal point, underscores and non-ASCII digits raise `ValueError`.
- **Leading zeros:** They are legal in every input and never appear in a result.
- **Zero with a sign:** In the variants, `-0` and `-000` are legal inputs with the value zero.
- **Ties:** Two numbers with equal size and opposite signs give `"0"`.
- **Block size:** Variant 3 accepts whole block sizes from 1 to 18. Any other value raises `ValueError`.
- **Empty collection:** Variant 4 returns `"0"` when there are no numbers.
