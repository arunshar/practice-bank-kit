# h045: Run-length encoding and decoding

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles not shown | level not shown | round not shown | reported month not shown | mentions 1 | difficulty untagged (this bank's estimate is easy)

**Source:** a reported Airbnb interview (month not shown). Only the title was available. The statement below is the standard form of the problem, and this bank chose the format, the signatures, the limits and all examples. Part of the answer is adapted from the Apple bank (p011), which only decodes and puts the letter before the number.

**Round context:** A separate report describes a senior ML phone screen in Oct 2026, where the candidate decoded strings by given rules and stored them. Nothing in the source links that report to this title.

## Problem

A run is a longest possible stretch of one repeated character. The text `"aaaaabbbc"` has three runs, which are five `a`, three `b` and one `c`.

The encoded form writes each run as its length in decimal, followed by the character. The runs stay in order, and a run of length 1 still gets its number. The text above becomes `"5a3b1c"`.

Write two functions:

- `encode(text)` returns the encoded form of `text`.
- `decode(encoded)` returns the original text, and it raises `ValueError` when the input is not a valid encoded form.

For every text that `encode` accepts, `decode(encode(text))` must give the same text back, up to the size limit below.

## Examples

The source gives no examples. All of these are additions for this bank.

| Call | Result |
|---|---|
| `encode("aaaaabbbc")` | `"5a3b1c"` |
| `encode("abc")` | `"1a1b1c"` |
| `encode("aabaa")` | `"2a1b2a"` |
| `encode("")` | `""` |
| `encode("a1")` | `ValueError` |
| `decode("5a3b1c")` | `"aaaaabbbc"` |
| `decode("12a1b")` | `"aaaaaaaaaaaab"` |
| `decode("2a3a")` | `"aaaaa"` |
| `decode("3")` | `ValueError` |
| `decode("a")` | `ValueError` |

## Constraints

The source shows no limits. This bank uses these choices:

- An input has 0 to 100,000 characters.
- A decoded text has at most 1,000,000 characters.
- The text holds no ASCII digit in the base problem. Any other character may appear.

## Variants

The source shows no variants. All of these are additions for this bank.

1. **No number for a single character:** A run of length 1 is written as the character alone, so `"aaaaabbbc"` becomes `"5a3bc"`. Write `encode_short(text)` and `decode_short(encoded)`.
2. **Character before the number:** The number follows its character and is left out for a run of length 1, so the same text becomes `"a5b3c"`. Write `encode_symbol_first(text)` and `decode_symbol_first(encoded)`.
3. **Text with digits:** The text may hold any character, including digits. Each run is written as its length, a colon and the character, so `"aaa77"` becomes `"3:a2:7"`. Write `encode_any(text)` and `decode_any(encoded)`.
4. **Input in chunks:** The input arrives in pieces that may be split anywhere, even inside a run or a number. The whole output may be too large for memory. Write `encode_stream(chunks)`, which yields one encoded run at a time, and `decode_stream(chunks)`, which yields the decoded text in small pieces.

## Follow-ups

The source shows no follow-ups. All of these are additions for this bank.

1. Which test cases would you write, and why?
2. Why does the base format refuse digits in the text?
3. What should happen with a tiny input that asks for a huge output, such as `"999999999999a"`?
4. When does each format save space, and how much longer than the text can the encoded form be?
5. Two servers each encode half of a long text. How do you join the two encoded halves?

## Assumptions

Every item is a choice made for this bank, because the source shows only the title.

1. The number comes before the character, and the base format always writes it.
2. Characters are compared exactly. Upper and lower case differ, and spaces and line breaks count as ordinary characters.
3. A character means one Python code point. A visible symbol made of several code points is treated as several characters.
4. Only `0` to `9` are digits. A digit from another script, such as `"²"`, is an ordinary character.
5. The encoders raise `ValueError` for a text with an ASCII digit, except in the third variant, which accepts every text.
6. The empty string encodes to the empty string and decodes to the empty string.
7. A number may have several digits and leading zeros, so `"03a"` means three copies. A number equal to 0 raises `ValueError`, because a run has at least one character.
8. Neighboring segments may repeat a character, and their copies join. So `decode("2a3a")` works, although `encode` never writes that form.
9. A missing number, a number with no character after it, or a missing colon raises `ValueError`. The two formats that leave out the number read a missing number as 1.
10. The four decoders that return a string accept a result of exactly 1,000,000 characters and raise `ValueError` for anything longer. The 100,000 limit on the input is not enforced.
11. The two stream functions use the base format and have no limit on the total length. Chunks may be empty. `decode_stream` yields no empty piece and no piece longer than 4,096 characters. Both raise `ValueError` when they reach the problem, so earlier pieces may already be out.
