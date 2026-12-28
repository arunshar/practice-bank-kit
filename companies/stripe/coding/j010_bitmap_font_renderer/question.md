# j010: BitFont bitmap renderer

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not shown | difficulty medium | round onsite coding, 60 minutes | reported month not shown, counted in the Q1 2026 trend report | mentions 6

**Source:** This is a reported Stripe interview (month not shown, counted in Q1 2026). Only a two-sentence summary and a few trend keywords were available. The font format, the signatures, the limits, the error rules and all examples are choices made for this bank.

**Round context:** The listing shows 6 related discussions, and the Q1 2026 trend report counts about 5. A later guide describes this as a build task, where you add missing logic to a skeleton over several parts. Tests and code quality count as much as finishing there. The trend report says that interviewers do not usually expect every part to be finished.

## Problem

You receive a bitmap font. It maps each character to a drawing made of text cells, where `#` is a filled cell and `.` is an empty cell. A drawing is a list of rows, with the top row first. All drawings in one font have the same height, but their widths may differ.

**Part 1:** Write `render(font, text, gap=1)`. It draws `text` on one line and returns the bitmap as a list of rows. Neighboring characters have `gap` empty columns between them.

**Part 2:** Write `render_wrapped(font, text, max_width, gap=1, line_gap=1)`. No line may be wider than `max_width` columns. A character moves to the next line only when it does not fit on the current one. Every row is padded on the right with `.` to `max_width`, and `line_gap` empty rows separate two lines.

Both functions raise `ValueError` for bad input, such as a character with no drawing. Assumptions lists every case.

## Examples

The source gives no examples. All of these are additions for this bank, and they use this font:

```text
H      I      space   !
#.#    ###    ...     #
#.#    .#.    ...     #
###    .#.    ...     #
#.#    .#.    ...     .
#.#    ###    ...     #
```

`render(font, "HI")` returns these rows:

```text
#.#.###
#.#..#.
###..#.
#.#..#.
#.#.###
```

`render(font, "I!")` returns these rows:

```text
###.#
.#..#
.#..#
.#...
###.#
```

`render_wrapped(font, "HIH", 8)` returns these rows. `HI` takes 7 columns, and `HIH` would take 11.

```text
#.#.###.
#.#..#..
###..#..
#.#..#..
#.#.###.
........
#.#.....
#.#.....
###.....
#.#.....
#.#.....
```

| Call | Result |
|---|---|
| `render(font, "")` | five empty strings |
| `render_wrapped(font, "", 8)` | an empty list |
| `render(font, "h")` | `ValueError`, because the font has only `H` |
| `render_wrapped(font, "H", 2)` | `ValueError`, because `H` is 3 columns wide |

## Constraints

The source shows no limits. This bank uses these choices:

- A font has 1 to 100 characters, and a drawing has at most 64 rows and 64 columns.
- A text has 0 to 100,000 characters.
- `max_width` is at least 1, and `gap` and `line_gap` are at least 0.

The code does not enforce the upper limits on the font and the text.

## Variants

The summary says that later parts add a decoder or an encoder that sends arbitrary input through the drawings. The trend keywords for this question include compression, decompression and run lengths. The first three variants build those ideas, and their details are choices made for this bank. The last two variants are additions for this bank.

1. **Decoder (from the source):** Write `decode(font, rows, gap=1)`, which takes a one-line bitmap and returns its text. All drawings in the font have the same width here.
2. **Compressed bitmap (from the source):** Each row is written as its runs of equal cells, and each run is its length followed by its cell. Every row ends with `/`. The rows `["###.", "...."]` become `"3#1./4./"`. Write `compress(rows)` and `decompress(data)`.
3. **Message in, message out (from the source):** Write `encode_message(font, text, gap=1, replacement=None)`, which returns the compressed one-line drawing of `text`. Write `decode_message(font, data, gap=1)`, which returns the text again. It reads the drawing with the decoder from variant 1, so all drawings in the font must have the same width. The sample font above does not meet this rule, because `!` is 1 column wide. When `replacement` is a character of the font, it is drawn for every character that has no drawing. For example, `"I"` becomes `"3#/1.1#1./1.1#1./1.1#1./3#/"`.
4. **Breaks between words (added):** Write `render_word_wrapped(font, text, max_width, gap=1, line_gap=1)`. A line break falls between two words when that is possible. A word that is wider than a line is split between characters.
5. **Decoder for mixed widths (added):** Write `decode_mixed(font, rows, gap=1)`, which works for drawings of any widths. It raises `ValueError` when no text matches or when more than one text matches. For example, a font with `i` as `["#"]` and `u` as `["#.#"]` makes the bitmap `["#.#"]` ambiguous, because `"ii"` and `"u"` look the same.

## Follow-ups

The source shows no follow-up questions. All of these are additions for this bank.

1. How would you load the font from a file, and what would you check?
2. How would you decode a bitmap that `render_wrapped` produced?
3. When does the compressed form save space, and how large can it get?
4. The text is far too long for memory. How would you change the renderer?
5. How would you store and compare the drawings if speed mattered a lot?
6. Which tests would you write first in a 60-minute round?

## Assumptions

Every item is a choice made for this bank, because the source leaves it open.

1. The font is a Python mapping from a single character to a list of equal-length strings. It has at least one character, and each drawing has at least one row and one column.
2. The functions check the whole font first. A malformed font raises `ValueError` even when the text does not use the bad drawing.
3. Characters are compared exactly. Upper and lower case differ, and a character means one Python code point.
4. A space is an ordinary character that needs its own drawing. A line break has no special meaning.
5. A character with no drawing raises `ValueError`. Only `encode_message` offers a replacement, and that replacement must have a drawing of its own.
6. Widths count columns of cells, not characters. A line that is exactly `max_width` columns wide fits.
7. The gap stands only between two characters of the same line. It is not counted after the last one, and a gap of 0 lets drawings touch.
8. `render_wrapped` keeps every space, also at the start or the end of a line. A drawing wider than `max_width` raises `ValueError` only when the text uses it.
9. Empty text gives one empty row per font row in `render`, and no rows at all in the two wrapping functions. No `line_gap` rows come before the first line or after the last one.
10. A negative `gap` or `line_gap`, or a `max_width` below 1, raises `ValueError`.
11. The decoders need rows of equal length and the same number of rows as the font. They reject other cells, a filled cell in a gap, an unknown shape, and a bitmap that ends inside a drawing or a gap.
12. Two characters may share the same drawing. The decoders raise `ValueError` only when they meet that drawing.
13. `decode` raises `ValueError` for a font with several widths, even when the bitmap uses only one of them.
14. `compress([])` is `""`, and `compress([""])` is `"/"`. `compress` writes the longest possible runs without leading zeros.
15. `decompress` also accepts leading zeros and neighboring runs of the same cell, so `"2#1#/"` gives `["###"]`. It rejects a zero or missing count, a count with no cell, a last row with no `/`, rows of different lengths, and any digit outside `0` to `9`.
16. `decompress` accepts a bitmap of exactly 1,000,000 cells (`MAX_CELLS`) and rejects a larger one. `compress` does not check this limit.
17. In `render_word_wrapped`, only the space character separates words. Extra spaces disappear, and one space is drawn between two words on a line. The width of the space never raises an error, because a space that does not fit is not drawn. A word that is too wide starts on a new line, and the next word may follow its last piece.
