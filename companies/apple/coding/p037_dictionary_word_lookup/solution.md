# p037 solution: Dictionary word lookup that must scale

The Mar 2026 statement asks for a trie by name. The Jul 2026 report says that the interviewer wanted one, but there the candidate had to propose it. A trie is a tree in which each edge holds one character, and the path from the root to a node spells a prefix.

**Clarifying questions:**

- Which questions do we ask of the dictionary? I ask first, because exact lookup alone does not need a trie, and prefix questions or a grid search do.
- Which characters can appear? The source promises lowercase English letters, so an array of 26 slots for each node would work. I use a map, because it also accepts any other character.
- Can a word be empty, and can it be inserted twice? The source promises at least one character. I reject an empty word, and a second insert changes nothing.
- Do words only arrive, or are they also removed? The source has no removal, and I can add it as an extension.
- For the grid, are diagonal moves allowed, and can a cell be used twice? I assume four directions and one use per word.
- How large are the dictionary and the grid? The small sample input says nothing about the real size.

**Brute force:** Let $W$ be the number of words, $m$ the length of the text in one call, $L$ the length of the longest word, and $T$ the total number of characters in all words.

- **Problems 1 and 2:** Keep the words in a list. Scan the list and compare each word with the text. This takes $O(W \cdot m)$ time for each call in the worst case.
- **Problem 3:** For each word, start at every cell and follow the word one letter at a time. A path has at most 4 choices for its first move and 3 for each later one, because it cannot go straight back. With $R$ rows and $C$ columns, the time is $O(W \cdot R \cdot C \cdot 3^{L})$. Words such as `car`, `card` and `care` repeat the same first three steps.

This version is fine for the first tiny input. It repeats work, because it never uses the fact that many words begin in the same way.

**Optimal approach:** Store each shared beginning once.

For Problems 1 and 2, each node has a map from a character to a child, and a flag that says whether a word ends there.

1. `insert` follows the characters of the word, creates the missing nodes, and sets the flag on the last one.
2. `search` follows the characters and returns `False` at the first missing child. At the end it returns the flag of the last node.
3. `startsWith` follows the characters in the same way. At the end it needs only the node, because every node below the root lies on the path of some stored word. The code adds one check for an empty prefix on an empty tree.

In the source example, `search("do")` is `False` after only `dog` is stored, because the node for `do` exists without the flag. The call `insert("do")` creates no node. It only sets that flag, so the last `search("do")` is `True`.

For Problem 3, walk the grid and the trie together. The key insight is that one walk can test all the words at once. If the letters so far are not the start of any word, the trie has no child for the next cell, and we stop there. The steps are as follows.

1. Count the letters in the grid. Drop each word that needs more copies of a letter than the grid holds.
2. Put the other words in a trie.
3. From each cell, do a depth-first search. Mark the cell as used, and move to an unused neighbor only when the current trie node has a child for its letter.
4. When a node ends a word, record the word and clear the flag. The word is then reported only once.
5. When all neighbors are done, free the cell. If the trie node now has no children and no flag, delete it from its parent. Later searches then skip that finished branch.

The code keeps its own stack, so a path of 5,000 cells does not reach Python's default recursion limit of 1,000.

**Why it is optimal:** The claims differ between the lookups and the grid search.

1. **Exact lookup reads every character:** Take a dictionary that holds only the word $w$, and suppose that a correct program answers `True` for $w$ without reading one of its characters. Change that character. The program sees the same input and still answers `True`, but the new text is not in the dictionary. So a correct program must read all $m$ characters in this case. The trie does $O(m)$ expected work, which matches the bound up to a constant.
2. **Prefix lookup:** The same argument works, because the changed text is not a prefix of $w$ either.
3. **Grid search:** I do not claim that this search is optimal. It never extends a path that is not the start of a remaining word, and that is the real saving. The worst case still grows exponentially with the word length. There is a good reason to expect this for long words. The question "does a word of $k$ letters `a` fit in a grid of `a` and `b` cells?" includes the Hamiltonian path problem on grid graphs, which is NP-complete. In that case $k$ is the number of `a` cells. A method that is polynomial in the grid size and the word length would therefore show that P equals NP.

**Complexity:** Let $d$ be the number of nodes below the prefix, and $s$ the total length of the listed words.

| Function | Time | Extra space |
|---|---|---|
| `insert`, `search`, `startsWith` | $O(m)$ expected | at most $m$ new nodes for `insert`, $O(1)$ for the others |
| `add`, `contains`, `has_prefix` | $O(m)$ expected | at most $m$ new nodes for `add`, $O(1)$ for the others |
| `remove` | $O(m)$ expected | $O(m)$ for the path |
| `words_with_prefix` | $O(m + d \log d + s)$ expected, less when the limit stops it early | $O(d)$ plus the output |
| `matches` | $O(m)$ expected without a wildcard, up to $O(T)$ with many wildcards | $O(T)$ at most |
| `longest_word_starting` | $O(m)$ expected | $O(m)$ for the result |
| `find_words_in_grid` | $O(T + R \cdot C \cdot 3^{L})$ expected | $O(T + R \cdot C)$ |

The trie holds at most $T + 1$ nodes. The grid bound has no factor $W$ on the search, and that is the gain over the brute force. The letter filter stays inside $O(T)$ because it looks up only the letters of each word. The Python expression `Counter(word) - available` also reads every distinct letter of the grid for each word, so the code avoids it. With diagonal moves, the base 3 becomes 7. The time is expected because Python dictionaries use hashing.

**Variants:**

