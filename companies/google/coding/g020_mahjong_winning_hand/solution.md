# g020: Solution notes

**Clarifying questions:**

1. How do the integers map to tiles? How many suits are there, and what is the rank range in each suit?
2. Are honor tiles (winds and dragons) included? I will assume they can form pairs and triplets but not runs.
3. Do flower or season tiles appear? I will assume they do not.
4. Can a tile value appear more than four times, and should I validate input?
5. Do special hands such as seven pairs or thirteen orphans count as wins?
6. If the meld count is two but there are 14 tiles, what happens to the six extra tiles?

**Brute force:**

Try each tile value as the pair, then try every multiset of four melds from the 34 triplets and 21 runs, and compare the result with the hand. There are 55 possible melds, so this checks up to $34 \cdot \binom{58}{4} \approx 1.4 \times 10^7$ combinations. A second brute force tries every way to split the 14 tiles into ordered groups, which is far worse. Both are correct, but they ignore structure.

**Optimal approach:**

Turn the hand into a count array of 34 slots. Then look at the smallest tile that is still present. Some group must contain it, and since it is the smallest remaining tile, it must be the smallest member of that group. Only three groups qualify. The tile can be the pair, it can start a triplet, or it can start a run with the next two ranks of the same suit.

So the recursion has at most three branches at each step. Remove the group, recurse on the smaller counts, and put the group back if the branch fails. The pair is used at most once, and the search succeeds when every count is zero, no melds are left, and the pair has been used.

This gives a full decomposition without guessing about later tiles. It also handles the trap in Example 4, where the first pair choice can fail and a later one succeeds.

The reported approach orders the work a little differently. It tries every tile value that has at least two copies as the pair, removes that pair, and then runs the same smallest-tile search for melds on the remaining 12 tiles. That version tries at most 7 pairs, and each meld search has at most two branches per step, so it is just as fast. Both versions are correct, and the pair-first version is often easier to explain at a whiteboard.

**Why it is optimal:**

Any algorithm must read all 14 tiles, so $\Omega(n)$ time is a lower bound. Our search makes at most five group choices (one pair and four melds), and each choice has at most three branches. So the search tree has at most $3^5 = 243$ leaves and fewer than 400 nodes in total. Each state does a scan over 34 slots. For a fixed hand size this is constant work, so the method matches the lower bound up to a constant. It is also correct because every valid decomposition assigns the smallest tile to one of the three tried groups, so no valid decomposition is skipped.

**Complexity:**

For a hand with $m$ melds, time is $O(n + 3^{m+1} \cdot K)$, where $K = 34$ is the number of tile types and $n = 3m + 2$. With $m = 4$ this is constant. Space is $O(K + m)$ for the count array and the recursion stack.

**Variants:**

For the two-meld version with 14 tiles, add a fourth branch at each step. That branch drops one copy of the smallest tile as an unused leftover. The search now ends with success as soon as the pair and the required melds are found, even if tiles remain. Because the branch count grows, the code memoizes on the tuple of counts, the melds left, and whether the pair is still needed. The number of reachable count states is bounded by the product of $(c_i + 1)$ over the tile types, which is small for 14 tiles.

The exact check also generalizes to any meld count through the `melds` parameter of `is_standard_win`, as long as the hand holds $3m + 2$ tiles.

**Follow-ups:**

**Special hands:** Keep the standard check and add independent checks. Seven pairs needs exactly seven values with count 2, which is one pass over the count array. Thirteen orphans needs every count outside the 13 orphan values to be zero and each orphan value to appear at least once, which also makes the 14th tile an orphan duplicate. `is_winning_hand` returns true if any check passes. This keeps each rule small and easy to test, and new special hands become one more function.

**Waiting tiles:** For 13 tiles, try adding each of the 34 types (skipping a type already held four times) and run the winning check. That costs 34 small searches, which is still well under a millisecond. A faster approach would track partial groups, but it is not needed at this size.

**Scaling question:** If the interviewer asks about many hands, cache results on the count tuple. The number of distinct legal 14-tile hands is large but finite, and real tools precompute per-suit decomposition tables, because suits are independent once the pair location is chosen.

**Pitfalls:**

1. Runs must not cross suits. A check like `t+1` and `t+2` exist will wrongly accept 8m, 9m, 1p unless you require `t % 9 <= 6` and `t < 27`.
2. Honor tiles must never start a run.
3. A greedy rule such as "always prefer a triplet" fails. For example, 111m 23m needs the run 123m plus the pair 11m. You must backtrack.
4. Forgetting to restore counts after a failed branch corrupts later branches.
5. Four copies of a tile are legal and can be split across a triplet and a run.
6. Hands with the wrong size should return false before any search.
7. Seven pairs with four identical tiles is a house-rule question, so ask instead of guessing.

**How to say it in the interview:**

1. Ask about the encoding, honors, flowers and special hands, and state the assumptions out loud.
2. Explain that I will convert the hand to a 34-slot count array, because counts make the groups easy to remove and restore.
3. Give the key insight. The smallest remaining tile must be the pair, start a triplet, or start a run, so the search has at most three branches per step.
4. Code the recursion with clear base cases, restore the counts after each failed branch, and guard runs against suit boundaries and honors.
5. Walk through Example 4 to show backtracking on the pair choice, then state that the search visits fewer than 400 states, which is a constant.
6. Extend to special hands and the two-meld variant by adding independent checks or one extra "skip this tile" branch.

**Note on the source:** The report gave no sample hands or expected outputs, so every example in question.md is constructed and verified by the tests against a brute force.
