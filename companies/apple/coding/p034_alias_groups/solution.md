# Solution for p034: Alias group mapping

**Clarifying questions:**

- Can a word be paired with itself, and should it then appear as a group of one?
- Does case matter, and is plain character order the right meaning of lexicographic?
- Can the list be empty, or hold repeated and reversed pairs?
- Does the order of the keys in the map matter?
- Do all pairs arrive at once, or do questions come between new pairs?

**Brute force:** Start with one set for each pair. Look for two sets that share a word, merge them, and start again until no two sets overlap. With $N$ pairs there are at most $N - 1$ merges, and each search compares $O(N^2)$ pairs of sets. Every comparison can also cost up to the size of a set. The search alone is $O(N^3)$ set comparisons, which is far too slow for $N = 10^5$.

**Optimal approach:** Treat each word as a vertex and each pair as an undirected edge. The groups are then the connected components, and union-find builds them directly.

The key insight has two parts. First, a pair only ever joins two whole groups, so I need one representative (a root) for each group and no record of the pairs. Second, one sort of all words does all the ordering work.

1. Give each new word itself as its parent.
2. For each pair, find the two roots. If they differ, attach the root of the smaller group under the root of the larger one.
3. Sort all distinct words once.
4. Walk through the sorted words and append each one to the list of its root. Every list is then sorted already, and its first word is the smallest word of the group.
5. Use that first word as the key.

For `[["a","b"],["b","c"],["d","e"]]`, the first two pairs leave `a`, `b` and `c` under one root. The third pair puts `d` and `e` under another. The sorted walk is a, b, c, d, e, and it fills `[a, b, c]` and `[d, e]`. The answer is `{"a": ["a","b","c"], "d": ["d","e"]}`.

The root is only an internal label. It does not have to be the smallest word, so I choose it by group size and find the key later.

**Why it is optimal:** Let $N$ be the number of pairs and $W$ the number of distinct words, so $W \le 2N$.

- **Reading:** A correct algorithm must look at every pair. If it skips one, I can put a brand new word there, and the right answer changes without the algorithm noticing. That gives $\Omega(N)$.
- **Sorting:** Take the pairs $[w_1,w_2],[w_2,w_3],\ldots$, which put all words in one group. The answer is the sorted list of all $W$ words, and the words can start in any of $W!$ orders. An algorithm that learns the order only from comparisons needs $\log_2(W!) = \Omega(W \log W)$ of them in the worst case.
- **What this covers:** The solution uses $O(W \log W)$ order comparisons, so it matches the bound in that model. A radix sort on characters is outside the model and could avoid the logarithm for short words.

**Complexity:** Time is $O(N \, \alpha(W) + W \log W)$ expected, where $\alpha$ is the inverse Ackermann function and stays below 5 for any practical size. The word "expected" comes from the hash maps. This counts hashing or comparing a word as one step. For words of length up to $L$, multiply both terms by $L$ as a safe bound. Extra space is $O(W)$ for the maps and the output.

**Variants:**

- **Word to main name:** Scan the words once and keep the minimum word for each root. Then map every word to the minimum of its root. No sort is needed, so the time is $O(N \, \alpha(W))$ expected.
- **Pairs arrive over time:** Keep the smallest word and a member list at each root. When two groups join, move the shorter list into the longer one. A word moves only when its group at least doubles, so it moves at most $\log_2 W$ times. All moves together cost $O(W \log W)$. Asking for the smallest alias takes $O(\alpha(W))$ amortized time. Asking for a group of $k$ words takes $O(k \log k)$ for the sort.
- **Explain a match:** Union-find forgets which pairs linked the words, so I keep the graph and run breadth-first search. Visiting neighbors in sorted order gives the smallest chain among the shortest ones. The queue holds each level in the order of the best chains, so the first parent that reaches a word gives it the best chain. The time is $O(N + W)$ plus the cost of sorting the neighbor lists, which is $O(N \log N)$ at most.
- **Known different words:** Build the groups from all alias pairs first. Then compare the two roots for each pair that must differ. The alias pairs must all come first, because a later alias pair can create a conflict. The time is $O((N + D) \, \alpha(W))$ expected for $D$ such pairs.

**Follow-ups:**

1. **Graph search or union-find:** Both work. Build neighbor sets and visit the words in sorted order. Each unvisited word is then the smallest of a new group. The search itself takes $O(N + W)$ time. The sort of the words and the sort of each group add $O(W \log W)$, so the total has the same order as union-find. I choose union-find because it stores only the words and it accepts new pairs later. If I used depth-first search, I would use an explicit stack, because a chain of $10^5$ words exceeds the default recursion limit of 1000.
2. **Removing a pair:** Union-find cannot undo an old join. If removals are rare, I keep the graph and search again inside the affected group only. If all changes are known in advance, I can process them offline with a segment tree over time and a union-find that supports rollback. A fully online version needs a dynamic connectivity structure, and I would first ask whether a periodic rebuild is good enough.
3. **More pairs than memory:** If the distinct words fit, I stream the pairs from disk, because union-find needs memory for the words only. If they do not fit, each machine can reduce its share of the pairs to a spanning forest with at most $W_i - 1$ pairs for its $W_i$ words. The forests are then merged step by step. When even the words do not fit on one machine, I would run an iterative connected components job. Each word repeatedly takes the smallest label among its neighbors until nothing changes. That simple version needs as many rounds as the longest shortest path from a group minimum, so long chains need a method that also shortcuts labels.
4. **One wrong pair:** I would store the source and a confidence for each pair, and apply only pairs above a threshold. I would send a join to review when both groups are already large, or when it contradicts the list of known different words. `alias_chain` then shows a reviewer which links connected two words. The original pairs must be kept so that the groups can be rebuilt.
5. **Case and Unicode:** I would normalize each word before it enters the map, for example with NFC and then `casefold`. I would keep the original spelling for display. The order can also depend on the language of the user, so I would ask whether code point order is acceptable. Normalization must happen in one place, or the same word can appear in two groups.
6. **Readers and one writer:** `_find` shortens paths, so even a read changes the structure. The simple answer is one lock around every call. If reads dominate, the writer can build a fresh word-to-name map and publish it by swapping one reference. Readers then see a complete but slightly old snapshot.

**Pitfalls:**

- Adding a pair must join the two roots. Setting the parent of the word itself cuts it away from its old group.
- The root is not the smallest word when you join by size, so do not use it as the key.
- A plain map from word to group needs every member updated when two groups join. The second example catches code that updates only one word.
- After all joins, call find for each word. A stored parent may be an old root.
- A word paired with itself must still appear in the output.
- The string `"ab"` unpacks into two letters in Python, so check the type of each entry.
- Path compression written with recursion can fail on a deep tree. The loop version has no such limit.

**How to say it in the interview:**

1. "Words are vertices and pairs are edges, so the groups are connected components." Confirm the rule for a self pair, for case and for an empty list.
2. "Merging overlapping sets until nothing changes is correct but about cubic. Union-find processes each pair in almost constant time."
3. "The root is only a label. I will sort all words once and append each to the list of its root, so every list is sorted and its first word is the key."
4. Write `find` as a loop with path halving, then the join by size, then the sorted walk.
5. Trace the given example, then a pair that joins two existing groups, then `["m","m"]` and the empty list.
6. State $O(N \, \alpha(W) + W \log W)$ time and $O(W)$ space. Say that the sort dominates and that the output order requires it for comparison-based code. Then offer the version where pairs arrive over time.
