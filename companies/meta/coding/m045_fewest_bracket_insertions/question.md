# m045: Fewest insertions to make parentheses valid

**Metadata:** kind coding | topic stacks, queues and monotonic structures | difficulty easy | roles SWE | level E5 | round phone screen (first problem, 20 minutes in the source) | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a one-sentence summary was available. It names a well-known public problem (LeetCode 921) and shows no examples, limits, signature, variants or follow-ups.

## Problem

You get a string made only of `(` and `)`. In one step you may insert a single `(` or a single `)` at any position, including the two ends. You may not delete, change or reorder the characters that are already there.

Return the smallest number of insertions that makes the string valid.

A string is valid when every `(` pairs with a later `)`, every `)` pairs with an earlier `(`, and pairs nest without crossing. The empty string is valid.

Write `min_insertions(text)`, which returns an integer.

## Examples

All of these examples are mine, because the source shows none.

| Input | Output | One valid result |
|---|---|---|
| `"())"` | 1 | `"(())"` |
| `"((("` | 3 | `"((()))"` |
| `")("` | 2 | `"()()"` |
| `"()))(("` | 4 | `"((()))(())"` |
| `"(()())"` | 0 | `"(()())"` |
| `""` | 0 | `""` |

## Constraints

The source states no limits. These are my choices.

- The base problem should handle a string of 1,000,000 characters in about a second.
- The string may be empty.
- The nesting depth can be as large as the string length allows.
- Any character other than `(` and `)` is an input error.

## Variants

The source lists no variants. All three are mine.

1. **Return the string:** Write `repair(text)`, which returns a valid string built with the fewest insertions. Any such string is accepted.
2. **Two closers for each opener:** Each `(` must now be closed by two `)` that sit next to each other. The string `"())"` is valid, and so is `"(())))"`. Write `min_insertions_double_close(text)`, which returns the fewest single-character insertions.
3. **Several bracket types:** The string may hold `()`, `[]` and `{}`. Pairs must match in type and must not cross. Write `min_insertions_multi(text)`, which returns the fewest insertions. Plan for up to about 200 characters.

Examples for the variants, all mine:

| Function | Input | Output | Reason |
|---|---|---|---|
| `repair` | `"())"` | `"(())"` or `"()()"` | Both use one insertion. |
| `min_insertions_double_close` | `"("` | 2 | It needs `"))"`. |
| `min_insertions_double_close` | `")"` | 2 | It needs one `(` and one more `)`. |
| `min_insertions_double_close` | `"()())"` | 1 | The first pair lacks one `)`. |
| `min_insertions_multi` | `"([)"` | 1 | `"([])"` is valid. |
| `min_insertions_multi` | `"([)]"` | 2 | `"([])[]"` is valid. |

## Follow-ups

The source lists no follow-ups. All four are mine.

1. Can you prove that your answer is the smallest possible?
2. How does the answer relate to the fewest deletions that make the string valid?
3. The string is split into chunks on many machines. How do you combine partial results?
4. Does your method for one bracket type carry over to several types?

## Assumptions

- **Alphabet:** The base problem, variant 1 and variant 2 accept only the ASCII characters `(` and `)`. Variant 3 accepts only the six ASCII brackets. Every other character raises `ValueError`, including spaces, letters and full-width brackets such as `（`.
- **Empty input:** The empty string is valid, so the answer is 0 and `repair("")` returns `""`.
- **Empty and touching pairs:** `()` with nothing inside is valid, and so are neighbors such as `()()`.
- **Ties:** `repair` may return any valid string with the fewest insertions. The tests check its properties and do not demand one exact string.
- **Return value:** The base problem returns only the count, as the summary says.
- **Adjacent closers in variant 2:** The two `)` of one opener must touch in the final string. No other character may stand between them.
- **Cost in variant 2:** Each inserted character costs 1, so inserting `"))"` costs 2.
- **Input type:** The input is a Python `str`. The functions do not check for other types.
