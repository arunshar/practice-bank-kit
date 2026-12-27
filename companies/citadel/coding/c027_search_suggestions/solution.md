# c027 solution: Product suggestions for each typed prefix

The reported statement asks for a trie, which is also called a prefix tree. The main solution uses one. The low-memory follow-up shows a faster way to answer a single search word.

I use $n$ for the number of names, $S$ for their total length, $L$ for the longest name, $m$ for the length of the search word and $k$ for the limit, which is 3 in the source.

**Clarifying questions:**

- Can the same name appear twice, and should it then fill two places? I assume yes, because the reported solution does that. If the answer is no, sorting `set(products)` is the only change.
- Is there one search word, or do many words arrive for the same catalog? This decides whether an index pays for itself.
- Is alphabetical order the order by character code, and is case significant? The source allows only lowercase letters, so both points are settled there.
- Does a name that equals the prefix count as a match? It does in the source example, where `mouse` matches `mouse`.

**Brute force:** For each of the $m$ prefixes, scan all names, keep those that start with the prefix, sort them and take the first $k$. One prefix costs up to $O(S)$ for the scan and $O(S \log n)$ for the sort. The total is $O(m \cdot S \log n)$ time.

**Optimal approach:** Sort the names once, then insert them into a trie in that order. Each trie node stands for one prefix, and it stores the first $k$ names that pass through it.

The key insight is that the insertion order does the ranking. When names arrive in sorted order, the first $k$ names to reach a node are the $k$ smallest names with that prefix. No node needs a sort or a heap.

To answer the search word, walk down one child per character and copy the list at each node. When a child is missing, that prefix and all longer prefixes have no match, so the rest of the answer is empty lists.

The code adds one saving. A single search word never reads a node deeper than $m$, so insertion stops at depth $m$. With names of 3000 characters and a word of at most 1000, this cuts the work by about two thirds.

**Why it is optimal:** Any correct method must write $m$ lists, so it needs $\Omega(m)$ time. It must also read almost all of the input. Take $n$ copies of the name `bbb...b` with length $L$, and a search word that starts with `b`. Suppose a method skips one character in position 2 or later of some copy. Changing that character to `a` makes that copy the smallest name that starts with `b`. It must now come first in the first list, but the method cannot see the change. So a correct method reads at least $S - n$ characters on this input, which is $\Omega(S)$ when $L \ge 2$. This argument uses repeated names, which the assumptions allow.

The trie costs $O(S \log n + m)$ for constant $k$, so it is within a $\log n$ factor of this bound because of the sort. The low-memory method in follow-up 2 reaches $O(S + m)$ for constant $k$, so it matches the bound. The trie is still the better tool when many words arrive, because each later word costs only $O(mk)$.

**Complexity:**

| Step | Time | Extra space |
|---|---|---|
| Sort the names | $O(S \log n)$ | $O(n)$ references |
| Build the trie | $O(S)$ | $O(S)$ |
| Walk the search word | $O(mk)$ | $O(mk)$ for the answer |

The sort bound holds because comparing two strings costs at most the length of the shorter one. A merge can charge each comparison to the name that it outputs, so one level of merge sort costs $O(S)$. The stored suggestions also fit in $O(S)$, because each insertion step adds at most one reference. The child lookups use hash maps, so their $O(1)$ cost is an expected cost.

**Variants:**

1. **Text input:** `solve` splits the text into fields, checks that `n` agrees with the field count, and prints the answer with `json.dumps`. Its default separators give the same spacing as the source output.
2. **Named data structure:** The source requires a trie, and `suggested_products` uses one. If the interviewer drops that rule, a sorted list with binary search is shorter to write. All names with one prefix sit side by side in sorted order. The first name that is not smaller than the prefix starts that block, so it is enough to check $k$ names from there. `LiveCatalog.suggest` works this way.

**Follow-ups:**

1. **Many searches:** Build the trie once to full depth and keep it. Each search then costs $O(mk)$ and does not depend on $n$. `SuggestionIndex` does this. The cost is memory. I measured about 960 MB of peak Python memory for 1000 random names of 3000 characters, because nearly every character gets its own node. A compressed trie, which merges chains of single children, needs only $O(n)$ nodes. A sorted list with binary search needs only $n$ references.
2. **Little memory:** Find how many leading characters each name shares with the search word. A name that shares $d$ characters matches exactly the prefixes of length 1 to $d$. Group the names by $d$, then go from the longest prefix to the shortest. Names only join along the way, so one sorted buffer of $k$ names is enough. Each name enters the buffer once and needs $O(\log k)$ comparisons, so the time is $O(S \log k + nk + mk)$. The extra space is $O(n + mk)$. On the same random names, `suggested_products_low_memory` peaked at about 0.1 MB, and the depth-limited trie peaked at about 320 MB.
3. **Popularity:** Change only the insertion order. Sort by score from high to low, then by name, and insert in that order. The first $k$ names at a node are then the best $k$ under the new ranking. Binary search on the alphabetical list no longer finds the top names directly, so the trie has a real advantage here. If scores change often, each node needs a structure that supports updates, or the lists are rebuilt on a schedule.
4. **Changing catalog:** `LiveCatalog` keeps a sorted list. Adding or removing a name takes $O(L \log n)$ for the search and $O(n)$ to shift references. A search takes $O(m^2 \log n + m^2 k)$ character steps in the worst case, because each of the $m$ prefixes has up to $m$ characters. In a trie with stored lists, adding a name updates the nodes on its path. Removal is harder, because a node that loses a stored name must find the next best one below it.
5. **Backspace:** Keep a stack with one entry per typed character. Each entry holds the node for that prefix, or a mark for a miss. Typing pushes one entry, and deleting pops one. Both steps take $O(1)$ time, plus $O(k)$ to show the list.
6. **Scale:** Store the top results for each short prefix ahead of time, because users see only a few names. Split the prefixes over several servers, and split popular first letters further so that no server gets too much traffic. Keep replicas for failures, and cache popular prefixes near the user. Build new versions offline from logs and swap them in as a whole. The client should also wait a few milliseconds between keystrokes before it sends a request. I would confirm the latency target and how fresh the results must be before I choose.

**Pitfalls:**

- Inserting the names before sorting them stores the first names in input order, which is wrong.
- Continuing from the last good node after a miss brings back false matches. For the names `xbc` and `ac` and the word `abc`, only the first list has a name.
- Returning the stored lists lets a caller damage the index. The code returns copies.
- Writing `[[]] * m` makes $m$ references to the same list.
- Stopping the output at the first miss gives too few lists. The answer needs one list for each prefix.
- An array of 26 children per node wastes memory here and fails for other characters. A dictionary avoids both problems.
- A recursive insert fails on a name of 3000 characters, because the default recursion limit in Python is 1000. The loops here avoid that.

**How to say it in the interview:**

1. "I will confirm three points first: repeated names, the order of characters, and whether one word or many words arrive."
2. "The direct way filters and sorts the whole list for each prefix. It repeats the same work for every character."
3. "I will sort once and insert the names into a trie in that order. Each node keeps the first three names that reach it, and sorted insertion makes those the three smallest."
4. "The query walks one node per character. After the first missing child, every remaining list is empty."
5. "Building costs $S \log n$ for the sort and $S$ for the trie. Each query costs time in proportion to the word length."
6. "I will test the given example, a word with no match, and a word longer than every name. For one query I could also avoid the trie and save most of the memory, and I can show that next."
