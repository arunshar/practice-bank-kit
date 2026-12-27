# q027 solution: Remove strings that are prefixes of others

The source tags this question with string, sorting and trie. A trie is a tree in which each edge holds one character, and the path from the root to a node spells a prefix. Sorting gives the shortest code, and a trie gives the better worst-case time. This answer covers both. `remove_prefix_strings` sorts, and `SurvivorStream` uses the trie.

**Clarifying questions:**

- What happens to equal copies? This is the main gap in the statement. I assume that only a longer string removes a string, so both copies stay.
- Which order should the output have? I assume the input order.
- Can a string be empty? I allow it, and I treat it as a prefix of every longer string.
- Does case matter, and which characters can appear? I assume that case matters and that any Unicode character can appear.
- How many strings are there, and how long are they? The total number of characters decides the cost.

**Brute force:** Let $n$ be the number of strings, $L$ the longest length and $T$ the total number of characters. Compare each string with every other string. This takes $O(n^2 L)$ time in the worst case, and $O(n)$ extra space for the output. A second simple idea stores every proper prefix of every string in a hash set. It then needs one lookup per string, but a string of length $m$ stores $m(m-1)/2$ characters of nonempty prefixes, so one long string can fill the memory.

**Optimal approach:** Sort the distinct strings, and compare each one only with its next neighbor.

1. Put the strings in a set to remove equal copies, and sort them.
2. For each neighboring pair, mark the first string when the second one starts with it.
3. Walk over the original list and return every string that is not marked. This step restores the input order and the copies.

The key insight is that all strings that start with $p$ stand in one block directly behind $p$ in sorted order. Here is the reason. Let $q$ be longer than $p$ and start with $p$. Take any string $x$ with $p < x \le q$, and suppose that $x$ does not start with $p$. Then $x$ is not a proper prefix of $p$, because it would sort before $p$. So $x$ and $p$ differ at some position inside $p$, and $x$ has the larger character there. But $q$ has the same character as $p$ at that position, so $x > q$, which is a contradiction. The next neighbor of $p$ therefore starts with $p$ whenever any longer string does.

The trie reaches a better bound. Insert every string and remember the node where it ends. A string survives exactly when its end node has no children, because a child means that a longer string passes through. `SurvivorStream` does this, and adding the whole list to it solves the base problem.

**Why it is optimal:** The trie does a constant number of expected-time dictionary steps per character, so it takes $O(n + T)$ expected time. No correct algorithm can beat order $T$ in the worst case. Take the two strings $p$ and $q$, where $q$ is $p$ plus one more character. The correct answer is $[q]$. If an algorithm skips one character of $p$, or the matching character of $q$, we can change that character. Then $p$ is no longer a prefix, and the correct answer is $[p, q]$, but the algorithm sees no difference. So it must read about $T$ characters. The sort pays an extra $\log n$ factor in the worst case, and in return its code is a few lines and it creates no node objects.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Compare all pairs | $O(n^2 L)$ | $O(n)$ |
| Sort and compare neighbors | $O((n + T) \log n)$ | $O(n + L)$ |
| Trie | $O(n + T)$ expected | $O(n + T)$ |

The sort bound holds for a merge sort. One comparison reads at most as many characters as the shorter string has, plus one, and it places one string in the merged list. Each merge level therefore costs $O(n + T)$, and there are $O(\log n)$ levels. The hash set reads each string once, which adds $O(n + T)$ expected time. The set and the sorted list hold references, so no text is copied except one slice of at most $L$ characters at a time.

**Variants:**

1. **Equal copies:** `KEEP_FIRST` removes later copies from the base answer. `DROP_ALL` keeps only the strings that occur once in the base answer. Counting after the base step is safe, because either all copies of a string survive it or none do.
2. **The opposite filter:** Walk the sorted distinct strings and remember the last one that was kept. Drop a string when it starts with the last kept one. The block argument shows that everything that starts with a kept string follows it without a gap, so one remembered string is enough.
3. **Folders:** Turn each path into a tuple of folder names and run the same neighbor check on the tuples. The proof uses only the order of the items at each position, so it holds for tuples. The tuples copy the folder names, so this variant needs $O(n + T)$ extra space. Sorting the raw path text and checking for `/a/` in the next neighbor fails, because `/a!` sorts between `/a` and `/a/b`.
4. **Endings:** Reverse every string, solve the base problem, and reverse the answers. An ending of a string is a beginning of the reversed string. The reversed copies need $O(T)$ extra space.
5. **Arrivals one at a time:** Use the trie. `add` takes expected time proportional to the length of the string, plus one slice when something is pushed out. `survivors` checks one node per arrival, so it takes $O(n)$ time.

**Follow-ups:**

1. **A better worst case, and production use:** The trie removes the $\log n$ factor. For a batch job in Python I would still start with the sort. Sorting runs in compiled code, while the trie creates a Python object and a dictionary for each new character. I would measure both on real data before I changed. I would choose the trie when strings arrive over time or when we also need other prefix lookups.
2. **Data larger than memory:** On one machine I attach the input position to each string and run an external merge sort. A single pass over the sorted file then compares each string with the next different one. If the input order matters, I sort the survivors by position. On many machines I partition the strings by sorted range. Each machine handles its own neighbors. A pair can also cross a border, so the last string of each range must be compared with the first string of the next range that is not empty. Equal strings must go to the same range.
3. **Removing a string again:** I would store in each node how many stored strings end there and how many pass through it. A removal lowers the counts along the path and deletes the nodes that reach zero. When this leaves a stored string with no children, that string returns to the answer. The arrivals list needs the same update, for example with an ordered map from an arrival number to its string.
4. **Case and language rules:** To ignore case, I compare `word.casefold()` as the key and return the original strings. I would not sort with the order of a human language. Such an order can rank strings by rules that are not character by character, and then the block argument no longer holds. I would sort by code point for the check and apply the language order only to the final output.
5. **How many strings one arrival pushes out:** It pushes out at most one different string. Suppose it pushed out two. Both would be prefixes of the new string, so the shorter would be a prefix of the longer. Then the shorter one was not in the answer before. That one string may have several equal copies.
6. **Testing:** I would write the all-pairs version and compare both on many small random lists. A small alphabet and short lengths make prefixes, copies and empty strings common. I would add fixed cases for characters that sort before letters, one very long string, and a chain such as `a`, `ab`, `abc`.

**Pitfalls:**

- Comparing neighbors without removing equal copies first needs care. A copy also starts with the string, so a plain `startswith` check would drop a string only because it appears twice.
- Comparing neighbors in the input order misses pairs that are far apart.
- Sorting by length alone does not put a string next to its extensions.
- Returning the sorted list changes the order that the caller gave.
- An array of 26 children breaks on digits, spaces and accents.
- A recursive walk over the trie fails on a long string, because Python stops at a depth of 1000 by default. The code here uses loops.

**How to say it in the interview:**

1. "I want to settle equal copies, output order and empty strings first. I will keep copies, keep the input order, and allow the empty string."
2. "The simple version compares every pair, which is quadratic in the number of strings."
3. "If I sort the strings, everything that starts with `p` comes right after `p`. So I only need to check the next neighbor."
4. "I remove copies before sorting, mark the prefixes, and filter the original list. This keeps the order."
5. "I test it on `abc, a, ab`, on two copies of `map`, and on an empty string next to `x`."
6. "The cost is the sort. A trie makes it linear in the total number of characters, and I would switch to it if the strings arrive one at a time."
