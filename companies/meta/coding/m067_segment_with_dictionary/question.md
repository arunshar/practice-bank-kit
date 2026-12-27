# m067: Split a string into reusable dictionary words

- **Kind:** coding
- **Topic:** dynamic programming on sequences, knapsack and intervals
- **Roles:** SWE
- **Level:** new grad
- **Round:** onsite coding (second question of the second coding round)
- **Reported month:** Aug 2026 (the report is from that month, and its timeline places the loop in the fall of 2025)
- **Mentions:** 1
- **Difficulty:** medium
- **Source:** a reported Meta interview (Aug 2026). The report itself gives a one-sentence summary and calls the question a variation. A question card in the same source supplies the examples and the constraints. A trend table also lists the question, with a title and keywords only.

## Problem

You receive a string `s` and a list of strings `words`. Decide whether you can build `s` exactly by writing one or more words from the list next to each other. You may use the same word as many times as you like, and you may leave words unused. The pieces must cover every character of `s`, in order, without overlap.

Write `can_segment(s, words)`, which returns `True` or `False`.

## Examples

These two examples come from the source.

| `s` | `words` | Result |
|---|---|---|
| `"leetcode"` | `["leet", "code"]` | `True` |
| `"catsandog"` | `["cats", "dog", "sand", "and", "cat"]` | `False` |

These examples are mine.

| `s` | `words` | Result | Reason |
|---|---|---|---|
| `"redbluered"` | `["blue", "red"]` | `True` | The word `red` is used twice. |
| `"aaaaaaa"` | `["aaaa", "aaa"]` | `True` | The pieces are `aaa` and `aaaa`. |
| `"abcd"` | `["abc", "ab", "cd"]` | `True` | The pieces are `ab` and `cd`. |
| `"abc"` | `["ab", "bc"]` | `False` | The two words would have to share the letter `b`. |

## Constraints

These limits come from the source.

- `1 <= len(s) <= 300`
- `1 <= len(words) <= 1000`
- Each word has 1 to 20 characters.

## Variants

1. **Return every split:** Write `all_segmentations(s, words)`, which returns all valid splits, each one as a list of pieces. The candidate's account quotes a running time of about `n * 2^n`, so the interviewer may have asked for this version. The source does not confirm it, so practice both.
2. **Return one split (mine):** Write `one_segmentation(s, words)`, which returns one valid split as a list of pieces, or `None` when there is none. The trend table entry is too short to say whether a split was ever requested.
3. **Count the splits (mine):** Write `count_segmentations(s, words)`, which returns the number of valid splits without listing them.

For `s = "catsanddog"` and `words = ["cat", "cats", "and", "sand", "dog"]` (my example), the results are:

- `all_segmentations` returns `[["cat", "sand", "dog"], ["cats", "and", "dog"]]`.
- `one_segmentation` returns `["cat", "sand", "dog"]`.
- `count_segmentations` returns `2`.

## Follow-ups

The source shows no follow-up for this question. These are mine.

1. What does your running time become when you count the cost of copying and comparing characters?
2. The word list stays fixed and millions of strings arrive. What do you change?
3. How large can the list of all splits get, and what would you return to a caller in that case?
4. What changes if each word in the list may be used at most once?
5. The string arrives one character at a time. Can you report after each character whether the text so far can be split?

## Assumptions

- **Empty string:** The source requires at least one character and at least one piece. Every word has at least one character, so an empty `s` has no valid split. The functions return `False`, `None`, `[]` and `0`.
- **Empty word list:** This is outside the source limits. It is accepted, and no split exists.
- **Empty word:** An empty string inside `words` raises `ValueError`.
- **Bare string as the list:** Passing one string as `words` raises `ValueError`, because Python would silently treat each character as a word.
- **Repeated words:** A word that appears twice in the list counts once, so it never creates a second copy of a split.
- **Matching:** Characters must match exactly. Case matters, and any Unicode character is allowed.
- **Touching pieces:** Each piece starts at the character right after the previous piece ends. Pieces never share a character, and no character is skipped.
- **Different splits:** Two splits are different when their cut positions differ.
- **Order and ties:** `all_segmentations` sorts by the length of the first piece, then the second piece, and so on, with shorter pieces first. `one_segmentation` returns the first split in that order.
- **Size:** The source limits are not enforced, so longer inputs are accepted.
