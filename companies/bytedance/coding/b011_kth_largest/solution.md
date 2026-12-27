# b011 solution: K-th largest value without a heap

**Clarifying questions:**

- Is the target expected O(n) or worst-case O(n)? Ask this first, because the reported interviewer was not satisfied with a quicksort-style answer.
- Do equal values count separately? This solution assumes that they do.
- May I reorder the input, or should I work on a copy?
- Can `k` be out of range, and can the array be empty? This solution raises `ValueError` in both cases.
- Do the values lie in a small range? If they do, counting is simpler.

**Brute force:** Sort the array from large to small and return index $k-1$. This takes $O(n \log n)$ time. It does more work than needed, because it orders every item and we need only one position.

**Optimal approach:** Use quickselect. Pick a random pivot and split the array into three blocks: larger than the pivot, equal to it, and smaller than it.

The key insight is that one split tells us the final position range of the pivot. The larger block fills the first positions, and the equal block comes next. If index $k-1$ falls inside the equal block, the pivot is the answer. Otherwise the answer lies in exactly one of the other two blocks, so we drop everything else. Quicksort must continue on both sides, and quickselect continues on only one.

During the split, the array holds four regions:

| Region | Contents |
|---|---|
| `lo .. first_equal - 1` | larger than the pivot |
| `first_equal .. scan - 1` | equal to the pivot |
| `scan .. last_equal` | not read yet |
| `last_equal + 1 .. hi` | smaller than the pivot |

The pivot value itself is in the range, so the equal block is never empty. The remaining range therefore shrinks on every pass, and the loop ends.

To get a worst-case guarantee, replace the random pivot with the median of medians. Split the range into groups of five, take the median of each group, and select the median of those medians with the same routine. That pivot leaves at most about 70 percent of the items.

**Why it is optimal:** Any algorithm that is correct on every input must read all $n$ items in the worst case.

Take an input of distinct integers with $n \ge 2$, and suppose the algorithm returns an answer without reading item $x$. The run is the same for every value of $x$. Set $x$ above all the other items, and then set it below all of them. The k-th largest value differs between these two inputs, because $x$ takes the first position in one and the last position in the other. The algorithm returns the same value both times, so it is wrong on one of them. Reading all items costs $\Omega(n)$, and the algorithms here match that bound up to a constant factor. Quickselect matches it in expectation, and median of medians matches it in the worst case.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Full sort | $O(n \log n)$ | $O(n)$ with a copy |
| Quickselect, random pivot | expected $O(n)$, worst case $O(n^2)$ | $O(1)$ in place, $O(n)$ with a copy |
| Median of medians | worst case $O(n)$ | $O(\log n)$ stack, plus the copy |
| Random pivot with a scan budget (introselect) | worst case $O(n)$, usual cost near quickselect | $O(\log n)$ stack, plus the copy |

The expected bound for quickselect has a short proof. Let $T(n)$ be the largest expected number of items scanned for size $n$, over all ranks. A random pivot is equally likely to have each rank, and in the bad case we keep the larger side. This gives

$$T(n) \le n + \frac{2}{n} \sum_{j=\lfloor n/2 \rfloor}^{n-1} T(j).$$

Assume $T(j) \le 4j$ for smaller sizes. The sum of $j$ over that range is at most $3n^2/8$, so $T(n) \le n + 3n = 4n$. Equal values only help, because the whole equal block is removed at once.

The bound for median of medians is similar. At least half of the $\lceil n/5 \rceil$ group medians are on each side of the pivot, counting ties. Each such full group adds three items to that side, and one group may be short. At most $7n/10 + 3$ items therefore remain, and

$$T(n) \le T(\lceil n/5 \rceil) + T(7n/10 + 3) + cn.$$

Since $1/5 + 7/10 = 9/10 < 1$, the guess $T(n) \le 20cn$ works for $n \ge 80$. The constant can be raised to cover the smaller sizes.

**Variants:**

