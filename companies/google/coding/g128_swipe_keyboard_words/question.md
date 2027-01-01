# g128: Find the words that a swipe across a phone keyboard could spell

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level not stated on the page, round onsite coding (45 minutes), last asked Nov 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Nov 2026). The page marks the frequency as a single report.

## Problem

Some phone keyboards let you write a word by sliding a finger from letter to letter. The finger also passes over letters that you did not mean to type. The keyboard records every letter that the finger touches, in order, as one string.

You get this string and a list of words. Give back every listed word that the swipe could spell. A word fits when its letters appear in the swipe in the right order, with any number of extra letters around them.

The interviewer starts by showing a phone and gives no formal input or output. You have to propose the input format, the output format and the rules yourself.

Write these functions. The names are mine.

- `find_swiped_words(swipe, words) -> list[str]` uses the base rule. Each letter of a word needs its own swiped letter.
- `find_swiped_words_with_doubles(swipe, words) -> list[str]` also covers words with doubled letters. Equal letters that are next to each other in a word may share one swiped letter.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

| # | swipe | words | base rule | with doubles |
|---|---|---|---|---|
| 1 | `"cxsasert"` | `["cat", "sat", "you", "insert"]` | `["cat", "sat"]` | `["cat", "sat"]` |
| 2 | `"gokgle"` | `["google"]` | `[]` | `["google"]` |
| 3 | `"trap"` | `["tap", "pat", "tap", "apt", "ta"]` | `["tap", "ta"]` | `["tap", "ta"]` |
| 4 | `"two"` | `["to", "too", "two"]` | `["to", "two"]` | `["to", "too", "two"]` |

The source gives only the base result for example 1, and only the result with doubles for example 2. It also says that a plain rule fails on example 2 at the second `o`.

## Constraints

The source gives no limits. For practice, assume a swipe of at most $10^3$ letters and a list of at most $10^5$ words with at most 20 letters each.

## Variants

1. **Many swipes, one word list (mine):** The phone keeps one dictionary and gets a new swipe every second. Write the class `SwipeDictionary(words)` with the method `find(swipe, reuse_doubles=False)`. It returns the same list as the two functions above.

## Follow-ups

The first three come from the source.

1. How can the swipe `gokgle` give the word `google`?
2. Several threads call your code at the same time. Where do you keep the results so that the calls stay correct?
3. What is a downside of your approach? The interviewer had one specific point in mind.
4. (Mine) Many words fit one swipe. Which one do you suggest first?
5. (Mine) On a real phone, the finger starts on the first letter and lifts on the last one. What changes?

## Assumptions

- **Start and end:** A word may start and end anywhere in the swipe. Example 1 needs this, because `sat` does not start with the first swiped letter.
- **Output order:** The source gives no order. The result follows the order of the word list.
- **Repeated words:** A word appears once in the result, even when the list repeats it.
- **Doubled letters:** The sharing rule covers two or more equal letters in a row. Letters that are apart in the word, such as the two letters `a` in `aba`, still need their own swiped letters.
- **Characters:** Matching is exact, so `a` and `A` differ. Any character is allowed.
- **Empty input:** An empty swipe or an empty list gives an empty result.
- **Bad input:** An empty word, a word that is not a string, or a single string in place of the list raises `ValueError`.
