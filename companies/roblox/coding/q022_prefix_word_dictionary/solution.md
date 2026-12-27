# q022 solution: Word dictionary with insert, search and prefix search

The source asks for a prefix tree, also called a trie, and it names problem 208 on LeetCode. A trie is a tree in which each edge holds one character, and the path from the root to a node spells a prefix. This answer reuses the dictionary part of the Apple bank entry p037 and adapts it to this report.

**Clarifying questions:**

- Do we need prefix questions, or only exact lookup? I ask first, because exact lookup alone needs only a hash set.
- Which characters can appear? I assume any Unicode text, so each node uses a map and not an array of 26 slots.
- Does case matter, and can a word or a prefix be empty? I say that case matters, I reject the empty word, and I treat the empty prefix as the start of every word.
- What happens when a word is inserted twice? I assume that the second call changes nothing.
- Will words ever be removed? It affects the design, because a removal must also clean up the prefixes that are no longer used.

**Brute force:** Let $W$ be the number of words, $m$ the length of the word or prefix in the call, and $T$ the total number of characters in all words. Keep the words in a Python set. Then `insert` and `search` take $O(m)$ expected time, but `starts_with` must check every word, which takes $O(W \cdot m)$ time in the worst case. We could also put every prefix of every word in a second set. Lookups then take $O(m)$ expected time, but one word of length $m$ stores prefixes with a total length of $m(m+1)/2$, so long words use far too much memory.

**Optimal approach:** Store each shared beginning once.

Each node has a map from a character to a child, and a flag that says whether a word ends there.

1. To insert a word, follow its characters from the root and create the missing nodes. Set the flag on the last node.
2. To search for a word, follow its characters and stop at the first missing child. If the walk reaches the end, the answer is the flag.
3. To test a prefix, do the same walk. The answer is `True` when the walk reaches the end, because every node below the root lies on the path of some stored word.

The key insight is that the two lookups are the same walk, and only the last check differs. The flag separates "a word ends here" from "a word passes through here". One private helper, `_walk`, serves both. The empty prefix needs care, because the root exists even when no word does, so the code also checks that the dictionary holds a word.

**Why it is optimal:** Any correct deterministic lookup must read all $m$ characters of the query in some cases. Take a dictionary that holds only the word $w$, and suppose that the program answers `True` for the query $w$ without reading one of its characters. Change that character. The program sees the same input and still answers `True`, but the new text is neither a stored word nor a prefix of one. An insert must read all of its characters for the same reason. If it skipped one, two different words would leave the same dictionary behind, and a later search would be wrong for one of them. The trie does $O(m)$ expected work per call, which matches this bound up to a constant.

**Complexity:** Let $d$ be the number of nodes at and below the prefix, and $s$ the total length of the listed words.

| Method | Time | Extra space |
|---|---|---|
| `insert` | $O(m)$ expected | $O(m)$, at most $m$ new nodes |
| `search`, `starts_with` | $O(m)$ expected | $O(1)$ |
| `remove` | $O(m)$ expected | $O(m)$ for the path |
| `words_with_prefix` | $O(m + d \log d + s)$ expected, less when the limit stops it early | $O(d)$ plus the output |
| `matches` | $O(m)$ expected without a wildcard, up to $O(T + m)$ with many | $O(T)$ at most |
| `longest_word_starting` | $O(m)$ expected | $O(m)$ for the result |
| `CountedWords`, all methods | $O(m)$ expected | $O(m)$ new nodes at most for `insert`, $O(1)$ for the others |

The trie holds at most $T + 1$ nodes. The times are expected because Python dictionaries use hashing.

**Variants:**

