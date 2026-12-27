# p037 solution: Dictionary word lookup that must scale

The report says that the interviewer wanted a trie. A trie is a tree in which each edge holds one character, and the path from the root to a node spells a prefix.

**Clarifying questions:**

- Which questions do we ask of the dictionary? I ask first, because exact lookup alone does not need a trie, and prefix questions or a grid search do.
- Which characters can appear? I assume any Unicode text, so each node uses a map and not an array of 26 slots.
- Does case matter, and can a word be empty? I say that case matters, and I reject the empty word.
- Do words arrive once or all the time? I support both adding and removing.
- For the grid, are diagonal moves allowed, and can a cell be used twice? I assume four directions and one use per word.
- How large are the dictionary and the grid? The small sample input says nothing about the real size.

**Brute force:** Let $W$ be the number of words, $m$ the length of the query, $L$ the length of the longest word, and $T$ the total number of characters in all words.

- **Lookup:** Scan the list and compare each word with the query. This takes $O(W \cdot m)$ time for each call in the worst case.
- **Grid:** For each word, start at every cell and follow the word one letter at a time. A path has at most 4 choices for its first move and 3 for each later one, because it cannot go straight back. With $R$ rows and $C$ columns, the time is $O(W \cdot R \cdot C \cdot 3^{L})$. Words such as `car`, `card` and `care` repeat the same first three steps.

This version is fine for the first tiny input. It repeats work in both parts, because it never uses the fact that many words begin in the same way.

**Optimal approach:** Store each shared beginning once.

For Part 1, each node has a map from a character to a child, and a flag that says whether a word ends there. To add a word, follow its characters, create the missing nodes, and set the flag on the last one. To look up a word, follow its characters and stop at the first missing child. An exact match also needs the flag. A prefix match needs only the node, because every node lies on the path of some stored word.

For Part 2, walk the grid and the trie together. The key insight is that one walk can test all the words at once. If the letters so far are not the start of any word, the trie has no child for the next cell, and we stop there. The steps are as follows.

1. Count the letters in the grid. Drop each word that needs more copies of a letter than the grid holds.
2. Put the other words in a trie.
3. From each cell, do a depth-first search. Mark the cell as used, and move to an unused neighbor only when the current trie node has a child for its letter.
4. When a node ends a word, record the word and clear the flag. The word is then reported only once.
5. When all neighbors are done, free the cell. If the trie node now has no children and no flag, delete it from its parent. Later searches then skip that finished branch.

The code keeps its own stack, so a path of 5,000 cells does not reach Python's default recursion limit of 1,000.

**Why it is optimal:** The claims differ for the two parts.

1. **Exact lookup reads every character:** Take a dictionary that holds only the word $w$, and suppose that a correct program answers `True` for $w$ without reading one of its characters. Change that character. The program sees the same input and still answers `True`, but the new text is not in the dictionary. So a correct program must read all $m$ characters in this case. The trie does $O(m)$ expected work, which matches the bound up to a constant.
2. **Prefix lookup:** The same argument works, because the changed text is not a prefix of $w$ either.
3. **Grid search:** I do not claim that this search is optimal. It never extends a path that is not the start of a remaining word, and that is the real saving. The worst case still grows exponentially with the word length. There is a good reason to expect this for long words. The question "does a word of $k$ letters `a` fit in a grid of `a` and `b` cells?" includes the Hamiltonian path problem on grid graphs, which is NP-complete. A method that is polynomial in the word length would therefore show that P equals NP.

**Complexity:** Let $d$ be the number of nodes below the prefix, and $s$ the total length of the listed words.

| Function | Time | Extra space |
|---|---|---|
| `add`, `contains`, `has_prefix` | $O(m)$ expected | $O(m)$ new nodes at most for `add`, $O(1)$ for the others |
| `remove` | $O(m)$ expected | $O(m)$ for the path |
| `words_with_prefix` | $O(m + d \log d + s)$ expected, less when the limit stops it early | $O(d)$ plus the output |
| `matches` | $O(m)$ expected without a wildcard, up to $O(T)$ with many wildcards | $O(T)$ at most |
| `longest_word_starting` | $O(m)$ expected | $O(m)$ for the result |
| `find_words_in_grid` | $O(T + R \cdot C \cdot 3^{L})$ expected | $O(T + R \cdot C)$ |

The trie holds at most $T + 1$ nodes. The grid bound has no factor $W$ on the search, and that is the gain over the brute force. With diagonal moves, the base 3 becomes 7. The time is expected because Python dictionaries use hashing.

**Variants:**

