# w078: Return all words in a list that start with a prefix

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Mar 2026 (last asked 27 Mar 2026) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Mar 2026). The source gives the method signature, the expected kind of answer and some notes. It shows no examples and no limits.

## Problem

You get a list of words. Build a data structure from it that answers many prefix questions.

Write a class `PrefixIndex(words)` with the method `find_all_by_prefix(prefix)`. It returns all stored words that begin with `prefix`, and an empty list when there is none.

The interviewer has one preferred data structure in mind, and accepts a simpler one only as a first step. Discuss the two options before you write code.

The method name and its result type come from the source. The class name and the method `add(word)`, which stores one more word, are mine.

## Examples

The source shows no examples. All of these are mine, and they use this list:

```
["cart", "car", "dog", "carbon", "cat", "card"]
```

| Prefix | Result | Reason |
|---|---|---|
| `"car"` | `["car", "carbon", "card", "cart"]` | The prefix is itself a word, so it is in the result. |
| `"cart"` | `["cart"]` | Only the word itself matches. |
| `"carts"` | `[]` | No word is that long. |
| `"a"` | `[]` | The letter appears inside words, but no word starts with it. |
| `""` | `["car", "carbon", "card", "cart", "cat", "dog"]` | Every word starts with the empty prefix. |

## Constraints

The source states no limits. I chose these.

- There are up to 20000 words, and the total length is up to 200000 characters.
- There are many questions for one list.
- A word may hold any characters.

## Variants

The first two come from the notes in the source. The others are practice additions from this bank.

1. **Best words by score:** The source names this as a common question for senior candidates. Write a class `ScoredPrefixIndex(limit=3)`. `set_score(word, score)` stores a word with a score or replaces its score. `remove(word)` deletes a word and returns whether it was stored. `top_k(prefix, k)` returns the `k` matching words with the highest scores, for any `k` up to `limit`. With the scores car 5, cart 9, card 5, cat 1 and dog 7, `top_k("car", 2)` gives `["cart", "car"]`.
2. **Only the letters a to z:** Write `LowercasePrefixIndex(words)` with the same method. Use the small alphabet, and compare the memory with your base version.
3. **Sorted list:** The words are already in one sorted sequence, and you may not build anything from it. Write `find_in_sorted(sorted_words, prefix)`.
4. **Removing words:** Write `PrefixIndex.remove(word)`, which returns whether the word was stored. The memory must shrink again. `prefix_count()` returns the number of different non-empty prefixes of the stored words, and the tests use it.

## Follow-ups

The first three come from the notes in the source. The others are mine.

1. What are the trade-offs between your first idea and your final structure?
2. What does one question cost, and how much of that is the output?
3. How would you reduce the memory?
4. The caller wants only the first ten matches in alphabetical order. What changes?
5. The user may mistype one letter of the prefix. How do you still find the words?

## Assumptions

- **Order:** The source does not give an order. I return the words in alphabetical order by character code, as Python compares strings. Upper and lower case are different.
- **Repeated words:** A word that appears several times in the list is returned once. In variant 3, a repeated word is returned each time that it appears.
- **Empty strings:** The empty prefix matches every word. An empty word raises `ValueError`.
- **Invalid input:** A word or a prefix that is not a string raises `ValueError`. In variant 2, a word with any other character raises `ValueError`, and such a prefix simply matches nothing. In variant 3, the order of the sequence is trusted and not checked.
- **Scores:** A score is an `int` or a finite `float`. Equal scores are ordered alphabetically, and fewer than `k` words come back when fewer match. A `limit` below 1 and a `k` outside 1 to `limit` raise `ValueError`.
