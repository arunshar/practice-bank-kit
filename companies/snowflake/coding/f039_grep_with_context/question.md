# f039: Grep with context lines

**Kind:** coding | **Topic:** two pointers and sliding window | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month untagged | **Mentions:** 1 (single report)

**Source:** a reported Snowflake interview. Only a listing card was available. It gives the title, one sentence that says the input is a scanned document stored as an array of strings with one line in each string, and the tags string-processing, parsing, io and medium. The pattern, the context counts, the merge rule, the signatures and all examples below are ours. They follow the usual behavior of the `grep` command line tool.

## Problem

You get a scanned document as an array of strings, and each string is one line. You also get a search pattern and two counts, `before` and `after`.

A line matches when it contains the pattern. Return every matching line together with the `before` lines above it and the `after` lines below it. Keep the lines in document order. When the context of two matches overlaps, each line still appears only once.

Write `grep_context(lines, pattern, before=0, after=0)`, which returns a list of strings.

- The pattern is plain text, and upper and lower case are different.
- Context stops at the first and last line of the document.
- A matching line can also be context for another match. It still appears once.
- Two lines with equal text at different positions are different lines, so both can appear.

## Examples

The source shows no examples, so all of these are ours. They use this document.

```text
1   INVOICE 1042
2   Customer: Lake Foods
3   Item: flour
4   Total: 80
5   Paid in full
6   INVOICE 1043
7   Customer: Hill Bakery
8   Item: sugar
9   Total: 45
10  Payment late
```

The numbers are only labels for this page. They are not part of the strings.

1. The pattern is `Total`, with `before=1` and `after=1`. The matches are lines 4 and 9. The answer is lines 3, 4, 5, 8, 9 and 10.
2. The pattern is `INVOICE`, with `before=1` and `after=2`. The matches are lines 1 and 6. Line 1 has nothing above it. The answer is lines 1, 2, 3, 5, 6, 7 and 8.
3. The pattern is `Item`, with `before=1` and `after=4`. The matches are lines 3 and 8, and both contexts cover line 7. The answer is lines 2 to 10, each one once.
4. The pattern is `total`, with any counts. The answer is the empty list, because case matters.

## Constraints

The source states no limits. These are ours.

- The document has 0 to 100,000 lines, and its total length is up to 10,000,000 characters.
- `before` and `after` are integers of at least 0, and they can be larger than the document.
- A negative count raises `ValueError`.

## Variants

The card shows no variants. These are likely ones, and we wrote them.

1. **Block ranges:** `find_blocks(lines, pattern, before, after)` returns the merged blocks as pairs `(first, last)`. Line numbers start at 1, and both ends are included.
2. **Printed report:** `grep_report(lines, pattern, before, after)` returns lines in the style of `grep -n`. A match prints as `4:Total: 80`, and a context line prints as `3-Item: flour`. A line `--` separates two blocks when document lines are missing between them.
3. **Stream:** `stream_context(lines, pattern, before, after)` accepts any iterable, such as a file that is too large for memory or a log that never ends. It yields `(number, text, is_match)` records, and it hands over each record as soon as the record is known to belong in the output.
4. **Match options:** `stream_context` and `grep_report` also accept `ignore_case`, `use_regex` and `invert`. The last one selects the lines that do not match.
5. **Separate blocks:** `context_per_match(lines, pattern, before, after)` returns one list for each match and does not merge anything, so a line can appear in several lists.

## Follow-ups

The card shows no follow-ups. These are ours.

1. The file is far larger than memory. How much must you keep?
2. The input is a live log. When can you print each line?
3. The interviewer wants many patterns at once. What changes?
4. The user asks for only the first $k$ matches. When can you stop reading?
5. The same document gets thousands of different queries. How do you avoid a full scan each time?
6. The document came from a scanner, so a phrase can break across two lines or contain a wrong character. How do you still find it?
7. How would you search one very large file with several workers?

## Assumptions

- **Pattern:** It is plain text by default. A character such as `.` or `*` has no special meaning unless `use_regex` is set.
- **Empty pattern:** Every line contains the empty string, so every line matches. The `grep` tool does the same.
- **Line content:** No string holds a newline character. Empty lines are allowed, and they count as lines.
- **Overlap:** A line that belongs to several contexts appears once.
- **Touching blocks:** Two blocks with no missing line between them, such as lines 1 to 3 and lines 4 to 6, form one block. There is no separator between them.
- **Gap of one line:** One missing line is enough to make two blocks.
- **Zero counts:** With `before=0` and `after=0`, only matching lines come back. The report then prints no `--` lines, and `find_blocks` still joins neighboring matches.
- **Overlap in the report:** A line that matches is printed with `:`, even when it is also context for another match.
- **Counts:** `before` and `after` are separate. A single context number $c$ means that both equal $c$. A negative number, a bool or a value that is not an `int` raises `ValueError`.
- **Case:** `ignore_case` compares plain text after `str.casefold`. With `use_regex` it uses the ignore-case flag of Python's `re` module.
- **Regular expression:** It may match anywhere in the line. An expression that Python cannot compile raises `ValueError`.
- **Early errors:** `stream_context` raises its errors when it is called, before the first record is requested.
- **Input:** The input list is not changed.
