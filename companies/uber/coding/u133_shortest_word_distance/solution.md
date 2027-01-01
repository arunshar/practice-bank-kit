# u133: Solution

**Clarifying questions:**

- Are the two words different, and do both appear? The source promises both.
- Is the comparison exact, including upper and lower case? I assume yes.
- Is this one query, or many queries on the same list? This decides whether an index is worth building.
- Can the list change between queries?

**Brute force:** Compare every position of `word1` with every position of `word2` and keep the smallest gap. With $n$ words there are up to $n^2/4$ such pairs, because each word can fill half of the list. At $n = 3 \cdot 10^4$ that is 225 million. It needs $O(1)$ extra space if the positions are found by two nested scans.

**Optimal approach:** Scan the list once and remember the latest position of each word. Suppose that the scan stands on `word1` at position $i$. Among the earlier positions of `word2`, the latest one is the closest to $i$, so the older ones can be forgotten. The same holds with the words swapped. Each time either word appears and both have been seen, compare the gap with the best one so far.

Every pair of positions has a later member. When the scan reaches that member, it checks the closest earlier partner, so the smallest gap is found.

Here is the scan for `["practice", "makes", "perfect", "coding", "makes"]` with `"makes"` and `"coding"`:

| Index | Word | Last `"makes"` | Last `"coding"` | Best |
|---|---|---|---|---|
| 1 | makes | 1 | none | none |
| 3 | coding | 1 | 3 | 2 |
| 4 | makes | 4 | 3 | 1 |

**Why it is optimal:** Take a list with `word1` at index 0, `word2` at index $n - 1$, and other words between them. The answer is $n - 1$. Suppose that an algorithm skips one position $p$ between the ends. If that position held `word1`, the answer would be $n - 1 - p$, which is smaller. The algorithm cannot tell the two lists apart, so on this input it must read all $n - 2$ inner positions. This gives a worst-case lower bound of $\Omega(n)$, and the scan meets it.

**Complexity:** Let $L$ be the length of the longer target word.

- **Base problem:** The time is $O(nL)$, because each word is compared with at most two targets. Here $L \le 10$, so this is $O(n)$ word comparisons. The extra space is $O(1)$.
- **Variant 1:** Building the index takes $O(S)$ expected time, where $S$ is the total number of characters, and $O(n)$ space for the positions. A query takes $O(L + k_1 + k_2)$ expected time and $O(1)$ extra space, where $k_1$ and $k_2$ count the positions of the two words.
- **Variant 2:** It has the same cost as the base problem.

**Variants:**

1. **Many queries on one list:** Map each word to the sorted list of its positions. One pass from left to right fills the lists in sorted order. A query walks both lists with one pointer each. It records the gap between the two current positions and then advances the pointer at the smaller one. That step is safe, because every later position of the other word is farther from the smaller position. The walk can stop when one list ends. What remains in the other list lies even farther from that last position than the pair just compared.
2. **Equal or missing words:** Remember only the latest position that holds either word. For two different words, the closest pair never has a third marked position between its members, because that position would form a closer pair with one of them. It is therefore enough to compare neighbors among the marked positions, and a neighbor counts only when it holds the other word. For equal words every neighbor counts. The separate test for equal words matters. Without it, the code would reject every pair of that word.

**Follow-ups:**

1. **Words are appended:** A new word gets the largest index so far. Appending it to its position list keeps that list sorted, so `add` takes $O(1)$ amortized time plus the hash of the word. Inserting in the middle would shift every later index, and it would need a different structure.
2. **One rare word and one common word:** For each position of the rare word, binary search the list of the common word and compare with the neighbors on both sides. This costs $O(k_s \log k_l)$, where $k_s$ is the smaller count and $k_l$ is the larger one. With $k_s = 1$ and $k_l = 29{,}999$ that is about 15 steps per query. The walk can take 29,999 steps, so I would choose the method from the two counts.
3. **The same pairs again and again:** Keep a cache from the unordered pair to its answer. Sort the two words to build the key, so that both orders share one entry. An `add` must drop the entries that contain the new word. Storing every pair in advance can need $O(V^2)$ space for $V$ distinct words, so I would use a cache with a size limit.
4. **Blocks on several machines:** Each block reports four global positions and one number: the first and last position of each word, and its best gap inside the block. When two neighboring blocks are joined, the best pair across the border uses the last position of one word on the left and the first position of the other word on the right. Keep the smaller first positions, the larger last positions and the smallest gap. This join is associative, so the blocks can be combined in a tree, as long as their order is kept.

**Pitfalls:**

- Updating the best gap before both words have been seen gives a false distance. Test both positions first.
- Using 0 as the "not seen" mark fails, because 0 is a real position.
- Comparing only the first occurrence of each word misses closer pairs later in the list.
- In the index walk, advancing the pointer at the larger position can skip the best pair.
- A `defaultdict` in the class would store an empty list for each unknown word that is queried.
- A distance of 1 is the smallest possible value for two different words, so the base scan may stop there. I leave this out of the code, because it does not change the worst case.

**How to say it in the interview:**

1. "The two words differ and both appear, so an answer exists. I will use exact comparison."
2. "Checking every pair of positions is quadratic. When I stand on one word, only the latest position of the other word can matter."
3. "I will keep the two latest positions and the best gap. That is one pass and constant extra space."
4. Trace the second source example, where the best gap goes from 2 to 1.
5. "My tests are two neighbors, a word that repeats many times between two copies of the other word, and a list with the words at both ends."
6. "If you query the same list many times, I store sorted positions for each word once. Each query then walks only the two position lists."
