# h008: Tag tokens inside a review text

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding and tech screen, 45 minutes | **Reported:** Jul 2026 and Aug 2026, last asked 26 Aug 2026 | **Mentions:** 4 on the listing card, 3 in the trend report | **Difficulty:** medium | **Frequency:** medium

**Source:** a reported Airbnb interview (Aug 2026). The question page was available in full, apart from the end of one example line.

## Problem

A guest leaves a review, and the product wants to mark the known names inside it. You get two inputs:

- `review` is a string.
- `tokens` is a map from a token string to its label, such as `"Airbnb"` to `"business"`.

Return the review with every occurrence of a token replaced by `[label]{original text}`. Two rules come with the task:

- Matching ignores case, and the text inside the braces keeps the casing of the review.
- A token may hold several words. Such a token is one match, even though it crosses whitespace.

The prompt leaves several rules open, and asking about them is part of the round. The Assumptions section lists the choices that the tests use.

Write `tag_review(review, tokens)`.

## Examples

**Example 1, from the source:** The page cut off the end of the output line, so its last word is completed here from the input.

```
review = "I booked a house on Airbnb for my trip to San Francisco. It was a lovely experience."
tokens = {"Airbnb": "business", "san francisco": "city"}
output = "I booked a house on [business]{Airbnb} for my trip to [city]{San Francisco}. It was a lovely experience."
```

The other examples are mine. Example 2 uses the token pair that the source names in its overlap question.

**Example 2:**

```
review = "AIRBNB inc runs airbnb."
tokens = {"Airbnb": "business", "Airbnb Inc": "company"}
output = "[company]{AIRBNB inc} runs [business]{airbnb}."
```

**Example 3:**

```
review = "San Francisco Bay Area"
tokens = {"san francisco bay": "water", "bay area": "region"}
output = "[water]{San Francisco Bay} Area"
```

**Example 4:** The review has a space, a line break and a space between the two words.

```
review = "Loved San \n Francisco!"
tokens = {"san francisco": "city"}
output = "Loved [city]{San \n Francisco}!"
```

**Example 5:**

```
review = "Scathing cat"
tokens = {"cat": "pet"}
output = "S[pet]{cat}hing [pet]{cat}"
```

## Constraints

- The source gives no numeric limits.
- One follow-up raises the token map to tens of thousands of entries.
- The source advises having the first version written in under 25 minutes.

## Variants

The source lists no separate variants. The first one below is its scale follow-up turned into code, and the second one is mine.

1. **Very large token map:** The map holds tens of thousands of tokens, and some of them are long. Return the same result as the base function. Write `tag_review_many_tokens(review, tokens)`.
2. **Whole words only:** A match may not cut a word in two, so `cat` is not tagged inside `Scathing`. Write `tag_review_whole_words(review, tokens)`.

## Follow-ups

The first four come from the source, and the rest are mine.

1. `Airbnb` and `Airbnb Inc` both match at the same position. Which one wins?
2. Why does a loop that calls `replace` once for each token give wrong results?
3. The token map grows to tens of thousands of entries. What do you change, and what is the new cost?
4. Which edge cases do you test? The source names punctuation, the start and end of the review, repeated tokens, and tokens contained in other tokens.
5. The caller wants every match, including the ones that overlap. What changes?
6. The same token map serves millions of reviews. How do you organize the code?
7. A review already contains text such as `[x]{y}`. Can a reader still parse the output?

## Assumptions

1. **Same start:** The longest matching token wins.
2. **Overlap with different starts:** The match that starts first wins, even when a later one is longer. Scanning continues right after the end of the chosen match, so matches never overlap.
3. **Touching matches:** Two matches may touch. With the token `aa`, the text `aaaa` gives two matches, and `aaa` gives one match followed by a plain `a`.
4. **Inside a longer word:** The base function follows the literal statement and tags a token wherever it occurs, as in Example 5. Variant 2 forbids it.
5. **Word characters in variant 2:** Letters, digits and the underscore are word characters. A match is refused when the characters on both sides of its start, or of its end, are word characters. If the longest token is refused, a shorter one at the same start may still win.
6. **Whitespace:** Any run of whitespace in a token matches any run of one or more whitespace characters in the review. The output keeps the run as it was. Whitespace at the ends of a token is ignored.
7. **Punctuation:** It must match exactly. The token `san francisco` does not match `San-Francisco`.
8. **Case:** Characters are compared one at a time with their case removed, for any Unicode letter. A letter whose caseless form has several characters is never expanded, so `ß` does not match `ss`.
9. **No second pass:** Inserted labels and wrapped text are never searched again.
10. **No escaping:** Brackets and braces in the review or in a label are copied as they are.
11. **Bad input:** An empty or whitespace-only token, an empty label, and a token or label that is not a string all raise `ValueError`.
12. **Duplicate tokens:** Two tokens may become equal after case is ignored and whitespace is treated as in assumption 6. They are accepted when their labels agree, and they raise `ValueError` when the labels differ.
13. **Empty cases:** An empty review returns an empty string. An empty map returns the review unchanged.
