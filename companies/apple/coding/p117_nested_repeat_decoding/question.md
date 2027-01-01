# p117: Expand a string with nested bracketed repeats

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Feb 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The question page gives a full statement with three examples and the limits. It shows no variant and no follow-up.

## Problem

You get a string `s` in a compact form. Write `decode_string(s)`, which returns the full string.

The compact form has two kinds of parts:

- **Letters:** They stand for themselves.
- **Groups:** A group is written as `k[content]`. It means that the decoded `content` appears exactly `k` times in a row. The number `k` is a positive integer and can have several digits.

The content of a group can hold letters and more groups, so groups can nest.

The source promises that the input is valid. Brackets match, there are no spaces, and the original text holds no digits. A digit is therefore always part of a count, and a count always stands directly before `[`. Inputs such as `3a` and `2[4]` do not occur.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 6 are mine.

| Example | `s` | Result | Reason |
|---|---|---|---|
| 1 | `3[a]2[bc]` | `aaabcbc` | Two groups stand side by side. |
| 2 | `3[a2[c]]` | `accaccacc` | The inner group gives `cc`, so the outer content is `acc`. |
| 3 | `2[abc]3[cd]ef` | `abcabccdcdcdef` | The letters after the last group stay as they are. |
| 4 | `abc` | `abc` | There is no group. |
| 5 | `12[ab]` | `ab` written 12 times | The count has two digits. |
| 6 | `2[2[2[z]]y]` | `zzzzyzzzzy` | Three groups nest. |

## Constraints

These come from the source.

- `1 <= s.length <= 30`.
- `s` is valid and uses only the letters a to z, the ten digits and the two square brackets.
- Every count is from 1 to 300.
- The decoded string has at most $10^5$ characters.

I add one practice goal. The code should also handle inputs that are far longer than 30 characters and nest tens of thousands of levels deep.

## Variants

The source shows none. These three are my own practice extensions.

1. **Length only:** Write `decoded_length(s)`, which returns the length of `decode_string(s)`. It must work for `x1000000000[1000000000[ab]c]y`, whose decoded string is far too long to build.
2. **One character:** Write `char_at(s, index)`, which returns the character at a zero-based index of the decoded string. It must also work when that string is too long to build.
3. **Wider format:** Write `decode_mixed(s)`. A count may now also stand directly before a single letter and repeats only that letter. So `3a` gives `aaa`, `3ab` gives `aaab`, and `3a2[bc]` gives `aaabcbc`.

## Follow-ups

The source shows none. These are my own practice questions.

1. Would you use recursion here? When does it fail?
2. Users send the input, and a short string can describe a huge result. How do you protect the service?
3. The caller writes the result to a file, and it does not fit in memory. What do you do?
4. The original text may now contain digits and brackets. How do you change the format?
5. How would you find a shortest compact form of a plain string?
6. How would you test this code?

## Assumptions

- **Broken input:** The source rules it out. The code raises `ValueError` for it in every function, including for an input that is not a string.
- **What counts as broken:** Examples are a count of 0, a bracket without a count, an unmatched bracket, and a count that repeats nothing. Any character other than a to z, the ten ASCII digits and the two brackets is also broken input.
- **Empty parts:** The empty string gives the empty string. A group with empty content, such as `2[]`, gives nothing.
- **Leading zeros:** `03[a]` means 3 copies.
- **Limits that the code does not check:** It accepts an input longer than 30 characters and a count above 300. A count with more than 4300 digits raises `ValueError`. `decode_string` and `decode_mixed` do not check the size of the result before they build it.
- **Index:** `char_at` accepts an integer from 0 to the decoded length minus 1. Any other value raises `ValueError`, and a boolean is not accepted.
