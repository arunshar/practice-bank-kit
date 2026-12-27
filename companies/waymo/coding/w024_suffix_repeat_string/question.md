# w024: Decode groups with a repeat count after them

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE, level not stated, round phone screen (45 minutes), reported May 2026, difficulty medium, mentions 1.

**Source:** a reported Waymo interview (May 2026). The source gives a short list of requirements and three examples. It gives no size limits, no rule for malformed input and no follow-up questions. The function names are ours.

## Problem

You get a string that describes a longer string in a compact way. Two kinds of parts can appear in it.

- **Literal characters:** They stand for themselves.
- **Groups:** A group is any content inside parentheses. A repeat count in braces can come right after the closing parenthesis, as in `(ab){3}`. The count says how many times the content of the group is written.

A group can hold literal characters and other groups, to any depth. Return the string with every group written out. The parentheses, braces and counts do not appear in the result.

A count can have several digits. A count of 0 removes the group. A group with no count is written once.

Write `expand(text)`, which returns the full string and raises `ValueError` for malformed input.

## Examples

| Input | Result | Origin |
|---|---|---|
| `a(b(c){2}){2}` | `abccbcc` | source |
| `abs(cs){3}g` | `abscscscsg` | source |
| `(a){2}b(c){3}` | `aabccc` | source |
| `x(ab){0}y` | `xy` | ours |
| `x(ab)y` | `xaby` | ours |
| `(ab){12}` | `ab` written 12 times | ours |
| `a2(b){2}` | `a2bb` | ours |
| `(a){2}{3}` | `ValueError` | ours |
| `(a` | `ValueError` | ours |

In the first example, the inner group gives `cc`. The outer group content is then `bcc`, and it is written twice after the `a`.

## Constraints

The source gives no limits. These are ours.

- Let $N$ be the input length and $M$ the output length. Aim for a running time that is linear in $N + M$.
- For `expand`, assume that the output fits in memory.
- Groups can nest tens of thousands of levels deep.

## Variants

1. **Count before the group (source):** The source compares this problem with the well-known version that writes `k[group]`. Write `expand_prefix(text)` for that form. The three source strings become `a2[b2[c]]`, `abs3[cs]g` and `2[a]b3[c]`, and the results stay the same.
2. **Length only (ours):** Write `expanded_length(text)`, which returns the length of `expand(text)`. It must work for an input such as `((ab){1000000000}c){1000000000}`, whose output cannot be built.
3. **One character (ours):** Write `char_at(text, index)`, which returns the character at a zero-based index of `expand(text)`. It must also work when the output cannot be built.

## Follow-ups

The source reports no follow-ups. These are ours.

1. The input comes from users, and a short string can describe a huge output. How do you protect the service?
2. How would you allow literal parentheses and braces?
3. The count may also follow a single literal character, so `ab{3}` means `abbb`. What changes?
4. The caller wants to write the output to a file, and the output does not fit in memory. What do you do?
5. How would you go the other way and find a shortest compact form of a plain string?
6. How would you test this code?

## Assumptions

- **No count:** A closing parenthesis without a brace right after it means a count of 1. The source suggests this reading.
- **Zero:** A count of 0 removes the group. The source suggests this too. The content of a removed group must still be well formed.
- **Digits in a count:** Only the ASCII digits 0 to 9 are allowed, with at least one digit. Leading zeros are fine, so `{007}` means 7. A count with more than 4300 digits after its leading zeros raises `ValueError`. Signs, spaces and underscores inside the braces raise `ValueError`.
- **Touching:** The opening brace must come directly after the closing parenthesis. In `(a) {2}` the space separates them, so the input is malformed.
- **One count per group:** `(a){2}{3}` is malformed.
- **Stray symbols:** An unmatched parenthesis, an unmatched brace, or a count with no group before it raises `ValueError`.
- **Literals:** In the base form, every character except `(`, `)`, `{` and `}` is a literal. Digits, spaces, square brackets and non-ASCII characters are literals.
- **Empty parts:** The empty string gives the empty string. An empty group gives nothing, whatever its count is.
- **Prefix form:** In variant 1, `[`, `]` and the ASCII digits are special, and every other character is a literal. A number must come directly before a `[`. A `[` with no number means a count of 1, to match the base form.
- **Index:** `char_at` accepts only an integer from 0 to the length minus 1. A negative index, an index that is too large, a boolean or another type raises `ValueError`.
- **Wrong type:** An input that is not a string raises `ValueError`.
