# b017: Recover the letter order of an unknown alphabet

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, Infra Eng | **Level:** intern in one report, otherwise untagged | **Round:** onsite coding, 60 min | **Reported month:** Aug to Nov 2026 | **Mentions:** 3 | **Difficulty:** hard

**Source:** The question comes from a reported ByteDance interview (Aug to Nov 2026). Only part of the source was available. It held a short statement of the problem and some interview notes, and it held no examples, no size limits and no follow-up questions. The source says that the base problem is the same as LeetCode 269.

## Problem

You receive a list of words from a language that uses familiar letters in an unfamiliar order. Somebody has already sorted the list by that language's own dictionary order. You do not know the order of the letters, and the word list is your only evidence.

Write `alien_order(words)`. It returns a string that holds every letter of the input exactly once, in an order that is consistent with the sorted list.

- Two neighboring words tell you something only at the first position where they differ. The letter in the earlier word comes before the letter in the later word.
- A letter that has no constraint must still appear in the answer.
- Several neighboring pairs may repeat the same constraint, and the repeats add nothing new.
- Return the empty string when no letter order can explain the list. This covers constraints that contradict each other and a list that no dictionary order could produce.
- Any consistent order is accepted when more than one exists.

## Examples

The source shows no example. All six examples below are mine.

| # | `words` | Answer | Reason |
|---|---|---|---|
| 1 | `["mq", "md", "qd", "qk", "dm", "kk"]` | `"mqdk"` | The pairs give q < d, m < q, d < k, q < d and d < k. Only one order fits. |
| 2 | `["gt", "gtoo", "p"]` | any order of g, t, o, p with g before p, such as `"gtpo"` | The letters t and o have no constraint, and they must still appear. |
| 3 | `["rs", "rt", "rs"]` | `""` | The pairs demand s < t and t < s. |
| 4 | `["plan", "pla"]` | `""` | A longer word stands before its own prefix. |
| 5 | `["c", "c"]` | `"c"` | Equal neighbors are allowed. |
| 6 | `["hi"]` | `"hi"` or `"ih"` | One word gives no constraint. |

## Constraints

The source gives no size limits. Ask for them in the interview. A reasonable target is linear time in the total number of characters.

## Variants

1. **Changed version in a USDS round (source):** One report says that a second coding round for USDS used a changed version of this problem. The source does not say what changed, so do not assume that every rule above still applies. The variants below are my own guesses at useful changes.
2. **Smallest order (mine):** `smallest_order(words)` returns the valid order that is smallest by character code, or the empty string on failure.
3. **Number of answers (mine):** `order_status(words)` returns `"none"`, `"unique"` or `"many"`.
4. **Explain the failure (mine):** `find_conflict(words)` returns `None` when a valid order exists. It returns `("prefix", [longer, shorter])` for the first word that stands directly before its own prefix. Otherwise it returns `("cycle", letters)`, where each letter must come before the next one and the last must come before the first.
5. **Check a known order (mine):** `is_sorted_under(words, order)` returns whether the words are sorted under the given letter order.
6. **Separate failure value (mine):** `find_order(words)` works like `alien_order`, but it returns `None` on failure. An input without letters then returns `""` without any confusion.

## Follow-ups

The source shows no follow-up question. These are mine.

1. Why is it enough to compare neighboring words, and why does only the first difference count?
2. The words arrive as a stream that does not fit in memory. What do you keep?
3. The list has billions of words on many machines. How do you split the work?
4. New words are appended at the end, and you must report the first word that breaks consistency. How do you do that?
5. Would you use a depth-first search in place of the queue?
6. A few rows are in the wrong place because of dirty data. Can you still recover an order?

## Round notes

These notes come from the source.

- One intern round for USDS spent about 20 minutes on the resume, with a question about the proudest project. About 40 minutes were left for this problem.
- The source says that edge cases get close attention. It names letters without constraints, repeated edges, cycles, and a longer word before its own prefix.
- One candidate had an indentation error and a graph update without an explanation. Both counted against the candidate, even after the bug was found.
- Another candidate built the graph but never reached the ordering step, although the interviewer hinted at a breadth-first search with a queue.
- The interview may be entirely in English even when the interviewer speaks Mandarin, and the last minutes may switch to Chinese.

## Assumptions

- **Failure value:** The source does not state one. `alien_order` returns `""`, and `find_order` returns `None`.
- **No letters:** `[]`, `[""]` and `["", ""]` are valid inputs. The answer is `""`, and `order_status` returns `"unique"` because the empty order is the only one.
- **Ties between orders:** The base problem accepts any valid order. The variant `smallest_order` breaks ties by code point.
- **Equal words:** Equal neighbors are valid and give no constraint.
- **Prefix rule:** A shorter word may stand before a longer word that starts with it. The reverse is invalid.
- **Zero-length words:** The empty word is a prefix of every word, so `["", "a"]` is valid and `["a", ""]` is invalid.
- **Alphabet:** A letter is one Python character (one code point). Upper and lower case are different letters. Nothing limits the input to a to z.
- **Two conflicts at once:** `find_conflict` reports the prefix conflict before any cycle.
- **Bad input:** A `words` argument that is itself one string, or a word that is not a string, raises `ValueError`. The whole list is checked, even after a conflict was found.
- **Known order:** `is_sorted_under` raises `ValueError` when `order` repeats a letter or lacks a letter that some word uses. Extra letters in `order` are allowed.
