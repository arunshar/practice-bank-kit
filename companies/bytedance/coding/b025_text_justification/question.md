# b025: Newspaper page layout with left or right alignment and a border

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level intern, round online assessment (question 4 of 4 in 70 minutes), reported Mar 2026, mentions 2, difficulty hard (rated for the whole assessment), frequency low.

**Source:** a reported ByteDance interview (Mar 2026). The full question page was available. It states the task in a few sentences and gives no example, interface or limit. The problem below is in our own words. The two mentions cover the whole assessment. It was a CodeSignal assessment with hidden tests, and each problem had roughly 15 to 20 minutes. The same report places it on SWE and SDE intern assessments from winter 2025 to spring 2026. The other three problems of this set are a memory allocator (b024), a count of subarrays with alternating parity (b130) and a relay toward a target (b131). An earlier version of this entry had only a short summary, and it assumed justification on both sides. That task is kept as variant 1.

## Problem

You are given some paragraphs and a line width. Each paragraph is a list of words, and it has a flag that says left or right. Lay the paragraphs out as a newspaper page with a border, and return the page.

Write `layout_page(paragraphs, alignments, width) -> list[str]`. `alignments[i]` is `"left"` or `"right"`, and it belongs to `paragraphs[i]`. The function returns the rows from top to bottom.

- Keep the words in their given order. Put as many words on each line as will fit, with one space between neighbours.
- Each paragraph starts on a new line.
- Every line holds exactly `width` characters of text area. A short line of a left paragraph has its spaces on the right. A short line of a right paragraph has its spaces on the left.
- A border of `*` surrounds the whole page. Each row therefore has `width + 2` characters.

## Examples

The source gives no example. All examples in this file are our own, and the tests check each one.

**Example 1:** One left paragraph and one right paragraph.

```text
paragraphs = [["maps", "help", "us"], ["find", "the", "way", "home"]]
alignments = ["left", "right"], width = 9
result = ["***********",
          "*maps help*",
          "*us       *",
          "* find the*",
          "* way home*",
          "***********"]
```

**Example 2:** A line fits exactly, and a word is as wide as the page.

```text
paragraphs = [["abc", "de"], ["abcdef"], ["a", "b"]]
alignments = ["right", "left", "right"], width = 6
result = ["********",
          "*abc de*",
          "*abcdef*",
          "*   a b*",
          "********"]
```

**Example 3:** The flag changes with every paragraph.

```text
paragraphs = [["a"], ["b"], ["c"]]
alignments = ["right", "left", "right"], width = 3
result = ["*****",
          "*  a*",
          "*b  *",
          "*  c*",
          "*****"]
```

**Example 4:** The page has no paragraphs.

```text
paragraphs = [], alignments = [], width = 4
result = ["******",
          "******"]
```

## Constraints

- The source gives no limits on the number of paragraphs, the number of words or the width.
- We assume that every word is non-empty and that no word is longer than the width.
- The width is at least 1.

## Variants

The source lists no variant of this problem. These five are our own.

1. **Flush on both sides:** Write `justify(words, width)`. There is one list of words and no border. Every line has exactly `width` characters.
   - On a normal line, share the spaces among the gaps as evenly as possible. When they do not divide evenly, the gaps nearest the left get one extra space each.
   - The last line is left-justified. Its words are one space apart, and the rest of the line is spaces.
   - A line that holds a single word is also left-justified.

**Example 1a:** The spare spaces do not divide evenly.

```text
words = ["maps", "help", "us", "find", "the", "way", "home"], width = 15
result = ["maps   help  us",
          "find   the  way",
          "home           "]
```

**Example 1b:** The first two lines fit exactly with single spaces.

```text
words = ["maps", "help", "us", "find", "the", "way", "home"], width = 12
result = ["maps help us",
          "find the way",
          "home        "]
```

**Example 1c:** Single words stand alone in the first and second lines.

```text
words = ["a", "longword", "b", "c"], width = 8
result = ["a       ",
          "longword",
          "b c     "]
```

**Example 1d:** Three gaps share five spaces.

