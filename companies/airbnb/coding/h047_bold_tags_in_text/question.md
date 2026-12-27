# h047: Add bold tags in a string

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** untagged | **Level:** untagged | **Round:** not shown | **Reported month:** not shown | **Mentions:** 1 | **Difficulty:** untagged | **Frequency:** untagged

**Source:** a reported Airbnb interview. Only the title was available, in a list of coding problems. The statement below follows the well-known standard problem with that title (LeetCode 616). The interview version may differ.

## Problem

You receive a string `text` and a list of strings `words`. A match is any place in `text` where one of the words appears as a run of neighboring characters. A word can match in many places, and its matches can overlap each other.

Every character that belongs to at least one match must be bold. Put `<b>` before each bold part and `</b>` after it, and change nothing else in the text. Use as few pairs of tags as you can. This means that two matches share one pair when they overlap, and also when one starts exactly where the other ends.

Write two functions:

- `add_bold_tags(text, words)` returns the tagged string.
- `bold_ranges(text, words)` returns the bold parts as a sorted list of `(start, end)` pairs. `start` is the first bold index, and `end` is one past the last bold index.

## Examples

The source shows no examples. All of these are mine.

| # | `text` | `words` | Ranges | Tagged string |
|---|---|---|---|---|
| 1 | `"sunny beach house"` | `["sun", "beach"]` | `[(0, 3), (6, 11)]` | `"<b>sun</b>ny <b>beach</b> house"` |
| 2 | `"cabana"` | `["cab", "ban"]` | `[(0, 5)]` | `"<b>caban</b>a"` |
| 3 | `"lakeside"` | `["lake", "side"]` | `[(0, 8)]` | `"<b>lakeside</b>"` |
| 4 | `"banana"` | `["ana"]` | `[(1, 6)]` | `"b<b>anana</b>"` |
| 5 | `"loft"` | `["villa"]` | `[]` | `"loft"` |

In example 2 the two matches overlap at the letter `b`. In example 3 they only touch. In example 4 one word matches twice, and the two matches share a letter.

## Constraints

The source shows no limits. These practice limits are mine:

- `0 <= len(text) <= 1000`
- `0 <= len(words) <= 100`
- `1 <= len(word) <= 1000` for every word

Variant 1 raises the limits.

## Variants

The source gives no variants. These four are mine.

1. **Large input:** The text can have 200,000 characters, and the words can have 100,000 characters in total. Write `add_bold_tags_many_words(text, words)`, which returns the same string as `add_bold_tags`.
2. **Ignore case:** `"Beach"` in the text matches the word `"beach"`. The output keeps the letters of the text as they were. Write `add_bold_tags_ignore_case(text, words)`. For `"Beach by the BEACH"` and `["beach"]` the answer is `"<b>Beach</b> by the <b>BEACH</b>"`.
3. **Touching parts stay apart:** Matches share a pair of tags only when they are linked by shared characters. Write `add_bold_tags_split_touching(text, words)`. For `"lakeside"` and `["lake", "side"]` the answer is `"<b>lake</b><b>side</b>"`. With the extra word `"kesi"` the answer is `"<b>lakeside</b>"`.
4. **Safe HTML:** A guest wrote the text, and the result goes straight into a web page. Everything except your own tags must show up as plain text. Write `add_bold_tags_html(text, words)`. Matching uses the original text. For `"a<b & c"` and `["b", "amp"]` the answer is `"a&lt;<b>b</b> &amp; c"`.

## Follow-ups

The source gives no follow-ups. These are mine.

1. The same word list is used for millions of reviews. What do you change?
2. The text arrives as a stream of characters. How soon can you write each character out?
3. Only whole words may match, so `"sun"` must not match inside `"sunny"`. What changes?
4. How does this task differ from tagging review tokens with labels (h008) and from redacting a document (h035)?
5. Which tests would you write first in a live round?

## Assumptions

1. **Statement:** Only the title is known, so the standard form is used.
2. **Touching matches:** Two matches with no gap between them share one pair of tags. Variant 3 changes only this rule.
3. **Case:** Matching is case sensitive, except in variant 2.
4. **Word boundaries:** A word may match inside a longer word.
5. **Empty text:** The answer is the empty string.
6. **Empty word list:** The text comes back unchanged.
7. **Empty word:** An empty word has no characters to make bold, so it is treated as a caller mistake and raises `ValueError`.
8. **Bad `words`:** `words` must be a list or a tuple of strings, and anything else raises `ValueError`. This includes the single string `"abc"`, which Python would otherwise read as three words.
9. **Repeated words:** Duplicates have no effect.
10. **Existing tags:** If the text already holds `<b>`, those characters are ordinary text. Only variant 4 escapes them.
11. **Case rule in variant 2:** Characters are compared one by one after case folding. A character whose folded form has more than one character is lowercased, or kept when that is also longer. So `"ß"` does not match `"ss"`.
12. **Escaping in variant 4:** The five characters `&`, `<`, `>`, `"` and `'` become `&amp;`, `&lt;`, `&gt;`, `&quot;` and `&#x27;`.
