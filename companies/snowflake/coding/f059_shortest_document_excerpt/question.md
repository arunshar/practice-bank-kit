# f059: Document target coverage and minimum window

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Snowflake interview. Only a short listing summary was available. It showed no signature, no example, no size limit and no follow-up. The function names, the examples and the detailed rules below are mine.

## Problem

You get a document and a list of target words. The document is ordinary text with punctuation. The target list may repeat a word, and each repeat asks for one more copy of that word.

Clean the punctuation away before you compare words. Then produce three results:

1. Say whether the document covers the targets. It does when it holds each target at least as many times as the list does.
2. Count how many times each distinct target occurs in the whole document.
3. Return the shortest excerpt of the document that covers all the targets. The excerpt must be the original text, with its own capital letters and punctuation.

Write these functions for the base problem:

- `split_words(document)` returns the words in order. Each `Word` holds the normalized text, the `start` and `end` offsets in the original document, and the position `index` among the words.
- `count_targets(document, targets)` returns a dictionary from each normalized target to its count.
- `covers_targets(document, targets)` returns a Boolean.
- `shortest_excerpt_span(document, targets)` returns `(start, end)`, where `end` is one past the last character. It returns `None` when the targets are not covered.
- `analyze_document(document, targets)` returns a `Report` with `covered`, `counts` and `excerpt`.

## Examples

The source shows no example. All five examples here are mine.

| # | Document | Targets | Covered | Counts | Excerpt |
|---|---|---|---|---|---|
| 1 | `The cat saw a dog. The dog, the CAT: friends!` | `the, cat, the` | yes | the 3, cat 2 | `The dog, the CAT` at `(19, 35)` |
| 2 | `One fish, two fish.` | `fish, fish, fish` | no | fish 2 | `None` |
| 3 | `I don't know a well-known way; you don't, well, know?` | `know, DON'T` | yes | know 2, don't 2 | `don't know` |

In example 1, the excerpt needs two copies of `the` and one `cat`. In example 3, `well-known` is one word, so it does not count as `know`.

Example 4 shows that the unit of length matters. The document is `red extraordinarily blue . . . . . . . . . . . . red a b blue` and the targets are `red, blue`. The excerpt with the fewest characters is `red a b blue`. The excerpt with the fewest words is `blue . . . . . . . . . . . . red`, because the dots are not words.

Example 5 shows a tie. The document is `a b a` and the targets are `a, b`. Both `(0, 3)` and `(2, 5)` have three characters, and the base function returns `(0, 3)`.

## Constraints

- The source gives no size limits.
- Aim for a running time that is linear in the length of the document plus the total length of the targets.

## Variants

The source shows no variant. These three are mine, and the first one covers a point that the summary leaves open.

1. **Fewest words:** `fewest_words_span(document, targets)` measures an excerpt by its number of words.
2. **All ties:** `all_shortest_spans(document, targets)` returns every span that ties for the fewest characters.
3. **Many queries:** `DocumentSearcher(document).analyze(targets)` answers many target lists for one fixed document.

## Follow-ups

The source shows no follow-up. These are likely ones that I added for practice:

1. The document is too large for memory and arrives as a stream. What changes?
2. The same document receives many target lists. How do you avoid reading it again each time?
3. A target may be a phrase such as `new york`. What changes?
4. The targets must appear in the given order. Does the same method still work?
5. How would you handle word forms, such as `run` and `running`?

## Assumptions

- **Length:** The excerpt length counts characters of the original text, including spaces and punctuation inside the excerpt. The fewest-words variant covers the other reading.
- **Excerpt edges:** An excerpt starts at the first character of a word and ends at the last character of a word. Outer punctuation is left out, so `(Hello!)` gives `Hello`.
- **Tie rule:** The leftmost excerpt wins.
- **Overlap in the all-ties variant:** Tied spans may overlap or touch, and each position is reported.
- **Word characters:** A word is made of characters that `str.isalnum` accepts, in any language. A combining accent stays with the letter before it.
- **Apostrophes and hyphens:** One apostrophe or hyphen stays inside a word when a letter or digit stands on both sides. So `don't` and `well-known` are single words, and `a--b` is two words. The typographic apostrophe (U+2019) equals the ASCII apostrophe. The Unicode hyphen (U+2010) and the non-breaking hyphen (U+2011) equal the ASCII hyphen.
- **Other punctuation:** Every other character separates words. So `end.Start`, `3.14` and `a_b` each hold two words.
- **Case:** Matching ignores case through Unicode case folding.
- **Whole words only:** `cat` does not match inside `concatenate` or `cat's`.
- **Target cleaning:** Targets follow the same rules as the document, so `Cat` and `cat!` are two copies of `cat`. A target that is not a string, or that does not hold exactly one word, raises `ValueError`. A bare string in place of the list also raises `ValueError`.
- **Counts:** The counts cover the whole document and are not capped at the needed number. Keys follow the order of first appearance in the target list, and a missing target has the count 0.
- **Not covered:** The span and the excerpt are `None`, and the all-ties list is `[]`.
- **Empty target list:** Nothing is required, so the document is covered. The counts are `{}`, the excerpt is `""`, the span is `(0, 0)`, and the all-ties list is `[(0, 0)]`.
