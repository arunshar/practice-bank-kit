# m012: Remove the fewest parentheses to make a string valid

**Metadata:** kind coding | topic stacks, queues and monotonic structures | difficulty medium | roles SWE and MLE | level not stated | round phone screen (40 minutes in the source) | reported month Aug 2026 | mentions 4

**Source:** a reported Meta interview (Aug 2026). Only a short summary with brief requirement notes was available. The source shows no worked examples, limits or function signature.

## Problem

You get a string that mixes parentheses with other characters. Delete as few `(` and `)` characters as you can so that the string that remains is valid, and return that string.

A string is valid when every `(` pairs with a later `)`, every `)` pairs with an earlier `(`, and pairs nest without crossing. Characters other than parentheses do not affect validity. You may only delete parentheses. You may not delete, add or reorder anything else.

Write `min_remove(text)`. When several answers use the same smallest number of deletions, any one of them is accepted.

## Examples

All of these examples are mine, because the source shows none.

| Input | One accepted output | Deletions |
|---|---|---|
| `"a(b)c)"` | `"a(b)c"` | 1 |
| `"))(("` | `""` | 4 |
| `"(()"` | `"()"` | 1 |
| `")x(y)z("` | `"x(y)z"` | 2 |
| `"plain"` | `"plain"` | 0 |
| `""` | `""` | 0 |

For `"a(b)c)"`, the output `"a(bc)"` is also accepted, because it uses one deletion too.

## Constraints

The source states no limits. These are my choices.

- The base problem should handle a string of 100,000 characters in well under a second.
- The string may be empty, and it may hold any Unicode characters.
- For several bracket types, plan for at most 200 brackets in one string.
- The nesting depth can be as large as the string length allows.

## Variants

1. **Several bracket types (from the source):** Support `()`, `[]` and `{}` at the same time. Pairs must match in type and must not cross. Write `min_remove_multi(text)`, which returns a valid string after the fewest possible deletions.
2. **Count only (mine):** Write `count_min_removals(text)`, which returns the smallest number of deletions for the base problem and does not build the string.
3. **The rule that the source describes for several types:** This text gives away a method, so solve the base problem before you read on. Read the string from left to right. Keep a closing bracket only when its type matches the most recent opening bracket that is still waiting for a partner. Delete every other closing bracket, and at the end delete every opening bracket that still waits. Write `remove_by_reported_rule(text)`, which returns the string that this rule leaves. Then decide whether the rule gives the fewest deletions on every input.

Examples for the variants, all mine:

| Input | Fewest deletions, several types | Fewest deletions, base problem |
|---|---|---|
| `"{[()]}"` | 0 | 0 |
| `"([)]"` | 2, for example `"()"` or `"[]"` | 0, because `[` and `]` are ordinary there |
| `"a]b"` | 1, giving `"ab"` | 0 |

## Follow-ups

1. How do you handle several bracket types at once? (from the source)
2. Can you prove that your base answer deletes as few characters as possible? (mine)
3. What changes if the string arrives as a stream? (mine)
4. How would you return every distinct answer of minimum deletions? (mine)

## Assumptions

- **Ties:** Any valid result with the fewest deletions is accepted. The tests check the properties of the result and do not demand one exact string when a tie exists.
- **Other brackets in the base problem:** `[`, `]`, `{` and `}` are ordinary characters there, and they stay in place.
- **Unicode:** Only the ASCII brackets count as brackets. Full-width forms such as `（` are ordinary characters.
- **Empty results:** The empty string is valid, and it can be the right answer.
- **Touching and empty pairs:** `()` with nothing inside is valid, and so are pairs that sit side by side, such as `()()`.
- **Input type:** The input is a Python `str`. The functions do not check for other types.
- **"Fewest" for several types:** I read the variant as asking for a true minimum. The source also describes a specific rule, so variant 3 keeps that rule as a separate function.
