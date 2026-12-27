# s036: Rebuild a sentence from a dictionary (word break)

- **Kind:** coding
- **Topic:** dynamic programming on sequences, knapsack and intervals
- **Roles:** MLE (the notes describe a principal applied scientist loop)
- **Level:** not tagged
- **Round:** onsite coding
- **Reported month:** Oct 2026
- **Mentions:** 1
- **Difficulty:** medium
- **Source:** a reported Microsoft interview (Oct 2026). The source gives a short statement, a solution outline and preparation notes. It shows no examples and no size limits.

## Problem

Someone deleted every space from a sentence. You receive the remaining text as a string `text`, and a list of allowed words `words`. Put spaces back into the text so that every piece between spaces is a word from the list. Keep every character, in its original order.

Write `restore_sentence(text, words)`. It returns the restored sentence as one string with single spaces between the words. It returns `None` when no placement of spaces works. A yes or no answer is not enough.

## Examples

The source shows no examples. All of these are mine.

| `text` | `words` | Result | Reason |
|---|---|---|---|
| `"thecatsat"` | `["the", "cat", "sat"]` | `"the cat sat"` | Only one placement works. |
| `"abcd"` | `["abc", "ab", "cd"]` | `"ab cd"` | The word `abc` would leave `d`, which is not a word. |
| `"redbluered"` | `["blue", "red"]` | `"red blue red"` | The word `red` is used twice. |
| `"catsandog"` | `["cats", "dog", "sand", "and", "cat"]` | `None` | Every attempt leaves letters that form no word. |
| `"catsanddog"` | `["cats", "cat", "sand", "and", "dog"]` | `"cat sand dog"` | `"cats and dog"` also works. The tie rule under Assumptions picks the first one. |

## Constraints

The source gives no limits. These are my working limits.

- The text has up to a few thousand characters.
- The list has up to a few thousand words, and each word has about 20 characters or fewer.
- A word may be used any number of times, and some words may stay unused.

## Variants

1. **Return every sentence (from the source):** Write `all_sentences(text, words)`, which returns every valid sentence. The source calls this a different problem and warns about the size of the output.
2. **Count the sentences (mine):** Write `count_sentences(text, words)`, which returns how many valid sentences exist without listing them.
3. **Pick the best sentence (mine):** The source asks for a meaningful sentence but gives no way to measure meaning. Write `best_sentence(text, word_scores)`, where `word_scores` maps each allowed word to a number. It returns the valid sentence with the largest total score, or `None`.

For `text = "catsanddog"` and `words = ["cats", "cat", "sand", "and", "dog"]` (my example), the results are:

- `all_sentences` returns `["cat sand dog", "cats and dog"]`.
- `count_sentences` returns `2`.
- `best_sentence` with scores `cat` 2, `cats` 2, `sand` 1, `and` 5 and `dog` 2 returns `"cats and dog"`, because 9 beats 5.

## Follow-ups

The first one comes from the source. The others are mine.

1. What is the time complexity, and how does it change when all sentences are requested?
2. The word list stays fixed and millions of texts arrive. What do you change?
3. How would you choose the sentence that a person most likely wrote?
4. Some words in the text are names or typing errors that are missing from the list. What do you return?
5. The text arrives one character at a time. What can you report early?

## Assumptions

- **Several valid sentences:** The source does not say which one to return. `restore_sentence` returns the one whose first word is shortest, then whose second word is shortest, and so on. `all_sentences` lists sentences in that same order.
- **Equal scores:** When several sentences share the largest total score, `best_sentence` uses the same order to choose.
- **Empty text:** The source does not state this case. Empty text needs no words, so the restored sentence is the empty string `""`. The list of all sentences is `[""]`, and the count is 1. `None` means only that no sentence exists.
- **Empty word list:** It is accepted. Only empty text can be restored with it.
- **Empty word:** An empty string among the words raises `ValueError`.
- **Spaces in the input:** A space inside `text` or inside a word raises `ValueError`, because the text is supposed to have none and the result would be ambiguous.
- **Bare string as the list:** Passing one string as `words` raises `ValueError`, because Python would treat each character as a word.
- **Repeated words:** A word that appears twice in the list counts once.
- **Matching:** Characters must match exactly. Case matters, and any character other than a space is allowed.
- **Touching words:** Each word starts right after the previous one ends. Words never share a character, and no character is skipped.
- **Scores:** A score may be negative or zero. A score that is infinite or not a number raises `ValueError`. Integer totals are exact at any size. Floating-point totals are compared after normal rounding, so use integers when exact ties matter.
