# m074: solution

**Clarifying questions:**

- Do equal values take separate places in the result? The base problem says that values may repeat, so I assume that they do.
- Can `k` be 0 or equal to `n`? The stated limits allow both.
- What should happen when `k` is out of range? I raise `ValueError`.
- May I change the input list? I assume that I may not.
- Do you want the values or their positions? An ML round often wants positions, and then the tie rule matters.

**Brute force:** Scan for the maximum, remove it, and repeat this `k` times. The time is $O(nk)$, and a copy of the list takes $O(n)$ space. A full sort takes $O(n \log n)$ time, but the problem forbids it.

**Optimal approach:** Keep a min-heap with at most `k` values. It contains the largest values read up to now, and the smallest of these sits at the root.

1. Return an empty list when `k` is 0.
2. Copy the first `k` values and turn them into a heap in $O(k)$ time.
3. Compare each later value with the root. Replace the root when the new value is larger, and skip the new value otherwise.
4. Sort the heap from largest to smallest and return it.

The key insight is that a new value only has to beat the weakest value that we kept. If it does not, then `k` values at least as large are already in the heap, so we can drop it for good. This is why the heap is a min-heap, although we want the largest values.

On the source example with `k = 3`, the heap first holds 3, 2 and 1. The value 5 replaces 1, the value 6 replaces 2, and the value 4 replaces 3. The result is 6, 5, 4.

**Why it is optimal:** The heap meets the target that the problem states. It is not the fastest method possible in theory, and it is honest to say so.

- Every correct method must read all `n` values when $1 \le k \le n$. An unread value could be larger than everything else, and then it would belong in the result. This gives $\Omega(n)$.
- A method that only compares values must also put the `k` winners in order. There are $k!$ possible orders, so some input needs at least $\log_2(k!)$ comparisons, which is $\Omega(k \log k)$.
- Together these give a lower bound of $\Omega(n + k \log k)$ for comparison methods. Variant 4 reaches it in expected time with $O(k)$ extra space. The heap can lose up to a factor of $\log k$ to it, but the heap is simpler and its worst case is guaranteed.

**Complexity:** Building the first heap takes $O(k)$. Each of the other $n - k$ values costs at most one heap operation, so the scan takes $O(n \log k)$. The last sort takes $O(k \log k)$, which is no larger because $k \le n$. The extra space is $O(k)$. For $k = 1$, read $\log k$ as 1.

**Variants:**

1. **Positions of the best scores:** Store the pair (score, negative position). A smaller position gives a larger pair on a tie, so it is kept and listed first. The time is $O(n \log k)$ and the space is $O(k)$. A NaN score is rejected because every ordering comparison with it is false.
2. **Most frequent values:** Count each value, then run the same heap over the pairs (count, negative value). With $d$ different values, the expected time is $O(n + d \log k)$ and the space is $O(d)$ for the counts.
3. **Sorted shards:** Keep the current head of each shard in a heap, and take the largest head `k` times. With $s$ shards, the time is $O(s + k \log s)$. The code reads at most one value past those that it returns from each shard.
4. **A tighter time target:** Keep a buffer of at most $2k$ values. When it is full, use quickselect to move the `k` largest to the front, and delete the rest. One cut takes $O(k)$ expected time and removes `k` values, so at most about $n/k$ cuts happen. The total is $O(n + k \log k)$ expected time and $O(k)$ space. Unlucky pivots can make one cut cost $O(k^2)$, so the worst case is $O(nk + k^2)$, which is $O(nk)$. Median of medians removes that risk but has a larger constant.

**Follow-ups:**

1. **Stream with unknown n:** The heap method already reads one value at a time and does not need `n`. I would drop the length check at the start, and report the case of fewer than `k` values at the end. After each value the heap holds the current answer, and a query costs $O(k \log k)$ to sort a copy.
2. **k close to n:** Finding the $n - k$ smallest values with a max-heap is cheap, but the output still needs `k` values in order. That ordering costs $O(k \log k)$ for any comparison method. When `k` equals `n`, the task is a full sort, so I would ask whether the ban still makes sense there.
3. **Many machines:** Each machine computes its own top `k` and sends it to one coordinator. A value outside its local top `k` has `k` values at least as large on its own machine, so the global answer does not need it. With $m$ machines, at most $mk$ values move. The coordinator then runs `merge_top_k`. When $m$ is large, a tree of merges keeps any single node from receiving everything. This shortcut does not work for the most frequent values, because a value can be common overall and still miss every local list. Counts must first be grouped by value.
4. **Batch of model scores:** In NumPy I would call `argpartition` along the last axis to select `k` positions per row, then sort only those `k`. In PyTorch I would call `torch.topk`. The tie order needs care, because neither call promises that the smaller position wins.
5. **Input order:** Descending input is the best case, because no value replaces the root after the first `k`. Ascending input is the bad case, because every value replaces it. When different values arrive in random order, value number $i$ enters the heap with probability $k/i$ for $i > k$. The expected number of replacements is therefore about $k \ln(n/k)$, and most values cost one comparison.

**Pitfalls:**

- Reading the root when `k` is 0 fails on an empty heap, so that case comes first.
- A max-heap of all `n` values uses $O(n)$ space and breaks the space target.
- The heap list is not in sorted order. Return it only after sorting.
- Python slices hide a bad `k`. For example, `ordered[:-1]` returns almost everything, so check the range first.
- `heapq.nlargest(k, nums)` solves the base problem in one line. Mention it, and then write the heap yourself.
- A hidden full sort still returns correct values. Two tests look for it: one counts comparisons on random input, and one measures the peak memory for a small `k`.

**How to say it in the interview:**

1. "I will confirm the rules first. Duplicates take separate places, `k` may be 0, and I should not sort the whole list."
2. "The simple method takes the maximum `k` times, which costs $O(nk)$."
3. "I only need to remember the best `k` values so far. A new value matters only if it beats the weakest one, so I keep a min-heap of size `k`."
4. "I will code it with `k = 0` first, then the scan, then a sort of the `k` kept values."
5. "I will trace 3, 2, 1, 5, 6, 4 with `k = 3`, and then test duplicates, negatives and `k` equal to `n`."
6. "The time is $O(n \log k)$ and the space is $O(k)$. If `k` is large, a buffer of $2k$ values with quickselect brings the expected time to $O(n + k \log k)$."
