# m078: Check whether brackets are balanced

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** not stated
- **Level:** not stated
- **Round:** not stated
- **Reported month:** not stated.
- **Mentions:** 1
- **Difficulty:** easy
- **Source:** a reported Meta interview (month not stated)

**Source coverage:** Only a problem title was available. The statement below follows the standard form of this well-known problem. The examples, limits, variants and follow-ups are mine.

## Problem

You receive a string `s` that holds only the six characters `(`, `)`, `[`, `]`, `{` and `}`. Decide whether the brackets are balanced.

The string is balanced when all of these rules hold:

- Every opening bracket is closed later by a bracket of the same type.
- Every closing bracket closes exactly one earlier opening bracket.
- Two pairs may sit side by side, or one may sit fully inside the other. They may not cross.

Return `True` when the string is balanced, and return `False` otherwise.

Write `is_balanced(s)`.

## Examples

The source shows no examples. All of these are mine.

| `s` | Result | Reason |
|---|---|---|
| `"()"` | `True` | One pair is opened and closed. |
| `"{[]}()"` | `True` | One pair sits inside another, and a third pair follows them. |
| `"(]"` | `False` | The closing bracket has the wrong type. |
| `"([)]"` | `False` | The two pairs cross. |
| `"(("` | `False` | Neither opening bracket is closed. |
| `")("` | `False` | The first bracket closes nothing. |
| `""` | `True` | There is no bracket to match. |

## Constraints

The source gives no limits. These are my choices.

- `0 <= len(s) <= 200000`
- `s` holds only the six bracket characters. Any other character is invalid input and raises `ValueError`.
- The nesting may be as deep as `len(s) / 2`.

## Variants

All four variants are mine.

1. **Where it breaks:** Write `first_break_index(s)`. Return `None` when `s` is balanced. Otherwise return the smallest index `i` such that no text added after `s[0..i]` could make it balanced. When every such prefix can still be completed and `s` only lacks closing brackets, return `len(s)`.

   | `s` | Result |
   |---|---|
   | `"([])"` | `None` |
   | `"([)]"` | 2 |
   | `"())("` | 2 |
   | `"(("` | 2 |

2. **Text with chosen bracket pairs:** Write `is_text_balanced(text, pairs)`. The mapping `pairs` sends each opening character to its closing character. Skip every character that is not in `pairs`. For example, `"f(a[0]) > 1"` with the pairs `()` and `[]` gives `True`. The text `"<a(b>)"` with the pairs `<>` and `()` gives `False`.
3. **One bracket type:** Write `is_round_balanced(s)` for a string that holds only `(` and `)`. Use a fixed number of extra variables.
4. **Input in chunks:** Write a class `BracketChecker`. Its method `feed(chunk)` accepts the next piece of the string and returns whether the text so far can still be completed. Its method `is_balanced()` tells whether the text so far is balanced. For example, feeding `"(["` and then `"])"` returns `True` both times, and the text is balanced only after the second piece.

## Follow-ups

All five follow-ups are mine.

1. Can you solve the version with three bracket types with less extra memory?
2. Why is it not enough to count the opening and closing brackets of each type?
3. The string is a 50 GB file. What changes?
4. Return the shortest text to append that makes `s` balanced, or say that none exists.
5. The input is source code, and brackets may appear inside string literals and comments. What changes?

## Assumptions

- **Statement:** The source has only a title, so I use the standard rules with three bracket types.
- **Empty string:** It is balanced.
- **Touching pairs:** Pairs that sit side by side, such as `"()[]"`, are balanced. No type has to sit outside another, so `"([])"` and `"[()]"` are both balanced.
- **Invalid characters:** Letters, spaces and look-alike Unicode brackets raise `ValueError` in the base problem and in variants 1, 3 and 4. The error is raised even when an earlier bracket already breaks the string.
- **Square and curly brackets in variant 3:** They count as invalid characters there.
- **Break index:** An index inside the string marks a closing bracket that cannot be matched. The value `len(s)` means that the string ended too early.
- **Pairs in variant 2:** Each key and value must be one character, and no character may appear twice. This also rules out a pair such as `|` with `|`. A bad mapping raises `ValueError`. An empty mapping makes every text balanced.
- **Chunks in variant 4:** An empty chunk changes nothing. A chunk with an invalid character raises `ValueError` and leaves the checker as it was. Once the text cannot be completed, every later valid `feed` returns `False`.
