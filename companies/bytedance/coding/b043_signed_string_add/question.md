# b043: Add two signed integers stored as character arrays

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, full time | **Level:** not stated | **Round:** technical phone screen | **Reported month:** Aug 2026 (interview between Apr and Jun 2026) | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported ByteDance interview (Aug 2026). Only a short outline of the question was available. The candidate described the task in outline, and the detailed rules come from the write-up that carried the report. That write-up is also partial, because it stops after the first example. A separate trend table repeats the title and gives no rules.

## Problem

Write `add_signed(a, b) -> str`. Each input holds one decimal integer as a string or as an array of single characters. The function returns the sum as a decimal string.

- An input may start with `-`. Every other character is a digit from `0` to `9`.
- The inputs can be very long, so the code must not turn a whole input into a built-in number.
- An input may have extra leading zeros, and they do not change its value.
- The result has no extra leading zeros.
- Zero is written as `0`. The function never returns `-0`.

## Examples

This example comes from the source with its result.

| `a` | `b` | Output |
|---|---|---|
| `"123"` | `"456"` | `"579"` |

The source also says that `"00012"` has the value `12` and that `"-00012"` has the value `-12`.

These examples are mine.

| `a` | `b` | Output | What it checks |
|---|---|---|---|
| `"-123"` | `"456"` | `"333"` | different signs, and the positive number is larger |
| `"123"` | `"-456"` | `"-333"` | different signs, and the negative number is larger |
| `"-999"` | `"-1"` | `"-1000"` | a carry that adds a digit |
| `"1000"` | `"-1"` | `"999"` | a borrow that removes a digit |
| `"5"` | `"-5"` | `"0"` | equal magnitudes |
| `"-0"` | `"0"` | `"0"` | a zero with a minus sign |
| `"00012"` | `"-00012"` | `"0"` | leading zeros and equal magnitudes |

## Constraints

- The source says only that the numbers can be very long. It gives no maximum length.
- The code must not convert a whole input to a built-in number type.

## Variants

The source reports no variants. These three are mine, and `solution.py` has code for each one.

1. **Subtraction:** Write `subtract_signed(a, b)`, which returns `a - b` under the same rules.
2. **Blocks of digits:** Write `add_signed_blocks(a, b, block_digits=9)`. It processes $k$ digits per step to do fewer arithmetic steps. Each block still fits in a machine integer. An input with at most $k$ digits then fits in one block, so ask whether the no-conversion rule allows this.
3. **Many numbers:** Write `sum_signed(numbers)`. It adds a whole list of signed numbers in time that is linear in the total input length.

## Follow-ups

The source reports no follow-ups. These are mine.

1. Python integers have no size limit. Why not return `str(int(a) + int(b))`?
2. How would you accept a leading `+` or spaces around the number?
3. The numbers do not fit in memory, and their digits arrive with the most significant digit first. What changes?
4. How would you support decimal fractions such as `-12.75`?
5. How would you multiply two such numbers?
6. What changes in C++ or Java?

## Assumptions

The source leaves several points open. This entry makes the following choices.

- **Input type:** An input is a string, or a list or tuple whose elements are single characters. An element such as `""` or `"12"` raises `ValueError`. The function does not change its inputs.
- **Output type:** The result is a string, as the source states. `list(result)` gives a character array.
- **Plus sign:** A leading `+` raises `ValueError`, because the source allows only `-`.
- **Zero length:** An empty input and a lone `-` raise `ValueError`.
- **Other characters:** Spaces, a second sign, a decimal point and non-ASCII digits raise `ValueError`.
- **Zero with a sign:** `-0` and `-000` are legal inputs with the value zero.
- **Ties:** Two numbers with equal magnitudes and opposite signs give `"0"`.
- **Block size:** Variant 2 accepts block sizes from 1 to 18 digits. Any other size, and any size that is not an integer, raises `ValueError`. The default is 9.
- **Empty list:** Variant 3 returns `"0"` for an empty list.
