# g139: Count the lines of a document at a fixed width

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level new grad, round onsite coding round 1 (45 minutes), last asked February 2026 (1 Feb 2026), mentions 1, difficulty medium, frequency single report.

**Source:** a reported Google interview (Feb 2026). The page frames the task as an online document whose pages have a limited width. It gives the rules, one worked example and a list of edge cases.

## Problem

The input is `text`, which is a string, and `width`, which is the largest number of characters on one line. Every character has the same width. Return the number of lines that the text needs.

The layout follows these rules:

1. Words are separated by whitespace. A word never continues on the next line.
2. Words on the same line have one space between them. Several whitespace characters in a row count as one gap.
3. Each line takes as many words as fit, in the given order.
4. A newline character `\n` starts a new line every time, even when the current line is empty.
5. Whitespace at the end of a line does not count toward the width.

The source lets you assume that each word fits within `width`.

Write `count_lines(text, width) -> int`. The function name is mine.

## Examples

The first row comes from the source. The source also names the texts of rows 2 and 3 as test cases, and it asks for tests with words as long as the line and with a width of 1, as in rows 4 and 5. It gives no answers for these tests. The answers, the other details of these rows and the remaining rows are mine.

| # | Text | Width | Lines | Reason |
|---|---|---|---|---|
| 1 | `"Hello world\nFoo bar baz qux"` | 10 | 4 | The lines are `Hello`, `world`, `Foo bar` and `baz qux`. |
| 2 | `"a\n\n\nb"` | 1 | 4 | The two lines in the middle are empty. |
| 3 | `" leading"` | 7 | 1 | The space at the start takes no room. |
| 4 | `"abc def"` | 3 | 2 | Each word has exactly the width of the line. |
| 5 | `"a b c"` | 1 | 3 | A width of 1 leaves no room for a space. |
| 6 | `"ab cd"` | 5 | 1 | Two words and one space fill the line exactly. |
| 7 | `"one  \t two   "` | 7 | 1 | The gap collapses to one space. |
| 8 | `"end\n"` | 5 | 2 | The newline opens a second line, which stays empty. |
| 9 | `""` | 5 | 1 | An empty document still shows one line. |

## Constraints

The source states no limits. I use these:

- The text has up to $10^6$ characters.
- `width` is an integer of at least 1.

## Variants

1. **Return the lines (named by the source as a likely follow-up):** Write `render_lines(text, width)`, which returns the list of lines without trailing spaces. An empty line is the empty string.
2. **Words that are too long (the source names this edge case):** With `break_long_words=True`, `count_lines` and `render_lines` put such a word at the start of a new line and cut it after every `width` characters. The next word may follow its last part. The text `"ab abcdefg h"` with width 3 gives `ab`, `abc`, `def` and `g h`. The source does not say how to treat such a word, so this rule is mine.
3. **Even lines (named by the source):** Write `least_ragged_lines(text, width)`. For every line except the last one of a paragraph, square the number of unused characters. Choose the breaks with the smallest sum. The text `"aaa bb cc ddddd"` with width 6 gives `aaa`, `bb cc` and `ddddd`.
4. **Text in pieces (mine):** Write the class `LineCounter(width, break_long_words=False)` with the methods `feed(text)` and `total()`. The pieces can end inside a word.

## Follow-ups

These are mine, for practice.

1. Does your method give the smallest possible number of lines?
2. The user drags the edge of the window, so the width changes many times. How do you avoid reading the whole text each time?
3. The user types one character in the middle of a long document. What must be computed again?
4. A page shows 50 lines. How many pages does the document need?
5. What changes when characters have different widths?

## Assumptions

- **Newline at the end:** The rules say that `\n` always starts a new line, so `"end\n"` has 2 lines. Some editors show this differently, so confirm it.
- **Empty text:** It gives 1 line, which follows from the same view: the count is at least one more than the number of newlines. Returning 0 is another possible choice.
- **Whitespace:** Whitespace is whatever Python's `str.isspace` accepts. Only `\n` starts a new line. A tab or a carriage return is an ordinary gap, so text with `\r\n` line ends works too.
- **Word longer than the width:** It raises `ValueError`, unless `break_long_words` is set. `least_ragged_lines` always raises the error.
- **Bad arguments:** A text that is not a string, or a width that is not an integer of at least 1, raises `ValueError`. `True` is not accepted as a width.
- **Ties in even lines:** Among layouts with the same sum, each line from the top takes as many words as possible.
- **After an error:** A `LineCounter` that raised an error must not be used again.