1. **Larger dictionary class:** `WordDictionary` uses the same nodes as `PrefixTree`. It also counts the words, so `add` can report whether a word is new.
2. **Remove a word:** `remove` clears the flag, and then it climbs back up. It deletes each node that has no children and ends no word, and it stops at the first node that is still needed. If we only cleared the flag, `has_prefix` would give `True` for words that are gone.
3. **Complete a prefix:** `words_with_prefix` walks to the prefix and then visits the nodes below it in sorted order. A node comes before its children, so `car` comes before `card`. The walk stops when it reaches the limit.
4. **Wildcard:** `matches` follows one child for a normal character and all children for a `.`. A pattern that starts with many dots visits a large part of the trie.
5. **Longest match:** `longest_word_starting` follows the text and remembers the last flag that it passed. Routers use the same idea to pick the longest matching address prefix.
6. **One word in the grid:** `word_in_grid` calls the same search with a list of one word. The trie is then a single chain, so the search is the usual one for a single word.
7. **Diagonal moves:** `find_words_in_grid` takes `diagonal=True`, which adds four steps to the list of moves. Nothing else changes.

**Follow-ups:**

1. **How would you optimize the first solution?** The first solution treats each word on its own. I store the words in a trie, so shared beginnings are stored and searched once. In the grid, one walk then covers all the words. After that I remove found words, prune empty branches and drop words whose letters are not in the grid. One more step helps when a last letter is rarer than a first letter. We can then search for the reversed word, because every trace works in both directions.
2. **When is a hash set better?** A hash set wins when we need only `search`. It also takes $O(m)$ expected time, it uses less memory in Python, and it makes one jump where a trie makes $m$. The trie wins for prefixes, sorted completion, wildcards and the grid. I would say this before I write the trie, because it shows that I choose the structure for the question.
3. **Which node layouts can you use?** An array of 26 slots finds a child with one index, and its $O(m)$ bound holds in the worst case. With 8-byte pointers it takes 208 bytes for each node, even when 25 slots are empty. A hash map stores only the children that exist, and its bound is an expected one. A short sorted list of pairs stays small when most nodes have one or two children, and each step then searches the list. I would use the array for dense lowercase data and the map for anything else.
4. **How do you save memory?** A chain of nodes with one child each can become a single edge that holds a string. This is a radix tree. Words also share endings, and merging equal subtrees gives a minimal automaton, which suits a dictionary that rarely changes. For a fixed dictionary, a sorted array with binary search is simpler. It answers prefix questions in $O(m \log W)$ time and needs no nodes.
5. **What if it does not fit on one machine?** I split the sorted words into ranges and balance the ranges by size, because first letters are very uneven. A small table maps each range to a machine, so a prefix query goes to one range or to a few neighbors. For exact lookup only, a hash of the word spreads the load better. A Bloom filter in front can answer "not present" for most absent words without a remote call.
6. **How do you handle readers and updates?** I treat the dictionary as read-only. A writer builds a new version, or copies only the nodes on the changed path, and then swaps the root reference. Each reader takes the root once at the start, so it sees one full version. This suits many reads and few writes. With many writes, I would use a lock for each part of the dictionary.
7. **How do you use more cores on a large grid?** Each start cell is an independent search, so workers can take different start cells. Each worker needs its own used marks, and it must not prune a shared trie. If the grid itself is split, each tile needs a border of $L - 1$ extra cells on every side. A trace that starts inside the tile then stays inside the tile and its border.
8. **How do you allow one typing mistake?** I walk the trie and carry one row of the edit distance table for each node. When the smallest value in the row is above 1, I leave that branch. Words with a shared beginning then share the rows.

**Pitfalls:**

- A prefix is not a word. `search` must check the flag, or `do` looks like a word when only `dog` is stored. The source example tests exactly this.
- `insert` must set the flag even when it creates no node. Otherwise `insert("do")` after `insert("dog")` has no effect.
- The bounds check needs `0 <= r`. In Python, index `-1` reads the last row and joins two opposite edges.
- The used mark must be cleared on the way back, or later paths lose cells that are free.
- The search must continue after it finds a word, because `card` may follow `car`.
- A node may be pruned only when it has no children and no flag. The check runs after the search leaves the node.
- Passing one string where a list of words is expected gives one-letter words. The code raises `ValueError`.
- Recursion fails on very long words with the default limit.

**How to say it in the interview:**

For Problem 1, the class is given, so the talk is short.

1. "Each node holds a map from a letter to a child, and a flag that says a word ends here."
2. "All three methods walk the same path. `insert` creates missing nodes and sets the flag. `search` checks the flag at the end, and `startsWith` only checks that the path exists."
3. "I will trace your example. After `dog`, the path for `do` exists without a flag, so `search` is false and `startsWith` is true."
4. "Each call costs the length of the text and does not depend on the number of words."

For the data team form, the structure is yours to choose.

1. "Before I choose a structure, do we need only exact lookup, or also prefixes and a search in a grid? For exact lookup alone, I would use a hash set."
2. "I will start with a short version that checks each word on its own, and I will run it on your small input."
3. "It repeats the same first letters for many words. A trie stores each shared beginning once."
4. "In the grid, I walk the cells and the trie together. When the trie has no child for the next letter, I stop. One walk covers all the words."
5. "I mark a cell on the way in and free it on the way out. I record each word once and prune finished branches."
6. "I will test a prefix that is not a word, a word that needs the same cell twice, and the grid edges. For more scale, I would compress the trie, or split the dictionary by sorted ranges."

Time was short in the data team round. If only ten minutes remain, name the trie early, write `insert` and the walk first, and explain the grid search in words.
