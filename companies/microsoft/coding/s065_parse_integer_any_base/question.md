# s065: Parse a string to a 32-bit integer in any base

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** phone screen | **Reported month:** Sep 2026 | **Difficulty:** not given | **Frequency:** trend count 1 | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026). The candidate gave only one line: the usual string-to-integer task, any base allowed, production-ready code expected. The detailed rules, the examples and the constraints come from the source's own rewrite of that line, so the candidate did not confirm them. A second source lists only a title and keywords.

## Problem

Write a function that reads a signed integer from the front of a string. The caller chooses the base that the digits are written in, and the result must fit in a signed 32-bit integer. The interviewer wants code that could ship to production.

The source calls the function `parseInt(s, base)`. This bank calls it `parse_int(text, base)`.

Apply these rules in order:

1. Skip any whitespace at the front.
2. Read at most one sign, `+` or `-`. A missing sign means a positive number.
3. Read digits. The characters `0` to `9` are worth 0 to 9. The letters `a` to `z` are worth 10 to 35, and uppercase letters are worth the same as lowercase ones.
4. Stop at the end of the string, or at the first character that is not a digit in this base. Ignore everything from there on.
5. Return 0 when step 3 read no digits.
6. When the number is below $-2^{31}$, return $-2^{31}$. When it is above $2^{31} - 1$, return $2^{31} - 1$.

## Examples

These four come from the source.

| Call | Result |
|---|---|
| `parse_int("  -1A", 16)` | -26 |
| `parse_int("101101", 2)` | 45 |
| `parse_int("7Z", 10)` | 7 |
| `parse_int("ZZ", 36)` | 1295 |

These are mine.

| Call | Result | Reason |
|---|---|---|
| `parse_int("", 10)` | 0 | There are no digits. |
| `parse_int("+-5", 10)` | 0 | Only one sign is read, and `-` is not a digit. |
| `parse_int("- 5", 10)` | 0 | Whitespace may not follow the sign. |
| `parse_int("129", 2)` | 1 | The digit `2` is not valid in base 2. |
| `parse_int("0x1A", 16)` | 0 | The letter `x` is not a base 16 digit, so parsing stops after `0`. |
| `parse_int("2147483648", 10)` | 2147483647 | The number is one above the range. |
| `parse_int("-80000000", 16)` | -2147483648 | The number is exactly the lower bound. |

## Constraints

- The base is from 2 to 36.
- The length of the string is from 0 to $10^5$.
- The source's target is $O(n)$ time and $O(1)$ extra space, where $n$ is the length of the string.

## Variants

The reported question is itself a variant of the classic base 10 task. The source lists no others. These two are mine.

1. **Strict parsing:** The whole string must be one number, with optional whitespace on both sides. Report bad text and out-of-range numbers as two different errors. The bank's name is `parse_int_strict(text, base)`.
2. **Text in pieces:** The text arrives as a sequence of strings, for example from a socket. Return what `parse_int` would return for the joined text, and stop asking for pieces once the answer cannot change. The bank's name is `parse_int_chunks(chunks, base)`.

## Follow-ups

The source shows none. These are likely ones, and they are mine.

1. **Fixed-width integers:** How does the code change in a language whose integers wrap around at 32 bits?
2. **Error reporting:** The caller cannot tell a real 0 from "no digits", or a real bound from a clamped one. What interface would you ship?
3. **Prefixes:** How would you support `0x`, `0b` and `0o`?
4. **Testing:** Which tests would you write before shipping this?
5. **Built-in parser:** Why not call the language's own parser?

## Assumptions

- **Base outside 2 to 36:** The source does not say what happens. This bank raises `ValueError`. A base that is not an `int`, including `True`, also raises `ValueError`.
- **Text that is not a `str`:** `None`, `bytes` and other types raise `ValueError`.
- **Whitespace:** It means the six ASCII characters space, tab, newline, carriage return, form feed and vertical tab. Any other character, such as a non-breaking space, stops the parse.
- **Digits:** Only ASCII digits and ASCII letters count. A digit from another script stops the parse.
- **Exact bounds:** $-2^{31}$ and $2^{31} - 1$ are in range and are returned as themselves. The next number outward is clamped.
- **Negative zero:** `"-0"` gives 0.
- **Clamped input with trailing junk:** Trailing characters do not matter, so `"99999999999abc"` in base 10 gives $2^{31} - 1$.
- **Strict variant:** Bad text raises `ValueError`, and a well-formed number outside the range raises `OverflowError`. Text that is both too large and malformed counts as bad text.
- **Pieces:** A piece may be empty, and a number may be split anywhere, including between the sign and the first digit.
