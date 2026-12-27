# e012: Solution

The source gave only a short summary, so the measure, the examples and the limits are choices listed in question.md.

**Clarifying questions:**

- Which similarity measure should I use, and does a score equal to the threshold count as a duplicate?
- Do I compare with kept strings only, or with every string seen so far?
- Must each decision be made as soon as the string arrives?
- Are case, spaces and Unicode forms significant?
- How long is the stream, how long is a string, and what must fit in memory?

**Brute force:** For Part 1, keep a list and scan it for each item. That costs $O(nA)$ string comparisons for $n$ items and $A$ kept strings. For Part 2, build the gram set of the new string and compute its score against every kept string. With about $G$ grams per string, that costs $O(nAG)$ expected time.

**Optimal approach:**

Part 1 uses a hash set. If the string is in the set, drop it. Otherwise add it and yield it. A generator gives the streaming behavior, because it yields before it reads the next item.

Part 2 rests on one fact. A kept string that shares no gram with the new string scores 0, and 0 is below every allowed threshold. So we only need the kept strings that share at least one gram.

1. Store a map from each gram to the ids of the kept strings that contain it. This is an inverted index.
2. For a new string, walk the id list of each of its grams and count how often each id appears. The count $c$ is the number of shared grams.
3. Compute the score as $c / (|X| + |Y| - c)$, where $|X|$ and $|Y|$ are the gram counts. Only the count of each kept string is needed here, so the sets are never intersected.
4. If a score reaches the threshold, drop the string. Otherwise keep it and add its grams to the index.

An exact repeat of a kept string is caught first by a set lookup. That keeps the common case cheap. The check changes no result, because equal strings score 1.0.

**Why it is optimal:**

Part 1 reads each character a constant number of times in expectation. Suppose a correct algorithm skips a character of the newest string. If the stream holds `"ab"` and the new string is `"ab"`, changing the skipped character makes it a new string, so the answer must change while the algorithm sees the same data. Time linear in the input is therefore needed, and the hash set reaches it in expectation.

I do not claim a lower bound for Part 2. The index returns the same answer as the full scan, because it skips only strings that score 0. Its counting work equals the number of (gram, kept string) matches. That is at most the number of kept strings times the grams in the new string. When every string shares common grams, it is still quadratic over the stream.

**Complexity:** Let $L$ be the length of the new string, $s$ the gram size, $G \le \max(1, L - s + 1)$ its number of distinct grams, and $P$ the total length of the id lists that it touches. Times are expected, because they rely on hashing.

