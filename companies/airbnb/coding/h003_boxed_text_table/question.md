# h003: Text justification printed as a bordered table

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE and MLE, level G8 for the MLE report and mid level for one SWE report, round tech screen or phone screen (45 minutes), reported May, Aug and Sep 2026 (last asked 19 Sep 2026), mentions 5, difficulty medium, frequency medium.

**Source:** reported Airbnb interviews (May to Sep 2026). The question page gives the rules, one table example and two follow-ups. The Aug 2026 and Sep 2026 reports describe their versions in only a sentence or two each. The May 2026 report appears only as a title in the trend list.

## Problem

You are given a list of texts, called articles, and an integer `width`. Break each article into lines, and print the result in a plain form and as a bordered table.

**Wrapping rules:**

1. The words keep their order, and a word is never split.
2. No line is longer than the limit.
3. A line must not begin with a punctuation mark such as `.`, `,`, `;`, `:`, `!` or `?`. Ask for the exact set.
4. Avoid a line that holds only one word whenever that is possible.

**Part 1, the plain form:** Lines hold at most `width` characters. Put a line `----` between two consecutive articles.

**Part 2, the table:** Put `|` at both ends of each line and pad the text with spaces on the right. Draw a rule of the form `+---...---+` above the first article, between articles and below the last one. There are exactly `width` characters between the two outer `|` marks.

Write these functions:

- `wrap_words(article, width) -> list[str]` applies rules 1 to 3 only. From the top, each line takes as many words as the rules allow.
- `wrap_article(article, width) -> list[str]` applies all four rules. When several wraps are allowed, return the one with the fewest one-word lines, then the fewest lines, then the longest first line, then the longest second line, and so on.
- `format_articles(articles, width) -> list[str]` returns the lines of Part 1.
- `render_table(articles, width) -> list[str]` returns the rows of Part 2. One space separates the text from the border on each side, so the text has `width - 2` characters.

A punctuation mark that stands alone as a token, as in `towels , coffee`, is where rule 3 matters. Such a mark stays on the line of the word before it, and it does not count as a word in rule 4.

## Examples

**Example 1 (from the source):** This is the table for `width = 55`.

```text
articles = ["Hello world", "How are you today", "Bye"]

+-------------------------------------------------------+
| Hello world                                           |
+-------------------------------------------------------+
| How are you today                                     |
+-------------------------------------------------------+
| Bye                                                   |
+-------------------------------------------------------+
```

All of the examples below are ours. The source gives no other example.

**Example 2:** Rule 4 changes the last two lines.

```text
article = "The host left fresh towels , coffee and a map near the door .", width = 30

wrap_words   -> ["The host left fresh towels ,", "coffee and a map near the", "door ."]
wrap_article -> ["The host left fresh towels ,", "coffee and a map near", "the door ."]
```

**Example 3:** A mark that does not fit takes its word to the next line.

```text
wrap_words("Hello world !", 13) -> ["Hello world !"]
wrap_words("Hello world !", 12) -> ["Hello", "world !"]
```

**Example 4:** Here every line has to change to avoid one lone word at the end.

```text
wrap_words("a b c d ee ff", 6)   -> ["a b c", "d ee", "ff"]
wrap_article("a b c d ee ff", 6) -> ["a b", "c d", "ee ff"]
```

**Example 5:** This is the plain form at width 30, followed by the table at width 32.

```text
articles = [<the article of Example 2>, "Late checkout is fine"]

The host left fresh towels ,
coffee and a map near
the door .
----
Late checkout is fine

+--------------------------------+
| The host left fresh towels ,   |
| coffee and a map near          |
| the door .                     |
+--------------------------------+
| Late checkout is fine          |
+--------------------------------+
```

## Constraints

- The source gives no numeric limits.
- `width` is at least 1 in the plain form and at least 3 in the table.
- When no wrap can satisfy rules 1 to 3, raise `ValueError`. This happens when one word, together with the marks that must stay with it, is longer than the limit.

## Variants

