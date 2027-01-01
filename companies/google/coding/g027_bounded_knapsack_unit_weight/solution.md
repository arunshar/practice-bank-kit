# g027 solution: Bounded knapsack with unit weights

**Clarifying questions:**

- Can a value be zero or negative? I assume yes, and such types are never taken in the base problem because underfilling is allowed.
- Must the knapsack be filled exactly, or is "at most W" enough? The base problem uses "at most W", and the exact version is variant 4.
- How large are `n`, the counts and `W`? If `W` reaches $10^9$ or more, any $O(W)$ table is ruled out.
- Do you want only the total value, or also the chosen copies?
- Is the input already sorted by value? If so, a single linear pass is enough.

**Brute force:** Treat it as a bounded knapsack and fill a DP table. Let `best[c]` be the top value with at most `c` copies. Processing each type with binary splitting costs $O(n \cdot W \cdot \log C)$, and a plain per-copy loop costs $O(W \cdot \sum c_i)$. A memoized search over (type index, remaining capacity) has the same $O(n \cdot W)$ state count. Trying every count vector costs $\prod (c_i + 1)$ and is only useful as a test oracle.

**Optimal approach:** Every copy weighs 1, so every slot in the knapsack is the same as every other slot. The knapsack therefore holds the `W` most valuable copies, and the problem becomes "sum the top `W` elements of a multiset" in which each type is a value with a multiplicity. The simple version sorts types by value in decreasing order and takes `min(count, room)` copies from each until the room runs out, which costs $O(n \log n)$. The linear version uses a weighted quickselect. Pick a random pivot value, then split the types into values above, equal to and below the pivot. If the copies above the pivot already cover the room, recurse on that side only. Otherwise take all of them, take as many pivot copies as still fit, and recurse on the side below with the smaller room. Each round keeps one side, so the expected work is $n + n/2 + n/4 + \dots = O(n)$.

**Why it is optimal:** Exchange argument for the greedy step: suppose an optimal packing skips a copy of value `a` and takes a copy of value `b < a`. Swapping them keeps the weight the same and raises the value by `a - b > 0`, which contradicts optimality. So some optimal packing takes the top `W` positive copies. For the time bound, any algorithm must read every type at least once, because an unread type could hold the largest value. That gives an $\Omega(n)$ lower bound, and quickselect meets it in expectation. Median-of-medians pivots make it worst-case $O(n)$ as well.

**Complexity:** The quickselect version takes expected $O(n)$ time and $O(n)$ extra space in this list-building implementation. An in-place partition brings the extra space down to $O(1)$ plus the recursion, which becomes a loop here. The sort version takes $O(n \log n)$ time and $O(n)$ space. The DP takes $O(n \cdot W \cdot \log C)$ time and $O(W)$ space. None of the fast versions depend on `W` or on the counts.

**Variants:**

- **Return the choice:** `choose_copies` runs the same quickselect but returns a threshold value `t` and the number of copies to take at `t`. Types above `t` are taken in full, and the copies at `t` are handed out across tied types in input order. One subtle bug appears here. When quickselect narrows to the high side and that side then fits completely, the cut is the smallest value left in the narrowed set. It is not "take everything", because the low side was discarded earlier. A regression test covers this case.
- **Equal non-unit weights:** If every copy weighs `k`, exactly $\lfloor W / k \rfloor$ copies fit, so call the base solution with that capacity.
- **Many capacity queries:** Sort the positive types once, build prefix sums of copies and of value, and answer each query with one binary search. The build costs $O(n \log n)$, and each query costs $O(\log n)$. This beats rerunning quickselect once the number of queries exceeds about $\log n$.
- **Exactly W copies:** Keep negative and zero values, since you may be forced to take them. Return `None` when fewer than `W` copies exist. Otherwise the answer is still the sum of the top `W` copies, and the same quickselect applies.
- **General weights:** Greedy by value fails, because one copy of value 10 and weight 2 loses to two copies of value 6 and weight 1 when `W = 2`. Greedy by value per weight also fails. With `W = 4`, it takes one copy of value 7 and weight 3, and then neither of two copies of value 4 and weight 2 fits, although those two copies together are worth 8. Use the bounded knapsack DP with binary splitting in $O(W \cdot \sum_i \log c_i)$, or a monotone-queue DP in $O(n \cdot W)$.

**Follow-ups:**

1. **Greedy proof:** Use the exchange argument above. Any packing that skips a more valuable copy for a less valuable one can be improved by a swap, and weights never change because they are all 1.
2. **Why DP works but wastes time:** The DP is correct for any weights, so it is correct here too. It ignores the fact that all slots are interchangeable, so it spends $O(W)$ work per type to rediscover the sorted order. It also fails outright when `W` is $10^9$.
3. **From $n \log n$ to $n$:** Sorting finds the full order, but we only need the cut point. Quickselect finds the cut by discarding one side per round. Its worst case is $O(n^2)$ with unlucky pivots, which a random pivot makes very unlikely. Median of medians guarantees $O(n)$ with a larger constant. Weighted selection differs from plain quickselect because it compares the room against copy counts on each side, not against the number of types.
4. **Huge counts and W:** The fast versions never loop over copies, so they handle $10^{18}$ directly. In Python the sums are exact. In C++ or Java, value times count can reach $10^{36}$, so use `__int128`, `BigInteger` or a checked multiply.
5. **Streaming with limited memory:** Keep a min-heap of types keyed by value, together with the total copies in the heap. When a new type arrives, push it, then pop or trim the smallest type while the copies above it already cover `W`. The heap holds at most the types that can still matter, and each update costs $O(\log m)$ for heap size `m`. If `W` is large but the number of distinct values is small, a bucket count per value also works.
6. **When it becomes hard:** With arbitrary weights the problem is the bounded knapsack, which is weakly NP-hard. Pseudo-polynomial DP in `W` solves it exactly. For large `W`, use a fully polynomial approximation scheme or branch and bound with the fractional relaxation as the bound.

**Pitfalls:**

- Reaching for the DP first and running out of time when `W` is large.
- Forgetting to skip values at most 0 in the "at most W" version.
- Comparing the room against the number of types on each side when you should compare it against the number of copies.
- Losing the pivot-equal group. Values equal to the pivot must be handled as their own group, or ties cause infinite loops or double counting.
- Mishandling `W = 0`, an empty list or zero counts.
- Overflow in fixed-width languages when value times count is large.
- In the choice variant, marking discarded low-side types as taken when the narrowed high side fits exactly.

**How to say it in the interview:**

1. "Before coding, I notice every copy weighs 1, so all slots are interchangeable. The answer is the sum of the `W` most valuable copies."
2. "The textbook bounded-knapsack DP works in $O(n \cdot W)$, but it is slow and fails when `W` is large, so I will not start there."
3. "Sorting types by value and filling greedily gives $O(n \log n)$. An exchange argument proves it, because swapping a cheaper copy for a skipped richer one always helps."
4. "We only need the cut point, not the full order, so a weighted quickselect gets expected $O(n)$. I compare the room against copy counts on each side of the pivot."
5. "I will handle non-positive values, zero counts, `W = 0` and ties, and I will test against the sort version and a brute force."
6. "If weights differ, greedy breaks and I fall back to the DP. If there are many queries, I precompute prefix sums and binary search."
