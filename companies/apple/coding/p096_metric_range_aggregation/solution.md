# p096: Metric collection with time range aggregation

**Clarifying questions:**

- If one key reports twice at the same time, do both readings count, or does one replace the other?
- Are both ends of the range included? (The source says yes.)
- Do readings arrive out of time order? (The source says yes.)
- What is the mix of adds and queries? A query-heavy or add-only load changes the choice.
- Must queries be answered as they arrive, or is the whole list known up front?
- Is old data ever dropped or rolled up?

**Brute force:** Keep an unsorted list of readings for each key. `add` appends in $O(1)$. `aggregate` scans all $m$ readings of the key in $O(m)$. With $10^5$ operations split evenly, this is about $2.5 \times 10^9$ steps in the worst case.

A common middle step is a sorted list with binary search. The search finds the range in $O(\log m)$, but the query still reads all $k$ readings inside it. An out-of-order insert also shifts up to $m$ items. Prefix sums do not fix this, because a late insert changes every later prefix, and `min` and `max` cannot be subtracted.

**Optimal approach:** The key insight is that four numbers describe any group of readings: count, sum, min and max. Two groups combine into one in $O(1)$:

$$(c_1, s_1, l_1, h_1) \oplus (c_2, s_2, l_2, h_2) = (c_1 + c_2,\ s_1 + s_2,\ \min(l_1, l_2),\ \max(h_1, h_2))$$

The average is derived at the end as $s / c$. An average alone cannot be combined, so the store never keeps one.

So keep a balanced search tree ordered by time, one for each key. Each node holds the summary of its own time and the summary of its whole subtree. An insert updates the summaries on one path. A query takes a whole subtree summary when the subtree lies inside the range, so it only walks down the two edges of the range.

Python has no balanced tree in the standard library. The code uses a treap, which is a search tree that rotates nodes by random priorities to stay shallow. In Java or C++ you would still write your own augmented tree, because `TreeMap` and `std::map` do not expose subtree summaries.

**When the whole input is known:** The program form could read every operation before printing. Then you can sort each key's times once and use a segment tree (an array tree over fixed positions). It is much shorter to write, and `answer_all_at_once` does this. Say this out loud, then ask whether the store must work live.

**Why it is optimal:** Suppose the store only compares timestamps. Add $m$ distinct times. Then ask for the range from the smallest 32-bit integer to each time $t$. The count is the rank of $t$, so $m$ adds and $m$ queries sort the times. Comparison sorting needs $\Omega(m \log m)$ comparisons. So `add` and `aggregate` cannot both cost less than order $\log m$ amortized in that model. Structures that use the bits of the integers fall outside this argument.

**Complexity:** `add` and `aggregate` take $O(\log m)$ expected time, where $m$ is the number of distinct times for the key. Space is $O(m)$ for each key. The `exact` rule also stores every distinct report. The batch form takes $O(n \log n)$ time and $O(n)$ space.

**Variants:**

- **All operations known up front:** Collect the times for each key, sort them, and build a segment tree over them. Replay the operations in order, so a query sees only earlier adds.
- **Deduplicated store:** Each time has one node, so a repeated report changes only that node's own summary. The rest of the path is recomputed as usual. This handles a replacement that lowers the maximum. A Fenwick tree (binary indexed tree) for maximum would not handle it.
- **No inserts after loading:** A sorted array with prefix sums answers count, sum and average. A sparse table answers min and max in $O(1)$.
- **Times arrive in order:** Append to an array-backed segment tree and skip the balancing.

**Follow-ups:**

1. **Cleaning and dedup:** First ask what a repeat means. A network retry should be dropped, a correction should replace, and two real events should both count. The best fix for retries is an event id from the producer, with a set of seen ids kept for the retry window. Without an id, `(key, time, value)` is a fair guess, but it merges two real equal readings. For corrections, `(key, time)` with last write wins works, and a version number protects it from late old data. Cleaning also covers schema checks, value ranges, unit checks and bad clocks. Send rejected rows to a separate log and count them.
2. **Fixed-width integers:** The source limits $n$ to $10^5$, so the size of the sum stays below $10^5 \cdot 2^{31} \approx 2.15 \times 10^{14}$ under the base rule. A 32-bit integer overflows, and a signed 64-bit integer is enough. With no limit on the number of reports, check for overflow or use a wider type. A float sum can lose precision, so keep integers.
3. **Bounded memory:** Keep raw readings for a short window. Roll older ones into minute or hour buckets that hold the same four numbers. A query then uses whole buckets and can only be exact at bucket edges. Set a retention time, and say how late a reading may arrive before it is rejected.
4. **Concurrency:** A reader must not see a half-rotated tree. Start with one lock for each key, so different keys do not wait for each other. Use a read-write lock when queries dominate. For heavy ingest, give each thread a buffer and merge in batches, and say that queries may then lag.
5. **Several machines:** Partition by key, so one key's query goes to one machine. Split a very hot key by time bucket. Each part returns count, sum, min and max, and the coordinator combines them. It must not average the averages. Replicate each partition, and keep a write-ahead log so a restart loses nothing.
6. **Median or percentile:** Exact percentiles do not combine from small summaries. You can keep the values and select from the range. A search tree over values inside each node is another choice, at a higher memory cost. At scale, store a mergeable sketch such as t-digest or a histogram in each bucket, and state that the answer is approximate.

**Pitfalls:**

- Storing the average and combining averages gives wrong results.
- A 32-bit sum overflows.
- Using 0 as the starting min or max breaks on all-negative or all-positive ranges.
- The range is closed, so `bisect_left` on the start and `bisect_right` on the end are both needed.
- A late reading breaks prefix sums.
- A plain search tree turns into a chain when times arrive in sorted order, so it must be balanced.
- Printing the average through a float can round a half the other way. Python's `f"{0.125:.2f}"` gives `0.12`, while this solution prints `0.13` by the stated assumption. Ask which rule the interviewer wants.

**How to say it in the interview:**

1. "Let me check two rules: do repeated reports at one time both count, and can data arrive late?"
2. "A list with a scan per query is the simple version. It costs $O(m)$ for each query."
3. "Count, sum, min and max combine in constant time, so I can cache them over groups of readings. The average comes from sum and count."
4. "Data arrives late, so I need a tree that accepts inserts anywhere. I will use a balanced tree by time with a summary in each subtree."
5. "If you let me read all operations first, a segment tree over sorted times is shorter. Which do you prefer?"
6. "Both operations are $O(\log m)$. I will test the range ends, an empty range, negative values and a repeated time."
