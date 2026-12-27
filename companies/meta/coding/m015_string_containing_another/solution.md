# m015 solution

Notation: $n$ is the number of entries, $L$ is the longest length, $T$ is the total number of characters, and $D$ is the number of distinct lengths. The total satisfies $T \le nL$. Bounds that use a hash table are expected bounds. I write $T$ for $T + n$ when empty strings are present.

**Clarifying questions:**

- Must one whole entry sit inside another, or is any common substring enough? The example points to the first meaning, but the wording is loose, so confirm it before coding.
- Should I return the entry, the pair, or every such entry? If several entries work, is any of them fine?
- Do two equal strings count? Can an entry be empty?
- How many strings are there, and how long are they? The answer decides which improvement matters.
- What may the AI assistant write, and which parts do you want me to explain first?

**Brute force:** Compare every ordered pair of different positions with Python's `in` operator. This is `find_containing_string_v1`. With a linear-time substring search it takes $O(n^2 L)$ time and $O(1)$ extra space. It is a good reference for testing the faster versions.

**Optimal approach:** The improvements come in four steps, and each one removes a specific kind of wasted work.

1. **Sort by length (`v2`):** A string cannot contain a longer one. For each entry, test candidates from shortest to longest and stop when they become too long. The worst case is still $O(n^2 L)$ time, with $O(n)$ space. The saving is about half of the pairs when lengths vary, and nothing when all lengths are equal.
2. **Hash set (`v3`):** Put all entries in a hash table. For each entry and each distinct smaller length, slide a window over the entry and look the window up. Equal strings are found by counting copies. A window costs up to $L$ to slice and hash, so the time is $O(T D L)$. The extra space is $O(n + L)$, because the table refers to strings that already exist. It is fast when there are few distinct lengths.
3. **Trie (`v4`):** Put all entries in one trie, which is a tree that shares common prefixes. From every start position of every entry, walk down the trie until a character is missing or a stored entry ends. One walk reads up to $L$ characters and tests all lengths together, so the time is $O(T L)$ and the space is $O(T)$.
4. **Trie with failure links (`find_containing_string`):** This is the Aho-Corasick automaton, and it takes $O(T)$ time and space. The trie walk in step 3 restarts at each position and reads the same characters again. A failure link avoids that. For each trie node, it points to the longest proper suffix of that node's string that is also in the trie.

The key insight for step 4 is that the entries ending at one position are all suffixes of the text read so far. Following failure links from the current node visits every suffix that is in the trie, from longest to shortest. The code stores the smallest entry index on that whole chain in `best[node]`, so one lookup per position is enough.

The entry being read is itself in the trie. The current node is therefore just the next node on its own path, and the scan never needs to follow a link. Links are only needed while building. At the last node the entry matches itself, so the code keeps the two smallest indices per node and skips the entry's own index.

**Why it is optimal:** Take the list `["b", "aa...a"]`, where the second entry has $T - 1$ copies of `a`. The correct answer is `None`. Suppose a deterministic algorithm answers without reading some position of the second entry. Change that position to `b`. The algorithm sees the same characters and gives the same answer, but the correct answer is now the second entry. It must read all $T - 1$ of those characters, so $\Omega(T)$ time is needed in the worst case. Step 4 matches this bound in expected time.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `v1`, all pairs | $O(n^2 L)$ | $O(1)$ |
| `v2`, sorted by length | $O(n^2 L)$ | $O(n)$ |
| `v3`, hash set of entries | $O(T D L)$ | $O(n + L)$ |
| `v4`, trie | $O(T L)$ | $O(T)$ |
| `find_containing_string`, trie with failure links | $O(T)$ | $O(T)$ |
| `find_pair_sharing_substring`, length $k$ | $O(T k)$ | $O(T k)$ |

Building the failure links takes $O(T)$ time by an amortized argument. Follow one entry from the root to its end. The depth of the failure node rises by at most 1 per character, and each extra step in the `while` loop lowers it by at least 1. The steps for one entry are therefore at most its length.

**Variants:**

