# p122: solution

Here $n$ is the number of strings, $k$ is the length of the longest one, $L$ is the total number of characters, and $A$ is the alphabet size. The source limits are $n \le 1000$, $k \le 100$ and $A = 26$, so $L \le 10^5$.

**Clarifying questions:**

- Which characters can appear? The source says only a to z. Should other text work too?
- Do case and spaces count?
- Does the order of the groups matter, or the order inside a group? The source says that neither does.
- Can there be empty strings or duplicates, and do I keep every copy?
- How long can one string be compared with the number of strings?

**Brute force:** Compare each string with one member of every group found so far. One comparison counts characters and costs $O(k)$ expected time. There can be $n$ groups, so the total is $O(n^2 k)$.

The usual first improvement is `group_anagrams_baseline`. It sorts the characters of each string and uses the result as a hash map key, because anagrams have the same sorted form. That costs $O(nk \log k)$ time.

**Optimal approach:** The key insight is that an anagram group is fully described by how many times each character occurs. Order is the only thing that anagrams change, and counts ignore order. We therefore need a key made of counts, and one scan of the string gives it.

1. For words over a to z, make a list of 26 zeros.
2. Scan the word and add 1 to the slot of each letter.
3. Turn the list into a tuple, because a hash map key must be immutable.
4. Append the word to the list stored under that key.
5. Return the lists. The source accepts any order. A Python dict keeps insertion order, so this code gives the groups in order of first appearance.

For `aab` the key starts with $(2, 1, 0, \ldots)$, and `baa` gives the same key. The word `abb` gives $(1, 2, 0, \ldots)$, so it goes elsewhere.

The base function `group_anagrams` accepts any characters, so it cannot use a fixed list. Its key is the frozen set of (character, count) pairs. A set has no order, so the order in which characters first appear does not affect the key.

**Why it is optimal:** Take $n \ge 2$ copies of the word that repeats the letter `a` $k$ times. The correct answer is one group. Suppose an algorithm leaves one character unread. Changing that character to `b` puts its word in a different group, but the algorithm sees the same data and gives the same answer. It is wrong in one of the two cases. So it must read all $nk$ characters of this input, and the worst case needs $\Omega(nk)$ time. The count key meets this bound in expected time when the alphabet size is a constant and the words are not empty.

**Complexity:** Hash map times are expected.

| Version | Time | Extra space for keys |
|---|---|---|
| `group_anagrams_baseline` | $O(nk \log k)$ | $O(L)$ |
| `group_anagrams_lowercase` | $O(L + nA)$ with $A = 26$ | $O(A)$ per group |
| `group_anagrams` | $O(L + n)$ | one pair per distinct character, per group |
| `group_anagrams_integer` | $O(L + nA)$ word operations for fields that fit in machine words | $A \cdot w$ bits per group, for field width $w$ |

The output lists hold $n$ references on top of this.

**Variants:**

1. **Compare two versions:** The count key costs $k + A$ steps per string, and sorting costs about $k \log k$. Counting wins clearly once $k$ is well above $A$. For very short words, the fixed 26 slots can cost more than the sort. I timed the code with Python 3.14 on an arm64 Mac, with random letters. Each entry is the best of 25 runs.

   | Input | Sorted key | 26 counts | Pairs | Integer |
   |---|---|---|---|---|
   | 1,000 words of 100 letters, the source limit | 6.1 ms | 5.2 ms | 6.4 ms | 6.8 ms |
   | 20,000 words of 8 letters | 9.1 ms | 16.7 ms | 40.4 ms | 45.2 ms |
   | 2,000 words of 1,000 letters | 155.7 ms | 96.9 ms | 54.0 ms | 100.8 ms |
   | 20 words of 100,000 letters | 169.5 ms | 103.2 ms | 51.7 ms | 103.3 ms |

   The built-in sort and `Counter` run in C, and my counting loop runs in Python. This moves the crossing point. At the source limits all four versions take about the same time, so sorting is a fair first answer there.
