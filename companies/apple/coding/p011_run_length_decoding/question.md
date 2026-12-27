# p011: Run-length string decoding with tests

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE and Infra Eng | level untagged | difficulty easy | frequency single report | round hiring manager phone screen, 45 minutes | reported Oct 2026 | mentions 1

**Source:** This is a reported Apple interview (Oct 2026). The interview report holds only the task name, one example and the request for test cases. The question page adds the rule that a letter with no number stands for one copy. A practice version of the problem in the same source adds the detailed rules and limits.

**Round context:** The team works on storage infrastructure. The 45 minutes cover behavioral questions and two easy coding tasks, and both tasks need test cases. The second task counts the nodes in a chain, and it is entry p012 in this bank. The candidate found the coding very easy and felt that the manager mostly judged communication and coding fluency. The source suggests a practice run of 10 minutes for the code and its tests, while you explain your choices aloud.

## Problem

You receive a short form of a text. In the short form, every letter may have a whole number right after it, and that number says how many copies of the letter belong in the text. A letter with no number stands for one copy.

Write `decode_run_length(s)`, which returns the full text. Then write test cases for your function and run them.

## Examples

These two examples come from the source. The first is from the interview report, and the second is from the practice version.

| Input | Output |
|---|---|
| `"a5b3c"` | `"aaaaabbbc"` |
| `"a12b"` | `"aaaaaaaaaaaab"` |

These examples are additions for this bank, and they follow the rules in Assumptions.

| Input | Output |
|---|---|
| `""` | `""` |
| `"abc"` | `"abc"` |
| `"a0b2"` | `"bb"` |
| `"a2a3"` | `"aaaaa"` |
| `"a03"` | `"aaa"` |
| `"3a"` | `ValueError` |

## Constraints

The interview report states no limits. The practice version in the source uses these limits:

- The encoded string has 0 to 100,000 characters.
- The decoded text has at most 1,000,000 characters.

## Variants

1. **JSON input and output (from the source):** The practice version reads a JSON object such as `{"s": "a5b3c"}` and writes the decoded text as a JSON string such as `"aaaaabbbc"`. Write `decode_json(text)`, which maps the first form to the second.
2. **Encoder (added for this bank):** Write `encode_run_length(text)`, the reverse operation. It leaves out the number for a single copy, so `"aaaaabbbc"` becomes `"a5b3c"`.
3. **Input in chunks (added for this bank):** The encoded string arrives in pieces, and a piece may end in the middle of a number. The decoded text may be too large for memory. Write `decode_stream(chunks)`, which yields the decoded text in small pieces.

## Follow-ups

1. **From the source:** Write test cases for your solution, and run them. The practice version asks for empty input, missing numbers, numbers with several digits, and zero.
2. **Added for this bank:** What should happen when the input is malformed, such as `"3a"` or `"a-2"`?
3. **Added for this bank:** What happens with a tiny input that asks for a huge output, such as `"a999999999999"`?
4. **Added for this bank:** The original text may itself contain digits. How would you change the format?
5. **Added for this bank:** When does this format save space, and when does it not?

## Assumptions

The first five rules come from the practice version, which says that the interview report did not specify them. The question page also states rule 3. The other rules are choices made for this bank.

1. A letter is one of the 52 ASCII letters. Upper case and lower case are different letters.
2. A number may have several digits, so `"a12"` means twelve copies.
3. A letter with no number means one copy, wherever it stands in the string.
4. The number 0 means no copies, so `"a0"` decodes to the empty string.
5. The empty string decodes to the empty string.
6. Leading zeros are allowed and do not change the value. `"a03"` means three copies, and `"a00"` means none.
7. Two neighboring segments may use the same letter. Their copies join, so `"a2a3"` gives five copies.
8. The practice version promises valid input. The code here still checks, and it raises `ValueError` when a number has no letter before it or when any other character appears. This includes spaces, signs and digits outside ASCII.
9. `decode_run_length` accepts a result of exactly 1,000,000 characters and raises `ValueError` for anything longer. The 100,000 limit on the input is not enforced.
10. `decode_json` ignores extra keys. It raises `ValueError` when the text is not valid JSON, when it is nested too deeply for the JSON reader, when it is not an object, or when `s` is missing or is not a string.
11. `encode_run_length` accepts only the same 52 letters and raises `ValueError` for any other character. It has no length limit.
12. `decode_stream` has no limit on the total length. It yields no empty piece, and no piece is longer than 4,096 characters. It raises `ValueError` when it reaches the bad character, so earlier pieces may already be out. Chunks may be empty.
