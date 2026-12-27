# p042: Roman numeral to integer (LC 13)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** not stated | **Level:** not stated | **Round:** coding, stage not stated | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Apple interview (Jun 2026). Only one table row was available. It gives the problem number, the keywords "string" and "Roman numerals", the month and the mention count. The wording, limits, examples, variants and follow-ups below were written for this bank from general knowledge of the standard problem.

## Problem

Roman numerals use seven symbols:

| Symbol | I | V | X | L | C | D | M |
|---|---|---|---|---|---|---|---|
| Value | 1 | 5 | 10 | 50 | 100 | 500 | 1000 |

A numeral is normally written from the largest symbol to the smallest, and the values are added. For example, `XVII` is 10 + 5 + 1 + 1 = 17.

There is one exception. A smaller symbol written directly before a larger one is subtracted. Standard numerals use only six such pairs:

- `IV` is 4 and `IX` is 9.
- `XL` is 40 and `XC` is 90.
- `CD` is 400 and `CM` is 900.

You are given a string `numeral` that holds a standard Roman numeral. Return its value as an integer.

Write `roman_to_int(numeral)`.

## Examples

None of these examples comes from the report. They were written for this bank or are well-known cases of the standard problem.

```text
"III"     -> 3      (1 + 1 + 1)
"LVIII"   -> 58     (50 + 5 + 1 + 1 + 1)
"MCMXCIV" -> 1994   (1000 + 900 + 90 + 4)
"XLIX"    -> 49     (40 + 9)
```

## Constraints

- The value is from 1 to 3999.
- The length is from 1 to 15. The longest standard numeral in this range is `MMMDCCCLXXXVIII`, which is 3888.
- The string holds only the capital letters `I`, `V`, `X`, `L`, `C`, `D` and `M`.

These are the limits of the standard problem. The report does not state any.

## Variants

The report gives no variant. These three were written for this bank.

1. **Reject bad numerals:** The input may now be any string. Write `parse_strict_roman(text)`, which returns the value of a standard numeral from 1 to 3999 and raises `ValueError` for everything else. It must reject `IIII`, `VV`, `IC`, `IIX`, `IXI` and `MMMM`.
2. **Other direction:** Write `int_to_roman(number)`, which returns the standard numeral for an integer from 1 to 3999. For example, 1994 gives `"MCMXCIV"`.
3. **Symbols arrive one at a time:** The symbols come from an iterator that can be read only once and has no known length. Write `roman_stream_to_int(symbols)`, which returns the same value as `roman_to_int` would for the joined symbols.

## Follow-ups

The report gives no follow-up. These were written for this bank.

1. What are the time and space costs, and can you do better?
2. Why is it enough to look at neighboring symbols?
3. What does your function do with a badly formed numeral such as `IIII` or `IC`?
4. How would you support values above 3999?
5. How would you test this function?

## Assumptions

- **Case:** Only the seven capital ASCII letters count. A lowercase letter, a space, a digit or a single-character Unicode numeral such as U+2163 raises `ValueError`.
- **Empty input:** An empty string or an empty stream raises `ValueError`, because the range starts at 1.
- **Badly formed order in the base problem:** The input is promised to be standard. If it is not, but every symbol is known, the function applies the rule literally. It subtracts a symbol when the one directly after it is larger, and it adds the symbol otherwise. So `IIII` is 4, `IC` is 99 and `IIX` is 1 - 1 + 10 = 10.
- **Equal neighbors:** Equal symbols are added. Only a strictly smaller symbol is subtracted.
- **Length:** The base function and the stream function do not enforce the limit of 15 symbols or the maximum of 3999. The strict function enforces the range.
- **Stream items:** Each item must be exactly one symbol. An item such as `"IV"`, or an item that is not a string, raises `ValueError`.
- **Range of `int_to_roman`:** Values below 1 or above 3999 raise `ValueError`. A value that is not an `int` also raises `ValueError`, and so do `True` and `False`.
