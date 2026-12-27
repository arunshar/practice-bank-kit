# f055: Valid parentheses

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SWE
- **Level:** untagged
- **Round:** untagged
- **Reported month:** not shown
- **Mentions:** 1
- **Difficulty:** easy
- **Source:** a reported Snowflake interview (month not shown)

**Source coverage:** Only a title and a one-sentence summary were available. The summary says that the input is a string made of the six bracket characters below. It does not state the task, so the validity rules follow the standard form of the problem (LeetCode 20). The signature, the examples, the limits, the variants and the follow-ups are also not from the source.

## Problem

You get a string `text` made of round, square and curly brackets: `(`, `)`, `[`, `]`, `{` and `}`. Return `True` when the string is valid and `False` when it is not.

A string is valid when both of these rules hold:

1. Every closing bracket has the same type as the most recent bracket that is still open.
2. No bracket is still open at the end of the string.

Write a function `is_valid(text)`. Then write your own test cases, run them all and show that they pass. Reports on other Snowflake rounds say that candidates write and run their own tests.

## Examples

The source gives no examples. `"()[]{}"` and `"(]"` are standard examples of the public problem, and the others were written for practice.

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

The source gives no limits. These limits are practice choices:

- The length $n$ of `text` is between 0 and 200,000.
- The nesting can be as deep as $n/2$, and the function must still work at that depth.

## Variants

The source shows no variant. These three were written for practice.

1. **Round brackets only:** The string holds only `(` and `)`. Solve it in `is_valid_round_only(text)` with extra memory that does not grow with the input.
2. **Brackets inside other text:** The string is a line of code or configuration, such as `"f(a[0]) { return; }"`. Skip every character that is not a bracket, in `is_valid_ignoring_text(text)`.
3. **Custom bracket types:** The caller passes a table from each opening character to its closing character, such as `{"<": ">"}`. Write `is_valid_with_pairs(text, pairs)`.

## Follow-ups

The source shows no follow-up. These five were written for practice.

1. **Error position:** Where is the first error, and what kind of error is it? Write `first_error(text)`.
2. **Input in chunks:** The input is a file that is too large for memory, and it arrives in chunks. Write `is_valid_stream(chunks)`.
3. **Very little memory:** Can you check all three types when the memory beyond the input is limited to a few integers? A slower running time is allowed. Write `is_valid_low_memory(text)`.
4. **Parallel check:** How would you split one very large string across several workers?
5. **Testing:** Which test cases would you run, and why is each one needed?

## Assumptions

1. **Bracket types:** The base problem uses round, square and curly brackets. The source names these six characters.
2. **Empty string:** The empty string is valid, which is the usual rule. The source does not state it.
3. **Other characters:** Any other character, including a space or a full-width bracket, makes the string invalid in the base problem. `is_valid` returns `False` and does not raise an error. Only `is_valid_ignoring_text` skips such characters.
4. **Round brackets only:** In variant 1, a square or curly bracket is an ordinary other character, so the result is `False`.
5. **Quotes and comments:** Variant 2 has no knowledge of a programming language. A bracket inside a quoted string or a comment still counts.
6. **Custom table:** In variant 3, every opening and closing entry must be one character. No character may appear twice in the table, so `{"|": "|"}` is rejected. A bad table raises `ValueError`. An empty table is allowed, and then only the empty string is valid.
7. **Error result:** `first_error` returns `None` for a valid string. Otherwise it returns `(index, kind)` with a zero-based index. The kind is `"not_a_bracket"`, `"unmatched_closer"`, `"wrong_type"` or `"unclosed_opener"`.
8. **Which error comes first:** The scan goes from left to right and stops at the first bad character. If the scan finishes and brackets are still open, the index is that of the leftmost open bracket. For `"(("` the result is `(0, "unclosed_opener")`.
9. **Chunks:** A chunk can be empty or hold any number of characters, and a pair can span two chunks. The function stops reading at the first error.
