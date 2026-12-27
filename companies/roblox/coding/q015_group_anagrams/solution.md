# q015: solution

Here $n$ is the number of words, $L$ is the length of the longest word, $S \le nL$ is the total number of letters, and $A = 26$ is the alphabet size. The source example is correct, and the code prints exactly the output that the source shows.

**Clarifying questions:**

- Does each word hold only the letters a to z?
- Can a word be empty, and how does an empty word appear in the input?
- Are duplicates kept?
- Is any output order accepted, or does the checker want a fixed one?
- For an applied prompt, which fields decide that two records match, and do repeated items count?

**Brute force:** Compare each word with one member of every group found so far. One comparison counts letters and costs $O(L)$. There can be $n$ groups, so the total is $O(n^2 L)$. At the limits this is up to about $5 \times 10^7$ comparisons of 100 letters, which is too slow in Python.

A better simple version is `group_anagrams_baseline`. It sorts the letters of each word and uses the sorted text as a hash map key, because anagrams have the same sorted text. It costs $O(nL \log L)$ time.

**Optimal approach:** The key insight is that a group is fully described by how often each letter occurs. Anagrams differ only in order, and counts ignore order. So the counts can serve as the hash map key, and one scan of the word produces them.

1. Start a list of 26 zeros for the word.
2. Scan the word and add 1 to the slot of each letter.
3. Turn the list into a tuple, because a dict key must be hashable.
4. Append the word to the list stored under that key.
5. Return the stored lists. A Python dict keeps insertion order, so the groups come out by first appearance.

For `aab` the key starts with $(2, 1, 0, \ldots)$, and `baa` gives the same key. The word `abb` gives $(1, 2, 0, \ldots)$, so it goes to another group. An empty word gives 26 zeros, so it needs no special case.

**Why it is optimal:** Take $n \ge 2$ copies of the word that repeats the letter `a` $L$ times, with $L \ge 1$. The correct answer is one group. Suppose an algorithm leaves one letter unread. Changing that letter to `b` puts its word in a different group, but the algorithm has seen the same data and gives the same grouping. It is wrong in one of the two cases. So it must read all $nL$ letters of this input, and the worst case needs $\Omega(nL)$ time. The count key meets this bound in expected time, because $A$ is a constant.

**Complexity:** Hash map times are expected.

| Version | Time | Extra space for keys |
|---|---|---|
| `group_anagrams_baseline` | $O(nL \log L)$ | $O(S)$ |
| `group_anagrams` | $O(S + nA)$, which is $O(nL)$ for $L \ge 1$ and constant $A$ | $O(A)$ per group |
| `group_anagrams_any_text` | $O(S + n)$ | one pair per distinct character, per group |
| `group_by_contents` | linear in the total size of the names and items | one pair per distinct item, per group |

The groups hold $n$ references on top of this. The printed text takes $O(S + n)$ space.

I timed the code once with Python 3.14 on an arm64 Mac, with random letters. Each number is the best of seven runs.

| Input | Sorted key | 26 counts | Pairs |
|---|---|---|---|
| 10,000 words of 8 letters | 5.4 ms | 9.3 ms | 17.4 ms |
| 10,000 words of 100 letters | 63.8 ms | 52.8 ms | 63.8 ms |
| 100 words of 10,000 letters | 96.7 ms | 56.9 ms | 41.6 ms |

The built-in sort runs in C and my counting loop runs in Python, so sorting wins for short words. All three versions are fast enough for the stated limits. In an online assessment, a correct sorted key would also pass on speed.

**Variants:**

1. **Applied version:** Read the long story and ask two questions. What decides that two records belong together, and what must be printed for each group? Then build a key from the first answer and store the second one. In `group_by_contents` the key is the set of (item, count) pairs, and the stored value is the player's name.
   - Item names are not single letters, so a list of 26 slots does not fit.
   - Joining the sorted items without a separator is wrong, because `["ab", "c"]` and `["a", "bc"]` would both give `abc`. A tuple of the sorted items is a correct and simple key.
   - A plain set of items is wrong when repeats count, because two hats and one hat would match.
2. **Any characters:** `group_anagrams_any_text` stores only the characters that occur. Its key is the frozen set of (character, count) pairs. A set has no order, so the order of the characters in the word does not affect the key.

**Follow-ups:**

1. **Live input:** `LiveAnagramGroups` keeps the same hash map between calls. An add costs $O(L)$ expected time. A query costs $O(L)$ plus the size of the answer, because it returns a copy. The query uses `get`, so asking about an unknown word does not create an empty group.
2. **Product of primes:** Exact products are correct, because every integer above 1 has one prime factorization. The number is the problem. With the primes 2 to 101, ten letters `z` give $101^{10}$, which is above $2^{64}$. A 64-bit integer keeps only the product modulo $2^{64}$, and then different words can share a key. The letter `a` has prime 2, so 64 letters `a` give 0. The words `a` repeated 64 times plus `b`, and `a` repeated 64 times plus `c`, both give 0 and are grouped wrongly. Python integers do not overflow, but they grow with the word, and the multiplications become slower. The 26 counts avoid both problems.
3. **Real Unicode text:** The letter é can be one code point or two. I would agree on a normal form such as NFC and apply `unicodedata.normalize` first. Ignoring case is a separate product decision, and `str.casefold` is the tool for it. Some visible symbols, such as many emoji, use several code points even after NFC. Those need a split into grapheme clusters, and the standard library has no function for that split.
4. **Too much data for one machine:** Compute the key next to the data, and send each word to a machine chosen by a hash of its key. All anagrams reach the same machine, so each machine finishes its groups alone. The hash must be the same in every process, and Python randomizes string hashes per process, so I would use a function such as SHA-256 on the encoded key. One very common key can overload a machine. Combining exact duplicates into (word, count) pairs before sending reduces that load. On one machine with little memory, the same idea works with files. Write the words into files by hash of the key, and then group one file at a time.

**Pitfalls:**

- `text.split()` drops the empty words, although the constraints allow length 0. Split on the newline and count the lines against $n$.
- Calling `strip` on the whole input also removes empty words at the end.
- A list cannot be a dict key. Convert the counts to a tuple.
- The set of letters is not enough, because `aab` and `abb` have the same set.
- Joined counts need a separator. The counts $(1, 11)$ and $(11, 1)$ both read `111` without one.
- `ord(char) - ord("a")` is negative for capitals. Python would then count at the wrong end of the list without an error, so check the range.
- `sorted(word)` returns a list, so join it before you use it as a key.
- `tuple(Counter(word).items())` is not a valid key, because its order follows first appearance.

**How to say it in the interview:** The report places this task in an online assessment, where nobody listens. The same steps work as a plan on paper, and as a talk track if it comes up live.

1. "Two words belong together when their letter counts match. May I assume lowercase letters, and is any output order accepted?"
2. "I need a key that is equal for all anagrams. Sorting each word works and costs $O(nL \log L)$."
3. "Counts carry the same information, so I will scan each word once and use a tuple of 26 counts. That is $O(nL)$ for a fixed alphabet."
4. "I group with a hash map from the key to a list of words, and I print one line per list."
5. "The limits allow empty words, so my parser reads exactly $n$ lines and does not split on whitespace."
6. "Let me trace `aab`, `abb`, `baa` and an empty word. The first and third share a key, `abb` has its own, and the empty word has all zeros."
