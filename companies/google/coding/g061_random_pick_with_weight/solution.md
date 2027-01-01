# g061 solution: Random Pick with Weight

**Clarifying questions:**

- Are all weights positive integers, or can a weight be zero or a float? A zero weight means that index must never be returned.
- How many picks happen per build? That ratio decides between prefix sums and the alias method.
- Can the weights change after construction?
- Do you want a seeded random source so I can write reproducible tests?
- Should `locate(target)` use targets from 1 to total, as the practice version says?

**Brute force:**

Expand the weights into a list where index `i` appears `w[i]` times, then pick a uniform element. For `w = [1, 3]` the list is `[0, 1, 1, 1]`. Each pick is $O(1)$, but build time and memory are $O(\sum w)$, which reaches $10^9$ under these constraints. A second brute force keeps prefix sums and scans them linearly, which costs $O(n)$ per pick.

**Optimal approach:**

Build the prefix sums `prefix[i] = w[0] + ... + w[i]`. Picture the integers 1 to `total` laid out on a line. Index `i` owns the block from `prefix[i-1] + 1` to `prefix[i]`, and that block holds exactly `w[i]` integers. Draw one integer `t` uniformly from `[1, total]`. The owner of `t` is the first index whose prefix sum is at least `t`. The prefix array is strictly increasing because every weight is positive, so a lower-bound binary search (`bisect_left`) finds that owner in $O(\log n)$. The probability of index `i` is its block size over the line length, which is $w_i / \sum w$. The `locate(target)` method is the same search with the random draw removed.

For `{"w": [1, 3], "targets": [1, 2, 3, 4]}`, the prefix array is `[1, 4]`. Target 1 lands at index 0, and targets 2, 3 and 4 land at index 1, so the output is `[0, 1, 1, 1]`.

**Why it is optimal:**

Any method must read all `n` weights at least once, so the build needs $\Omega(n)$ time. A comparison-based search over sorted prefix sums needs $\Omega(\log n)$ comparisons in the worst case, because it must tell `n` possible answers apart. So prefix sums plus binary search are optimal within the comparison model. The alias method beats $O(\log n)$ per pick only because it uses random array indexing in place of comparisons.

**Complexity:**

Build takes $O(n)$ time and $O(n)$ space. Each `pickIndex()` or `locate()` call takes $O(\log n)$ time and $O(1)$ extra space. For 10000 calls on 10000 weights this is about 140000 comparisons.

**Variants:**

- **Variant A, one-based targets:** Draw from `[1, total]` with `randint(1, total)` and search with `bisect_left` (first `prefix[i] >= t`). This is `WeightedPicker` in `solution.py`.
- **Variant B, zero-based targets:** Draw from `[0, total)` with `randrange(total)` and search with `bisect_right` (first `prefix[i] > t`). This is `ZeroBasedPicker`. The two conventions agree because zero-based target `t` matches one-based target `t + 1`, and the tests check that for every target.
- **Variant C, deterministic `locate`:** The function is the search step alone. The function `solve_locate` handles the practice-page JSON protocol.

**Follow-ups:**

1. **Weights change between picks:** Store the weights in a Fenwick tree (binary indexed tree). A point update costs $O(\log n)$. A pick uses Fenwick binary lifting, which walks down powers of two and subtracts subtree sums until it finds the first prefix sum that reaches the target. That walk is also $O(\log n)$. See `DynamicWeightedPicker`. Rebuilding plain prefix sums after each update would cost $O(n)$.
2. **Many more picks than builds:** Use Vose's alias method. Scale each weight by `n`, so the average bucket height equals `total`. Pair each underfull bucket with an overfull one so that every bucket holds at most two indices. A pick draws a bucket uniformly and then flips one biased coin, so it costs $O(1)$. The build stays $O(n)$. My code keeps the thresholds as integers out of `total`, which avoids floating-point drift. See `AliasPicker`. Its weakness is that one weight change forces an $O(n)$ rebuild.
3. **Floating-point weights:** Draw `u = random() * total` from $[0, total)$ and search for the first prefix strictly greater than `u`. Rounding can make `u` equal the last prefix sum, so clamp the result to `n - 1`. See `FloatWeightedPicker`. Very small weights next to huge ones can lose precision in the running sum. Summing the weights in ascending order usually reduces that loss, as long as each original index stays beside its weight. Kahan summation keeps the original order and limits the accumulated error, but a tiny weight right after a huge prefix can still round to an empty block.
4. **Testing a randomized function:** Make the random source injectable and seeded. Test the deterministic core (`locate`) exhaustively against a brute force for every target. Then run a frequency check with a tolerance of a few standard deviations. For 40000 draws at $p = 0.75$ the standard deviation of the observed rate is about 0.002, so a tolerance of 0.01 rarely fails by chance. A chi-squared test is the formal version of that check.
5. **`k` distinct indices without replacement:** Give each index the key $u_i^{1/w_i}$ with $u_i$ uniform in $(0, 1)$, and keep the `k` largest keys (the Efraimidis–Spirakis method). This matches drawing one index at a time and renormalizing. It costs $O(n \log k)$ with a heap. My code uses $\ln(u_i) / w_i$, which orders the keys the same way and avoids underflow. See `sample_without_replacement`.
6. **Weights arrive as a stream:** Keep one candidate and a running total. When an item with weight `w` arrives, add `w` to the total and replace the candidate with probability `w / running_total`. Induction shows each item survives with probability `w_i / total`. Memory is $O(1)$. See `stream_weighted_sample`.

**Pitfalls:**

- Mixing conventions is the classic bug. A draw from `[0, total)` paired with a `>=` search maps target 0 to index 0 for free, so index 0 gains one extra slot. The last index loses a slot, because no draw ever reaches `total`.
- `random.randint(a, b)` includes both ends, while `random.randrange(n)` excludes `n`. Confusing them creates the same off-by-one.
- An exact-match binary search fails because most targets fall inside a block and never equal a prefix sum.
- A hand-written binary search can loop forever when `lo = mid` is used with `mid = (lo + hi) // 2`. Use `hi = mid` and `lo = mid + 1`.
- In Java or C++, a total up to $10^9$ fits in a 32-bit int, but a larger limit would overflow. Use a 64-bit type for the prefix sums.
- A single weight must always return index 0, and equal weights must split targets evenly. The tests cover both cases.
- The record's example (`[0, 1, 1, 1]` for targets 1 to 4) is correct, so no example needed explaining away.

**How to say it in the interview:**

1. Restate the goal as "return `i` with probability `w[i]` over the total." Ask whether weights are positive integers and whether they change.
2. Give the brute force of repeating each index `w[i]` times. Point out that it needs $O(\sum w)$ memory, which can reach $10^9$.
3. Describe the number line from 1 to `total`, where index `i` owns `w[i]` consecutive integers. Say that a prefix-sum array marks the block ends.
4. State the convention aloud: draw from `[1, total]` and find the first prefix sum `>= t` with a lower-bound search. Then code it in about ten lines.
5. Walk the `[1, 3]` example through `locate` to show the output `[0, 1, 1, 1]`. Give the cost as $O(n)$ build and $O(\log n)$ per pick.
6. Offer the follow-ups before the interviewer asks: a Fenwick tree for updates, the alias method for $O(1)$ picks, and seeded frequency tests.
