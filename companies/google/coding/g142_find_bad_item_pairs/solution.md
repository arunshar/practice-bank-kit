# g142 solution: Find every bad pair with few runTest calls

**Clarifying questions:**

- Can one item be in several bad pairs? The source says yes, and it changes the method.
- Do I know the number of bad pairs $K$? I assume not.
- Is the cost the number of calls, whatever the size of the set? I assume yes.
- Is the test always right? I assume yes, and follow-up 5 drops this.

Think of the items as points and of the bad pairs as hidden edges. A call asks whether any edge lies inside a set of points.

**Brute force:** Call `runTest` on every pair. This takes $N(N-1)/2$ calls. For $N = 1{,}000$ that is 499,500 calls, even when only one pair is bad.

**First step, find one bad pair:** Test the full set. If it fails, look at growing prefixes of the item list. Once a prefix fails, every longer prefix fails too, so binary search finds the shortest failing prefix. Its last item $b$ must be in a bad pair, because the prefix passes without it. Now keep $b$ and run the same search for the shortest prefix that fails together with $b$. Its last item $a$ gives the pair $(a, b)$. For $N \ge 2$ this takes at most $1 + 2 \lceil \log_2 (N-1) \rceil$ calls.

**The source's sketch for all pairs:** After finding $(a, b)$, continue on the set without $a$ and on the set without $b$. Removing both at once would hide a pair such as $(a, c)$. Every other bad pair avoids $a$ or avoids $b$, so the sketch is correct. The test file holds this sketch as `branching_sketch`. It skips a set that it has already searched, and it counts its calls.

The page states $O(K \log N)$ calls for $K$ bad pairs. That bound can be reached, but this sketch does not reach it. With $K$ bad pairs that share no items, both branches still hold all the other pairs, so the work can double with every pair.

| Disjoint bad pairs among 64 items | Branching sketch | Method below |
|---|---|---|
| 2 | 27 calls | 23 calls |
| 5 | 303 calls | 41 calls |
| 10 | 11,119 calls | 67 calls |

**Optimal approach:** Split the items in half, solve each half, and then find the bad pairs that cross from one half to the other.

1. Test the block. If it passes, it holds no bad pair, so stop.
2. Otherwise solve the left half and the right half in the same way. All bad pairs inside each half are now known.
3. Use those known pairs to divide each half into clean groups. A clean group holds no bad pair. Take the items in order, and put each one into the first group that holds none of its known bad partners.
4. Test the union of each left group with each right group. Both groups are clean, so a failure means that a bad pair crosses between these two groups.
5. For a failing pair of groups, cut the larger group in half and test each part with the other group. Keep going only where a test fails. When both sides have one item, that is a bad pair.

Two kinds of calls can be skipped. In step 5, if the first part passes, the second part must fail. In step 4, if each half is a single clean group, their union is the block, and it has already failed.

**Why it is correct:** Every bad pair lies inside exactly one smallest block of the splitting. In that block its two items are in different halves, so they are in one left group and one right group. That union fails, and step 5 follows each failing part down to single items. A reported pair is always bad, because it is a set of two items that fails.

**Why it is optimal:** The method uses $O(1 + K \log N)$ calls, and counting shows that this is close to the best possible.

- *Upper bound:* Let $L = \lceil \log_2 N \rceil$ be the number of splitting levels. Blocks on one level do not overlap, so at most $K$ of them fail.
  - *Blocks:* Each failing block causes at most two more block tests, which adds up to at most $1 + 2KL$.
  - *Groups:* Let $u$ and $v$ be the numbers of bad pairs inside the two halves. Any two groups of one half have a known bad pair between them, so $g$ groups need at least $g(g-1)/2$ pairs. This gives at most $1 + \sqrt{2u}$ and $1 + \sqrt{2v}$ groups, and their product is at most $2 + 2(u + v)$. One level therefore needs at most $4K$ such tests.
  - *Crossing pairs:* Each bad pair is found at one block. Cutting two groups down to single items takes at most $2L$ steps with at most two tests each, which is at most $4KL$ in total.
  - *Sum:* The total is at most $1 + 10KL$. The tests check this limit on all cases with up to 5 items and on random larger ones.
- *Lower bound:* Each call gives one bit. There are $M = N(N-1)/2$ pairs, so $\binom{M}{K}$ answers are possible, and some case needs at least $\log_2 \binom{M}{K} \ge K \log_2 (M/K)$ calls. When $K$ is at most about $N$, this is also proportional to $K \log N$.