```text
words = ["a", "b", "c", "d", "eeee"], width = 9
result = ["a  b  c d",
          "eeee     "]
```

**Example 1e:** There are no words.

```text
words = [], width = 5
result = []
```

2. **Words longer than the width:** Write `justify_breaking(words, width)`. Cut a long word into pieces of `width` characters, with a shorter last piece when needed. Then lay out the pieces as ordinary words by the rules of variant 1, and add no hyphen.
   - Example: `["go", "abcdefghij", "is", "x"]` with width 4 gives `["go  ", "abcd", "efgh", "ij  ", "is x"]`.
3. **More alignments on the page:** `layout_page` also accepts `"center"` and `"justify"`. A justified paragraph follows the rules of variant 1.
   - Example: `[["hi", "you"], ["to", "all"]]` with `["center", "justify"]` and width 8 gives `["**********", "* hi you *", "*to all  *", "**********"]`.
4. **Words that arrive one at a time:** Write `justify_stream(words, width)`. It takes any iterable of words and returns an iterator over the lines of variant 1. It must not hold the whole text in memory.
5. **Even-looking line breaks:** Write `balanced_lines(words, width)`. You now choose where the lines break. A line that needs $s$ spaces beyond single spacing costs $s^2$, and the last line costs 0. Choose the breaks with the smallest total cost, and then pad the lines by the rules of variant 1.
   - Example: `["aaa", "bb", "cc", "ddddd"]` with width 6 gives `["aaa   ", "bb  cc", "ddddd "]`. That costs $9 + 1 = 10$. The layout of variant 1 has the lines `aaa bb`, `cc` and `ddddd`, and it costs $0 + 16 = 16$.

## Follow-ups

The source lists no follow-ups. These are our own.

1. Does filling each line as far as possible also give the fewest lines?
2. How would you test this function without a second solution to compare with?
3. What changes when the text holds Chinese characters, accents or emoji?
4. The user resizes the window many times, and the text stays the same. How do you find the new number of lines quickly?
5. This was one of four problems in 70 minutes. What would you write first, and what would you check before submitting?

## Assumptions

The source leaves all of these open. This entry makes the following choices.

- **Meaning of the flag:** The page says to pad on the indicated side. We read the flag as the side where the text sits, so `"left"` puts the spaces on the right. Ask the interviewer to confirm this.
- **Types:** The input is a list of word lists and a list of flag strings. The output is a list of row strings. Flag names are lower case, and the two lists have the same length. An unknown flag raises `ValueError`, and so does a flag list of a different length.
- **Width and border:** The width counts the text area only. The border is one `*` thick on all four sides, with no blank padding inside it.
- **Paragraph gaps:** No blank row separates two paragraphs. Two paragraphs never share a line.
- **Exact fit:** A line may be completely full. A word joins the line when the words plus single spaces need at most `width` characters.
- **Zero length:** A paragraph with no words adds no rows. A page with no paragraphs is only the two border rows. No words give an empty list of lines in the variants. An empty word raises `ValueError`.
- **Long words:** In every function except `justify_breaking`, a word longer than the width raises `ValueError`. A word of exactly the width stands alone on its line.
- **Width type:** The width must be an integer of at least 1. Anything else raises `ValueError`, including `True`, and including the case where there are no words.
- **Word content:** A word that contains whitespace raises `ValueError`. Punctuation belongs to its word. One plain string in place of a list also raises `ValueError`.
- **Character count:** Length means Python's `len`, which counts Unicode code points.
- **Last line in variant 1:** The last line stays left-justified even when it holds several words. With one line in total, that line is the last line.
- **Pieces of a long word:** The final short piece may share its line with the words after it. The first piece starts a new line, because it is as wide as the line.
- **Centering:** When the spare spaces are odd in number, the extra one goes on the right.
- **Stream errors:** A bad width raises an error at the call. A bad word raises an error as soon as the iterator reads it. The lines returned before that stay valid, but the line that was still being built is not returned.
- **Equal costs in variant 5:** Among layouts with the same cost, choose the one with more words on the first line, then on the second line, and so on.
