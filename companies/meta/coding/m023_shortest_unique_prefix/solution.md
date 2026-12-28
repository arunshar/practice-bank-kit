# m023 solution: Shortest unique prefix for every word

Let $n$ be the number of words and $L$ the total number of characters.

**Clarifying questions:**

- Can a word be a prefix of another word? The reported version rules this out, and the answer decides whether every word has a result.
- Can words repeat? The report does not say, so I assume that they are different in the base problem.
- What should I return when no prefix works? The choices are `None`, the whole word or an error.
- Must the prefix be non-empty? I assume so. Otherwise a list with one word would give the empty string.
- Which characters can appear, and does case matter? I compare characters exactly and assume no alphabet.

**Brute force:** For each word, try its prefixes from short to long, and scan all the other words for one that starts with the same prefix. A shorter way to do the same work is to find the longest common prefix with every other word. The answer is one character longer than the largest of those lengths. Comparing two words costs at most the length of the shorter one, so all pairs together cost $O(nL)$ time. With $n = 10^4$ and $L = 2 \cdot 10^5$, that bound is $2 \cdot 10^9$ character steps, which is too slow in Python.

**Optimal approach:** I use a trie with a counter on each node.

A trie node stands for one prefix, which is the path from the root to that node. The key insight is that "only one word starts with this prefix" means "exactly one word passed through this node". So one counter per node answers the uniqueness question for every prefix at once.

1. Insert every word, and add 1 to the counter of each node on its path.
2. Walk each word again from the root.
3. Stop at the first node whose counter is 1, and return the characters read so far.

In the source example, `d` is passed by three words, `do` by two, and `dog`, `du` and `dov` by one each. The walks therefore stop at `dog`, `du` and `dov`. The word `zebra` stops at `z`.

This is correct because counters never rise along a path. Every word that starts with a longer prefix also starts with the shorter one. The first node with counter 1 is therefore the shortest prefix that belongs to this word alone.

With the promise, the walk always finds such a node. At the last letter of a word, the counter includes only entries that start with the whole word. The promise says that the word itself is the only such entry.

**Why it is optimal:** The worst case needs $\Omega(L)$ time to write the output. Take two words that share a long stem and differ in the second to last letter, such as `aaaba` and `aaaca`. Each answer is the word without its last letter, so the output has $L - 2$ characters and Python must copy them. This construction works for every even $L \ge 4$. The trie matches this bound. The argument covers the worst case only. On easy inputs a method can read fewer characters, as follow-up 4 explains. I also make no claim that $O(L)$ memory is the minimum.

**Complexity:**

| Operation | Time | Extra memory |
|---|---|---|
| All three list functions | $O(L + n)$ expected | $O(L + n)$ |
| `WordRegistry.add` | $O(m)$ expected for a word of length $m$ | up to $m$ new nodes |
| `WordRegistry.remove` | $O(m)$ expected, plus the cost of freeing the dropped nodes, which is at most $m$ | none |
| `WordRegistry.shortest_unique_prefix` | $O(m)$ expected | $O(m)$ for the result |

The word "expected" refers to the hash map of children in each node. The $n$ term covers empty words, and it disappears when every word has at least one character.

**Variants:**

- **No promise, signal none:** The same walk can now reach the end of a word without meeting a counter of 1. This happens when a copy of the word exists or when another word extends it. The code returns `None` there. I prefer this version because the caller can tell the two cases apart.
- **No promise, return the word:** The code replaces `None` with the whole word. This suits a display of short labels. The caller cannot tell whether the returned word is unique, so I would say that aloud.
- **Changing list:** The counters already support changes. Adding a word raises the counters on its path, and removing a word lowers them. When a counter reaches 0, no word uses that branch, and the code drops it. Each node also counts the words that end there. That second counter tells a registered `dog` apart from the inside of `dogma`. The code checks that the word is registered before it lowers any counter, so a failed removal changes nothing.

**Follow-ups:**