1. **Worst-case linear time:** `find_kth_largest_linear` uses median of medians on every pass. `find_kth_largest_introselect` starts with random pivots and lets them scan at most $8n$ items. It then switches to median of medians, so its total stays $O(n)$. The mean scan count is at most $4n$, so Markov's inequality puts the chance of a switch at no more than one half. That bound is loose.
2. **Top k values:** `top_k_largest` runs quickselect in place and returns the first `k` items. The time is expected $O(n)$, and sorting those items adds $O(k \log k)$.
3. **Distinct values:** `kth_largest_distinct` puts the values in a set and then runs quickselect. The time is expected $O(n)$ and the space is $O(n)$.
4. **Small value range:** `kth_largest_counting` counts each value and walks down from the maximum. With $R = \max - \min + 1$, it takes $O(n + R)$ time and $O(R)$ space. It rejects a range above a set limit, because one extreme value could otherwise use all the memory.
5. **Read-only array:** `kth_largest_read_only` binary-searches the answer between the minimum and the maximum. The answer is the largest integer $v$ for which at least $k$ items are $\ge v$. The time is $O(n \log R)$ and the extra space is $O(1)$ machine words. This $v$ is in the array, because the count drops right after it.
6. **Stream:** `kth_largest_stream` keeps a buffer of at most $2k$ values. When the buffer is full, one selection keeps the $k$ largest. That costs expected $O(k)$ and happens once per $k$ arrivals, so the total is expected $O(n)$ with $O(k)$ space.

**Follow-ups:**

1. **Can you improve this solution?** The answer depends on what the interviewer means, so ask. The source does not explain the remark, and there are four likely meanings.
   - A full quicksort takes $O(n \log n)$ expected time, and quickselect removes the extra $\log n$ factor by keeping one side.
   - Quickselect still has an $O(n^2)$ worst case. Median of medians removes it, and introselect removes it with a smaller usual cost.
   - A two-way split can be slow on equal values, and the three-way split fixes that.
   - Copying the array uses $O(n)$ space, and the in-place version uses $O(1)$.

   After those changes, the $\Omega(n)$ argument shows that only constant factors remain.

2. **How do you choose the pivot, and what input makes it slow?** A fixed choice such as the last item is slow on sorted input, where each pass can remove only one item. A random pivot has expected $O(n)$ time on every fixed input, because the average is over the algorithm's own random choices. An unlucky run can still take $O(n^2)$. An adversary that sees the choices as they happen can force that, and `test_solution.py` contains one. Median of three makes bad splits less likely, but it does not remove the quadratic case.

3. **What happens when many values are equal?** Suppose every value is the same and the split puts all equal items on one side. Each pass then removes only the pivot, and the time is $O(n^2)$ even with random pivots. The three-way split puts all of them in the equal block, so the search ends after one pass.

4. **When would you pick a heap if it were allowed?** A min-heap of size $k$ takes $O(n \log k)$ time and $O(k)$ space. It gives the current answer after every arrival in $O(1)$ time, which suits a live stream. The $2k$ buffer has a better total time, but it must run a selection to answer a query in the middle of the stream.

5. **How would you solve this across many machines?** Keep the data in place and move only small messages. A coordinator picks a random item among those still in play and broadcasts it as the pivot. To keep that choice uniform, it first picks a machine with probability proportional to its remaining count. Each machine splits its own part and returns how many items are larger and how many are equal. The coordinator adds the counts, decides which block holds the answer, and repeats. The expected number of rounds is $O(\log n)$. For small $k$, a simpler plan is that each machine sends its own top $k$ and the coordinator selects from those.

**Pitfalls:**

- The target index is $k-1$ in descending order and $n-k$ in ascending order. Mixing the two is the most common bug.
- After a swap with the right end, do not advance `scan`, because the arriving item has not been read.
- The loop condition is `scan <= last_equal`. With `<`, the last unread item is never placed.
- Validate `k`. In Python, `k = 0` would read index `-1` and return a wrong value without an error.
- A recursive quickselect can go $n$ levels deep on an unlucky run, and Python's default limit is 1000. The loop here avoids that. Only the median-of-medians pivot recurses, and its depth is about $\log_5 n$.
- Do not say that quickselect is O(n) without the word "expected".
- Say aloud whether your function changes the input.
- Test `k = 1`, `k = n`, one item, and an array of equal values.

**How to say it in the interview:** The same reported round also had a long paper discussion and a hand-written multi-head attention, so aim for a short explanation and quick code.

1. "I will treat equal values as separate positions. Do you want expected linear time or a worst-case guarantee?"
2. "Sorting gives $O(n \log n)$. We need one position, so a full order is wasted work."
3. "I will use quickselect. One split fixes where the pivot belongs, and then I keep only the side that holds index $k-1$."
4. "I use a random pivot so that no fixed input is bad on average, and a three-way split so that equal values end quickly." Write the loop while saying this.
5. "I will trace `[5, 8, 8, 3]` with `k = 2`, and then check `k = 1`, `k = n` and all-equal input."
6. "This is expected $O(n)$ with an $O(n^2)$ worst case. Median of medians makes the worst case $O(n)$, and introselect uses it only as a fallback. Every item must be read, so linear time is the best possible order."
