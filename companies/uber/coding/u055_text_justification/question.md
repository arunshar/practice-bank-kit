# u055: Text justification

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (full time) | **Level:** not stated | **Round:** technical phone screen with two problems | **Reported:** Aug 2026, for an interview held in Jan to Mar 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Uber interview (Aug 2026). The source gave the full statement, the limits, one example and a worked solution. The source links it to the well-known problem Text Justification (LeetCode 68). The hint and the test cases were hidden. The second problem of the same screen was the minimum number of meeting rooms (see u002). The reporter found the interviewer not very engaged, finished both problems with 7 to 8 minutes left and was still rejected, without a stated reason.

## Problem

You are given a list of words and a line width. Lay the words out as lines of text that are flush on both sides. Write `justify(words, width) -> list[str]`, which returns the lines from top to bottom.

- Keep the words in their given order. Put as many words on each line as will fit, with at least one space between neighbours.
- Every returned line has exactly `width` characters, and only spaces are used as padding.
- On a normal line, share the spaces among the gaps as evenly as possible. When they do not divide evenly, the gaps nearest the left get one extra space each.
- The last line is left-justified. Its words are one space apart, and the rest of the line is spaces.
- A line that holds a single word is also left-justified.

The source also fixes an input format, so write `format_text(text) -> str` as a wrapper. The first line of `text` is the width. The second line holds the words, with single spaces between them. Return the laid-out lines joined by newline characters.

## Examples

Example 1 comes from the source. The others are our own. The tests check each one.

**Example 1 (source):** The first line shares its spaces evenly, and the second line does not.

```text
input text:
16
This is an example of text justification.

result = ["This    is    an",
          "example  of text",
          "justification.  "]
```

**Example 2:** The spare spaces do not divide evenly.

```text
words = ["maps", "help", "us", "find", "the", "way", "home"], width = 15
result = ["maps   help  us",
          "find   the  way",
          "home           "]
```

**Example 3:** The first two lines fit exactly with single spaces.

```text
words = ["maps", "help", "us", "find", "the", "way", "home"], width = 12
result = ["maps help us",
          "find the way",
          "home        "]
```

**Example 4:** Single words stand alone in the first and second lines.

```text
words = ["a", "longword", "b", "c"], width = 8
result = ["a       ",
          "longword",
          "b c     "]
```

**Example 5:** Three gaps share five spaces.

```text
words = ["a", "b", "c", "d", "eeee"], width = 9
result = ["a  b  c d",
          "eeee     "]
```

**Example 6:** There are no words.

```text
words = [], width = 5
result = []
```

## Constraints

These limits come from the source.

- There are 1 to 300 words.
- Each word has at least 1 character and at most `width` characters.
- The width is at most 100.
- A word contains no whitespace.

## Variants

The source lists no variants. These four are our own guesses at how the task could be changed.

1. **Words longer than the width:** Write `justify_breaking(words, width)`. Cut a long word into pieces of `width` characters, with a shorter last piece when needed. Then lay out the pieces as ordinary words, and add no hyphen.
   - Example: `["go", "abcdefghij", "is", "x"]` with width 4 gives `["go  ", "abcd", "efgh", "ij  ", "is x"]`.
2. **A page with alignments and a border:** Write `layout_page(paragraphs, alignments, width)`. Each paragraph is a list of words, and it has its own alignment: `"left"`, `"right"`, `"center"` or `"justify"`. Each paragraph starts on a new line. Surround the whole page with a border of `*`, so each row has `width + 2` characters.
   - Example: `[["hi", "you"], ["to", "all"]]` with `["left", "right"]` and width 8 gives `["**********", "*hi you  *", "*  to all*", "**********"]`.
3. **Words that arrive one at a time:** Write `justify_stream(words, width)`. It takes any iterable of words and returns an iterator over the lines. It must not hold the whole text in memory.
4. **Even-looking line breaks:** Write `balanced_lines(words, width)`. You now choose where the lines break. A line that needs $s$ spaces beyond single spacing costs $s^2$, and the last line costs 0. Choose the breaks with the smallest total cost, and then pad the lines by the base rules.
   - Example: `["aaa", "bb", "cc", "ddddd"]` with width 6 gives `["aaa   ", "bb  cc", "ddddd "]`. That costs $9 + 1 = 10$. The base layout has the lines `aaa bb`, `cc` and `ddddd`, and it costs $0 + 16 = 16$.

## Follow-ups

The source lists no follow-ups. These are our own.

1. Does filling each line as far as possible also give the fewest lines?
2. How would you test this function without a second solution to compare with?
3. What changes when the text holds Chinese characters, accents or emoji?
4. The user resizes the window many times, and the text stays the same. How do you find the new number of lines quickly?
5. This was one of two problems in one phone screen. How would you divide the time, and what would you do with the minutes left at the end?

## Assumptions

The source settles the packing rule, the left gaps, the last line and single-word lines. It leaves the points below open, and this entry makes the following choices.

- **Source limits:** The code does not enforce 300 words or a width of 100, so larger inputs also work. It does enforce the rules on word length and whitespace.
- **Exact fit:** A line may be completely full. A word joins the line when the words plus single spaces need at most `width` characters.
- **Zero length:** The source promises at least one word. Here, no words give an empty list of lines. An empty word raises `ValueError`, because it would create a gap with no visible word beside it.
- **Long words:** In `justify`, `layout_page`, `justify_stream` and `balanced_lines`, a word longer than the width raises `ValueError`. A word of exactly the width stands alone on its line.
- **Width:** The width must be an integer of at least 1. Anything else raises `ValueError`, including `True`, and including the case where there are no words.
- **Word content:** A word that contains whitespace raises `ValueError`. Punctuation belongs to its word. One plain string in place of a list also raises `ValueError`.
- **Character count:** Length means Python's `len`, which counts Unicode code points.
- **Last line:** The last line stays left-justified even when it holds several words. With one line in total, that line is the last line.
- **Pieces of a long word:** The final short piece may share its line with the words after it. The first piece starts a new line, because it is as wide as the line.
- **Centering:** When the spare spaces are odd in number, the extra one goes on the right.
- **Page edge cases:** A paragraph with no words adds no rows. A page with no paragraphs is only the two border rows. The numbers of paragraphs and alignments must match, and alignment names are lower case.
- **Stream errors:** A bad width raises an error at the call. A bad word raises an error when the iterator reaches it, after any finished lines have been returned.
- **Equal costs in variant 4:** Among layouts with the same cost, choose the one with more words on the first line, then on the second line, and so on.
- **Input text:** In `format_text`, the first line may have whitespace around the number. The number may contain only the digits 0 to 9, so `+16`, `1_6` and digits of other scripts raise `ValueError`. An empty text or a missing number also raises `ValueError`.
- **Words in the input text:** Any run of whitespace separates two words, and words on further lines are also read. A text with a width and no words gives an empty string.
- **Output text:** The spaces at the end of a line are kept, because each line must have exactly `width` characters. There is no newline after the last line.
