# m040: Decide whether a string is a valid number

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE | level E5 | round phone screen (warm-up) | reported May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). The source gives the rules in short form and a list of edge inputs. It gives no function signature and no expected outputs. The report itself names only the LeetCode number, 65.

## Problem

You receive a string `s`. Decide whether the whole string spells one number, and return `True` or `False`.

A number has these parts, in this order:

1. It may start with one sign, `+` or `-`.
2. It then has a mantissa. The mantissa is made of digits and at most one decimal point. The digits may stand before the point, after it, or on both sides, but there must be at least one digit.
3. It may end with an exponent. The exponent is the letter `e` or `E`, then an optional sign, then one or more digits. The exponent has no decimal point.

Every other character makes the string invalid, and that includes spaces.

Write `is_valid_number(s)`. You may not hand the work to a built-in number parser, such as calling `float(s)` and catching the error. Most interviewers are reported to forbid that shortcut.

## Examples

The seven inputs in this first table come from the source. The source shows no answers for them, so the results and reasons are mine, taken from the rules above.

| `s` | Result | Reason |
|---|---|---|
| `"."` | `False` | The mantissa has no digit. |
| `".1"` | `True` | A digit after the point is enough. |
| `"1."` | `True` | A digit before the point is enough. |
| `"1e"` | `False` | The exponent has no digit. |
| `"+.8"` | `True` | The sign is followed by a legal mantissa. |
| `"4e+"` | `False` | The exponent has a sign but no digit. |
| `" 3 "` | `False` | Spaces are not allowed. |

The inputs in this second table are mine.

| `s` | Result | Reason |
|---|---|---|
| `"0"` | `True` | It is a plain integer. |
| `"-007"` | `True` | No rule forbids leading zeros. |
| `"-1.5E+10"` | `True` | It uses every part. |
| `"1.e5"` | `True` | The mantissa `1.` is legal, so an exponent may follow. |
| `".e1"` | `False` | The digit in the exponent does not help the mantissa. |
| `"1e2.5"` | `False` | The exponent must be an integer. |
| `"1e2e3"` | `False` | Only one exponent is allowed. |
| `"1.2.3"` | `False` | Only one point is allowed. |
| `"+-3"` | `False` | Only one sign is allowed. |
| `"3-"` | `False` | The sign must come first. |
| `""` | `False` | There is no digit. |
| `"inf"` | `False` | Letters other than one `e` or `E` are not allowed. |

## Constraints

- The source gives no length limit. I use up to $10^6$ characters as a working size.
- The source budgets 20 minutes. A second coding problem followed it in the reported phone screen.
- The source says that the round is graded on how many cases you cover. State your edge cases aloud and check each one.

## Variants

The report says that its questions differed slightly from the well-known versions, and it does not say how. Both contracts below are mine.

1. **Return the value:** One listing title for this problem says "parse", which may mean that the caller wants the value. Write `parse_number(s)`. It returns `None` for an invalid string. For a valid string it returns two integers `(coefficient, power)`, and the exact value is $coefficient \times 10^{power}$. For example, `"-1.50e3"` gives `(-150, 1)`.
2. **Spaces around the number:** Write `is_valid_padded_number(s)`. It allows any number of space characters before and after the number, and no space inside it.

## Follow-ups

1. **Edge inputs (from the source):** Walk through each of the seven source inputs with your code before you say that you are done.
2. **Very long input (from a listing title in the source, which gives no detail):** The text is too large to hold in memory and arrives in pieces. Write `is_valid_number_chunks(chunks)`, which takes an iterable of strings and judges their concatenation.
3. **Many machines (mine):** The very long text is already split across several machines. Explain how they can share the work.
4. **Changed rules (mine):** The interviewer now wants digit groups such as `1_000`, or words such as `inf`. Explain what changes in your code.
5. **Regular expression (mine):** Write one pattern that accepts the same strings. Does it stay fast on a very long invalid string?

## Assumptions

1. **Digits:** Only the ten ASCII digits `0` to `9` count. Digits from other scripts and superscripts are invalid.
2. **Signs:** Only the ASCII characters `+` and `-` count. The longer Unicode minus sign is invalid.
3. **Bare point side:** `"1."` and `".1"` are both valid, because the source asks for only one digit somewhere in the mantissa.
4. **Leading zeros:** They are valid in the mantissa and in the exponent, so `"00"` and `"1e00"` are valid.
5. **Empty input:** The empty string is invalid. An empty iterable of chunks and a list of empty chunks are invalid too.
6. **Size of the value:** The task is about spelling only, so `"1e999999"` is valid even though a float cannot hold it.
7. **Input type:** The caller passes a string, or an iterable of strings for the chunk version. I do not check the type.
8. **Chunk borders:** A border carries no meaning. It may fall anywhere, and a chunk may be empty.
9. **Early answer:** The chunk version stops asking for chunks once it reaches a character that makes the text invalid.
10. **Parsed pair:** `parse_number` keeps every mantissa digit in the coefficient and does not reduce the pair. `"1.50"` gives `(150, -2)`, and `"-0"` gives `(0, 0)`.
11. **Padding:** Only the space character U+0020 counts as padding. A tab or a newline is invalid. A string of spaces alone is invalid.
