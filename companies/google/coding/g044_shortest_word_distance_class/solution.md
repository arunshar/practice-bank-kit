# g044 solution: Shortest Word Distance with a Word-Utility Class

**Clarifying questions:**

1. Can word1 and word2 be the same word? If so, must the two positions be different occurrences?
2. Are both words guaranteed to appear? If not, what should I return?
3. Is the comparison case-sensitive, and should I trim punctuation?
4. Will I answer one query or many queries against the same list?
5. Can the list grow after construction?
6. For the class, which methods do you want, and should the anagram check respect case and Unicode?

**Brute force:**

Check every pair of indices $(i, j)$ where position $i$ holds word1 and position $j$ holds word2. Keep the smallest $|i - j|$. This costs $O(n^2)$ time and $O(1)$ space.

**Optimal approach:**

Scan the list once and remember the latest index of each target. When you see word1, the best partner for it among earlier positions is the most recent word2, because any older word2 is farther away. The same argument holds in reverse. So each time either target appears, compare it with the latest index of the other target and update the answer.

For the same-word variant, compare each occurrence with the previous occurrence of that word. The closest pair of equal words is always a pair of neighboring occurrences.

For many queries, build a map from each word to its sorted list of positions in one pass. A query merges two sorted lists with two pointers. At each step, compare the two current values and move the pointer at the smaller value. That smaller value cannot pair better with anything further right in the other list, so dropping it is safe. Cache answers per unordered pair, because real query streams repeat.

**Why it is optimal:**

Any correct algorithm must read every word at least once. An unread position could hold a target that sits closer than every pair seen so far. So $\Omega(n)$ is a lower bound for one query, and the single pass meets it. For the many-queries class, the merge reads each relevant position list once, which is the same work as reading the occurrences of the two words.

**Complexity:**

- Single query: $O(n)$ time and $O(1)$ extra space.
- Class preprocessing: $O(n)$ time and $O(n)$ space for the position map.
- Class query: $O(k_1 + k_2)$ time, where $k_1$ and $k_2$ are the occurrence counts. A cached repeat costs $O(1)$.
- `is_anagram`: $O(L)$ time with a counter, and $O(\Sigma)$ space for the alphabet.
- `anagram_groups`: $O(n \cdot L \log L)$ time with sorted signatures.

**Variants:**

1. **Base:** Use the one-pass two-latest-indices scan.
2. **Same word allowed:** Branch when word1 equals word2 and track only the previous occurrence. Without this branch, the generic code compares a position with itself and returns 0, which is a common bug.
3. **Many queries:** Use the `WordDistance` class with the position map, the two-pointer merge and a pair cache. When one word is very frequent and the other is rare, binary search the rare word's positions inside the frequent list. That costs $O(k_{small} \log k_{large})$.
4. **Missing word:** Return -1 when either position list is empty or no valid pair exists.

**Follow-ups:**

- **Design the class:** `WordUtility` stores the list and the position map. It exposes `shortest_distance`, `is_anagram`, `frequency` and `anagram_groups`. The `shortest_distance` and `frequency` methods use the position map, so construction pays that cost once. The `is_anagram` and `anagram_groups` methods do not use the map.
- **Anagram check:** Compare lengths first, then compare character counts. Sorting both strings also works in $O(L \log L)$. For lowercase ASCII, a fixed array of 26 counts is fastest. For Unicode, normalize with NFC first, and decide with the interviewer whether case folding applies.
- **Appending words:** New indices are larger than all old ones, so appending to each position list keeps it sorted. The pair cache must be cleared, or only the entries that involve the new word must be dropped.
- **Precompute all pairs:** Storing every pair answer costs $O(V^2)$ memory for $V$ distinct words. That is only worth it when $V$ is small and queries are very frequent.
- **Thread safety:** The position map does not change after construction unless `add` is called. A distance query still writes to the pair cache, so concurrent queries need a thread-safe cache or a lock. If `add` runs concurrently with queries, guard both the map and the cache with a lock.

**Pitfalls:**

- Returning 0 when word1 equals word2 because a position is compared with itself.
- Using `if` twice in the scan, so one word matches both branches when the targets are equal.
- Forgetting the initial sentinel, so a distance is computed before both words have appeared.
- Treating "Makes" and "makes" as equal without asking.
- Caching by the ordered pair and missing the reversed query, or forgetting to clear the cache after `add`.
- The source record gives no worked numbers, so the examples here come from the standard problem statement and from added edge cases. No source example conflicts with the code.

**How to say it in the interview:**

1. Restate the problem, then ask about equal targets, missing words, case, and single versus many queries.
2. State the $O(n^2)$ pair check in one sentence, and explain why the latest index of the other word is the only useful partner.
3. Code the one-pass scan, then walk through ["practice", "makes", "perfect", "coding", "makes"] aloud for "makes" and "coding".
4. Add the equal-word branch, and say why neighboring occurrences give the minimum.
5. For the class, describe the position map, the two-pointer merge and the cache, and give per-query cost.
6. Add the anagram method, mention Unicode and case choices, and close with tests for empty, single and missing inputs. Keep narrating throughout, because the reported candidate solved everything and still lost on communication.