1. **One word in the grid:** `word_in_grid` calls the same search with a list of one word. The trie is then a single chain, so the search is the usual one for a single word.
2. **Diagonal moves:** `find_words_in_grid` takes `diagonal=True`, which adds four steps to the list of moves. Nothing else changes.
3. **Remove a word:** `remove` clears the flag, and then it climbs back up. It deletes each node that has no children and ends no word, and it stops at the first node that is still needed. If we only cleared the flag, `has_prefix` would give `True` for words that are gone.
4. **Complete a prefix:** `words_with_prefix` walks to the prefix and then visits the nodes below it in sorted order. A node comes before its children, so `car` comes before `card`. The walk stops when it reaches the limit.
5. **Wildcard:** `matches` follows one child for a normal character and all children for a `.`. A pattern that starts with many dots visits a large part of the trie.
6. **Longest match:** `longest_word_starting` follows the text and remembers the last flag that it passed. Routers use the same idea to pick the longest matching address prefix.

**Follow-ups:**

1. **How would you optimize the first solution?** The first solution treats each word on its own. I store the words in a trie, so shared beginnings are stored and searched once. In the grid, one walk then covers all the words. After that I remove found words, prune empty branches and drop words whose letters are not in the grid. One more step helps when a last letter is rarer than a first letter. We can then search for the reversed word, because every trace works in both directions.
2. **When is a hash set better?** A hash set wins when we need only exact lookup. It also takes $O(m)$ expected time, it uses less memory in Python, and it makes one jump where a trie makes $m$. The trie wins for prefixes, sorted completion, wildcards and the grid. I would say this before I write the trie, because it shows that I choose the structure for the question.
3. **How do you save memory?** A chain of nodes with one child each can become a single edge that holds a string. This is a radix tree. Words also share endings, and merging equal subtrees gives a minimal automaton, which suits a dictionary that rarely changes. For a fixed dictionary, a sorted array with binary search is simpler. It answers prefix questions in $O(m \log W)$ time and needs no nodes.
4. **What if it does not fit on one machine?** I split the sorted words into ranges and balance the ranges by size, because first letters are very uneven. A small table maps each range to a machine, so a prefix query goes to one range or to a few neighbors. For exact lookup only, a hash of the word spreads the load better. A Bloom filter in front can answer "not present" for most absent words without a remote call.
5. **How do you handle readers and updates?** I treat the dictionary as read-only. A writer builds a new version, or copies only the nodes on the changed path, and then swaps the root reference. Each reader takes the root once at the start, so it sees one full version. This suits many reads and few writes. With many writes, I would use a lock for each part of the dictionary.
6. **How do you use more cores on a large grid?** Each start cell is an independent search, so workers can take different start cells. Each worker needs its own used marks, and it must not prune a shared trie. If the grid itself is split, each tile needs a border of $L - 1$ extra cells on every side. A trace that starts inside the tile then stays inside the tile and its border.
7. **How do you allow one typing mistake?** I walk the trie and carry one row of the edit distance table for each node. When the smallest value in the row is above 1, I leave that branch. Words with a shared beginning then share the rows.

**Pitfalls:**

- A prefix is not a word. Exact lookup must check the flag, or `ca` looks like a word when only `car` is stored.
- The bounds check needs `0 <= r`. In Python, index `-1` reads the last row and joins two opposite edges.
- The used mark must be cleared on the way back, or later paths lose cells that are free.
- The search must continue after it finds a word, because `card` may follow `car`.
- A node may be pruned only when it has no children and no flag. The check runs after the search leaves the node.
- Passing one string where a list of words is expected gives one-letter words. The code raises `ValueError`.
- Recursion fails on very long words with the default limit.

**How to say it in the interview:**

1. "Before I choose a structure, do we need only exact lookup, or also prefixes and a search in a grid? For exact lookup alone, I would use a hash set."
2. "I will start with a short version that checks each word on its own, and I will run it on your small input."
3. "It repeats the same first letters for many words. A trie stores each shared beginning once, so a lookup costs the length of the text and does not depend on the number of words."
4. "In the grid, I walk the cells and the trie together. When the trie has no child for the next letter, I stop. One walk covers all the words."
5. "I mark a cell on the way in and free it on the way out. I record each word once and prune finished branches."
6. "I will test a prefix that is not a word, a word that needs the same cell twice, and the grid edges. For more scale, I would compress the trie, or split the dictionary by sorted ranges."

Time is short in this round. If only ten minutes remain, name the trie early, write `add` and the walk first, and explain the grid search in words.
