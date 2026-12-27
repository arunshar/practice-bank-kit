# Solution for d023: Fewest batches under a capacity and a time window

Only a truncated summary was available. The variants and follow-ups below are my own additions. The source tags the question as greedy, sliding window, interval and heap. The base problem needs only the greedy method, and the heap appears in variant 4.

**Clarifying questions:**

- Is the input sorted, and can timepoints repeat?
- Do you want the batches or only the count?
- Is a gap of exactly $W$ allowed?
- Does $B$ count items, or does it limit a total size?
- Are all the timepoints known now, or do they arrive live?

**Brute force:** Try every way to split the $n$ items into groups, and keep the valid split with the fewest groups. The number of splits is the Bell number, which already exceeds 100,000 at $n = 10$. The tests use this method on lists of up to 7 items.

**Optimal approach:** Sort the timepoints. Open a batch at the earliest item that has no batch yet. Add the next items while the batch has room and each item is at most $W$ after the first one. Otherwise, open a new batch at the current item.

The key insight is that the earliest item must be in some batch. That batch can only hold items from the range $[p, p + W]$, where $p$ is the earliest timepoint. Filling it with the earliest such items leaves the later items, and those are the easiest to group with what comes next.

For `[1, 3, 5, 7, 9]` with $B = 3$ and $W = 4$, the first batch takes 1, 3 and 5. It is now full. The second batch takes 7 and 9, so the answer is 2.

**Why it is optimal:** This is an exchange argument.

1. Let $G$ be the first greedy batch, and take any optimal split. Let $P$ be the batch in that split that holds $p$. Both $G$ and $P$ hold at most $B$ items from $[p, p + W]$.
2. Suppose an item $x$ of $G$ is not in $P$. If $P$ has an item $y$ outside $G$, then $y \ge x$, because $G$ took the earliest items. Swap $x$ and $y$.
3. The swap is valid. $P$ stays inside $[p, p + W]$. The other batch loses $x$ and gains $y \ge x$, so its earliest time does not go down. Also $y \le p + W$, and every item is at least $p$, so $y$ is within $W$ of that batch's earliest item.
4. If $P$ has no such $y$, then $P$ is a smaller part of $G$. It has room, so move $x$ into it.
5. Repeat until $P$ contains $G$. $P$ then equals $G$: if $G$ stopped because it was full, $P$ has no room for more. If $G$ stopped at the window, no other item fits the range. The batch count did not go up.
6. Remove $G$ and apply the same argument to the remaining items. The greedy split therefore uses the smallest count.

**Complexity:** Sorting takes $O(n \log n)$ time, and the scan takes $O(n)$. The space is $O(n)$ for the sorted copy and the output. If the input is sorted and only the count is needed, the scan takes $O(n)$ time and $O(1)$ extra space.

**Variants:**

1. **Live arrivals:** Keep one open batch and the latest time seen. A full batch closes at once. An arrival more than $W$ after the first item closes the old batch and opens a new one. Without an early `flush`, the batches are the same as in the offline version, because the offline scan never looks ahead in the sorted order. A quiet stream sends no arrivals, so a real service also needs a timer that calls `advance`. Each call takes $O(1)$ time.
2. **Sizes, kept in order:** The same scan works with a running total size. Any part of a valid run is also valid, so taking the longest possible run never puts the greedy behind another plan. The time is $O(n \log n)$.
3. **Sizes, any grouping:** The greedy method fails here. For sizes 3, 3, 2, 2 at the same moment with $B = 5$, the in-order scan gives 3 batches, but pairing each 3 with a 2 gives 2. If all the times are equal, this is exactly bin packing, which is NP-hard. The code tries every partner set for the lowest item in each subset, so it takes $O(3^n)$ time and $O(2^n)$ space. For large inputs I would use a heuristic such as first-fit decreasing within each window, and I would say that it can miss the best answer.
4. **Own deadlines:** Sort by ready time and keep the waiting orders in a heap by deadline. Let $d$ be the earliest deadline among the orders that have not left. Dispatch at $d$, and take the ready orders with the earliest deadlines. The time is $O(n \log n)$.
   - **Why it works:** No remaining order has a deadline before $d$, so any earlier dispatch can move to $d$. All dispatches are then at $d$ or later. Suppose the first dispatch takes $k$ and leaves out a ready order $j$ with an earlier deadline. Swap them. Order $j$ is ready at $d$. Order $k$ is also ready at $d$, and its new time is no later than the deadline of $j$, which is no later than its own. If the first dispatch has room left, moving a ready order into it is also valid, because that order is ready at $d$ and its deadline is not before $d$.
   - **Link to the base problem:** Items fit in one window of length $W$ exactly when the ranges $[t, t + W]$ share a point. The base problem is therefore this variant with equal range lengths. The tests check that the two counts agree.

