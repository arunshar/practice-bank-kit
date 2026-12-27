# m042: Group anagrams

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty easy | roles SWE | level senior software engineer | round phone screen, as the warm-up problem | reported month May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). The source gives a short statement, one example and preparation notes. It states no size limits.

## Problem

You receive a list of strings `words`. Two strings are anagrams when one can be rearranged into the other, using every character exactly as many times as it appears. Split the list into groups so that two strings share a group exactly when they are anagrams.

Write `group_anagrams(words)`, which returns a list of groups. Each group is a list of strings. The groups may come in any order, and the strings inside a group may come in any order. The empty string counts as an anagram of itself.

## Examples

This example comes from the source:

| `words` | Result |
|---|---|
| `["eat", "tea", "tan", "ate", "nat", "bat"]` | `[["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]` |

These examples are mine:

| `words` | Result | Reason |
|---|---|---|
| `["", "a", ""]` | `[["", ""], ["a"]]` | The two empty strings form one group. |
| `["ab", "ab", "ba"]` | `[["ab", "ab", "ba"]]` | A repeated string stays in the output each time it appears. |
| `["aab", "abb", "ab"]` | `[["aab"], ["abb"], ["ab"]]` | The letters match, but their counts differ. |
| `[]` | `[]` | An empty list has no groups. |

## Constraints

- The source gives no limits. I use up to $10^4$ strings as a working size, and one string may have hundreds of thousands of characters.
- The base function accepts any characters. The source mentions lowercase ASCII letters only as a special case, which is variant 2.
- The source lists a 20-minute slot and advises finishing in under 10 minutes, because a second problem follows.

## Variants

1. **Largest group first (from the source):** Write `group_anagrams_by_size(words)`. It returns the same groups ordered by size, largest first. For `["bat", "tan", "eat", "nat", "tea", "ate"]`, the result is `[["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]`.
2. **Lowercase letters only (from the source notes):** Write `group_lowercase_anagrams(words)`. Every character is now one of the 26 letters `a` to `z`, and the strings may be long. The result follows the same rules.
3. **Strings that arrive in pieces (mine):** Write `group_chunked_words(chunked_words)`. Each word is now an iterable of string pieces, because a whole word may not fit in memory. Return groups of word positions. For `[["ea", "t"], ["b"], ["t", "", "ea"]]`, the result is `[[0, 2], [1]]`.

## Follow-ups

The first two come from the source. The other four are mine.

1. How do you return the groups from largest to smallest, and what does it cost?
2. What changes when the string length k is very large?
3. What if the strings can hold any Unicode text?
4. Could you give each letter a prime number and use the product to identify a group?
5. The list no longer fits on one machine. How do you split the work?
6. How would you support a stream of words, with a query for the current group of a word?

## Assumptions

- **Order rule:** `group_anagrams` and `group_lowercase_anagrams` may return groups and members in any order. The tests ignore order for them.
- **Tie rule:** In `group_anagrams_by_size`, groups of equal size keep the order in which their first members appear in `words`. Members of a group keep their input order.
- **Order of positions:** `group_chunked_words` orders groups by their smallest position, and positions rise inside each group.
- **Repeats:** Each occurrence of a string appears once in the output, so the output holds exactly as many strings as the input.
- **Zero-length rule:** All empty strings share one group. A word with no pieces, or with only empty pieces, is an empty string. An empty list gives `[]`.
- **Character rule:** Characters are compared exactly, by code point. Uppercase and lowercase differ, and spaces and punctuation count as characters.
- **Input checks:** A member that is not a `str` raises `ValueError`. Passing one bare string in place of the list also raises `ValueError`. The lowercase variant raises `ValueError` for any character outside `a` to `z`.
- **Side effects:** No function changes the input list.
