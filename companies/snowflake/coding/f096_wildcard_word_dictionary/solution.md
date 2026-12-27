# f096: Solution

**Clarifying questions:**

- Can the same word be stored more than once, and does `delete` remove one copy or all of them? The source says it removes one.
- Which characters can a word hold? The source names lowercase letters for patterns.
- Does `?` stand for exactly one letter? It does.
- How long can a word be? This decides whether recursion is safe.
- How large can the output get? Copies can make it far larger than the input.
- Should `match` print the answer or return it?

**Brute force:** Keep a map from each word to its number of copies. For `match`, test every distinct word of the right length letter by letter, then sort the hits. `add` and `delete` take $O(L)$ for a word of length $L$. One `match` takes $O(D L + M L \log M + K)$, where $D$ is the number of distinct words, $M$ the number of distinct hits and $K$ the number of listed copies. With $5 \cdot 10^4$ distinct words and $5 \cdot 10^4$ queries, this is $2.5 \cdot 10^9$ word tests.

**Optimal approach:** Store the words in a trie, which is a tree with one edge per letter. Words with the same start share the same path. Each node keeps the number of copies of the word that ends there.

- `add` walks down the letters, creates missing nodes and raises the count.
- `delete` walks down and returns early when the word is absent. Otherwise it lowers the count. When the count reaches zero, it removes nodes from the bottom up, as long as a node has no children and no copies.
- `match` does a depth-first search. A fixed letter follows one edge. A `?` follows every edge, in sorted order.

The key insight has two parts. A wrong fixed letter cuts off every word below it with one lookup. Visiting children in sorted order also produces the words already sorted, so no final sort is needed.

The search uses an explicit stack. A word of several thousand letters would break Python recursion.

**Why it is optimal:** `add` and `delete` must read the whole word, so they need $\Omega(L)$ time, and the trie meets that. `match` must write its answer, so it needs time at least in proportion to the length of the output. The trie can still visit paths that end in no answer, so `match` is not output-optimal for every pattern. I do not claim a lower bound for the search part.

**Complexity:**

- `add` and `delete`: $O(L)$.
- `match`: $O(P + V \log A + K)$, where $P$ is the pattern length, $V$ the number of visited nodes, $A$ the largest number of children and $K$ the number of copies returned. With lowercase letters, $A \le 26$, so this is $O(P + V + K)$. $V$ is at most one plus the number of nodes with depth up to the pattern length.
- Space: $O(S)$ nodes, where $S$ is the total length of the distinct stored words. A node where a word ends also keeps a reference to that word, so the search never rebuilds it.
- Output: the line lengths add to $O(KL)$ characters.

**Variants:** All four reuse the same search, which yields pairs of word and copies.

- `has_match` stops at the first pair.
- `count` adds the copies and never builds the repeated list.
- `match(pattern, limit=k)` expands the pairs lazily and stops after `k` entries.
- `match_counts` returns the pairs themselves.

**Follow-ups:**

1. **Very long answers:** Return each word once with its count, as `match_counts` does. If the text format is fixed, write the line in pieces so that the whole line is never held in memory.
2. **Dead ends:** Keep one trie for each word length. A search then never walks into words that are too long or too short. For a pattern of only `?`, every visited node then leads to an answer. A pattern such as `??z` can still have dead ends. A second trie over reversed words helps when the fixed letters are near the end.
3. **Memory:** Merge each chain of one-child nodes into one edge with a text label (a radix tree). For a mostly fixed word list, a sorted array or a minimal automaton is smaller, but updates cost more.
4. **Many threads:** Start with one lock around each operation, because it is easy to prove correct. A read-write lock lets searches run together. For lock-free reads, one writer at a time copies the nodes on one path and then swaps the root. Each reader then sees one complete version.
5. **The `*` symbol:** Lengths no longer have to agree. Visit each trie node once, with the set of pattern positions that can be reached there. A `*` may be skipped, or it may take one letter and stay. Report the node's word when the set holds the end position, and do it before the children, so the order stays sorted. A search that finishes one position at a time can list words out of order.
6. **Many machines:** Split by word length, and then by first letters when one length is too big. A pattern goes to the shards of its length. A leading `?` must go to all shards of that length. Each shard returns a sorted list, and the caller merges the lists.

**Pitfalls:**

- Deleting an absent word must not change any count. A word that is only a prefix is absent.
- Cleanup must stop at a node that ends a shorter word, or that has another child.
- A node is a match only when the pattern is used up and its count is above zero.
- Printing the word once is wrong when it has several copies.
- A stack reverses order, so push the children from largest to smallest.
- Recursion fails on very long words in Python.
- Building the word by copying a string at each level costs $O(L^2)$ for one long word.

**How to say it in the interview:**

1. Restate the three operations with the `cat`, `car`, `cat` example, and confirm that `delete` removes one copy.
2. State the map-and-scan solution and why $10^5$ operations can make it slow.
3. Propose the trie with a count on each node, and say that sorted child order gives sorted output.
4. Explain deletion: lower the count, then prune from the bottom while the node is unused.
5. Code `add`, `delete` and `match` with an explicit stack, then run the example, a double delete and a prefix delete.
6. State the costs, and say that copies can make the output the largest cost.

**Notes on the source:** The page tags are Trie, DFS and Design, and it names a public add-and-search word dictionary as a similar problem. That problem only asks whether a match exists, uses `.` as the wildcard and has no deletion. The hint and solution on the page were not visible, so this solution is our own.
