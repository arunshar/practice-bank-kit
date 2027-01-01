# g023 solution: Sliding-window average after removing the K largest values

**Clarifying questions:**

- Do duplicates count by occurrence? (Assume yes. Two copies of the max with `k = 1` drop one copy.)
- Is `0 <= k < w <= n` guaranteed, or should I validate it? (Assume guaranteed, and validate cheaply anyway.)
- What output precision is needed, and can sums overflow 64 bits? (Six decimals. Sums reach about $2 \times 10^{14}$, which fits in 64 bits, and Python ints are exact anyway.)
- Is the whole array known in advance, or do values arrive as a stream? (The base version is offline. The follow-up is a stream.)
- Are values integers? (Yes, from $-10^9$ to $10^9$.)

**Brute force:** For every window, copy it, sort it, drop the last `k` items, and average the rest. This costs $O((n - w + 1) \cdot w \log w)$ time and $O(w)$ extra space. With $n = 2 \times 10^5$ and $w = 10^5$, there are about $10^5$ windows of $10^5$ items each, so sorting them costs more than $10^{11}$ operations. That is far too slow.

**Optimal approach:** Each answer equals (sum of the window minus the sum of its `k` largest) divided by `w - k`. Equivalently, it is the sum of the `w - k` smallest values divided by `w - k`. Sliding the window changes only two items: one value enters and one value leaves. So the solution needs a structure that supports insert, delete and "sum of the m smallest" in logarithmic time.

Two structures do this well.

1. **Two multisets (the reporter's approach):** Keep `top`, which holds the `k` largest items, and `rest`, which holds everything else, with a running sum for each. Every value in `top` is at least every value in `rest`. To insert, put the value into `rest`, move the largest item of `rest` into `top`, and move the smallest item of `top` back if `top` now holds more than `k` items. To delete, remove the item from whichever side holds it, and then refill `top` from the max of `rest` if `top` fell below `k`. The answer is `rest_sum / (w - k)`. In Python there is no ordered multiset, so each side is a heap with lazy deletion. Each item is a `(value, index)` pair, which makes duplicates distinct, and a dictionary records which side currently owns each live index.
2. **Fenwick trees over compressed values (offline):** Sort the distinct values and map each to a rank. Keep two Fenwick trees indexed by rank, one for counts and one for sums. A binary descent over the count tree finds how far the `m` smallest values reach, and it collects their sum on the way. The final value is only partly used, so the code adds `(m - taken)` copies of it. This handles duplicates with no special case.

The key insight is the same in both: you never need the window sorted. You only need the boundary between the `k` largest and the rest, plus a running sum on one side.

**Why it is optimal:** Reading the input already costs $\Omega(n)$. For general `k`, the answer depends on order statistics of each window. For the related sliding median, a comparison-model lower bound of $\Omega(n \log w)$ is known, and a similar argument is plausible here, but I would not claim a proof in the interview. Two special cases are cheaper. With `k = 0` a running sum gives $O(n)$, and with `k = w - 1` the answer is the sliding minimum, which a monotonic deque finds in $O(n)$. So the right claim is that $O(n \log w)$ with heaps, or $O(n \log n)$ with a Fenwick tree, is the standard bound for general `k`, and that it is optimal for comparison-based methods in the median-like cases.

**Complexity:** The Fenwick version runs in $O(n \log n)$ time and uses $O(n)$ space for the compressed values and the trees. The heap version runs in $O(n \log w)$ amortized time. It keeps $O(w)$ live items, and it rebuilds a heap whenever stale entries outnumber live ones, so its memory also stays $O(w)$. Without that rebuild, stale entries that never reach the top of a heap could pile up to $O(n)$, which breaks the stream follow-up.

**Variants:**

- **k = 0:** Both structures still work. In the heap version, `top` has capacity 0, so every new value is promoted and immediately demoted, and `rest_sum` is the window sum. A shortcut is a plain running sum in $O(n)$ total time. A common bug divides by `w - k` but forgets that `top` must stay empty.
- **Many duplicates:** Index keys in the heap version and the partial last bucket in the Fenwick version make duplicates correct. Never delete "a value" from a set by value alone, because that can remove the wrong copy or all copies.
- **Trimmed mean (drop k largest and j smallest):** With the Fenwick structure, the kept sum equals `sum_smallest(j + keep) - sum_smallest(j)`, where `keep = w - k - j`. This is `sliding_trimmed_mean` in `solution.py`. With heaps, you would keep three sets (bottom `j`, middle, top `k`) and rebalance at both boundaries.

**Follow-ups:**

1. **Big data and streams:** The offline Fenwick method needs every value up front for compression, so it does not fit a stream. The two-heap structure needs no future knowledge, so `StreamingDropKAverage` wraps it with a `push(x)` method and a deque that remembers what leaves the window. Each push costs $O(\log w)$ amortized, and memory stays $O(w)$ because the heaps are rebuilt when stale entries outnumber live ones. Another stream option is a Fenwick tree over a known value range, or a balanced BST or skip list keyed by `(value, arrival_index)`. For many parallel streams, shard by stream key so each worker owns its windows. If `w` is huge and approximate answers are fine, a quantile sketch such as a t-digest per window bucket gives a bounded-memory estimate.
2. **No ordered multiset available:** Use two heaps with lazy deletion (as here), or a Fenwick tree over compressed coordinates. In C++ a pair of `std::multiset` objects is the direct translation. In Java, a `TreeMap<Integer, Integer>` of counts per side works.

**Pitfalls:**

- A delete by value alone can remove every copy of a duplicated value, but only one copy leaves the window. Key each item by its index.
- After a deletion from `top`, the refill step must run, or `top` ends up with fewer than `k` items.
- Lazy deletion can leave an item stale in one heap after it moves. This code avoids that, because a move always pops the item and only deletions leave stale entries.
- Stale entries that never surface can grow the heaps without bound on a long stream. The code rebuilds a heap when stale entries outnumber live ones.
- Float running sums lose precision near $10^{14}$, so keep integer sums and divide once per window.
- The element that leaves has index `i - w`, so the window that ends at index `i` starts at `i - w + 1`. No average should be emitted before the first full window.
- Three edge cases deserve tests. `w = n` gives one output, `k = w - 1` gives the window minimum, and `w = 1` with `k = 0` returns the array itself.
- The source example checks out by hand, so no reference output needed correction.

**How to say it in the interview:**

1. Restate the task and confirm that duplicates count by occurrence and that `k < w` is guaranteed.
2. Give the brute force (sort each window) and its $O(n w \log w)$ cost, and say why it fails at $n = 2 \times 10^5$.
3. Point out that each slide changes only one entering and one leaving value, so the answer is "running sum of everything except the `k` largest."
4. Describe the two-multiset split with its invariant and running sums, and walk through insert, delete and refill on the example [1, 5, 2, 4, 3].
5. State $O(n \log w)$ time and $O(w)$ space for the heaps, then cover `k = 0`, duplicates and exact integer sums.
6. For the stream follow-up, explain that the heap version already works online, and mention the Fenwick option for a known value range and sketches for approximate answers.
