# f033: Reverse each alphanumeric run in a string

- **Kind:** coding
- **Topic:** two pointers and sliding window
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen
- **Reported month:** Jun 2026
- **Mentions:** 1
- **Difficulty:** easy
- **Source:** a reported Snowflake interview (Jun 2026)

**Source coverage:** The full question page was available. It gives the task, one example and two short notes. It gives no function signature, no size limits, no variants and no follow-ups.

## Problem

You get a string `text`. Call a character a run character when it is an English letter or a digit. A run is a block of neighboring run characters that cannot be made longer on either side.

Write `reverse_alphanumeric_runs(text: str) -> str`. It returns the string in which the characters of each run appear in the opposite order. Each run keeps its place in the string. Every other character, such as a space, a punctuation mark or an apostrophe, stays at the index where it was.

An apostrophe is not a run character, so it separates two runs. The word `Let's` therefore holds the runs `Let` and `s`, and it becomes `teL's`.

## Examples

Example 1 comes from the source. The other examples are mine. Quotes mark the ends of each string.

| # | `text` | Output | What it checks |
|---|---|---|---|
| 1 | `"Hello! 2026!!! Let's dance!!!"` | `"olleH! 6202!!! teL's ecnad!!!"` | the source example |
| 2 | `"abc123"` | `"321cba"` | letters and digits share one run |
| 3 | `"  ab  cd"` | `"  ba  dc"` | spaces at the start, and a run that touches the end |
| 4 | `"snake_case"` | `"ekans_esac"` | the underscore separates runs |
| 5 | `"?!  ..."` | `"?!  ..."` | no run at all |
| 6 | `""` | `""` | the empty string |

## Constraints

The source states no limits. These are practice values.

- The string has at most $10^6$ characters.
- The function should finish in about a second at that size.

## Variants

The source reports no variants. These four are mine, and `solution.py` has code for each one.

1. **In place (`reverse_alphanumeric_runs_in_place(chars)`):** The input is a list of single characters. Change that list with $O(1)$ extra space and return `None`.
2. **Stream (`iter_reverse_alphanumeric_runs(chunks)`):** The text arrives in chunks that can be cut at any point, even inside a run. Yield pieces that join to the full answer. Yield each piece as early as the rules allow.
3. **Custom rule (`reverse_runs_where(text, belongs)`):** The caller passes a function that decides whether a character is a run character. With a rule that also accepts the apostrophe, `Let's` becomes `s'teL`.
4. **One reversal across the string (`reverse_across_fixed(text)`):** Treat all run characters of the whole string as one sequence and reverse it. The other characters still keep their indices. Example 1 becomes `"ecnad! steL!!! 620'2 olleH!!!"`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Can you do it without a second buffer of size $n$?
2. The text is a stream that does not fit in memory. What do you have to hold?
3. What changes for text in other languages, or for accented letters?
4. The product team wants `Let's` to become `s'teL`. What do you change?
5. The input is a UTF-8 byte buffer in C++. Does the same method still work?
6. How would you split the work over several machines?
7. Which tests would you write first?

## Assumptions

- **In place:** The summary of the question says "in place", but a Python string cannot be changed. I assume that the base function returns a new string. Variant 1 covers the version that changes a list.
- **Run characters:** Only `A` to `Z`, `a` to `z` and `0` to `9` count, because the source says English letters and digits. An accented letter, a digit from another script and the underscore all stay fixed and separate runs.
- **Touching runs:** Letters and digits do not separate each other, so `abc123` is one run. One fixed character is enough to separate two runs.
- **Short input:** The empty string gives the empty string. A run of one character does not change.
- **Case:** A letter keeps its case when it moves, so `Hello` becomes `olleH`.
- **Characters:** One character means one Unicode code point, which is one item of a Python string.
- **Wrong types:** An argument that is not a `str` raises `ValueError`. In variant 1, the argument must be a `list` whose items are all strings of length 1. The function checks the whole list first, so a bad list is left unchanged.
- **Stream pieces:** Yielded pieces are never empty, and chunks may be empty. After each chunk, everything that later input cannot change has been yielded. A chunk that is not a `str` raises `ValueError` when the function reaches it.
- **Custom rule:** `belongs` gets one character, and its answer depends only on that character. A value that is not callable raises `ValueError`.
