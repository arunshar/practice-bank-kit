# g024 solution: Best anagram selection

The source gave only the name and the tags, so this solution follows the reconstruction in question.md. The source had no reference examples, so none of them needed a correction.

**Clarifying questions:**

- What does "best" mean? Ask whether it is a weight, a frequency, a score or an alphabetical rule.
- Does the query count as its own anagram when it is in the dictionary?
- Is the comparison case sensitive, and is the alphabet only `a` to `z`?
- Is this one query or many queries against a fixed dictionary?
- Must the answer use all the letters, or may it use a subset (the Scrabble version)?
- What should the function return when nothing qualifies?

**Brute force:**

Generate every permutation of the query and look each one up in a dictionary set. A query of length $L$ has up to $L!$ permutations, so the cost is $O(L! \cdot L)$. This is hopeless for $L$ above about 10. A second brute force compares the sorted query against every word sorted on the fly, which costs $O(N \cdot L \log L)$ per query.

**Optimal approach:**

Two words are anagrams exactly when they have the same multiset of letters. So map every word to a canonical key, its signature, which is either its letters in sorted order or a tuple of 26 letter counts. All anagrams share one signature, so a hash map from signature to word list groups them.

- For one query, do a single pass over the dictionary. Skip words of the wrong length, compare letter counts, skip the query itself and keep the best candidate under (higher weight, then smaller word).
- For many queries, build the index once. Sort each bucket best first when you build it. A query computes its signature, reads its bucket and returns the first entry that is not the query itself.

**Why it is optimal:**

Any correct algorithm must read every letter of the query, because changing one letter changes the answer. So a query costs at least $\Omega(L)$. With the count signature, the index answers in $O(L)$ plus a constant number of bucket reads, so it meets that bound. The sorted signature costs $O(L \log L)$, which is the same in practice for short words. For the one-shot version, any algorithm must look at every dictionary word that has the right length, so a single $O(\text{total characters})$ pass is also optimal.

**Complexity:**

- One-shot scan: $O(S)$ time, where $S$ is the total number of dictionary characters, and $O(\sigma)$ extra space for the letter counts ($\sigma$ is the alphabet size).
- Index build: $O(S \log L + N \log N)$ time with sorted signatures and bucket sorting, and $O(S)$ space.
- Index query: $O(L \log L)$ time, or $O(L)$ with count signatures, and $O(L)$ space.

**Variants:**

- **Variant A (sub-anagram):** A word fits the rack when each of its letter counts is at most the rack's count for that letter. A scan checks every word in $O(S)$ time. For many queries with a short rack of $k$ letters, enumerate the distinct sub-multisets of the rack. Their number is $\prod_c (n_c + 1) \le 2^k$. Look each one up in a map from signature to the best word with that signature. A 7-letter rack needs at most 128 lookups, which is much cheaper than scanning 200,000 words.
- **Variant B (blanks):** Count the deficit, which is the sum over letters of $\max(0, \text{need} - \text{have})$. The word fits when the deficit is at most the number of blanks. To score it, real tiles cover $\min(\text{need}, \text{have})$ copies of each letter, and blanks cover the rest at 0 points. The scan stays $O(S)$.
- **Variant C (largest group):** Group the distinct words by signature and return the biggest group. This costs $O(S \log L)$ time and $O(S)$ space.

**Follow-ups:**

1. **Millions of queries:** Build the signature index offline and store the two best words per signature, because the query itself can be the best one. A longer best-first list also works if you need more results. Each query is then one hash lookup. Put a cache in front for popular queries.
2. **Unicode or mixed case:** Normalize first, with Unicode NFC or NFKC plus case folding, and decide whether accents matter. A 26-count array no longer works, so use a sorted string of code points or a sorted tuple of (character, count) pairs as the key.
3. **Dictionary too large for one machine:** Shard by a hash of the signature. All anagrams of a word land on the same shard, so a query touches exactly one shard. Sub-anagram queries must fan out to the shards that hold each enumerated signature.
4. **Live updates:** Keep each bucket as a heap or a sorted container keyed by (negative weight, word). An insert, delete or weight change then costs $O(\log b)$ for a bucket of size $b$, and a query reads the top entry, or the second best entry when the top one is the query itself.
5. **Long racks:** Enumerating $2^k$ subsets grows too fast. Use a trie of words with letters in sorted order and walk it with the rack counts, pruning any branch that needs a letter the rack lacks. Visit high-value branches first and stop when an upper bound on the remaining score cannot beat the best found.

**Pitfalls:**

- The query must never come back as its own best anagram.
- Without a tie rule, the answer depends on dictionary order, so the output is not deterministic.
- A case-sensitive comparison wrongly treats `Listen` and `silent` as different words.
- The sub-anagram variant must use each rack letter at most once, so `zzz` cannot be spelled from the rack `zz`.
- A blank should cover only letters that no real tile covers, because every letter on a blank scores 0.
- A 26-slot count array breaks when the input holds characters outside `a` to `z`.
- The sum of letter codes is not a valid key, because `ad` and `bc` have the same sum. A product of primes is valid, but it needs care with overflow in fixed-width languages.

**How to say it in the interview:**

1. "First I want to pin down what best means, whether the query counts and whether case matters. I will assume a weight with alphabetical tie breaks."
2. "Anagrams share a multiset of letters, so I will map each word to a signature, either its sorted letters or a 26-count tuple."
3. "For a single query I scan once and compare counts, which is linear in the dictionary size. For many queries I build a hash map from signature to a best-first list."
4. "A query then costs one signature computation and one lookup. With count signatures this is linear in the query length and matches the lower bound."
5. "Then I will test the query-excluded case, ties, empty input and case folding, and talk about the Scrabble subset version and sharding by signature."
