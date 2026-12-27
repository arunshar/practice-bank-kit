# s024: Alien dictionary: recover a character order from sorted words

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** L61 Software Engineer | **Round:** phone screen, live coding on HackerRank | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Aug 2026). The source gives the full task, one example, and some preparation notes. It says that the round used LeetCode 269 without changes. It shows no size limits and no follow-up questions from the interviewer. The answer is reused and adapted from the bytedance bank (b017).

## Problem

A list of words comes from a language whose alphabet has an order that you do not know. Somebody has already sorted the list by that language's own dictionary order. You must recover an order of the characters from the list alone.

Write `alien_order(words)`, where `words` is a list of strings. It returns a string that holds every character of the input exactly once, in an order under which the list is sorted.

- When several orders fit, return any one of them.
- When no order fits the list, return the empty string. This includes a list whose words demand contradictory orders.

Dictionary order works as usual. When one word is the beginning of another word, the shorter word comes first.

## Examples

Example 1 comes from the source, which names it as an invalid case. Examples 2 to 7 are mine.

| # | `words` | Answer | Reason |
|---|---|---|---|
| 1 | `["abc", "ab"]` | `""` | A longer word stands before its own beginning. |
| 2 | `["mq", "md", "qd", "qk", "dm", "kk"]` | `"mqdk"` | Only this order sorts the list. |
| 3 | `["gt", "gtoo", "p"]` | any order of g, t, o, p with g before p, such as `"gtpo"` | The list says nothing about t and o, and they must still appear. |
| 4 | `["rs", "rt", "rs"]` | `""` | The list needs s before t and also t before s. |
| 5 | `["plan", "pla"]` | `""` | This is the same case as example 1 with other letters. |
| 6 | `["c", "c"]` | `"c"` | Equal neighbors are allowed. |
| 7 | `["hi"]` | `"hi"` or `"ih"` | One word says nothing about the order. |

## Constraints

The source gives no size limits, so ask for them in the interview. A reasonable target is linear time in the total number of characters.

## Variants

The source shows no variant of the task. Its preparation notes ask for variant 1. Variants 2 to 6 are mine.

1. **Answer checker:** `is_valid_answer(words, order)` returns whether `order` holds every character of the words exactly once and the list is sorted under it. Tests need it because several answers can be right.
2. **Smallest order:** `smallest_order(words)` returns the valid order that is smallest by character code, or the empty string on failure.
3. **Number of answers:** `order_status(words)` returns `"none"`, `"unique"` or `"many"`.
4. **Explain the failure:** `find_conflict(words)` returns `None` when a valid order exists. It returns `("prefix", [longer, shorter])` for the first word that stands directly before its own prefix. Otherwise it returns `("cycle", letters)`, where each letter must come before the next one and the last must come before the first.
5. **Check a known alphabet:** `is_sorted_under(words, order)` returns whether the words are sorted under the given order. The order may hold extra letters.
6. **Separate failure value:** `find_order(words)` works like `alien_order`, but it returns `None` on failure. An input without letters then returns `""` without any confusion.

## Follow-ups

Questions 1 and 2 come from the preparation notes in the source. Questions 3 to 7 are mine.

1. Why does only the first differing character of two neighboring words count, and why is it unnecessary to compare words that are not neighbors?
2. How would you test the function when several answers are valid?
3. The words arrive as a stream that does not fit in memory. What do you keep?
4. The list has billions of words on many machines. How do you split the work?
5. New words are appended at the end, and you must report the first word that breaks consistency. How do you do that?
6. Would you use a depth-first search in place of a queue?
7. A few rows are in the wrong place because of dirty data. Can you still recover an order?

## Assumptions

- **Failure value:** `alien_order` returns `""`, as the source states. `find_order` returns `None`.
- **No letters:** `[]`, `[""]` and `["", ""]` are valid inputs. The answer is `""`, and `order_status` returns `"unique"` because the empty order is the only one.
- **Ties between orders:** The base problem accepts any valid order. The variant `smallest_order` breaks ties by code point.
- **Equal words:** Equal neighbors are valid and give no constraint.
- **Prefix rule:** A shorter word may stand before a longer word that starts with it. The reverse is invalid.
- **Zero-length words:** The empty word is a prefix of every word, so `["", "a"]` is valid and `["a", ""]` is invalid.
- **Alphabet:** A letter is one Python character (one code point). Upper and lower case are different letters. Nothing limits the input to a to z.
- **Two conflicts at once:** `find_conflict` reports the prefix conflict before any cycle.
- **Bad input:** A `words` argument that is itself one string, or a word that is not a string, raises `ValueError`. The whole list is checked, even after a conflict was found.
- **Checker:** `is_valid_answer` returns `False` when `order` lacks a letter, repeats a letter or holds an extra letter. It raises `ValueError` when `order` is not a string. It does not decide whether `""` is right for a contradictory list. It returns `False` there, because the letters are missing.
- **Known alphabet:** `is_sorted_under` raises `ValueError` when `order` repeats a letter or lacks a letter that some word uses.
