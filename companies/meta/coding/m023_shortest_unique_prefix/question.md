# m023: Shortest unique prefix for every word

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE | level E6 in the Oct 2026 report, not stated for Jun 2026 | round phone screen | reported Jun 2026 and Oct 2026 | mentions 2

**Source:** two reported Meta interviews (Jun 2026 and Oct 2026). The source gives a full statement and one example. Its test cases were not visible, and only a mention of the June report was available.

## Problem

You receive a list of words. For each word, find the shortest prefix that identifies it. A prefix identifies a word when that word is the only entry in the list that starts with it.

Return one prefix per word, in the same order as the input. You may rely on this promise: all words are different, and no word is a prefix of another word.

Write `shortest_unique_prefixes(words)`.

## Examples

The first input comes from the source. The remaining rows are mine.

| `words` | Result | Reason |
|---|---|---|
| `["zebra", "dog", "duck", "dove"]` | `["z", "dog", "du", "dov"]` | Both `dog` and `dove` start with `do`, so each needs three letters. |
| `["zebra"]` | `["z"]` | One word needs one letter, because a prefix must not be empty. |
| `["ab", "ac"]` | `["ab", "ac"]` | The words differ only in the last letter, so each answer is the whole word. |
| `["b", "a"]` | `["b", "a"]` | The result keeps the input order. |
| `[]` | `[]` | There are no words. |

## Constraints

The source's practice version adds these limits and says that they were not confirmed from the interview:

- The list has 1 to 10,000 words.
- Each word has 1 to 1,000 lowercase English letters.
- All words together have at most 200,000 letters.

The practice version reads a JSON object with the key `words` and prints a JSON array. This bank uses plain function calls.

The screen may hold only this problem. The source says that clean code and a clear cost statement then matter most.

In the E6 report, this was the first of two coding questions in one phone screen. The candidate spent longer on it than planned and had to hurry through the second one.

## Variants

The first variant comes from the source, which leaves the choice of output open. The function names are mine, and so is the third variant.

1. **No promise, signal none:** Now a word may be a prefix of another word, and words may repeat. Such a word may have no identifying prefix. Write `shortest_unique_prefixes_or_none(words)`, which returns `None` in that position. For `["dog", "dogma", "cat"]`, the result is `[None, "dogm", "c"]` (my example).
2. **No promise, return the word:** Write `shortest_unique_prefixes_or_word(words)`, which returns the whole word in that position. For the same input, the result is `["dog", "dogm", "c"]`.
3. **Changing list (mine):** Write a class `WordRegistry` with `add(word)`, `remove(word)` and `shortest_unique_prefix(word)`. The last method answers for the words that are registered at that moment, and it returns `None` when no prefix identifies the word.

## Follow-ups

These two come from the source:

1. What are the time and memory costs?
2. An E6 screen may continue with a second problem, which checks whether an abbreviation matches a word. That problem is m020 in this bank. How do you save time for it?

These four are mine:

3. How would you use less memory?
4. Which characters does your method read without needing them?
5. What changes if the words contain any Unicode text?
6. What if the list does not fit on one machine?

## Assumptions

- **Promise:** One source says that the interview guaranteed that no word is a prefix of another. Another source says that the candidate's report left this open, and it adds the rule itself. I keep the promise for the base problem and drop it in the variants.
- **Broken promise:** `shortest_unique_prefixes` raises `ValueError` when a word repeats or is a prefix of another word. It never returns a shorter list.
- **Zero-length rule:** The empty prefix is never an answer, even when the list has one word.
- **Empty word:** The base function raises `ValueError` for an empty word. The variants accept it, and it has no identifying prefix, so they return `None` or `""`. It does not change the answers of other words.
- **Duplicates in the variants:** Entries are counted by position. Two copies of a word block each other, so neither copy has an identifying prefix.
- **Whole-word answers:** A word may be its own shortest identifying prefix. In the second variant, a returned whole word can therefore mean either case.
- **Characters:** Comparison is exact and case sensitive, one Python character at a time. No alphabet is assumed.
- **Types:** An entry that is not a string raises `ValueError`. A single string in place of the list also raises `ValueError`.
- **Registry:** `add` may register the same word many times, and `remove` takes away one copy. `remove` and `shortest_unique_prefix` raise `ValueError` when the word is not registered. A failed `remove` changes nothing.
- **Input list:** No function changes the caller's list.
