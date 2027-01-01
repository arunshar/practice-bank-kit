# j010: BitFont bitmap renderer

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not shown | difficulty medium | round onsite coding, 60 minutes | reported May 2026 | mentions 6

**Source:** a reported Stripe interview (May 2026). The source labels the frequency as medium. The three parts, their signatures and Examples 1 to 3 come from it. Assumptions marks the rules that are mine.

**Round context:** This question is rarer than the integration and debugging rounds, but it comes back. Few candidates reach the end of Part 3. The page advises you to prepare at least Parts 1 and 2. The round comes in two forms, and the choice depends on the interviewer. One form is a single file in an editor. In the other form you clone a repository, fix an issue from its issue list and write tests with `pytest`. The setup then leaves about 30 minutes for code.

## Problem

You build a system that draws text with bitmap fonts. In such a font, every character is a small grid of pixels. A grid is a list of strings of equal length. Each string holds only the digits `0` and `1`, where `0` is a pixel that is off and `1` is a pixel that is on. A font is a dictionary with a name and its grids:

```python
font = {
    "face": "Simple Font",
    "chars": {
        "H": ["10001", "10001", "11111", "10001", "10001"],
        "I": ["111", "010", "010", "010", "111"],
    },
}
```

**Part 1:** Write `render_character(grid) -> list[str]`. Turn one grid into a picture, with `.` for an off pixel and `#` for an on pixel. Grids of every size are legal. An empty grid gives `[]`, and an empty row gives `""`. Any other cell is invalid.

**Part 2:** Write `render_word(text, font) -> list[str]`. Draw the characters side by side and return one picture. There is no space between two characters. Every grid in a font has the same height, but the widths may differ. Empty text gives `[]`.

**Part 3:** Some fonts are compressed. Each row of a grid is then a string of run lengths. The runs alternate between off and on, and the first run is always off. Each run length is one character: `0` to `9` mean 0 to 9, and `a` to `z` mean 10 to 35. A run of length 0 draws nothing, but it still counts as a run. Write three functions:

- `char_to_length(c) -> int` returns the run length of one character.
- `decode_rle(encoded_rows) -> list[str]` returns the rows of `0` and `1`.
- `render_word_rle(text, font) -> list[str]` does the same as `render_word` for a compressed font.

## Examples

Examples 1 to 3 come from the source. The others are additions for this bank.

**Example 1:** `render_character(["0001000", "0101000"])` returns `["...#...", ".#.#..."]`.

**Example 2:** `render_word("HI", font)` with the font above returns these rows. The source shows the first two.

```text
#...####
#...#.#.
#####.#.
#...#.#.
#...####
```

**Example 3:** `decode_rle(["532", "19"])` returns `["0000011100", "0111111111"]`. The first row has 5 off, 3 on and 2 off. The second row has 1 off and 9 on.

**Example 4:** More calls.

| Call | Result |
|---|---|
| `decode_rle(["05"])` | `["11111"]`, which is 0 off and then 5 on |
| `decode_rle(["a0"])` | `["0000000000"]`, which is 10 off and then 0 on |
| `char_to_length("z")` | `35` |
| `char_to_length("A")` | `ValueError` |
| `render_word("h", font)` | `ValueError`, because the font has only `H` and `I` |

## Constraints

The source shows no limits. This bank uses these choices, and the code does not enforce them:

- A font has 1 to 100 characters, and a grid has at most 64 rows and 64 columns.
- A text has 0 to 100,000 characters.

## Variants

1. **Phrase printer (reported for a minority of rounds):** Part 2 takes another form in some rounds. Write `render_phrase(text, font, max_width=72)`. No line of the picture may be wider than `max_width` columns. A character moves to the next line only when it does not fit on the current one. With the font above, `render_phrase("HIH", font, 8)` draws `HI` on the first line, which is exactly 8 columns wide, and `H` on the second. Ask which form of Part 2 applies before you code.

The page says that later parts add a decoder and an encoder, but it gives no rules for them beyond Part 3. The next four variants are the bank's own practice, and an earlier edition had them for a different font format.

2. **Letter spacing:** Give `render_phrase` one more argument, `gap=0`. Two neighbors on the same line have `gap` empty columns between them.
3. **Write a compressed font:** Write `encode_rle(rows)`, which returns rows that `decode_rle` turns back into the input. The row `["0" * 36]` becomes `["z01"]`. Then write `compress_font(font)`, which returns the font with compressed grids and the extra key `"encoding": "rle"`.
4. **Breaks between words:** Write `render_phrase_by_words(text, font, max_width=72)`. A line break falls between two words when that is possible. A word that is wider than a line is split between characters.
5. **Picture back to text:** Write `read_word(rows, font)`, which returns the text that `render_word` drew. It raises `ValueError` when no text matches or when more than one text matches. For example, a font with `a` as `["1"]` and `b` as `["11"]` makes the picture `["##"]` ambiguous, because `"aa"` and `"b"` look the same.

## Follow-ups

The first three come from the source. The others are additions for this bank.

1. (Source) Write one entry point, `render_text(text, font)`, that accepts both kinds of font and picks the right renderer. It raises `ValueError` for a font that it does not know. The source picks by the `face` name, and it accepts an `encoding` key as an equal choice.
2. (Source) The grids are supposed to share one height. What does your code do when they do not?
3. (Source) What happens when the font lacks a letter of the text, or when the text holds a line break?
4. How would you load the font from a file, and what would you check?
5. When does the compressed form save space, and how large can it get?
6. The text is far too long for memory. How would you change the phrase printer?
7. Your round uses a repository with an issue list. How do you spend the time?

## Assumptions

Items 1 and 2 follow the source. The rest are choices made for this bank.

1. **Spacing:** Characters touch. Only the `gap` argument of variant 2 adds empty columns.
2. **Height:** The grid of the first character of the text sets the height. A shorter grid gets rows of off pixels at the bottom, as wide as that grid.
3. **Taller grid:** A grid that is taller than the first one raises `ValueError`, because cutting it would lose pixels without a warning.
4. **Checks:** A wrong cell, rows of different lengths in one grid, a missing `chars` key or a missing character raises `ValueError`. Only the grids that the text uses are checked. In `read_word` every grid is checked.
5. **Characters:** They are compared exactly, and upper and lower case differ. A space and a line break are ordinary characters that need their own grids.
6. **Run lengths:** Only the ASCII digits and the lower-case ASCII letters are valid. `decode_rle` raises `ValueError` when the decoded rows have different widths.
7. **Lines of a phrase:** Each line is drawn exactly as `render_word` draws it. Rows are not padded on the right, and no empty rows separate two lines. The height of the first character holds for the whole phrase.
8. **Widths of a phrase:** A line that is exactly `max_width` columns wide fits. A character that is wider than `max_width` raises `ValueError`. So does a `max_width` below 1 or a negative `gap`, even for empty text.
9. **Letter gap:** The gap is not counted after the last character of a line.
10. **Words:** Only the space character separates words. Extra spaces disappear, and one space is drawn between two words on a line. The space needs a grid only when the text has two words. A word that is too wide starts on a new line, and the next word may follow its last piece.
11. **Entry point:** When the font has an `encoding` key, the value must be `"raw"` or `"rle"`, and the face is ignored. Otherwise the face must be in `RAW_FACES`, which holds `"Simple Font"`, or in `RLE_FACES`, which holds `"Compressed Font"`. The second name is mine.
12. **Reading a picture:** `read_word([], font)` returns `""`. All grids must have the height of the picture and at least one column.