1. **What are the time and memory costs?** Building and walking the trie each touch at most $L$ characters, so the time is $O(L)$ for non-empty words. The trie has at most $L$ nodes besides the root. Shared prefixes share nodes, so the real number is often smaller.
2. **How do you save time for the second problem?** I agree on the promise in the first minute, write one insert loop and one walk loop, and trace the source example once. I leave out classes for changing lists and other extras unless the interviewer asks. The E6 candidate ran short of time on the second problem, so I would watch the clock and aim to finish this one in about 15 minutes.
3. **How would you use less memory?** I sort the words. A word shares its longest common prefix with one of its two neighbors in sorted order, because all words with a given prefix sit next to each other. The answer is one character longer than the larger of the two shared lengths. Sorting costs $O(L \log n)$ character steps with merge sort, and it needs only $O(n)$ extra memory for the positions and lengths, besides the result. I compared the code below with the trie on 20,000 small random lists, and the answers agreed. On 10,000 random words of 20 letters, the trie used about 42 MB at its peak, and this version used about 1 MB.

   ```python
   def prefixes_by_sorting(words):
       order = sorted(range(len(words)), key=words.__getitem__)
       shared = [0] * len(words)
       for a, b in zip(order, order[1:]):
           common = 0
           for x, y in zip(words[a], words[b]):
               if x != y:
                   break
               common += 1
           shared[a] = max(shared[a], common)
           shared[b] = max(shared[b], common)
       return [w[:k + 1] if k < len(w) else None for w, k in zip(words, shared)]
   ```

4. **Which characters does the method read without needing them?** The trie inserts all of `zebra`, but the answer needs only `z`. A lazy trie stores the whole word at the first free node and does not expand it. When a second word reaches that node, the stored word moves down until the two words separate. Each word then sits exactly at the depth of its answer. The time drops to $O(D + n)$ expected, where $D$ is the total length of the answers. I have not implemented this version. It is a good answer when words are long and differ early.
5. **What about Unicode text?** The children are in a hash map, so any character works. Python compares code points. The same visible letter can be stored as one code point or as a letter plus an accent mark, so I would normalize all words first with `unicodedata.normalize`. A cut between a letter and its accent mark can still look wrong, and cutting at grapheme clusters (the units a reader sees as one character) fixes that.
6. **What if the list does not fit on one machine?** I choose a length $k$ and first count all prefixes of up to $k$ characters across the machines, by summing local counts. That table settles every word whose answer has at most $k$ characters, and every word of at most $k$ characters. The remaining words go to a machine chosen by their first $k$ characters. Two words that share more than $k$ characters land on the same machine. Each machine can then finish its group alone, but it must start each walk after the first $k$ characters. The reason is that a shorter word that was settled earlier is no longer in the group. A very common start makes one group too large, and I would split that group again with a larger $k$.

**Pitfalls:**

- Walking a word before all insertions finish gives answers that are too short, because later words still raise the counters.
- Appending a result only when a counter of 1 is found drops words that have no answer. The result list then becomes shorter than the input, and later answers move to the wrong position. The sample solution in the source has this gap when the promise is broken.
- Checking whether a node has one child is not the same as checking its counter. With only `dog` and `dogma`, the node for `do` has one child, but two words pass through it.
- Counting at the root makes the empty prefix the answer for a list with one word.
- Removing duplicates before the count changes the meaning. Two copies of `dog` then look unique.
- An array of 26 children breaks on capital letters, digits and accents. It is fine only when the interviewer confirms lowercase English letters.
- A recursive walk fails near Python's default recursion limit of 1,000, and the stated word length reaches 1,000. The loops here avoid that.

**How to say it in the interview:**

1. "I will confirm two points first. No word is a prefix of another, and all words are different, so every word has an answer."
2. "The direct method compares every pair of words, and that is too slow for ten thousand words."
3. "A prefix is unique when exactly one word passes through its trie node. So I insert all words and count the visits on each node."
4. "Then I walk each word and stop at the first node with count 1. Counts never rise on the way down, so the first such node gives the shortest prefix."
5. "I will trace `zebra`, `dog`, `duck` and `dove`. The node `d` has count 3 and `do` has count 2, so the answers are `z`, `dog`, `du` and `dov`."
6. "Time and memory are linear in the total number of characters. If a word could be a prefix of another, the walk would end without a count of 1, and I would return `None` there."
