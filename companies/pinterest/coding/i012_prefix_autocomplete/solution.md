# i012 solution: Prefix search and autocomplete

The source asks for a trie, which is also called a prefix tree. All four classes here use one, and they differ only in what each node stores.

I use $n$ for the number of words, $S$ for their total length, $P$ for the length of a prefix, $M$ for the number of matches and $k$ for the limit, which is 3 in the ranked form.

**Clarifying questions:**

- Should `suggest` return all matches or only the best few, and in what order? The source leaves this open. I assume all matches in alphabetical order, and I offer the ranked top $k$ as the follow-up.
- Is the dictionary fixed, or do words arrive between queries? This decides whether a sorted array is enough.
- Do case, spaces and non-English letters matter? I compare characters exactly and use a hash map for the children, so any alphabet works.
- For the index form, what is the answer when no word matches? I return `-1`.
- For the ranked form, which character ends a sentence, and can the input repeat a sentence? I use `#`, and I add the times of repeated sentences.

**Brute force:** Check every word with `startswith`, keep the matches and sort them. One query costs $O(nP)$ character steps for the scan, plus the sort of the $M$ matches. It uses no index, so it is a fair answer for a single query. It repeats the full scan for every typed character.

**Optimal approach:** Put the words into a trie. Each node stands for one prefix, and its children are keyed by the next character. A node where a word ends stores that word.

The key insight is that all words with the same prefix sit below one node. The query walks $P$ steps to that node and never looks at any other word. After that, it only has to collect what lies below.

To collect in alphabetical order, visit the node first and then its children from the smallest character to the largest. A word is reported before its extensions, which matches normal string order. The code uses its own stack, so a word of 5000 characters does not hit Python's recursion limit of 1000.

The ranked form goes one step further. Each node stores its best $k$ words, so a query walks to the node and copies a short list. The work moves from the query to the insert.

**Why it is optimal:** Consider the ranked query, which costs $O(P + k)$. Suppose that some words begin with the prefix. A method that skips one of the $P$ characters cannot notice when that character changes to one that no word contains, although the answer then becomes empty. So a correct method must read all $P$ characters. It must also write up to $k$ results. The query therefore needs $\Omega(P + k)$ steps in the worst case, and the stored lists reach that bound.

The plain `suggest` does not reach its bound of $\Omega(P + M)$. It visits every node below the prefix, and a few long words can create many nodes. A compressed trie, which merges chains of single children, fixes this. Each of its nodes below the prefix either ends a word or has at least two children, so $M$ matches need at most $2M$ nodes. I would mention this and write the simple version first.

**Complexity:** The child lookups use hash maps, so these are expected times. $T$ is the number of trie nodes below the prefix, and $\sigma$ is the largest number of children of one node.

| Operation | Time | Extra space |
|---|---|---|
| Build `WordSuggester` | $O(S)$ | $O(S)$ |
| `search`, `starts_with` | $O(P)$ | $O(1)$ |
| `WordSuggester.suggest` | $O(P + T \log \sigma)$ | $O(T + M)$ |
| Scan for $q$ prefixes in variant 1 | $O(q \, n P)$ | $O(q)$ for the answer |
| Build `FirstIndexLookup` | $O(S)$ | $O(S)$ |
| `first_index` | $O(P)$ | $O(1)$ |
| `TopSuggester.insert` for a word of length $L$ | $O(L \, k \log k)$ comparisons | $O(Lk)$ |
| `TopSuggester.suggest` | $O(P + k)$ | $O(k)$ |
| `AutocompleteSystem.input`, normal character | $O(k)$ | $O(k)$ |
| `AutocompleteSystem.input`, terminator | same as one insert | $O(Lk)$ |

A comparison between two words with equal frequency can read several characters. The table counts it as one step because $k$ is small.

**Variants:**

