# g138: Decode a string that holds nested repeat groups

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE and MLE, level not stated on the pages (by their titles, one linked report is about an internship and one is about L4), round onsite coding (40 and 45 minutes), last asked July 2026 (29 Jul 2026), mentions 4, difficulty medium, frequency low on the first page and single report on the second.

**Source:** two question pages on reported Google interviews (Dec 2025 to Jul 2026). The first page covers the well-known form `k[group]` (LC 394) and lists three related reports. The second page covers the form `(group){k}` and lists one report, from February 2026, where it was round 2 of an onsite. The title of one report on the first page names a phone screen. The mention count adds both lists. It is not a count of separate confirmed reports.

## Problem

A long string is stored in a short form that can repeat parts of it. You get the short form and return the full string. Two forms were reported.

**Form 1, the count comes first:** `k[group]` means that the group is written `k` times. All other letters stand for themselves. A group can hold letters and more groups, to any depth. Write `decode(text)`.

**Form 2, the count comes last:** `(group){k}` means the same. The count in braces follows the closing parenthesis directly, and it is an integer from 2 to 99. Letters outside a group stay as they are, and groups can be nested to any depth. Write `decode_suffix(text)`.

For form 2, the source promises balanced parentheses and a well-formed input. I assume the same for form 1. The function names are mine.

## Examples

All rows except the last three come from the source.

| Form | Input | Output |
|---|---|---|
| 1 | `3[a]2[bc]` | `aaabcbc` |
| 1 | `2[abc]3[cd]ef` | `abcabccdcdcdef` |
| 1 | `3[a2[c]]` | `accaccacc` |
| 2 | `a(abc){3}` | `aabcabcabc` |
| 2 | `a(b(c){2}){3}d` | `abccbccbccd` |
| 2 | `a(b){2}c(d){3}` | `abbcddd` |
| 1 | `12[a]` | `a` written 12 times |
| 2 | `a2(b){2}` | `a2bb` |
| 1 | `2[a` | `ValueError` |

## Constraints

The source gives the range 2 to 99 for the count in form 2. It gives no other limits. I use these:

- The output of `decode` and `decode_suffix` fits in memory.
- Groups can be nested tens of thousands of levels deep.
- Aim for a time that is linear in the input length plus the output length.

## Variants

The first three are named by the source.

1. **Curly braces:** The groups use curly braces, as in `3{a2{c}}`. Write `decode(text, brackets="{}")`. The source names this variant without an example, so this reading is mine.
2. **Escape character:** A backslash makes the next character an ordinary letter, so brackets and digits can appear in the text. Write `decode_escaped(text)` for form 1. The input `2[\[a\]]` gives `[a][a]`, and `\3[a]` gives `3a`.
3. **The reverse task (LC 471):** Write `encode_shortest(text)`, which returns a shortest string in form 1 that decodes to `text`. The input has up to 200 letters. When nothing is shorter than the text, return the text. For `abbbabbbcabbbabbbc` the result is `2[2[abbb]c]`.
4. **Length only (mine):** Write `decoded_length(text)` for form 1. It must work for `1000000000[1000000000[ab]c]`, whose output cannot be built.

## Follow-ups

The first one comes from the source. The others are mine.

1. The input becomes far too long for the memory of one machine. How do the interface and the use of memory change? Write `decode_chunks(chunks)` for form 1, which reads the input in pieces and yields the output in pieces.
2. The input comes from users. How do you protect the service from a short string with a huge output?
3. Would you use recursion or an explicit stack, and why?
4. How would you return only the character at a given index of the output?
5. How would you test the decoder?

## Assumptions

- **Malformed input:** The input is well formed by the rules above. My functions still raise `ValueError` for unbalanced brackets, a count without a group, a brace that does not follow a closing parenthesis, and input that is not a string.
- **Count of any size:** The functions accept every whole number. A count of 0 removes the group, and its content must still be well formed. Leading zeros are allowed. A count with more than 4300 digits after its leading zeros raises `ValueError`.
- **No count:** A group without a count is written once, as in `[ab]` or `(ab)`.
- **Digits:** In form 1, only the ASCII digits 0 to 9 form a count, and a digit in the text must belong to a count. In form 2, digits outside the braces are ordinary letters.
- **Other characters:** Every other character, including a space, is an ordinary letter. In form 2, square brackets are ordinary letters too.
- **Empty parts:** The empty string gives the empty string, and an empty group writes nothing.
- **Bracket choice:** `brackets` must be two different characters that are not digits. Anything else raises `ValueError`.
- **Escapes:** A backslash as the last character raises `ValueError`. In `decode`, a backslash is an ordinary letter.
- **Encoding:** `encode_shortest` raises `ValueError` when the text holds a square bracket or an ASCII digit, because form 1 cannot express them. Several shortest results can exist, and any one is allowed.
- **Chunks:** A chunk may end anywhere, also inside a number, and it may be empty. An error can appear after some output was already yielded.