1. **Plain version (source):** This is Part 1 without any border.
2. **Overflowing punctuation (source):** Some interviewers want a mark to stay on the current line even when that line becomes too long. Write `wrap_overflow(article, width)`. It fills lines in the way of `wrap_words`, and only punctuation tokens may pass the limit. Our example is `wrap_overflow("Hello world !", 11) -> ["Hello world !"]`.
3. **Book titles (source, MLE, G8, Sep 2026):** The data is provided, and the candidate prints a list of book titles as a text table. The report gives no layout. One column of titles is `render_table(titles, width)`. We also guess at a version with several columns, `render_grid(rows, widths)`, where a row is as tall as its tallest cell.

```text
rows = [["Title", "Year"], ["A Room of One's Own", "1929"], ["Dune", "1965"]], widths = [14, 6]

+--------------+------+
| Title        | Year |
+--------------+------+
| A Room of    | 1929 |
| One's Own    |      |
+--------------+------+
| Dune         | 1965 |
+--------------+------+
```

4. **Boxed sentence in parts (source, SWE, mid level, Aug 2026):** Part 1 prints one sentence in a box, `box_sentence(sentence, width)`. Part 2 wraps the sentence to the width inside the box, which is `render_table([sentence], width)`. Part 3 is a bonus that prints several sentences with different widths in one box, and follow-up 2 covers it.
5. **Fixed-width justification (source, title only):** The listing also names a plain fixed-width text justification problem. We use its standard form. Write `justify(words, width)`, where every line has exactly `width` characters and the spare spaces are shared among the gaps, with extra ones on the left. The last line and any one-word line are left-justified.

## Follow-ups

The first two come from the source. The others are ours.

1. **Several columns:** You get `n_columns` and a width for each column. Balance one article across the columns. Write `render_columns(article, n_columns, width)`.
2. **Different widths in one outer box:** The first two sentences have narrow widths and the next one is wider. The Aug 2026 report gives 15 and 16 for the first two, and then says that the "second" sentence has width 32. Write `render_mixed_box(sentences, widths)` for stacked blocks, and `render_tiled_box(rows)` for blocks that can sit side by side.
3. How do you handle a word that is longer than the limit?
4. What changes when the text holds Chinese characters, accents or emoji?
5. The article is too large for memory. Can you still print the table?
6. How would you test this in the interview without a second solution?

## Assumptions

- **What the width counts:** We measured the source example. It has 55 dashes between the corner marks, so `width` counts the characters between the borders and a full row has `width + 2`. The summary on the page says that each line has exactly `width` characters. That fits the example only when the borders are not counted.
- **Margins:** The example shows one space before the text. We also keep one space after it, so the table wraps text to `width - 2`. The source does not confirm the right margin.
- **Rules in the table:** Every article in the example is one line long, so the example cannot show whether a rule also separates the wrapped lines of one article. We draw rules only between articles, and they replace the `----` line.
- **Punctuation set:** The default set is `.,;:!?`, and each wrap function takes another set as an optional third argument. The test looks at the first character of a token, so `...` and `.5` also count as punctuation.
- **Punctuation policy:** The mark stays with the word before it, and both move down together when they do not fit. The single space from the input stays between them. The first token of an article may be punctuation, because no word comes before it. Such a first token counts as a word in rule 4.
- **Exact fit:** A line may be completely full. The next word joins when the line, one space and the word need at most the limit.
- **One-word lines:** Rule 4 is a preference and never breaks rules 1 to 3. It applies to every line, including the last. An article with one word keeps its one-word line.
- **Whitespace:** Any run of whitespace, including a newline, counts as one space. Plain lines have no trailing spaces.
- **Empty input:** No articles give an empty list. An empty article adds no plain lines, but its separators stay. In a table it is one blank row.
- **Bad input:** A width that is not an integer, is a boolean or is too small raises `ValueError`. A plain string in place of a list raises `ValueError`, and so does a text that is not a string.
- **Boxed sentence:** `box_sentence` raises `ValueError` when the sentence does not fit on one line.
- **Columns:** `width` is the cell width of one column, borders excluded. Column heights differ by at most one line, and the leftmost columns take the extra lines. Unused columns stay blank.
- **Stacked widths:** Each block wraps to its own width, and the box is as wide as the widest block.
- **Side-by-side widths:** We read the numbers as 15 + 1 + 16 = 32, where the 1 is the inner border. Then two cells sit above one full-width cell. This reading is our inference. Rows with different total widths raise `ValueError`, and a rule shows `+` wherever a border touches it from above or below.
- **Character count:** Length means Python's `len`, which counts Unicode code points.
