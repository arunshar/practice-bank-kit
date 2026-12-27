# i021: Implement round() on a string, then round to a given precision

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (SWE) and Machine Learning Engineer (MLE) | **Level:** not tagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** May 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Pinterest interview (May 2026). The question page gives both parts, six examples and a list of edge cases. A trend page adds only a title, three keywords and a count of 1.

## Problem

You receive a decimal number written as a string. You must round it without ever turning it into a floating point number. The input and the output are both strings.

1. **Part 1:** Write `round_string(s, mode)`, which returns the integer nearest to `s`. A tie is a number exactly halfway between two integers. The interviewer expects you to ask how to settle ties. The two choices are the even neighbor and the ordinary half-up rule.
2. **Part 2:** Write `round_to(s, p, mode)`, which returns the multiple of `p` nearest to `s`. The string `p` is a power of ten. For example, `"100"` rounds to hundreds and `"0.1"` keeps one decimal.

The source calls these functions `round(s)` and `roundTo(s, p)`. The new names avoid hiding Python's own `round`. The `mode` argument is mine, and it is `HALF_EVEN` (the default) or `HALF_UP`.

## Examples

These rows come from the source. The source leaves the result of `"1e300"` open, so the result shown for it is my choice.

| Call | `HALF_EVEN` | `HALF_UP` |
|---|---|---|
| `round_string("2.5")` | `"2"` | `"3"` |
| `round_string("-.2")` | `"0"` | `"0"` |
| `round_string("2.")` | `"2"` | `"2"` |
| `round_string("1e300")` | `"1"` and then 300 zeros | the same |
| `round_string("999.5")` | `"1000"` | `"1000"` |
| `round_to("12567", "100")` | `"12600"` | `"12600"` |
| `round_to("1234.678", "0.1")` | `"1234.7"` | `"1234.7"` |

These rows are mine.

| Call | `HALF_EVEN` | `HALF_UP` |
|---|---|---|
| `round_string("2.50001")` | `"3"` | `"3"` |
| `round_string("-2.5")` | `"-2"` | `"-3"` |
| `round_string("1.25e1")` | `"12"` | `"13"` |
| `round_to("50", "100")` | `"0"` | `"100"` |
| `round_to("2", "0.1")` | `"2.0"` | `"2.0"` |
| `round_to("9.96", "0.1")` | `"10.0"` | `"10.0"` |
| `round_to("-0.04", "0.1")` | `"0.0"` | `"0.0"` |

## Constraints

- Floating point conversion is not allowed, and this rule comes from the source. I also rule out `decimal` and `fractions`, because they would do the whole task.
- The source names these inputs as ones to settle: a leading `-` or `+`, a leading point (`"-.2"`), a trailing point (`"2."`), scientific notation (`"1e3"`), a value near the top of the float range (`"1e300"`) and the empty string.
- The source gives no length limit. I allow inputs of 100,000 digits and more, and results of up to `MAX_DIGITS` (1,000,000) digits.

## Variants

1. **Round away the last digit (from the source):** A SWE onsite asked for the last digit of a non-negative decimal or integer to be rounded, with many cases and no minus sign. The source gives only this one-line summary and no example. Write `round_last_digit(s, mode)`. In my examples, `"1.26"` gives `"1.3"`, `"1.6"` gives `"2"`, `"127"` gives `"130"` and `"999"` gives `"1000"`.
2. **Both tie rules (from the source):** Support `HALF_EVEN` and `HALF_UP` in every function.

## Follow-ups

The source says that edge cases are pressed hard. The first three questions follow its list, and the others are mine.

1. What do you return for `"-.2"`, `"+7.2"`, `"2."` and `""`?
2. How do you handle `"1e3"` and `"1e300"`? What about `"1e999999999999"`?
3. What happens when the precision is larger than the number, such as `"50"` rounded to `"100"`?
4. Why does Python's `round(2.675, 2)` give `2.67`, while your answer is `"2.68"`?
5. Can you round to one decimal and then round that result to an integer?
6. How would you add other modes, such as floor and ceiling?
7. The digits arrive as a stream that does not fit in memory. What do you need to keep?

## Assumptions

1. **Tie rule:** The default is `HALF_EVEN`, because the source describes Python's `round()`, which works that way. A tie means that the dropped part is exactly half of one unit, so `"2.5000"` is a tie and `"2.50001"` is not.
2. **Negative ties:** `HALF_UP` moves a tie away from zero, so `"-2.5"` gives `"-3"`. Some languages move it toward positive infinity instead, so ask.
3. **Valid input:** The string holds an optional sign, then digits with at most one point, then an optional exponent. At least one digit must stand before or after the point. The exponent is `e` or `E`, an optional sign and at least one digit.
4. **Invalid input:** Everything else raises `ValueError`. This covers the empty string, `"."`, spaces, commas, `"inf"`, `"nan"`, digits outside `0` to `9` and values that are not strings.
5. **Output form:** The result never uses scientific notation, a plus sign or extra leading zeros. A zero result never has a minus sign.
6. **Decimals:** When `p` is below 1, the result shows exactly as many decimals as `p` needs. So `"2"` rounded to `"0.1"` is `"2.0"`.
7. **Precision:** `p` may use any valid form of a positive power of ten, such as `".1"`, `"0.10"` or `"1e2"`. Zero, negative values and values such as `"50"` raise `ValueError`.
8. **Huge results:** `"1e300"` is written out in full. A result with more than `MAX_DIGITS` digits, counted on both sides of the point, raises `ValueError`. A huge negative exponent is fine and gives zero.
9. **Huge exponents:** An exponent with more than 18 digits, after its leading zeros are removed, raises `ValueError`.
10. **Last digit variant:** The last digit is the last one written, and the number is rounded to the next place on its left. A trailing point adds no digit, so `"7."` acts like `"7"` and gives `"10"`. A written zero counts, so `"2.50"` gives `"2.5"`. A sign or an exponent raises `ValueError`.
