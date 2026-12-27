# a019: Concatenated words that return the actual splits

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** not tagged, and the page notes that the problem also appears in SDE I virtual loops | **Round:** phone screen and onsite coding | **Reported:** Oct 2026 and Nov 2026 | **Mentions:** 3 | **Difficulty:** hard | **Frequency:** low

**Source:** a reported Amazon interview (Nov 2026). The question page was available, but its approach section was not, and it showed no example. The same family is LeetCode 472, which asks only for the words and not for their splits.

## Problem

You are given a list of words. Some of them can be built by writing other words one after another. Find every such word, and return the actual ways to build it. A yes or no answer is not enough.

The interviewer leaves the prompt vague on purpose. It does not say whether the parts must come from the list, whether one part may be used twice, or how many parts a split may have. You are expected to ask, and to ask for a worked example early, because the answers may be short.

For practice, use these rules. The parts come from the list, a part may be used many times, and a split has two or more parts. Return a mapping from each buildable word to all of its splits.

The base function is `concatenated_words(words, max_parts=None)`.

## Examples

The source gives no example. All of these examples are mine.

**Example 1:** `words = ["snow", "ball", "snowball", "fight", "snowballfight", "ballfight"]`

| Word | Splits |
|---|---|
| `snowball` | `[snow, ball]` |
| `snowballfight` | `[snow, ball, fight]`, `[snow, ballfight]`, `[snowball, fight]` |
| `ballfight` | `[ball, fight]` |

**Example 2:** `words = ["go", "gogo", "gogogo"]`

| Word | Splits |
|---|---|
| `gogo` | `[go, go]` |
| `gogogo` | `[go, go, go]`, `[go, gogo]`, `[gogo, go]` |

**Example 3:** `words = ["a", "aa", "aab"]` returns `{"aa": [["a", "a"]]}`. The word `aab` starts well, but no word covers its last letter.

**Example 4:** `words = ["sun", "moon"]` returns `{}`.

## Constraints

- The source gives no limits on the number of words, their lengths or the alphabet.
- The number of splits of one word can be very large, so be ready to state the cost in terms of the output.
- Reports say that the code usually cannot be run, so you must trace one split by hand. Some rounds are talk only.

## Variants

The first variant comes from the source. The next two turn its open questions into code, and the last two are mine.

1. **Exactly two words:** The interviewer may narrow the task to splits with exactly two parts. Write `two_word_splits(words)`.
2. **No reuse:** Each entry of the list may be used at most once inside one split. Write `concatenated_words_without_reuse(words)`.
3. **Separate dictionary:** The words to build and the allowed parts are two different lists. Write `splits_from_dictionary(targets, dictionary, max_parts=None)`.
4. **One split only:** Return one split for each buildable word. Write `first_splits(words)`.
5. **Count only:** Return how many splits each buildable word has, without listing them. Write `count_splits(words)`.

## Follow-ups

The source lists no separate follow-ups. The first three come from its advice on what interviewers press on, and the rest are mine.

1. What is the time complexity of your first idea? The interviewer may question it before you write any code.
2. The interviewer steers you toward a different way to store the word list. What does that structure save, and what does it not save?
3. Explain the full method aloud in three minutes, with the worst case, and trace one split by hand.
4. A word has too many splits to hold in memory. How do you return them? Write `iter_splits(word, parts, max_parts=None)`.
5. New words keep arriving. How do you keep the answers up to date?
6. The word list does not fit on one machine. What do you change?

## Assumptions

1. **Where parts come from:** Every part must be a word of the list. Variant 3 covers a separate dictionary.
2. **Reuse:** One part may appear many times in a split. Variant 2 forbids it.
3. **Number of parts:** A split has at least two parts and no upper limit. `max_parts` sets a limit, and it must be an integer of 2 or more. Any other value raises `ValueError`.
4. **The word itself:** A word alone is not a split of itself, because one part is not a combination. The same rule holds in variant 3 when a target is also in the dictionary.
5. **Order of splits:** Compare two splits by the length of the first part, then the second part, and so on. The shorter part comes first.
6. **Order of words:** The result follows the first appearance of each word in the input. Words with no split are left out.
7. **Duplicates:** A repeated word gives one entry in the result. In variant 2, a word that is listed twice may be used twice in one split.
8. **Empty strings:** They are ignored, both as words and as parts. Otherwise a split could hold any number of them.
9. **Characters:** Matching is exact and case-sensitive. Any Unicode character is allowed.
10. **Bad input:** A single string in place of a list raises `ValueError`, and so does an entry that is not a string.