1. **Remove a word:** `remove` clears the flag, and then it climbs back up. It deletes each node that has no children and ends no word, and it stops at the first node that is still needed. If we only cleared the flag, `starts_with` would give `True` for words that are gone.
2. **Complete a prefix:** `words_with_prefix` walks to the prefix and then visits the nodes below it in sorted order. A node comes before its children, so `car` comes before `card`. The walk stops when it reaches the limit.
3. **Wildcard:** `matches` follows one child for a normal character and all children for a `.`. A pattern that starts with many dots can visit a large part of the trie.
4. **Longest match:** `longest_word_starting` follows the text and remembers the last flag that it passed. Routers use the same idea to pick the longest matching address prefix.
5. **Repeated words:** `CountedWords` replaces the flag with two counters. One counts the copies that end at the node, and the other counts the copies that pass through it. `count_prefix` then reads one number. `erase` first checks that a copy exists, because a failed call must not change any counter. When a passing count reaches zero, the whole branch below it is unused, so one deletion removes it.

**Follow-ups:**

1. **When is a hash set better?** A hash set wins when we need only exact lookup. It also takes $O(m)$ expected time, and it uses less memory in Python because it has no node objects. The trie wins for prefixes, sorted completion and wildcards. I would say this before I write the trie, because it shows that I choose the structure for the question.
2. **What if the words use only a to z?** Each node can hold an array of 26 child slots, indexed by the letter. This removes the hashing, so the time is $O(m)$ in the worst case, and it is fast in C++. The cost is 26 slots per node even when most are empty. The code must also reject other characters, because in Python a wrong character can give a negative index that silently reads another slot. In Python I keep the dictionary.
3. **How do you save memory?** A chain of nodes with one child each can become a single edge that holds a string. This is a radix tree. Words also share endings, and merging equal subtrees gives a minimal automaton, which suits a dictionary that rarely changes. For a fixed dictionary, a sorted array with binary search is simpler. It answers prefix questions in $O(m \log W)$ time and needs no nodes.
4. **How do you handle readers and updates?** I treat the published trie as read-only. A writer copies only the nodes on the changed path and then swaps the root reference. Each reader takes the root once at the start, so it sees one full version. Two writers still need a lock or a compare-and-swap on the root, or one update can be lost. This suits many reads and few writes.
5. **What if it does not fit on one machine?** I split the sorted words into ranges and balance the ranges by size, because first letters are very uneven. A small table maps each range to a machine, so a longer prefix usually goes to one range or to a few neighbors. For exact lookup only, a hash of the word spreads the load better. A Bloom filter in front can answer "not present" for most absent words without a remote call.
6. **How do you return the ten most popular words for a prefix?** I store the best ten words at each node, so a query walks the prefix and reads the list. When a word gains popularity, I update the lists along its path. If popularity can also fall, a word outside the stored ten may need to enter a list, so I rebuild the lists in batches or keep a full ordered set per node. This trades memory and slower writes for fast reads.
7. **How do you allow one typing mistake?** I walk the trie and carry one row of the edit distance table for each node. When the smallest value in the row is above 1, I leave that branch. Words with a shared beginning then share the rows.

**Pitfalls:**

- A prefix is not a word. `search` must check the flag, or `rob` looks like a word when only `robux` is stored.
- Inserting `rob` after `robux` creates no node. The code must still set the flag.
- A lookup must not create nodes. Using `defaultdict` or `setdefault` in the walk makes a failed search add false prefixes.
- The children map must be new for each node. A shared default value would join all the nodes.
- The empty prefix on an empty dictionary is easy to get wrong, because the walk succeeds at the root.
- Passing one string where a collection of words is expected gives one-letter words. The code raises `ValueError`.
- A recursive version fails on very long words with Python's default recursion limit of 1000, so the code uses loops.

**How to say it in the interview:**

1. "Do we need prefix questions, or only exact lookup? For exact lookup alone, I would use a hash set."
2. "With a set, a prefix question has to scan every word. A trie stores each shared beginning once, so a call costs the length of its text and does not depend on the number of words."
3. "Each node has a map of children and a flag that marks the end of a word. I use a map so that any character works."
4. "Search and prefix search share one walk. Search also checks the flag, and prefix search needs only the node."
5. "I will test a prefix that is not a word, then insert that prefix as a word, then an empty dictionary and a repeated insert."
6. "Every call is linear in its text. If you want more, I can add removal with cleanup, wildcards, or counts for repeated words."
