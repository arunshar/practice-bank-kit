# a085 solution: Top-K trending products in a time window

**Source limits:** The source page has no example and no tie rule, and its answers were not available. Its summary names windowed counts in a hash map with a min-heap of size `k` for each query. For the read-heavy follow-up it names an ordered set of `(count, productId)` that each write updates. It also warns about clock skew, expired purchases and a window that changes between calls. The details below are mine.

**Clarifying questions:**

- Where does the current time come from: the latest purchase, or a clock that the caller passes?
- Is the window fixed, or does each query choose its own? This question decides the whole design.
- Does a purchase that is exactly `windowSeconds` old count? I use the half-open window $(now - W, now]$.
- How are ties ordered? Should the result carry counts?
- Do purchases arrive in time order, and can they arrive late?
- Whose clock sets the timestamp, and how far can two clocks disagree?
- What is the ratio of reads to writes, and do we need exact counts?

**Brute force:** Keep every purchase in a list. For each query, scan all $n$ purchases, count the ones inside the window, sort the $d$ distinct products, and take the first $k$. A query costs $O(n + d \log d)$ time and $O(d)$ extra space, plus $O(n)$ for the list.

**Optimal approach:** Purchases arrive in time order, so the list of timestamps is already sorted. The purchases inside any window therefore form one contiguous slice, and two binary searches find its ends. Only the $m$ purchases in that slice need counting.

The next step picks the best $k$ of $d$ counts. A min-heap holds the best products seen so far, with the worst of them at the root. A new product only has to beat the root. If it does, it replaces the root, and otherwise it is discarded. On equal counts the larger ID is the worse one, so the root is the correct one to evict. Popping the heap gives the worst first, so the code reverses the result.

If the sorted log is not allowed to be one global list, another layout keeps a sorted queue of timestamps for each product. A query then counts each product with two binary searches, which costs $O(D \log s + D \log k)$, where $D$ is the number of stored products and $s$ is the longest queue. It helps when a few products have very many purchases. It is wasteful when the window is short, because it visits every stored product.

**Why it is optimal:** The claim is narrow. Suppose that the store keeps only the raw log, so nothing is known about a purchase until the query reads it. Take a window in which products `a` and `b` have equal counts except for one purchase that the query did not read. That purchase could belong to either product, and it decides the winner for $k = 1$. A correct query must therefore read all $m$ purchases in the worst case, so $\Omega(m)$ holds. The heap step is $O(d \log k)$, which is linear in $d$ for a small constant $k$. Quickselect followed by a sort would take $O(d + k \log k)$ on average, so the heap is not the best possible for large $k$. A store that does more work on each write, such as an index for each product, can read fewer than $m$ purchases. The first follow-up does more work on each write.

**Complexity:** Let $n$ be the stored purchases, $m$ the purchases in the window, and $d \le m$ the distinct products in it.

| Class | Record | Query | Space |
|---|---|---|---|
| `TrendingProducts` | $O(1)$ amortized | $O(\log n + m + d \log k + k \log k)$ | $O(n)$, never freed |
| `BoundedTrending`, limit $R$ | $O(1)$ average | $O(W + e + d \log k + k \log k)$, with $e$ the (second, product) pairs in the window | $O(R + E)$, with $E$ the pairs held |
| `ReadHeavyTrending`, one window | $O(\log d)$ comparisons and an $O(d)$ list shift, amortized | $O(k)$ plus any expiry that is due | $O(m)$ |

With a balanced tree or a skip list, the $O(d)$ shift disappears and a write costs $O(\log d)$ amortized. For `ReadHeavyTrending`, multiply the write cost by the number of listed windows and add up the space of all of them. In the table, $k$ means the number of products returned, so it never exceeds $d$.

**Variants:**

1. **Limited history:** `BoundedTrending` groups purchases by second. It uses a ring of $R$ slots, and second $t$ lives in slot $t \bmod R$. Each slot stores its own second, so stale data is recognized and overwritten without a cleanup pass. Two seconds that share a slot differ by at least $R$, so they are never both live. A late purchase goes straight into the slot of its own second. Many sales of one product in one second become a single counter, which helps on a flash-sale day. The ring always takes $R$ slots, so for a very long limit I would keep the live seconds in a map and delete expired ones.

**Follow-ups:**

