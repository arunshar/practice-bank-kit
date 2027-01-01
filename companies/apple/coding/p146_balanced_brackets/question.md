# p146: Check that brackets are matched and nested correctly

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** easy | **Reported frequency:** single report | **Reported:** Feb 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The question page gives a full statement, three examples and constraints. It shows no variant and no follow-up.

## Problem

You get a string `text` made only of round, square and curly brackets: `(`, `)`, `[`, `]`, `{` and `}`. Return `True` when the string is valid and `False` when it is not.

A string is valid when all three of these rules hold:

1. Each opening bracket has a closing bracket of its own type.
2. Brackets close in the right order. Two pairs may stand side by side or one inside the other, but they may not cross.
3. Each closing bracket has an opening bracket of its own type.

For practice, write `is_valid(text) -> bool`.

## Examples

Examples 1 to 3 come from the source. The others were written for this bank.

| # | Input | Output | Reason |
|---|---|---|---|
| 1 | `"[]"` | `True` | One pair opens and closes. |
| 2 | `"([{}])"` | `True` | The pairs are nested in the right order. |
| 3 | `"[(])"` | `False` | The brackets do not close in the right order. |
| 4 | `"()[]{}"` | `True` | The pairs sit side by side. |
| 5 | `"(]"` | `False` | The closing bracket has the wrong type. |
| 6 | `"(("` | `False` | Two brackets are still open at the end. |
| 7 | `")("` | `False` | The first bracket closes nothing. |
| 8 | `""` | `True` | There is nothing to match. |

## Constraints

These limits come from the source.

- The length $n$ of `text` is between 1 and 10,000.
- `text` holds only the six bracket characters.

## Variants

The source shows no variant. These three were written for this bank.

1. **Round brackets only:** The string holds only `(` and `)`. Solve it with $O(1)$ extra space in `is_valid_round_only(text)`.
2. **Brackets inside other text:** The string is a line of code or configuration, such as `"f(a[0]) { return; }"`. Skip every character that is not a bracket, in `is_valid_ignoring_text(text)`.
3. **Custom bracket types:** The caller passes a table from each opening character to its closing character, such as `{"<": ">"}`. Write `is_valid_with_pairs(text, pairs)`.

## Follow-ups

The source shows no follow-up. These five were written for this bank.

1. **Error position:** Where is the first error, and what kind of error is it? Write `first_error(text)`.
2. **Input in chunks:** The input is a file that is too large for memory, and it arrives in chunks. Write `is_valid_stream(chunks)`.
3. **Constant extra memory:** Can you check all three types with only a few integers of extra memory? Write `is_valid_constant_space(text)`.
4. **Parallel check:** How would you split one very large string across several workers?
5. **Testing:** Which test cases would you run, and why is each one needed?

## Assumptions

1. **Empty string:** The source starts at length 1. This bank treats the empty string as valid, which is the usual rule.
2. **Length:** The code sets no upper limit, and longer strings must also work.
3. **Other characters:** The source promises that none appear. In this bank, any other character makes the string invalid in the base problem, including a space or a full-width bracket. `is_valid` returns `False` and does not raise an error. Only `is_valid_ignoring_text` skips such characters.
4. **Round brackets only:** In variant 1, a square or curly bracket is an ordinary other character, so the result is `False`.
5. **Quotes and comments:** Variant 2 has no knowledge of a programming language. A bracket inside a quoted string or a comment still counts.
6. **Custom table:** In variant 3, every opening and closing entry must be one character. No character may appear twice in the table, so `{"|": "|"}` is rejected. A bad table raises `ValueError`, whatever the text is. An empty table is allowed, and then only the empty string is valid.
7. **Error result:** `first_error` returns `None` for a valid string. Otherwise it returns `(index, kind)` with a zero-based index. The kind is `"not_a_bracket"`, `"unmatched_closer"`, `"wrong_type"` or `"unclosed_opener"`.
8. **Which error comes first:** The scan goes from left to right and stops at the first bad character. If the scan finishes and brackets are still open, the index is that of the leftmost open bracket. For `"(("` the result is `(0, "unclosed_opener")`.
9. **Chunks:** A chunk can be empty or hold any number of characters, and a pair can span two chunks. The function stops reading at the first error.