| Function | Time per item | Memory |
|---|---|---|
| `dedupe_exact` | $O(L)$ | all distinct strings |
| `dedupe_near` | $O(Ls + P)$, with $P \le AG$ | kept strings, each distinct gram once at up to $s$ characters, and one id per (gram, kept string) pair |
| `dedupe_near_by_edits` | $O(L \cdot L')$ for each kept string of length $L'$ that passes the length check | all kept strings |
| `dedupe_exact_bounded` | $O(L)$ | at most `capacity` strings, plus one for a moment |

**Variants:**

- **A. Edit-based score:** The standard edit-distance table needs only one row, so memory is the shorter length. The difference in lengths is a lower bound on $d$, so the score is at most $\text{short} / \text{long}$. Kept strings are grouped by length, and a whole group is skipped when that bound is below the threshold. This measure suits short strings with typos. `"color"` and `"colour"` score 5/6 here, but only 0.4 with grams of size 3.
- **B. Fixed memory:** An ordered dictionary holds the remembered strings from oldest to newest. A repeat moves to the newest end, and an overflow removes the oldest one. The output can now contain a repeat, but only of a string that was forgotten. A drop is still correct, because each remembered string did appear earlier.

**Follow-ups:**

1. **Exact against fuzzy cost:** The exact check hashes the string once and does an expected $O(1)$ lookup. Equality has a single key, so a hash can find it. Similarity has no single key, and it is not transitive, so a new string can match any kept string. The fuzzy check therefore grows with the kept strings that look somewhat alike. I run the exact check first so that plain repeats never pay the fuzzy cost.
2. **Fixed memory for Part 1:** An exact answer is not possible with a fixed number of bits on an endless stream of unbounded distinct strings. Two different sets of past strings must lead to different memory states. If they shared a state, a string in only one of the sets would get the same answer in both cases, and one answer would be wrong. Over a universe of $U$ possible strings there are $2^U$ such sets, so $U$ bits are needed. There are three ways to relax this. A window such as Variant B lets old repeats through. A Bloom filter sometimes drops a new string, and it never passes a repeat. At a fixed size it fills up on an endless stream, so in the end it drops almost every new string unless I reset or rotate it. Storing a 128-bit hash of each string cuts the memory per string but still grows, and it has a tiny chance of a wrong drop.
3. **Hundreds of millions of documents:** I would use MinHash with locality-sensitive hashing. For one random hash function, two gram sets have the same minimum with probability equal to their score $s$. I compute 100 minimums and split them into $b = 20$ bands of $r = 5$. Two documents become candidates when one whole band matches, which has probability $1 - (1 - s^r)^b$ under independent hashes. That is about 0.9996 at $s = 0.8$, 0.47 at $s = 0.5$ and 0.047 at $s = 0.3$. I then compute the true score for each candidate, so no wrong drop occurs. The cost is a few missed near-duplicates.
4. **Common grams:** Prefix filtering keeps the answer exact. Fix one global order of grams, with rare grams first. A pair that reaches threshold $t$ shares at least $k = \lceil t \cdot |X| \rceil$ grams, because the union is at least $|X|$. So index and probe only the first $|X| - k + 1$ grams of each string. Take the first shared gram in the global order. At least $k - 1$ other shared grams come after it in $X$, so it lies inside the prefix of $X$. The same argument holds for $Y$, so the two prefixes meet. In a stream the gram frequencies are not known in advance, so I would fix the order from an earlier sample. Any fixed order is correct, and a good one is only faster. The rounding needs care, because `0.07 * 100` is `7.000000000000001` in floating point and its ceiling is 8.
5. **Case, spaces and Unicode:** I would compare a normalized key and output the original string. The key could apply Unicode NFKC, then `casefold()`, and then collapse runs of spaces. This is a product choice, because case matters in code and in some names.
6. **Measure and threshold:** Edits suit short strings with typos. Character grams suit medium strings, and word grams suit documents. Embeddings catch paraphrases, but they can merge two texts that differ in one key number. I would label a few hundred pairs, plot precision and recall against the threshold, and choose by the cost of each error. A wrong drop loses content, and a missed duplicate only shows a repeat.
7. **Many machines:** For exact repeats, route each string by its hash, so all copies reach the same machine. For near-duplicates, route by MinHash band, so one string goes to several machines and any of them can report a candidate. The rule "compare with kept strings only" depends on order. A distributed version needs one sequence number per string and a single final decision, or it must accept that the output can vary slightly.

**Pitfalls:**

- Similarity is not transitive, so the output depends on the order. Do not promise groups. If the interviewer wants groups, that is a clustering problem.
- Comparing with dropped strings changes the result. A chain of small edits would then drop everything after the first string.
- Threshold 1 does not mean equal strings. `"aaa"` and `"aaaa"` have the same gram set.
- Short strings need a rule. Without one, their gram sets are empty and the score divides by zero.
- The expression `1 - 9 / 10` is slightly below 0.1 in floating point. Computing `(10 - 9) / 10` as one division gives exactly the float `0.1`, so ties work for thresholds written as short decimals.
- Reading `postings[gram]` on a `defaultdict` creates an empty list for every unknown gram. Use `.get` so that dropped strings leave nothing behind.
- A generator function checks its arguments only at the first `next()`. The public functions here check first and then return the generator.

**How to say it in the interview:**

1. "I will confirm the measure, the tie rule, and that I compare only with strings I kept."
2. "Part 1 is a hash set inside a generator. It is linear in the input, and it works on an endless stream."
3. "For Part 2 I start with a scan over the kept strings. It is slow, and I will use it as the reference in my tests."
4. "A string that shares no gram scores zero, so I index grams and count shared ones. The answer stays exact."
5. "I test the tie, the chain of three similar strings, short strings, and a random comparison with the scan."
6. "At a much larger scale I would find candidates with MinHash bands and then check the true score. That trades a small loss in recall for speed."