1. **Return the pair:** The automaton already carries an entry index, so `find_containing_pair` returns it directly. The other functions are thin wrappers around the same generator.
2. **Any shared substring:** Two strings share a substring of at least $k$ characters exactly when they share one of exactly $k$ characters, because a longer one contains a shorter one. Store each window of length $k$ with the first entry that has it. Add the windows of an entry only after checking that entry, so that it cannot match itself.
3. **Benchmark framing:** Check that all answers agree, then compare time and memory on inputs with different shapes. I ran `compare_approaches` with five repeats on this Mac with Python 3.14.6 and got the numbers below. The random words use lowercase letters from `random.Random(15)`. No list has a match, so every approach does its full work. Times change from run to run.

   | Input | `v1` | `v2` | `v3` hash set | `v4` trie | failure links |
   |---|---|---|---|---|---|
   | 3,000 random words of 8 to 16 letters | 327 ms | 250 ms | 5.3 ms, 0.16 MB | 18 ms, 6.7 MB | 22 ms, 7.8 MB |
   | `"a"*2000 + "b"` and `"a"*4000` | under 0.1 ms | under 0.1 ms | 1.3 ms | 691 ms | 1.6 ms |
   | 200 random words, one for each length from 101 to 300 | 5.0 ms | 5.1 ms | 159 ms, 0.02 MB | 16 ms, 9.3 MB | 20 ms, 10.6 MB |

   The best growth rate does not win on every input. On many short words the hash set is fastest, because trie walks run in Python and slicing and hashing run in C. With 200 distinct lengths the hash set is slowest. The simple versions win when there are few words, because `in` also runs in C.
4. **All entries:** Keep scanning after the first match and collect one result per entry. The time stays $O(T)$.

**Follow-ups:**

1. **Similar speed, more memory:** The reported pair is a hash set and a trie. Choose the hash set when speeds are close, because it uses less memory and less code. A trie in Python has one dictionary per node, up to one node per character. The trie becomes the better choice when there are many distinct lengths, or when prefix queries are also needed. Say which input the benchmark used, because the result can change with the shape of the data.
2. **Thirty seconds per approach:** Give one sentence on the idea, one on why no match is missed, and one on time and space. For the trie: "Every contained string starts somewhere. I try every start, and the trie follows all entries at once from there. That is total characters times the longest length, and memory is one node per character."
3. **Equal strings do not count:** Remove duplicates first with `list(dict.fromkeys(words))`, which keeps the first position of each string. The functions that return strings then answer the strict version. `find_containing_pair` returns positions in the shorter list, so map them back. `find_all_containing_strings` reports a repeated string only once.
4. **Strings arrive one at a time:** The new string can contain an old one, or an old one can contain the new one. For the first case, keep a trie of old strings and walk it from every start. For the second case, keep all substrings of old strings in a suffix automaton and look up the new string. A static failure-link structure does not support cheap insertion, because one new string can change many links.
5. **Longest shared substring:** Sharing length $k$ implies sharing length $k - 1$, so binary search on $k$ with variant 2 works. It takes $O(T L \log L)$ expected time. A suffix automaton or suffix array over all entries avoids the slicing cost.

**Pitfalls:**

- The source suggests inserting strings shortest first into a trie and says that the check for a longer string then takes $O(L)$. That bound does not hold for a plain trie, because a match can start in the middle of the string. For `"a"*m + "b"` and `"a"*(2*m)`, the walks from the $2m$ starts read about $1.5 m^2$ characters. The $O(L)$ check needs failure links.
- Walking the trie only from position 0 finds prefixes and misses `"am"` in `"programming"`.
- An entry matches itself in the hash set and in the trie. Skip that match by position or by count. Skipping by text would lose real duplicates.
- At a node of the automaton, checking only whether an entry ends there misses shorter suffixes. For `["xabc", "xabz", "ab"]`, the node for `"xab"` has no entry, but its failure link leads to `"ab"`.
- The empty string ends at the root, so the root must be checked before the first character is read.
- The number of trie levels equals the longest string. A recursive build would hit Python's default recursion limit of 1000, so the code uses loops.
- Do not repeat the assistant's complexity claims without deriving them. The round grades the explanation as much as the code.

**Practice:** The source suggests two related drills, LeetCode 720 and Aho-Corasick. It also suggests that you derive each complexity yourself before you read the assistant's answer.

**How to say it in the interview:**

1. "I will confirm the meaning first. One whole entry must sit inside another, and for `programming`, `am`, `pro` the answer is `programming`. I will also ask about duplicates and empty strings."
2. "The baseline checks every pair with `in`. It takes n squared times L, and I will use it to test the faster versions."
3. "Sorting by length removes comparisons that cannot succeed. It helps in practice, but the worst case does not change."
4. "Next I stop comparing pairs. I put all entries in a hash set and look up windows, or I put them in a trie and walk from every start. The trie takes total characters times L."
5. "The trie still reads characters again after each restart. Failure links remove that, and the total becomes linear in the input. I can ask the assistant to write this, and then I will check the self-match and the suffix chain myself."
6. "Finally I run all versions on the same inputs, confirm equal answers, and compare time and memory. If two are close, I choose the simpler one that uses less memory."