1. **First index with a prefix:** For a few queries, scan the list and stop at the first match. This is `first_indices_with_prefix`, and it needs no extra structure. In the source example, `a` fails for `ap` and `apple` matches, so the answer is 1. The answer depends on list order, so sorting the words without keeping their positions gives wrong results.
2. **Suggestions ranked by frequency:** `AutocompleteSystem` keeps a pointer to the current node, so each new character moves one step down and copies a list. The rank key is `(-frequency, sentence)`. When a character has no child, the pointer becomes `None` and stays there until the terminator. The typed text is still collected, because the full sentence must be saved. At the terminator, the sentence gets one more use, its path is updated and the pointer returns to the root.
3. **Pin log moderation:** Question i026 covers this form. It uses a hash set for users and a multi-pattern text matcher for phrases.

**Follow-ups:**

1. **Large dictionary:** `TopSuggester` stores the best $k$ words at every node. After an insert, only the nodes on that word's path can change. At each one, the new list comes from the old list plus this one word. This is safe because frequencies only grow. A word outside the list was beaten by $k$ words, those words did not get worse, and so it can enter only when its own frequency grows. The cost is up to $k$ references per node.
2. **Many prefix queries for variant 1:** `FirstIndexLookup` stores one index per node. The words are inserted in list order, so the word that creates a node is the first one with that prefix. No later word can improve it. A query costs $O(P)$. Another choice is a sorted array of (word, index) pairs. Binary search finds the block for the prefix, and a range-minimum table gives the smallest index inside it. That needs far fewer objects than a trie.
3. **Falling frequencies:** The argument in follow-up 1 breaks, because a word outside the list can become the best one when a listed word drops. If the changed word is still listed, the node needs the next best word from below. One repair is to rebuild the lists from the bottom of the path upward. Each node merges its own word with the lists of its children, and that gives a correct top $k$. It costs about $O(\sigma k)$ candidates per node on the path. When exact freshness is not needed, I would rebuild all lists on a schedule and filter deleted words at query time.
4. **Memory:** First, merge chains of single children, which leaves $O(n)$ nodes. Second, store word ids in the lists and keep the text once. Third, store lists only at short prefixes, because deep nodes have few words below them and a direct collection is cheap there. A fixed dictionary can also live in one sorted array, where all words with the same prefix are neighbors. Past one machine, split the data by prefix and copy the busy shards.
5. **Testing:** Shuffle the pairs together many times, replay the same typed characters and require identical answers. The data must contain ties and a repeated sentence, or a bug in the tie rule stays hidden. A second test compares every answer with a simple filter and sort over a dictionary of totals. A third test commits a sentence and checks that its rank changes. `test_solution.py` holds all three.

**Pitfalls:**

- Declaring `children` as a class variable makes every node share one dictionary. It must be created in `__init__`. The source names this as a common bug.
- Reporting any reached node as a word is wrong. The text `pinb` is a prefix of `pinboard`, but it is not a word. `search` needs the end mark.
- Appending a word that is already in the stored list shows it twice after a commit.
- Sorting by `(frequency, sentence)` in reverse order also reverses the alphabetical tie rule. The key must negate only the frequency.
- Returning the stored list lets a caller damage the index. The code returns copies.
- Continuing from the last good node after a miss brings back false matches.
- Forgetting to reset the pointer at the terminator makes the next sentence start in the middle of the trie.
- Shuffling `sentences` and `times` separately breaks the pairs. A test must shuffle the pairs.

**Practice plan:** The time budgets come from the source.

- Write a trie with insert, starts-with and search from an empty file in 8 minutes.
- Then add the stored top $k$ lists, so that each insert repairs the lists on its path.
- Write the ranked top-3 form, and run the shuffle test and the commit test from follow-up 5.
- Allow 30 minutes for one base form and 20 minutes for its follow-up.
- Build the Aho-Corasick failure links once for the moderation form in i026.

**How to say it in the interview:**

1. "I will confirm the output first: all matches or the top few, the order, and what to return when nothing matches."
2. "The direct way scans every word for each query. That is fine for one query, but autocomplete repeats it for every character."
3. "All words with one prefix sit under one trie node, so I walk $P$ characters and collect below. I will write insert, search and starts-with first, because suggest reuses them."
4. "For a large dictionary, I will store the best $k$ words at each node. An insert repairs only its own path, and that is correct because frequencies only grow."
5. "A query then costs $P + k$. The price is more memory and slower inserts."
6. "I will test a prefix with no match, a word that equals the prefix, a tie in frequency, shuffled input and a commit that changes the ranking."