**Complexity:** There are $O(1 + K \log N)$ calls. Building the sets takes $O(N)$ time for each call, so the program's own expected time is $O(N (1 + K \log N))$, apart from the time inside `runTest`. Space is $O(N + K)$. The recursion is at most $L + 1$ deep.

These are measured calls for $N = 1{,}000$, over five seeded random cases for each $K$.

| $K$ | Fewest | Most | Information lower bound |
|---|---|---|---|
| 1 | 27 | 34 | 19 |
| 5 | 122 | 140 | 88 |
| 20 | 430 | 458 | 318 |

**Variants:**

1. **Find any one bad pair:** This is the first step above.
2. **No item is in two bad pairs:** Removing both items is now safe. Find one pair, remove both items and repeat until a test passes. This takes at most $K + 1 + 2K \lceil \log_2 N \rceil$ calls.
3. **Single bad items:** This is two-stage pooled testing, known from Dorfman and from pooled COVID tests. Healthy pools are cleared with one test. For 8 items and 1 bad item, the counts are:

| Pool size | Pool tests | Retests | Total |
|---|---|---|---|
| 1 | 8 | 0 | 8 |
| 2 | 4 | 2 | 6 |
| 3 | 3 | 2 or 3 | 5 or 6 |
| 4 | 2 | 4 | 6 |
| 8 | 1 | 8 | 9 |

If exactly one item is known to be bad, halving finds it with 3 calls. The gain of the two-stage method is that all pool tests can run at the same time.

**Follow-ups:**

1. **Quick estimate:** One pair costs about $2 \log_2 N$ calls, so $K$ pairs cost a small multiple of $K \log_2 N$. For $N = 1{,}000$ and $K = 20$, $K \log_2 N$ is about 200. I measured 430 to 458 calls, and testing all pairs takes 499,500.
2. **A much better method:** The lower bound says no for a small $K$. Only the constant factor can improve.
3. **Almost every pair is bad:** When $K \log N$ is near $N^2$, pools almost always fail and teach little. Pairwise testing of 64 items uses 2,016 calls. My method uses 2,047 calls when every pair is bad, and 2,753 calls on one random case where 984 pairs are bad. I would test a random sample of pairs first, and switch to pairwise testing when a large share of them is bad.
4. **Parallel calls:** All blocks on one level can be tested in the same round. The crossing step has $O(\log N)$ rounds for each level, so the whole method needs $O(\log^2 N)$ rounds. Two-stage ideas use more calls and fewer rounds.
5. **Wrong answers sometimes:** Repeat each call and take the majority. If each answer is wrong with a fixed probability below one half, and the errors are independent, then $O(\log(T/\delta))$ repeats for each of $T$ calls keep the total failure chance below $\delta$. Testing each reported pair again on its own is a cheap last check.
6. **Bad groups of three:** The prefix search still works, because a failing set stays failing when items are added. Find the shortest failing prefix, and keep its last item. Repeat twice, and keep all the items found so far in every test. Three binary searches give one bad group.

**Pitfalls:**

- **Removing both items of a found pair:** When 1 is bad with 2 and also with 3, removing 1 and 2 hides the pair (1, 3).
- **Only searching inside the halves:** When both halves pass, the bad pair crosses the cut. Plain halving for single bad items has no such case, so a copied solution misses it.
- **Testing groups that are not clean:** If a group already holds a known bad pair, its test always fails and teaches nothing. Step 3 exists for this reason.
- **Claiming $O(K \log N)$ for the branching version:** Say that it can double with each pair, or use the method above.
- **Testing single items or repeating a set:** Both waste calls. The tests confirm that my method does neither.

**How to say it in the interview:**

1. "I want to beat $N^2/2$ calls. One failing test on a large set tells me little, so I will use passing tests to remove many pairs at once."
2. "To find one bad pair, I binary search for the shortest failing prefix. Its last item is in a bad pair. A second binary search finds its partner. That is about $2 \log_2 N$ calls."
3. "For all pairs I cannot remove both items, because they can be in other bad pairs."
4. "I solve each half, and then look for pairs that cross. I first divide each half into groups with no known bad pair, so a failing union can only mean a crossing pair."
5. "Each bad pair costs $O(\log N)$ calls, so the total is $O(K \log N)$. For a fixed $K$, the number of possible answers grows like $N^{2K}$, and each call gives one bit, so this is the right order."
6. "I will test no bad pairs, a shared item, a pair that crosses the middle, and the case where every pair is bad."
