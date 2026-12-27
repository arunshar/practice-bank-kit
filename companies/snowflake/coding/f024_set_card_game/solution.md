# f024 solution: Set card game

**Clarifying questions:**

- Can the collection hold two equal cards? I assume yes, and I treat each position as its own card.
- Should I return positions or cards? I return positions `(i, j, k)` with `i < j < k`, in increasing order.
- Does each attribute take exactly three possible values, as in the real game? The fast search needs at most three.
- Is the attribute count fixed at four? I write the code for any count $d$.

**Brute force:**

The validator looks at one attribute at a time and counts the distinct values on the three cards. One distinct value means all the same, and three means all different. Two distinct values break the rule. This takes $O(d)$ time.

To find every set, test all $\binom{N}{3}$ triples with the validator. This takes $O(dN^3)$ time and at most $O(N)$ extra space beyond the output. It has no limit on the number of values, so it is also a good oracle for tests.

**Optimal approach:**

The key insight is that two cards fix the third one. Take one attribute with three possible values. If the two cards agree, the third card must have that same value. If they differ, the third card must have the one value that is left. So a pair needs one exact card, and a hash map can find it.

Arithmetic makes this rule short. Rename the values of each attribute to 0, 1 and 2. Three codes are all the same or all different exactly when their sum is divisible by 3. The sums $3x$ and $0+1+2$ are both divisible by 3. If two codes are $x$ and the third is $y \ne x$, the sum is $2x + y \equiv y - x \not\equiv 0 \pmod 3$. The needed code is therefore $(-a-b) \bmod 3$.

The search then works like the hash map version of three-sum:

1. Fix the first position $i$.
2. Move $j$ from the right end down to $i+1$, and keep a map from each card to its positions to the right of $j$.
3. Compute the needed card, and report every position $k$ that the map holds for it.
4. Add $j$ to the map only after the lookup. This gives $i < j < k$, so each group appears once.

Both $j$ and $k$ are visited from right to left. Reversing the groups found for each $i$ gives increasing order without a sort.

**Why it is optimal:**

Any algorithm must write its output. Consider the full deck of $N = 3^d$ distinct cards. Every pair of different cards has exactly one third card, and that card differs from both. Each set contains three pairs, so the deck has $N(N-1)/6$ sets. The real deck of 81 cards has 1080. The output alone needs $\Omega(N^2)$ time on these inputs. The search takes $O(dN^2)$ time, so it is within a factor $d = \log_3 N$ of the bound on these decks. For a fixed $d$, distinct cards run out at $N = 3^d$, so larger collections must repeat cards. With at most $3^d$ kinds of card, one kind then has at least $N/3^d$ copies. The output is therefore cubic in $N$, and the search time matches it. This argument covers listing the sets. It does not cover the easier question of whether one set exists.

**Complexity:**

Let $R$ be the number of groups in the output.

| Function | Time | Extra space |
|---|---|---|
| `is_set` | $O(d)$ | $O(1)$ |
| `find_sets_basic` | $O(dN^3)$ | $O(N)$ for the list of positions, beyond the output |
| `find_sets` | $O(dN^2 + R)$ expected | $O(dN)$, beyond the output |

The time of `find_sets` is expected because it uses hashing. With distinct cards, each pair has at most one match, so $R \le N(N-1)/6$ and the total is $O(dN^2)$. With many equal cards, $R$ can be cubic. For example, $N$ equal cards give $\binom{N}{3}$ groups, and any listing algorithm must write all of them.

**Variants:**

- **Any number of attributes:** The code never uses the number four. The validator walks over the attributes, and the search uses a tuple of $d$ codes as the map key.

**Follow-ups:**

1. **Find every set:** Run the validator on every triple of positions from `combinations(range(N), 3)`. The triples come out in increasing order. Write this version in two or three minutes, then use it to check the faster one.
2. **Improve $O(N^3)$ to $O(N^2)$:** Fix two cards, compute the third, and look it up in a hash map, as above. The map holds only positions to the right of $j$, so no duplicate removal is needed.

These extra questions are not in the source, but an interviewer could ask them:

- **What if an attribute has more than three values?** Two different values then leave several choices for the third, so the pair no longer fixes one card. A lookup for every choice could need up to $(v-2)^d$ probes for $v$ values. The brute force still works, and `find_sets` raises `ValueError` so that it never returns a wrong answer.
- **What if only the number of sets matters?** Count each distinct card. A card with $c$ copies gives $\binom{c}{3}$ groups. Three different cards that form a set give the product of their counts. This takes $O(dU^2)$ time for $U$ distinct cards, even when the list itself would be cubic.
- **What if we only need to know whether a set exists?** Stop at the first match. For the real four-attribute deck, it is a known result that 20 distinct cards can avoid a set and 21 cannot.

**Pitfalls:**

- The hour held a second problem. A candidate who polishes the triple scan may only have time to describe the faster version, so move to it early.
- A plain hash set of cards fails in two ways. It can report the same group three times, and it can match a card with itself when a pair is made of equal cards.
- Adding `j` to the map before the lookup lets one card be used twice when `cards[i] == cards[j]`.
- The sum rule works only on the codes 0, 1 and 2. The raw numbers 1, 1 and 4 add up to 6, but they do not form a valid attribute.
- An attribute may show only two values in the collection. The needed code 2 then matches no card, which is correct.

**How to say it in the interview:**

1. "I will restate the rule: for each attribute, exactly two equal values is the only failure. May I assume three values per attribute, and can cards repeat?"
2. "The validator counts distinct values per attribute and rejects a count of two. It works for any number of attributes."
3. "For all sets, I first write the triple scan in $O(N^3)$. I will keep it as a test oracle."
4. "Any two cards fix the third one. I compute that card and look it up in a hash map, which brings the search to $O(N^2)$."
5. "I add each position to the map after its lookup, so every group appears once and equal cards are handled."
6. "I test all-same, all-different and two-same attributes, then equal cards, then random hands against the scan. A full deck has $N(N-1)/6$ sets, so no method can list them in fewer than about $N^2$ steps in the worst case."
