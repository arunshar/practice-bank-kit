# x011: Strict string to integer parser

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles Software Engineer (not the Ads group) | level not stated | round technical phone screen | reported Feb 2026 | mentions 1

**Source:** a reported Netflix interview (Feb 2026). The source has the candidate's short account of three stages and a longer structured version of the problem. The candidate finished in a little over 30 minutes, and the screen ended early after some general talk.

## Problem

You receive a string `s`. Return the 32-bit signed integer that it spells. When the string breaks any rule below, throw an exception.

You may not call a built-in converter such as `valueOf`, `parseInt` or `stoi`. In Python this also rules out `int(s)`.

The string is valid only when it meets all of these rules:

1. **Sign:** One `-` may come first, and it makes the number negative. A `-` at any later position is an error. A `+` is an error everywhere.
2. **Characters:** Apart from that optional `-`, every character is one of the digits `0` to `9`. Letters and special characters are errors.
3. **Zeros:** The digit part may be a single `0`. A digit part that has two or more characters may not start with `0`.
4. **Range:** The value lies between $-2^{31}$ and $2^{31} - 1$, and both ends are allowed.

Write `parse_int(s)`.

## Examples

The source gives these six cases:

```text
"6"          -> 6
"-6"         -> -6
"012"        -> exception (the digit part starts with 0)
"12a"        -> exception (a letter)
"1-2"        -> exception (the minus sign is not first)
"2147483648" -> exception (out of range)
```

The source also names `"00"`, `"012"` and `"-01"` as invalid in its zero rule.

These cases are mine:

```text
"0"           -> 0
"-0"          -> 0            (see Assumptions)
"100"         -> 100
"2147483647"  -> 2147483647
"-2147483648" -> -2147483648
"-2147483649" -> exception (out of range)
"-"           -> exception (no digit)
""            -> exception (no digit)
"--6"         -> exception (the second minus sign is not first)
"+6"          -> exception (plus is not allowed)
" 6"          -> exception (a space is a special character)
```

## Constraints

- The source limit is $1 \le \text{len}(s) \le 10^5$.
- The source states no time or memory target.

## Variants

The first item is the source's own order of rules. The others are mine.

1. **Three stages (source):** The interviewer adds the rules one stage at a time.
   - Stage 1 promises that the input holds only digits and perhaps a leading `-`. You handle the sign and throw when the value is out of range.
   - Stage 2 lets letters and special characters appear, and you throw on them.
   - Stage 3 adds the zero rule and the check for a `-` that is not first.
2. **One spare zero (mine, from the candidate's wording):** The candidate's account says that a single leading zero is fine and that more than one is an error. That can also mean that `"012"` is valid. Write `parse_int_spare_zero(s)`, where `"012"` gives 12, `"-01"` gives -1, and any digit part that starts with `"00"` is an error.
3. **Other widths (mine):** Write `parse_int_bits(s, bits)` for a signed integer that is `bits` wide, such as 64.
4. **Input in pieces (mine):** Write `parse_int_chunks(chunks)`. The string arrives as a sequence of pieces, and a piece may be empty.
5. **Lenient version (mine, after the public problem that the source links):** Write `parse_int_lenient(s)` with the rules of String to Integer (atoi). Skip leading spaces, accept one `+` or `-`, and read digits until another character appears. Return 0 when there are no digits, and return the nearest limit when the value is out of range.

## Follow-ups

The source lists no follow-up beyond the three stages. These are mine.

1. Your language has only 32-bit integers. Does any step of your code leave that range?
2. How do you handle $-2^{31}$, whose positive counterpart does not fit?
3. How much of a string with $10^5$ characters do you read?
4. Should bad input throw an exception or return an error value?
5. How do you test this function?
6. How would you support other bases, such as hexadecimal?

## Assumptions

1. `"-0"` returns 0. The rules do not forbid it, and the source's sample code also accepts it. Confirm this with the interviewer.
2. `"-"` and `""` throw, because the string has no digit. The source limit excludes the empty string, but the function still checks it.
3. `"012"` throws in the main problem, because the source lists it as an error. Variant 2 covers the other reading.
4. Every invalid string raises `ValueError`. An out-of-range value raises `IntegerRangeError`, which is a kind of `ValueError`, so a caller can tell the two apart. The source accepts any exception.
5. When a string has several problems, the first one from left to right decides the error. So `"12a99999999999"` has a character error, and `"99999999999a"` has a range error.
6. Only the ten ASCII digits count as digits. Digits from other scripts are special characters.
7. Spaces and line breaks are special characters, and the function does not trim them.
8. An input that is not a string raises `TypeError`.
9. The source does not say what stage 1 and stage 2 do with extra leading zeros. Ask, or say that you will wait for the rule.
10. In `parse_int_bits`, a width that is below 1 or is not an integer raises `ValueError`.
11. In `parse_int_lenient`, only the plain space counts as leading space.
