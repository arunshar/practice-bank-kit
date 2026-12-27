# a090: Split a string into dictionary words

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** not stated | **Round:** not stated | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (month not stated). Only a two-sentence summary was available. It gives the task, the helper, the "any one split" rule and the guarantee. It shows no examples, limits, variants or follow-ups, so this bank wrote all of those.

## Problem

You receive a lowercase string that has no spaces in it. You also receive a helper, `isWord`, which tells you whether a given string is a valid word. You cannot see the dictionary behind the helper.

Cut the string into consecutive pieces so that every piece is a valid word and no letter is dropped, reused or moved. Return the pieces in order. Several cuts may be valid, and you may return any one of them. The input is guaranteed to have at least one valid cut.

```python
def split_into_words(text, is_word) -> list[str]: ...
```

## Examples

The source shows no examples. All of these were written for this bank, and the word lists show what the helper accepts.

| text | accepted words | one valid answer |
|---|---|---|
| `"packagearrived"` | package, arrived, pack, age | `["package", "arrived"]` or `["pack", "age", "arrived"]` |
| `"abcd"` | ab, abc, cd | `["ab", "cd"]` |
| `"aaa"` | a, aa | `["a", "a", "a"]`, `["a", "aa"]` or `["aa", "a"]` |
| `"box"` | box | `["box"]` |

In the second row, `abc` is a word, but no valid answer uses it, because the leftover `d` is not a word.

## Constraints

- The source gives no size limits. Assume that the text can hold a few thousand characters.
- The helper is the only access to the dictionary. Assume that each call may be costly, and be ready to say how many calls you make.
- A word may be used more than once.

## Variants

The source lists no variants. This bank added these four.

1. **No guarantee:** The text may have no valid cut. Write `split_or_none(text, is_word)`, which returns `None` in that case.
2. **Known longest word:** The interviewer tells you that no word is longer than L characters. Both functions above accept `max_word_length=L`.
3. **Fewest words:** Return a valid cut with the smallest number of pieces, or `None`. Write `fewest_words_split(text, is_word)`.
4. **Count and list:** Return the number of different valid cuts with `count_splits(text, is_word)`, and return every valid cut with `all_splits(text, is_word)`.

## Follow-ups

The source lists no follow-ups. These are likely ones, written for this bank.

1. How slow can the simplest search get, and does the guarantee protect you?
2. Would it work to take the longest valid word each time?
3. Each `isWord` call now goes over the network. What do you change?
4. You now receive the dictionary itself as a list of words. What changes?
5. The text is millions of characters long. What limits you?
6. Many cuts are valid, and the product wants the most natural one. How do you choose?

## Assumptions

1. **Interface:** The helper is a Python callable that takes a string and returns a true or false value. It gives the same answer each time it gets the same string.
2. **Return type:** The answer is a list of pieces, and joining them gives back the text exactly.
3. **Empty text:** The empty text has exactly one cut, which has no pieces. The functions return `[]`, the count is 1, and the list of all cuts is `[[]]`.
4. **Empty pieces:** A piece has at least one character. The helper never receives an empty string.
5. **Broken guarantee:** `split_into_words` raises `ValueError` when no valid cut exists.
6. **Ties:** Any valid cut is accepted. In variant 3, any cut with the smallest number of pieces is accepted.
7. **Characters:** The code does not check that letters are lowercase, and it does not change case. The helper decides what a word is.
8. **Length limit:** A word of exactly `max_word_length` characters is allowed, and a longer piece is never used. A limit below 1 raises `ValueError`. `None` means that no limit is known.
9. **Order of all cuts:** `all_splits` puts cuts with a shorter first piece earlier, then compares the second piece, and so on. Two cuts are different when they cut at different positions.
