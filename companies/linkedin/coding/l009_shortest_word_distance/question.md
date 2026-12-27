# l009: Shortest word distance with repeated queries

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** Senior application track in one report, untagged in the others | **Round:** phone screen of 60 minutes, usually the second of two coding questions | **Reported month:** Aug to Oct 2026 (last asked 13 Oct 2026) | **Mentions:** 3

**Source:** a reported LinkedIn interview (Aug to Oct 2026). The full statement, one example and the limits were available. The reports say that the problem matches LeetCode 244.

## Problem

You receive one list of words, and the list does not change afterwards. The same word may appear at several positions.

Write a class `WordDistance` with two operations:

- `WordDistance(words)` prepares the object from the list.
- `shortest(word1, word2)` returns the smallest gap in positions between a copy of `word1` and a copy of `word2`. The gap between positions `i` and `j` is `|i - j|`.

The two query words are different, and both of them occur in the list. The interviewer will call `shortest` many times with different pairs, so each call should be fast.

## Examples

These two calls come from the source:

```text
words = ["practice", "makes", "perfect", "coding", "makes"]
shortest("coding", "practice") -> 3
shortest("makes", "coding")    -> 1
```

The word "coding" is at position 3 and "practice" is at position 0, so the first gap is 3. The word "makes" is at positions 1 and 4, and position 4 is next to "coding", so the second gap is 1.

These examples are mine:

```text
words = ["a", "x", "x", "b", "x", "a"]
shortest("a", "b") -> 2      (positions 5 and 3)

words = ["a", "b"]
shortest("b", "a") -> 1      (the order of the arguments does not matter)
```

## Constraints

The source gives these limits:

- The list holds between 1 and $10^5$ words.
- All the words together hold at most $10^6$ characters.
- There are at most $10^5$ calls to `shortest`.

## Variants

1. **Single query (from the source, LeetCode 243):** The list and one pair of different words arrive together, and only one answer is needed. Implement `shortest_distance_once(words, word1, word2)`. In my version `words` may be any iterable, so the function may see each word only once.
2. **The two words may be equal (mine, close to LeetCode 245):** Implement `shortest_distance_allow_same(words, word1, word2)`. When the words are equal, return the smallest gap between two different copies of that word.
3. **Uneven word counts and repeated pairs (mine):** Implement `SkewedWordDistance` with the same contract as `WordDistance`. A few words fill most of the list, many queries pair one of them with a rare word, and the same pair may be asked again and again.

## Follow-ups

1. What does the preparation cost, and what does each query cost? State the two costs separately. (This one is from the source, which says that interviewers ask for the complexity directly.)
2. Why does the repeated-query version do work in advance when the single-query version does not? (This one is from the source, as preparation advice.)
3. What is the worst total cost over all $10^5$ queries, and how would you lower it? (mine)
4. Can you make every single query fast, even the first query for a pair? (mine)
5. What changes when new words are appended to the end of the list between queries? (mine)

## Assumptions

- Positions count list entries from 0, and the distance is the absolute difference of two positions. Neighbors have distance 1.
- Two different words cannot share a position, so an answer is at least 1. It is at most $n - 1$ for a list of $n$ words.
- Only the distance is returned, so ties between pairs of positions do not matter.
- Words match exactly. The match is case-sensitive, nothing is trimmed, and the empty string counts as an ordinary word.
- The source promises that both words are present and different. I choose to raise `ValueError` when a word is missing, and when the two words are equal in any interface except `shortest_distance_allow_same`.
- In `shortest_distance_allow_same`, equal words need at least two copies. The function raises `ValueError` when there is only one.
- An empty list is outside the limits, so it raises `ValueError`.
- A single string passed as `words` raises `ValueError`, because Python would silently read it as a list of characters. An entry that is not a string also raises `ValueError`.
- The object does not change when the caller edits the original list later.