1. **Far more reads:** Move the work from the query to the write.
   - Fix the set of allowed windows, because a ranking can only be kept ready for a window that is known in advance.
   - For each window, keep a queue of its purchases, a map from product to count, and an ordered set of `(-count, productId)`.
   - A purchase removes the old pair of its product and inserts the new pair. An expired purchase does the same with a count that is one lower. Each purchase enters once and leaves once, so expiry is amortized over the writes.
   - A read copies the first $k$ entries. The key order already contains the tie rule.
   - The write cost is the price. Each purchase moves one entry when it arrives and moves it again when it expires, for every listed window.
   - One map and one ranking are valid for one window length only. If callers can send any length, I go back to counting at query time, from per-product queues or time buckets.
   - Python has no ordered set, so `solution.py` uses a sorted list with `bisect`. Its shift is a fast memory move, but it is still linear in $d$. In Java I would use a `TreeSet`, and in a service I would use a Redis sorted set.
   - The $O(\log d)$ write is needed for comparison-based exact rankings with $O(k)$ reads. Insert $d$ new products once each and then read all $d$. The tie rule returns the IDs in sorted order. Sorting needs $\Omega(d \log d)$ comparisons, the read does only $O(d)$ work, and so the writes must do $\Omega(\log d)$ each on average.
   - If results may be one second old, publish the top 100 of each window once per second as a cached list. Read replicas then serve any amount of traffic without touching the counters. I would offer this first, because a trending list rarely needs to be exact to the second.
2. **Skewed clocks and old events:**
   - A slow clock makes a purchase look old. It can leave the window too early, or `BoundedTrending` can drop it as too late.
   - A fast clock is worse. One purchase far in the future moves the latest time forward, and then real purchases look too old. `BoundedTrending` drops them, and `ReadHeavyTrending` rejects them with `ValueError`.
   - I would stamp each purchase with the server time when it arrives, if the business can accept arrival time. Otherwise I keep the event time, set aside timestamps beyond the server time plus a small tolerance, and accept late events up to a stated limit.
   - `solution.py` trusts its timestamps, so this check belongs in the ingestion layer in front of it.
   - To test expiry, I record one purchase at time $t$ and query at $t + W - 1$ and at $t + W$. It must count in the first query and not in the second. I also check that a product whose count falls moves down the ranking and leaves it at zero.
3. **Quiet periods:** The answer changes as time passes, even without purchases. The class expires old purchases on a read as well as on a write, so the result stays correct when the caller passes `now`. The cost is that one unlucky read can pay for a large cleanup. A timer that calls the cleanup every second keeps the reads short.
4. **Many threads:** One writer thread owns the counters and the ranking. After each change, or once per second, it builds an immutable top list and swaps one reference to it. Readers take the reference and never wait for a lock. A read-write lock is simpler, but a read that triggers expiry then needs the write lock.
5. **Many machines:** Partition purchases by product ID, so that each product's count lives on exactly one machine. Each machine sends its own top $k$, and a coordinator merges these lists. The merge is exact, because a product outside its machine's top $k$ already has $k$ products ranked above it. If purchases are split randomly, the counts of one product are spread out and merging local top lists can be wrong. A very hot product can be split over several counters that are summed before ranking. All machines must use the same window end, or the merged counts describe different windows.
6. **Meaning of trending:** Compare the current rate with a baseline. One score is $(c + s) / (b + s)$, where $c$ is the count in the last hour, $b$ is the usual count for that hour, and $s$ is a smoothing constant that stops tiny products from winning by chance. I would also set a minimum count and agree on the definition with the product team first.

**Pitfalls:**

- Using `bisect_left` for the start of the window counts a purchase that is exactly `windowSeconds` old.
- A max-heap of all products works, but it costs $O(d)$ memory in the heap and hides the size-$k$ idea.
- The heap tie rule is reversed compared with the output. The larger ID must count as worse, or the wrong product is evicted.
- An ordered set breaks when the count inside an entry changes in place. Remove the old pair first, and then insert the new one.
- Products whose count falls to zero must leave both the map and the ranking.
- A ranking for one window cannot answer a query for another window.
- A read-heavy design that expires only on writes returns stale products in a quiet period.
- A single timestamp from a fast clock can push every honest purchase out of the window.

**How to say it in the interview:**

1. "I will first settle the window edges, ties, the source of the current time, and whether the window is fixed." Write the half-open window down.
2. "The simple version keeps a log. Time order means that a window is one slice, so I find it with binary search."
3. "I count the slice in a hash map and keep the best $k$ in a min-heap, with the worst kept product at the root." Write the comparison rule with the tie.
4. Trace the six purchases with `k = 2` and a window of 8. Show that the lamp sale at 2 falls out and that `book` wins the tie.
5. State the costs: constant time per write, and time linear in the window per read.
6. "With 100 times more reads, I fix the windows and keep a sorted ranking on each write. If one second of staleness is fine, I cache the top list." Name the price, which is slower writes and memory for each window.
