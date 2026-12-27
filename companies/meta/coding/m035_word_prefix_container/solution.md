# m035: Solution

The source tags this problem with trie, strings, data structure and optimization. It lists Word Break, Design Add and Search Words Data Structure, and Palindrome Pairs as related problems. In the reported round, the AI assistant proposed a trie and a hash set, and the candidate built the trie first.

**Clarifying questions:**

- Must the stored word sit at the front of the query, or may it match anywhere inside? The rest of this page assumes the front.
- Does a word match itself? I assume yes.
- Do adds and queries mix, or do all adds come first? I assume that they mix.
- Will words ever be removed? I assume no, and one shortcut below depends on it.
- Which matters more in the benchmark, time or memory? What do its two tests look like?
- May I use the AI assistant for brainstorming now, or only for writing code? The candidate was unsure about this during the round. In a later reply, the candidate guessed that the tool is usually closed for a first debugging part and expected for brainstorming and coding. Rules may differ, so ask.

**Brute force:** Keep a list of words, and test `s.startswith(w)` for each word. A query costs time that grows with the number of stored words, up to the total stored length $A$. With 100,000 one-letter words and 100,000 one-letter queries that miss, this makes $10^{10}$ checks. The bottleneck is that each query looks at words that have nothing in common with $s$.

**Optimal approach:** Use a trie, which is a tree where each edge is one letter and each node stands for the string on its path from the root. Mark the node where a stored word ends.

The key insight is that all possible matches for $s$ lie on one path. A stored word is a prefix of $s$ exactly when its end node is on the path that spells $s$. The query therefore walks one path and ignores all other words. It stops in three cases:

1. The current node is marked, so the answer is `YES`.
2. The next letter has no edge, so the answer is `NO`.
3. The letters of $s$ run out. The answer is then `YES` only if the last node is marked.

One shortcut applies to `add`. When the walk passes a marked node, the new word can be dropped, because a stored word is already its prefix. Every query that the new word would match is matched already.

**Why it is optimal:** Take a container that holds only $w = s$. If a query answers `YES` without reading some letter of $s$, then changing that letter makes the right answer `NO`, and the method would not notice. The same argument applies to the letters of $w$ during `add`. So the worst case needs time proportional to the total length $T$ of all strings, and the trie meets this bound (in expected time, because each node uses a Python dict).

**Complexity:** Here $T$ is the total length of all strings, $A \le T$ is the total length of the added words, and $D$ is the number of different word lengths.

| Version | Add | Query | Memory |
|---|---|---|---|
| Baseline | $O(1)$ | $O(A)$ plus one step per stored word | references to all words |
| `WordContainer` (trie) | $O(\lvert w \rvert)$ expected | $O(\lvert s \rvert)$ expected | up to $A + 1$ nodes |
| `AlternativeWordContainer` (hash set) | $O(\lvert w \rvert)$ expected | $O(D + \lvert s \rvert \cdot \min(D, \lvert s \rvert))$ expected | one set entry per different word |

The hash set stores whole words and the set of their lengths. A query goes through all $D$ stored lengths, which gives the term $D$. It cuts $s$ at each length that fits and looks up the piece. The number of lengths stays small: $D$ different nonzero lengths need at least $1 + 2 + \dots + D = D(D+1)/2$ letters, so $D \le \sqrt{2A}$. With $A \le 200{,}000$, this gives $D \le 632$. All queries together therefore cost $O(T\sqrt{T})$ expected in the worst case, because every query in the command format has at least one letter.

**Variants:** The source has no variant of the problem. `AlternativeWordContainer` is the hash set above. A rolling hash can remove the repeated hashing of long prefixes. It then needs a check of the real letters on a hit, because two strings can share a hash.

**Follow-ups:**

1. **Making the given version faster:** Name the bottleneck first, which is the scan over unrelated words. Then offer the trie and the hash set, and compare them before you write code. I would build the trie first, because its query bound does not depend on the stored lengths.
2. **Using the provided benchmark:** Keep the same `add` and `query` methods, so the benchmark needs only a different factory. Check that the answers equal the baseline's answers before you read any timing. A fast wrong container is worthless.
3. **Writing the other solution:** The set needs only a few lines. Loop over the stored lengths instead of all lengths up to $\lvert s \rvert$. This is a large saving when the words have few lengths.

   | Workload | Version | Time | Peak memory |
   |---|---|---|---|
   | 10,000 adds and 10,000 queries, 10 random letters each | baseline | 2834.9 ms | 167 KiB |
   | | trie | 22.6 ms | 16,777 KiB |
   | | hash set | 6.6 ms | 641 KiB |
   | words of every length 1 to 364, then 364 queries that miss late | baseline | 3.4 ms | 7 KiB |
   | | trie | 8.1 ms | 101 KiB |
   | | hash set | 19.4 ms | 73 KiB |

   Neither version wins on every input. The hash set wins on short words, because hashing a slice runs in C and the trie takes one Python step per letter. The trie wins when there are many lengths. The baseline is fastest on the second workload, because 364 words are few and `startswith` is quick. The trie uses more memory here, because every node owns a dict.

   The candidate saw similar run times and higher memory for one version. The wording points to the second one, the hash set, but it is not explicit. My numbers show the opposite for memory. The language, the code and the workloads of that benchmark are unknown, so measure before you claim a winner.
5. **Removing a word:** Drop the `add` shortcut first. If `app` is stored and `apple` is skipped, then removing `app` would lose `apple`. The trie then stores every word in full, clears the mark on removal, and deletes nodes that no other word uses. The hash set needs a count of words per length, so that a length disappears with its last word.
6. **Matching anywhere inside $s$:** Starting a trie walk at each position of $s$ costs up to $\lvert s \rvert$ times the longest stored word. The Aho-Corasick method adds failure links to the trie and scans $s$ once. Its links must be rebuilt or updated after an add, so it fits best when adds come in batches.
7. **Reversed question:** Now `s` must be a prefix of a stored word. The trie answers `YES` when the walk over $s$ finishes without a missing edge. The `add` shortcut must go, because the longer words now matter. A hash set would need every prefix of every word, which costs much more memory.
8. **Many readers and rare adds:** Build a new version of the structure in the background, and then swap one reference to it. Readers keep using the old version until the swap, so they need no lock. Batch the adds, because each rebuild costs time that grows with the stored text.

**Pitfalls:**

- Returning `YES` because the walk over $s$ finished answers the reversed question. The last node must be marked.
- Checking the mark only at the end of the walk misses short words such as `app` for the query `apple`.
- A length test with `<` in place of `<=` misses a word that equals the query.
- Testing `w in s` matches in the middle of the query, as with `car` in `scar`.
- Trying every length up to $\lvert s \rvert$ in the hash set does needless work when only a few lengths are stored.
- A recursive walk fails on long words, because Python's default recursion limit is 1000. This code uses loops and flat lists.
- Tracing memory slows the code. Time and memory should come from separate runs.

**How to say it in the interview:**

1. "Let me confirm the rule. A stored word must be at the front of the query, and a word matches itself."
2. "The slow part is that every query scans every word, even words that share no letters with the query."
3. "I see two options. A trie reads the query once. A hash set checks one slice for each stored length, and there are at most about 632 lengths under these limits."
4. "I will build the trie first, because its query cost depends only on the query. I will keep the same interface and compare its answers with the slow version."
5. "Now I will add the hash set and run both benchmark tests. I expect the trie to use more memory in Python, because each node has its own dict."
6. "Here are the numbers. I would choose the hash set for short words with few lengths, and the trie when lengths vary a lot or the worst case matters."