2. **No sorting allowed:** `group_anagrams_lowercase` is the expected answer. It checks each slot, because a character below `a` would give a negative index, and Python would then count it at the wrong end of the list.
3. **One integer as the key:** `integer_key` gives each letter a field of $w$ bits and writes its count there. A count can be as large as the longest word, so $w$ must be the bit length of that word's length. No field can then carry into the next, so two keys are equal exactly when all 26 counts are equal.
   - The width must be the same for the whole batch, so the code finds the longest word first.
   - The key has $26w$ bits. A 64-bit integer allows $w = 2$, which covers words of up to 3 letters. A 128-bit integer allows $w = 4$, which covers up to 15 letters. Python integers grow as needed, so the code has no such limit.
   - With $w$ one bit too small, `aaaa` would get the same key as `b`.

**Follow-ups:**

1. **No sorting:** Use the count key above. It replaces the $\log k$ factor with one scan and a fixed cost of 26 slots per word.
2. **Product of primes:** The idea is correct on paper. Every integer above 1 has one prime factorization, so exact products are equal only for anagrams. The problem is the size of the number.
   - **It overflows:** The product can reach $101^k$. Ten letters `z` already exceed $2^{64}$.
   - **It collides once reduced:** A fixed-size integer keeps the product modulo $2^{64}$. The letter `a` has prime 2, so 64 letters `a` make the product 0. Then 64 letters `a` plus a `b` and 64 letters `a` plus a `c` get the same key, and the grouping is wrong.
   - **A prime modulus does not save it:** With modulus $10^9 + 7$, the words `orttt` and `acekvy` both give 26130830. The tests check both collisions.
   - **Exact integers are large:** Python never overflows, but the product needs up to about $6.66k$ bits. The packed counts need only $26w$ bits, where $w$ grows like $\log_2 k$.
   - A hash map also hashes its keys, but it compares the full keys when hashes match. A reduced product used as the key has nothing left to compare.
3. **Other character sets:** A list with one slot for every Unicode code point would waste memory, because there are 1,114,112 of them. Store only the characters that occur, as `group_anagrams` does. An equal choice is the sorted tuple of (character, count) pairs, which sorts only the distinct characters. Then ask what a character means. The letter é can be one code point or two, so I would agree on a normal form such as NFC and apply `unicodedata.normalize` first. Case folding is a separate product decision. Some visible symbols, such as many emoji, use several code points even after NFC. Those need a split into grapheme clusters, and the standard library does not have that split.
4. **Live input:** `LiveAnagramGroups` keeps the same hash map between calls. An add costs $O(k)$ expected time. A query costs $O(k)$ plus the size of the answer, because it returns a copy. The query uses `get`, so asking about an unknown string does not create an empty group.
5. **Too much data for one machine:** Compute the key next to the data, and send each string to a machine chosen by a hash of its key. All anagrams then reach the same machine, so each machine finishes its groups alone. Use a hash that is stable across processes, because Python randomizes string hashes in each process. One very common key can overload a machine. If only the group sizes are needed, count locally and send partial sums. If the strings themselves are needed, combine exact duplicates into (string, count) pairs, or split the hot key into several parts and accept that its group is stored in parts. On one machine with little memory, write the strings into files by hash of the key, and then group one file at a time.

**Pitfalls:**

- A list cannot be a dict key. Convert the counts to a tuple.
- The set of letters is not enough, because `aab` and `abb` have the same set.
- Joined digits need a separator. The counts $(1, 11)$ and $(11, 1)$ both read `111` without one.
- `ord(char) - ord("a")` is negative for uppercase letters and many symbols. Check the range.
- `sorted(text)` returns a list, so the baseline must join it before using it as a key.
- A field width taken from each word on its own makes integer keys that cannot be compared.
- `Counter` objects cannot be dict keys. Taking `tuple(counter.items())` is also wrong, because its order follows first appearance.
- Passing one string where a collection is expected would silently group its characters.

**How to say it in the interview:**

1. "Two words are anagrams when their character counts match. I will assume lowercase English letters and any output order, as the prompt says."
2. "I need a key that is the same for all anagrams. Sorting each string works, and it costs $O(nk \log k)$ in total."
3. "Counts carry the same information, so I will scan each word once and use a tuple of 26 counts as the key. That is $O(nk)$ for a fixed alphabet."
4. "I will write that now. I group with a hash map from the key to a list of words."
5. "Let me trace the first example. `act` and `cat` share a key, and so do `pots`, `tops` and `stop`. `hat` is alone. An empty word has all zeros, so it also works."
6. "I could pack the counts into one integer if I know the longest word. I would avoid a product of primes, because it overflows and then collides. For Unicode I would store only the characters that occur."
