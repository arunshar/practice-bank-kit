# b005: Validate a string of brackets

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SRE
- **Level:** senior
- **Round:** the end of the first round of an SRE loop, as a short exercise
- **Reported month:** Sep 2026
- **Mentions:** 2
- **Source:** a reported ByteDance interview (Sep 2026)

The report on this question holds only a short task statement. It says to decide whether the brackets in a string are valid and to run the test cases, and it matches the well-known LeetCode 20. The three bracket types come from a standard practice version, which the report itself does not confirm.

## Problem

You get a string `text` made of round, square and curly brackets: `(`, `)`, `[`, `]`, `{` and `}`. Return `True` when the string is valid and `False` when it is not.

A string is valid when both of these rules hold:

1. Every closing bracket has the same type as the most recent bracket that is still open.
2. No bracket is still open at the end of the string.

Write a function `is_valid(text)`. Then write your own test cases, run them all and show that they pass. The report says that the candidate had to run every test case. A suggested split is 15 minutes to code and 10 minutes to test.

## Examples

The source gives no examples. All of these were written for this bank.

| Input | Output | Reason |
|---|---|---|
| `"()"` | `True` | One pair opens and closes. |
| `"()[]{}"` | `True` | The pairs sit side by side. |
| `"{[()]}"` | `True` | The pairs are nested in the right order. |
| `"(]"` | `False` | The closing bracket has the wrong type. |
| `"([)]"` | `False` | The pairs cross each other. |
| `"(("` | `False` | Two brackets are still open at the end. |
| `")("` | `False` | The first bracket closes nothing. |
| `""` | `True` | There is nothing to match. |

## Constraints

The source gives no limits. This bank uses these limits for practice:

- The length $n$ of `text` is between 0 and 200,000.
- The nesting can be as deep as $n/2$, so a recursive solution can exceed Python's default recursion limit of 1000.

## Variants

The source shows no variant. These three were written for this bank.

1. **Round brackets only:** The string holds only `(` and `)`. Solve it with $O(1)$ extra space in `is_valid_round_only(text)`.
2. **Brackets inside other text:** The string is a line of code or configuration, such as `"f(a[0]) { return; }"`. Skip every character that is not a bracket, in `is_valid_ignoring_text(text)`.
3. **Custom bracket types:** The caller passes a table from each opening character to its closing character, such as `{"<": ">"}`. Write `is_valid_with_pairs(text, pairs)`.

## Follow-ups

The source shows no follow-up. These five were written for this bank.

1. **Error position:** Where is the first error, and what kind of error is it? Write `first_error(text)`.
2. **Input in chunks:** The input is a file that is too large for memory, and it arrives in chunks. Write `is_valid_stream(chunks)`.
3. **No stack:** Can you check all three types without a stack, using only a few integer counters? Write `is_valid_constant_space(text)`.
4. **Parallel check:** How would you split one very large string across several workers?
5. **Testing:** Which test cases would you run, and why is each one needed?

## Assumptions

1. **Bracket types:** The base problem uses round, square and curly brackets. The report does not confirm the types.
2. **Empty string:** The empty string is valid, which is the usual rule. The source does not state it.
3. **Other characters:** Any other character, including a space or a full-width bracket, makes the string invalid in the base problem. `is_valid` returns `False` and does not raise an error. Only `is_valid_ignoring_text` skips such characters.
4. **Round brackets only:** In variant 1, a square or curly bracket is an ordinary other character, so the result is `False`.
5. **Quotes and comments:** Variant 2 has no knowledge of a programming language. A bracket inside a quoted string or a comment still counts.
6. **Custom table:** In variant 3, every opening and closing entry must be one character. No character may appear twice in the table, so `{"|": "|"}` is rejected. A bad table raises `ValueError`. An empty table is allowed, and then only the empty string is valid.
7. **Error result:** `first_error` returns `None` for a valid string. Otherwise it returns `(index, kind)` with a zero-based index. The kind is `"not_a_bracket"`, `"unmatched_closer"`, `"wrong_type"` or `"unclosed_opener"`.
8. **Which error comes first:** The scan goes from left to right and stops at the first bad character. If the scan finishes and brackets are still open, the index is that of the leftmost open bracket. For `"(("` the result is `(0, "unclosed_opener")`.
9. **Chunks:** A chunk can be empty or hold any number of characters, and a pair can span two chunks. The function stops reading at the first error.