**Follow-ups:**

1. **Simple formulas:** They give lower bounds, and they do not always give the answer. At least $\lceil n / B \rceil$ batches are needed. Timepoints that are pairwise more than $W$ apart also need separate batches. For `[0, 0, 0, 10]` with $B = 2$ and $W = 1$, both bounds are 2, but the answer is 3. The scan is already cheap, so I would run it.
2. **Sorted or very large input:** With sorted input I skip the sort and stream the data. The count needs only the first time and the length of the open batch. If the data does not fit in memory, I use an external merge sort and then stream the merged result through the same scan.
3. **Late events:** I would agree on an allowed lateness $L$. A small buffer sorted by event time holds each event until the latest time seen passes it by $L$, and then releases it to the batcher. An event later than that goes to a separate path, such as its own batch, and a metric counts it. The cost is an extra delay of up to $L$. The reference class raises an error, so the problem is visible.
4. **Many machines:** No batch can cross a gap larger than $W$ between neighboring sorted timepoints. I would partition by time and cut only at such gaps. Each piece is then independent, and the counts add up. If a long stretch has no such gap, cutting it anyway can add at most one batch per cut, because at most one batch of an optimal consecutive split crosses each cut.
5. **The right goal:** The fewest batches lowers the number of trips or model calls, but it can make items wait. I would measure the waiting time, the late rate and the cost per batch. If I keep batches consecutive in time, a dynamic program can minimize the number of batches first and the total wait second. It tries each last batch of length 1 to $B$, so it takes $O(nB)$ time after sorting.
6. **Choosing the limits for a model server:** I would first measure latency and throughput for several batch sizes. I would set $B$ near the point where throughput stops improving or memory runs out. $W$ is the longest wait for the first request, so it must fit in the latency target after the measured compute time is subtracted. At low traffic most batches close on time, and at high traffic most close full. I would then test both settings with replayed traffic.

**Pitfalls:**

- Measuring the gap from the previous item is wrong. For `[0, 3, 6]` with $W = 3$, each neighbor gap is fine, but the full span is 6.
- Cutting time into fixed buckets is wrong. For `[1, 2]` with $W = 1$, buckets that start at even times split the pair, but one batch is enough.
- Using `<` in place of `<=` rejects a gap of exactly $W$.
- Forgetting the last open batch loses items at the end of a stream.
- Calling `timepoints.sort()` changes the caller's list, so the code uses `sorted`.
- Using the in-order greedy for sizes with free grouping can return too many batches.

**How to say it in the interview:**

1. "I will confirm the input order, the return value and whether a gap of exactly $W$ is allowed."
2. "The earliest item must go in some batch, and that batch can only reach $W$ past it. So I sort, open a batch there and fill it with the next items."
3. "An exchange argument shows that this is optimal. I can swap any optimal first batch into mine without adding a batch."
4. "I will code one pass with a single open batch and two checks, one for room and one for the window."
5. "I will test an exact window, one unit past it, duplicates over the capacity, unsorted input and an empty list."
6. "The cost is the sort, $O(n \log n)$. If arrivals are live, the same state works online with a timer. If each order has its own deadline, I add a heap."
