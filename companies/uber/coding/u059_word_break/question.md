# u059: Word break

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** Software Engineer (SWE) | **Level:** not tagged | **Round:** onsite coding, 60 minutes | **Reported month:** Jun 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Uber interview (Jun 2026). The page is a short summary with the task, two notes and some practice advice. It shows no examples, no size limits and no follow-up questions. Part of this entry is adapted from the meta bank (m067), which holds the same problem.

## Problem

You receive a string `s` and a dictionary `words`, given as a list or a set of strings. Decide whether you can build `s` exactly by writing one or more dictionary words next to each other. You may use the same word as many times as you like, and you may leave words unused. The pieces must cover every character of `s`, in order, without overlap.

Write `can_segment(s, words)`, which returns `True` when such a split exists and `False` when no split covers the whole string.

## Examples

The source shows no examples. The first two come from the meta bank entry, and the others are mine.

| `s` | `words` | Result | Reason |
|---|---|---|---|
| `"leetcode"` | `["leet", "code"]` | `True` | The pieces are `leet` and `code`. |
| `"catsandog"` | `["cats", "dog", "sand", "and", "cat"]` | `False` | Every attempt leaves some letters at the end. |
| `"redbluered"` | `["blue", "red"]` | `True` | The word `red` is used twice. |
| `"aaaaaaa"` | `["aaaa", "aaa"]` | `True` | The pieces are `aaa` and `aaaa`. |
| `"abcd"` | `["abc", "ab", "cd"]` | `True` | The pieces are `ab` and `cd`. |
| `"abc"` | `["ab", "bc"]` | `False` | The two words would have to share the letter `b`. |

## Constraints

The source gives no limits, so ask for them. For practice, this bank uses the limits of the meta bank entry:

- `1 <= len(s) <= 300`
- `1 <= len(words) <= 1000`
- Each word has 1 to 20 characters.

## Variants

1. **Return every split (from the source):** Write `all_segmentations(s, words)`, which returns all valid splits, each one as a list of pieces. The source advises you to ask whether the interviewer wants this version. The reported prompt asked only for the yes or no answer.
2. **A second method (from the source's practice advice):** Write `can_segment_second_way(s, words)`, which returns the same answer as `can_segment` but works in a different way. Be ready to compare the two.
3. **Return one split (mine):** Write `one_segmentation(s, words)`, which returns one valid split as a list of pieces, or `None` when there is none.
4. **Count the splits (mine):** Write `count_segmentations(s, words)`, which returns the number of valid splits without listing them.

For `s = "catsanddog"` and `words = ["cat", "cats", "and", "sand", "dog"]` (my example), the results are:

- `all_segmentations` returns `[["cat", "sand", "dog"], ["cats", "and", "dog"]]`.
- `can_segment_second_way` returns `True`.
- `one_segmentation` returns `["cat", "sand", "dog"]`.
- `count_segmentations` returns `2`.

## Follow-ups

The source shows no follow-up questions. The first one is based on its practice advice, and the others are mine.

1. Which tests would you write for this function, and what would each one catch?
2. What does your running time become when you count the cost of copying and comparing characters?
3. The dictionary stays fixed and millions of strings arrive. What do you change?
4. How large can the list of all splits get, and what would you return to a caller in that case?
5. What changes if each word in the dictionary may be used at most once?
6. The string arrives one character at a time. Can you report after each character whether the text so far can be split?

## Assumptions

- **Empty string:** The source asks for one or more words, and every word has at least one character. An empty `s` therefore has no valid split. The functions return `False`, `None`, `[]` and `0`. Many versions of this problem return `True` here, so ask.
- **Empty dictionary:** It is accepted, and no split exists.
- **Empty word:** An empty string inside `words` raises `ValueError`.
- **Bare string as the dictionary:** Passing one string as `words` raises `ValueError`, because Python would silently treat each character as a word.
- **Repeated words:** A word that appears twice in the list counts once, so it never creates a second copy of a split.
- **Matching:** Characters must match exactly. Case matters, and any Unicode character is allowed.
- **Touching pieces:** Each piece starts at the character right after the previous piece ends. Pieces never share a character, and no character is skipped.
- **Different splits:** Two splits are different when their cut positions differ.
- **Order and ties:** `all_segmentations` sorts by the length of the first piece, then the second piece, and so on, with shorter pieces first. `one_segmentation` returns the first split in that order.
- **Size:** The practice limits are not enforced, so longer inputs are accepted.
