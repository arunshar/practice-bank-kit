# g044: Shortest Word Distance with a Word-Utility Class Follow-up

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level L4, round onsite (second of two coding interviews), reported Apr to Jun 2026 (the trends report dates the report Oct 2026, which is probably the month it was written), mentions 1.

**Source:** A reported Google interview (Jun 2026). The interviewer called it a variation of LeetCode 243, and the report does not say exactly what changed. The other onsite question was the variable store in g008. The candidate solved both questions and every follow-up optimally but still received a no-hire, and the stated reason was weak communication.

## Problem

You receive a list of words, such as the tokens of a document, and two target words. Return the smallest distance between a position holding the first target and a position holding the second target. Distance means the absolute difference of the two list indices.

## Examples

| words | word1 | word2 | answer |
|---|---|---|---|
| ["practice", "makes", "perfect", "coding", "makes"] | "coding" | "practice" | 3 |
| ["practice", "makes", "perfect", "coding", "makes"] | "makes" | "coding" | 1 |
| ["a", "b"] | "a" | "b" | 1 |
| ["a", "c", "b", "a"] | "a" | "b" | 1 |
| ["a", "a", "b", "a"] | "a" | "a" | 1 (same-word variant) |

The first two rows are the standard LC 243 example. The others are added edge cases.

## Variants

1. **Base:** The two target words are different and both appear at least once. Return the minimum index distance in one pass.
2. **Same word allowed (LC 245 style):** The two targets may be equal. Then the answer is the smallest gap between two different occurrences of that word.
3. **Many queries (LC 244 style):** The list is fixed and you answer many distance queries for different word pairs. Preprocess once so each query is fast.
4. **Missing word:** A target may not appear. Return -1 in that case.

## Follow-up

The interviewer asked for a class that bundles several word utilities as methods. The report names an anagram check as one method. A reasonable class holds the word list and offers:

1. `shortest_distance(word1, word2)` for repeated distance queries.
2. `is_anagram(a, b)` to test whether two words use the same letters with the same counts.
3. `anagram_groups()` to group the stored words by anagram class.
4. `frequency(word)` to count occurrences of a word in the list.

Further spoken follow-ups to expect: the cost of preprocessing versus per-query cost, Unicode handling in the anagram check, and how the class behaves when words are appended later.

## Assumptions:

- The exact change from LC 243 is unknown, so this entry covers the base problem plus the three common sibling variants listed above.
- Comparison is case-sensitive and exact. "Makes" and "makes" are different words.
- Indices are zero-based, and distance is $|i - j|$.
- For the base problem, word1 and word2 differ and both appear. The general function returns -1 when a word is missing.
- When the targets are equal, the two positions must be different occurrences. One occurrence alone gives -1.
- The anagram check compares exact characters, including case. Two empty strings are anagrams of each other.
- The class takes its word list at construction. An `add` method appends a word, and the index stays correct.
- The full method list is unknown, so the class methods above are a reasonable stated choice.
