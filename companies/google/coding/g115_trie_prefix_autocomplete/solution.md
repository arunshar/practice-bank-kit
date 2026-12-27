# g115: Trie prefix search and autocomplete (LC 208 plus LC 1268)

I use $n$ for the number of words, $S$ for their total length, $L$ for the longest word, $P$ for the prefix length, $\sigma$ for the number of distinct characters and $K$ for the result limit.

**Clarifying questions:**

- Must the letters be at the start of the word, or can they be anywhere inside it? I assume the start.
- Is the output alphabetical, or ranked by frequency? I assume alphabetical.
- Do you want every match or only the best $K$? I assume every match.
- Can the dictionary change after it is built, and can it hold repeated words?
- Which characters can appear, and does case matter?

**Brute force:** Check every word with `startswith`, then sort the matches. One query costs $O(nP)$ for the checks, plus the sort. This repeats the whole scan for every query.

**Optimal approach:** Each trie node stands for one prefix. It has a map from the next character to a child, and a mark that says whether a word ends there. To answer a query, walk $P$ edges to the prefix node. If an edge is missing, return an empty list. Otherwise run a depth-first search from that node, visit the children in sorted order, and collect each word end.

The code stores the full word at its end node, and this takes the place of the usual `is_end` flag. The search then does not rebuild each word from its path. The search uses an explicit stack, because a recursive one fails in Python on a word of more than about 1000 characters.

**Why it is correct:**

1. *The right words come back.* A word is stored on the path that spells it. Its end node is at or below the prefix node exactly when the word starts with the prefix. The search visits every node in that subtree once, so it returns each match once and nothing else.
2. *The order is right.* Take two matches $u < v$. If $u$ is a prefix of $v$, the end node of $u$ is an ancestor of the end node of $v$, and the search reports a node before its descendants. Otherwise the two words first differ at some character, and $u$ has the smaller one. Their paths split at one node there. The search finishes the smaller child's subtree before it starts the larger one, so $u$ comes first.

**Why it is optimal:** Suppose the answer must be written out character by character. Every node below the prefix node lies on the path of some matching word, so the subtree has no more nodes than the answer has characters. A method must also read the whole prefix, because changing one unread character can change the answer. With a constant alphabet, the $O(P + \text{output})$ query therefore cannot be improved by more than a constant factor.

**Complexity:**

| Operation | Time | Notes |
|---|---|---|
| Build | $O(S)$ | At most $S$ nodes besides the root |
| `contains` | $O(P)$ | Hash map lookups, so this is an expected cost |
| `search_prefix` | $O(P + T \log \sigma)$ | $T$ is the number of nodes in the subtree, and the log is for sorting children |
| `search_prefix` with limit $K$ | $O(P + KL\,\sigma \log \sigma)$ | At most $KL$ nodes are visited |

The limited search is fast only because every node leads to a stored word. Deletion must keep that true, which is why it removes unused nodes.

**Variants:**

1. **Substring search:** A word contains the query exactly when one of its suffixes starts with the query. `SubstringIndex` sorts all suffixes and uses binary search, so the substring question becomes a prefix question. It stores $S$ suffixes, and copying them costs up to $O(SL)$ characters. For a single query, a scan with `query in word` is simpler and needs no index. For a large dictionary, use an index from each group of three letters to the words that hold it, then check the candidates.
2. **Suggestions while typing:** Move one edge for each typed character, and collect at most three words at each node. After the first missing edge, every remaining list is empty. If many queries arrive, sort the words before insertion and let each node keep the first three that reach it. Each list is then ready without a search.
3. **Sorted list:** All words with one prefix are neighbors in sorted order. Binary search finds the first one in $O(P \log n)$, and a short scan takes the rest. This is less code and less memory than a trie, and it is a good choice for a fixed dictionary with alphabetical output.

**Follow-ups:**

1. **Deletion:** Walk to the end node and clear its mark. Then go back up and remove each node that has no children and no word. Stop at the first node still in use. This takes $O(L)$.
2. **Fuzzy match:** Carry one row of the edit-distance table down the trie. Entry $j$ is the distance from the node's path to the first $j$ characters of the query.
   - *Matching:* A word matches when the last entry at its end node is at most 1. In prefix mode, a last entry of at most 1 at any node accepts the whole subtree.
   - *Pruning:* Each new entry is at least as large as some entry of the parent row, because it copies one or adds 1 along the way. The smallest entry of a row therefore never falls as the path grows. A single entry can still fall: for the query `a`, the last entry goes from 1 at the root to 0 after the letter `a`. When it reaches 2, the branch cannot match and is dropped.
   - *Cost:* Each checked node costs $O(q)$ for a query of length $q$. The kept nodes spell strings within one edit of some prefix of the query, so there are at most $O(\sigma q^2)$ of them, and never more than the size of the trie. Prefix mode adds the cost of the output.
3. **Ranking by frequency:** `RankedTrie` stores the best $K$ words at each node.
   - *Adding:* Only the added word $w$ changes, and its count goes up. A different word outside a node's list already had $K$ better words there. Those words are still better, so it stays out. The new list is therefore the best $K$ of the old list plus $w$. One add costs $O(L \cdot K \log K)$.
   - *Removing:* The lost place must be filled. A node's best $K$ words are always among its own word and the best $K$ of each child. The code rebuilds the lists on the path from the bottom up, and each one merges up to $\sigma K$ words.
4. **Best K only:** With stored lists, a query costs $O(P + K)$. Without them, search the subtree and keep a heap of size $K$, which costs $O(P + T + M \log K)$ for $M$ matches.

**Which collection method is faster:**

| Situation | Better choice | Reason |
|---|---|---|
| All matches are needed | Search the subtree | The output already costs as much as the search |
| First $K$ in alphabetical order | Search with an early stop | It visits at most $KL$ nodes and stores nothing extra |
| Best $K$ by frequency, short prefixes, many queries | Stored lists | A short prefix covers a large subtree, and frequency gives no early stop |
| Many updates, few queries | Search the subtree | Each update to stored lists touches every node on the path |

Stored lists hold up to $K$ references at every node, so they multiply the memory.

**Pitfalls:**

- Leaving out the word-end mark. A search for `app` then succeeds when only `apple` was inserted.
- Visiting children in insertion order. Python dictionaries keep that order, and it is not alphabetical.
- Reporting a node after its children, which puts `apple` before `app`.
- Clearing the mark on deletion but keeping dead nodes, or removing nodes that a longer word still uses.
- Restarting from the last good node after a miss, which brings back false suggestions.
- Returning the stored list itself, which lets a caller change the index.
- Starting to code before the prefix or substring question is settled.

**How to say it in the interview:**

1. "Do the letters have to be at the start of the word? If so, I will use a trie."
2. "Each node has a map of children and a word-end mark. Building costs time in proportion to the total number of characters."
3. "A query walks the prefix, then searches the subtree with children in sorted order. That gives alphabetical output without sorting the words."
4. "I will test `ap` on the four words, then a missing prefix, the empty prefix and a prefix that is itself a word."
5. "For the best K by frequency, I would store the top K at each node during insertion. The query then costs only the prefix length plus K."

**Time plan:** The source lists 40 minutes and advises writing the trie class from memory in under 12 minutes. It treats the version with stored top-K lists as a stretch goal. Practice the subtree search first, then the stored lists.

**Related entries:** g025 covers trie basics as a follow-up to a tree question.
