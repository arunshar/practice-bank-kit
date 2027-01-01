# t012: First anagram occurrence (anagrammed indexOf)

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding | **Reported month:** Aug 2026 | **Mentions:** 3 | **Difficulty:** medium | **Frequency:** Low

**Source:** a reported Databricks interview (Aug 2026). The full statement, examples and variants were available. Parts of the answer are adapted from the stream version of this question in the amazon bank (a105).

## Problem

You get a text and a query string. Find the first place in the text where some rearrangement of the query appears as a run of neighboring characters, and return the index where that run starts. Return -1 when there is no such place.

Two strings are anagrams when they hold exactly the same characters, each the same number of times. The order does not matter, so `act` is an anagram of `cat`.

```python
def anagram_index(lookup_string: str, query: str) -> int: ...
```

- `lookup_string` is the text to search, and `query` is the string to rearrange.
- An empty query returns 0, even when the text is empty too.
- An empty text with a non-empty query returns -1.
- A query longer than the text returns -1.
- When several places match, return only the first one.

## Examples

These examples come from the source.

| `lookup_string` | `query` | Result | Reason |
|---|---|---|---|
| `"databricks"` | `"tad"`, `"atd"` or `"dat"` | 0 | The text starts with `dat`. |
| `"databricks"` | `"ribkc"` | 4 | `brick` covers indices 4 to 8. |
| `"databricks"` | `"sk"` | 8 | The text ends with `ks`. |
| `"databricks"` | `"abc"` | -1 | No three neighboring characters hold all three letters. |
| `"databricks"` | `"xyz"` | -1 | The text has none of these letters. |
| `"data"` | `"databricks"` | -1 | The query is too long. |
| `"databricks"` | `""` | 0 | An empty query matches at the start. |
| `""` | `"query"` | -1 | The text is empty. |
| `""` | `""` | 0 | The empty query rule applies. |
| `"a"` | `"a"` | 0 | |
| `"a"` | `"b"` | -1 | |
| `"abc"` | `"c"` | 2 | |
| `"abc"` | `"bca"` or `"cab"` | 0 | The whole text matches. |
| `"abcabc"` | `"abc"` | 0 | Only the first match counts. |
| `"xyzabc"` | `"bca"` | 3 | |

**Three source checks look wrong:** The source also expects 0 for `("aabbcc", "abc")`, `("aabbcc", "bca")` and `("aaabbbccc", "abc")`. Neither text has three neighboring characters that hold one `a`, one `b` and one `c`. By the definition above, the answer is -1 for all three, and the tests here use -1.

These examples are mine.

| `lookup_string` | `query` | Result | Reason |
|---|---|---|---|
| `"abbaab"` | `"aab"` | 2 | `abb` and `bba` have the right letters in the wrong amounts. |
| `"Tad"` | `"tad"` | -1 | Case matters in the base problem. |

## Constraints

- The source gives no limits on the length of either string.
- The statement does not limit the alphabet. One of the source's own answers assumes only `a` to `z`, so ask about it.
- Assume that both strings can be long, so checking every place from scratch is too slow.

## Variants

The first five variants come from the source. The source names only the function of variant 1, so the other names, and every example not marked as the source's, are mine.

1. **Every match:** Return the start of every match in increasing order. Write `find_all_anagram_indices(lookup_string, query)`. For `("abcabc", "abc")` the answer is `[0, 1, 2, 3]`.
2. **Ignore case:** Treat `A` and `a` as the same letter. Write `anagram_index_ignore_case(lookup_string, query)`. For `("DataBricks", "KCIrb")` the answer is 4.
3. **Letters only:** Skip spaces, punctuation and other characters that are not letters. Write `anagram_index_letters_only(lookup_string, query)`. In the source's example, the text `"data bricks!"` has a match for `"tad"`, which starts at 0. For `("d-a-t-a", "aat")` the answer is 2.
4. **Many queries:** One text and a list of queries are given. Find the first match for each query efficiently. Write `anagram_indices_for_queries(lookup_string, queries)`. For `"databricks"` and `["tad", "sk", "abc", ""]` the answer is `[0, 8, -1, 0]`.
5. **Longest section:** Find the longest run of the text that can be built from the letters of the query. The source does not say whether a letter can be used again, so write both forms. Each returns `(start, end)` with an exclusive end.
   - `longest_section(lookup_string, query)` uses each letter at most as often as the query has it. For `("databricks", "abdt")` the answer is `(0, 3)`.
   - `longest_section_with_reuse(lookup_string, query)` has no such limit. For the same input the answer is `(0, 5)`.

## Follow-ups

The first four topics come from the source, which gives only their subject. The wording and the function names are mine. The last question is mine.

1. **Unicode:** How do you count characters when the input is UTF-8 or any Unicode text? What is one character? Write `anagram_index_visible_chars(lookup_string, query)`, where a character and the marks that follow it count as one unit. For the text `cafe` plus U+0301 (a combining acute accent) and the query U+00E9 (the single character `é`), the answer is 3.
2. **Tests:** Which edge cases do you test?
3. **Invalid input:** What do you do with `None`, bytes or other bad input? How does the caller tell an error from "not found"?
4. **Scale:** What changes when the text is very long or does not fit in memory? Write `anagram_index_in_chunks(chunks, query)`, which reads the text piece by piece. What changes when you have many machines?
5. **Alphabet:** What changes when the input holds only the letters `a` to `z`?

## Assumptions

1. **Index:** Indices are zero-based. They count Python characters, which are Unicode code points, and not bytes.
2. **Matching:** The base problem is exact. Case matters, and spaces and punctuation are ordinary characters. No alphabet is assumed.
3. **The query itself:** The query is an anagram of itself, so an exact copy matches.
4. **Bad input:** An argument of the wrong type raises `ValueError`, also when the query is empty. Bytes are rejected. The value -1 means only "no match".
5. **Every match:** Matches that overlap or touch all count. An empty query matches at every index from 0 to the text length, both included, so the first item agrees with the base problem.
6. **Ignore case:** Two characters match when their `str.lower()` values are equal, one character at a time. The index refers to the original text, even for a character whose lowercase form is longer.
7. **Letters only:** A letter is a character for which `str.isalpha()` is true. Digits are skipped, and case still matters. The result is the original index of the first letter of the match. A query with no letters counts as empty and returns 0.
8. **Many queries:** The answers keep the order of the queries. Repeated and empty queries are allowed, and an empty list returns an empty list. A single string in place of the list raises `ValueError`.
9. **Longest section:** The leftmost section wins a tie. When no letter fits, the result is `(0, 0)`.
10. **Visible characters:** A unit is one character plus all Unicode marks after it. Two spellings of the same unit are equal when their NFC forms are equal. A mark at the very start of the text forms its own unit. Joined emoji sequences and split Hangul syllables are not merged.
11. **Chunks:** A match may cross borders, and chunks may be empty. Nothing is read after the chunk that completes the first match. A bad chunk raises an error only when it is read.
