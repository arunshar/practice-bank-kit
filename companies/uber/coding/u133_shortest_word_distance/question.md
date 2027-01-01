# u133: Smallest distance between two words in a list

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: not given | round: phone screen | reported month: Mar 2026 (last asked 2026-03-13) | mentions: 1 | difficulty: easy | listed frequency: single report

**Source:** a reported Uber interview (Mar 2026). The source gives a full statement, two examples, the limits and one follow-up about repeated queries. This entry started from the same question in the Google bank (g044), and its text, code and tests were rewritten for this page.

## Problem

You get a list of words, `words`, and two different words, `word1` and `word2`. Each of the two words appears in the list at least once.

The distance between two positions is the absolute difference of their indexes. Look at every position that holds `word1` and every position that holds `word2`. Return the smallest distance between one position of the first kind and one of the second kind.

Implement `shortest_distance(words, word1, word2)`.

## Examples

The first two examples come from the source. The others are mine.

| `words` | `word1` | `word2` | Answer | Reason |
|---|---|---|---|---|
| `["practice", "makes", "perfect", "coding", "makes"]` | `"coding"` | `"practice"` | 3 | The positions are 3 and 0. |
| `["practice", "makes", "perfect", "coding", "makes"]` | `"makes"` | `"coding"` | 1 | Positions 4 and 3 are neighbors. |
| `["a", "b"]` | `"b"` | `"a"` | 1 | The order of the two words does not matter. |
| `["a", "x", "x", "b", "b", "b", "x", "a"]` | `"a"` | `"b"` | 2 | The last `"b"` is at 5 and the last `"a"` is at 7. |

## Constraints

These limits come from the source.

- `1 <= len(words) <= 3 * 10^4`
- `1 <= len(words[i]) <= 10`
- `word1 != word2`
- The list holds `word1` at least once and `word2` at least once.

## Variants

1. **Many queries on one list (source):** The list stays the same and you answer many pairs of words. Write a class `WordDistance(words)` with a method `shortest(word1, word2)`. It follows the same rules as the base problem.
2. **Equal or missing words (mine):** `word1` and `word2` may be equal, and either word may be missing from the list. When the words are equal, use two different positions of that word. Return -1 when no valid pair of positions exists. Write `shortest_distance_any(words, word1, word2)`. For `["a", "a", "b", "a"]` with `"a"` and `"a"`, the answer is 1.

## Follow-ups

The source names variant 1 as its only follow-up. These four are mine.

1. Words are appended to the list between queries. What must the class do? The coding form is a method `add(word)`.
2. One word appears once and the other word fills the remaining 29,999 positions. Can a query be faster?
3. The same few pairs are asked again and again. What would you store?
4. The list is split into blocks on several machines. How do you find the answer?

## Assumptions

- **Comparison:** Two words are equal only when every character matches, so `"Makes"` and `"makes"` are different words.
- **Distance:** Two neighbors have distance 1. The base answer is never 0, because one position holds one word.
- **Ties:** Several pairs can have the smallest distance. Only the distance is returned, so ties do not matter.
- **Broken promises:** `shortest_distance` and `WordDistance.shortest` raise `ValueError` when the two words are equal or when one of them is missing. An empty list therefore raises it too.
- **Own copy:** `WordDistance` does not see later changes to the list that the caller passed in.
- **Not checked:** The code does not check the size limits or the types of the words.
