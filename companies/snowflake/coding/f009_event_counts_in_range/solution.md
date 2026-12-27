# f009: solution

**Clarifying questions:**

- Do both ends of the range count? The source says yes.
- Do timestamps never decrease across all types, and can two events share a timestamp? Yes to both.
- What should `count` return for an unknown type, and for a start after the end? Both give 0 here.
- How should `receive` treat a timestamp that goes backwards? I raise `ValueError`, because a silent append would break later answers.
- How do the numbers of events and queries compare, and may I keep every event in memory?

**Brute force:** Keep every event in one list and scan it for each query. `receive` takes $O(1)$ time, and `count` takes $O(N)$ time for $N$ events in total. With $10^5$ events and $10^5$ queries, that is $10^{10}$ steps.

**Optimal approach:** Keep a hash map from event type to a list of that type's timestamps. Events arrive in time order, so an append keeps each list sorted at no extra cost. The events inside a range are therefore one contiguous block of the list, and only its two edges are needed.

- `bisect_right(times, end)` is the number of events at or before the end.
- `bisect_left(times, start)` is the number of events strictly before the start.
- The difference is the answer. The two different functions make both ends inclusive, even with repeated timestamps.

LeetCode 981 (Time Based Key-Value Store) uses the same structure. It looks up a value there, and this problem only counts.

For the source example, the login list is `[100, 120, 200]`. For the range from 100 to 150, the two results are 2 and 0, so the count is 2.

**Why it is optimal:** Take a type with $n$ distinct timestamps and fix the start before all of them. The answer can be any of the $n + 1$ values from 0 to $n$. An algorithm that only compares times needs at least $\log_2(n+1)$ comparisons in the worst case to separate them, so $O(\log n)$ matches this bound. The bound covers comparison-based methods only, because integer structures such as van Emde Boas trees can beat it when the range of values is small. An exact answer also needs the full history. The queries `count(e, t, t)` over all `t` would reveal every stored timestamp, so the object cannot forget any of them.

**Complexity:** Let $n$ be the number of events of the queried type and $N$ the number of all events.

| Class | Record one event | Query | Space |
|---|---|---|---|
| `EventCounter` | $O(1)$ amortized | $O(\log n)$ | $O(N)$ |
| `OutOfOrderEventCounter` | $O(\log n)$ expected | $O(\log n)$ expected | $O(N)$ |
| `RecentKeyWindow` | $O(1)$ | $O(m)$ | $O(m)$ |

Hash map operations take expected constant time, and I treat the length of a type or key as a constant. Finding the most frequent key compares tied keys, which is also constant work under that rule.

**Variants:**

1. **Only the most recent records:** Keep a deque of `(timestamp, key)` pairs. Append on the right, and pop from the left when the size passes $m$. A query walks from the left until the cutoff fails and builds a frequency map. The number of keys in the map is the unique count. The most frequent key is the minimum of `(-frequency, key)`, which states the tie rule in one place. Keep this class apart from `EventCounter`, because it forgets data on purpose and the base class does not.
2. **Events in any order:** An append no longer keeps a list sorted. I use a treap for each type, which is a search tree on time with random priorities. Every node stores its subtree size. To count the events at or before a limit, walk down once and add the left subtree sizes that the walk skips. The code uses loops, so depth cannot reach the recursion limit.

**Follow-ups:**

1. **Out-of-order timestamps:** The counting idea stays the same, and only the ordered container changes.
   - **Short code first:** `bisect.insort` keeps the list sorted. The search takes $O(\log n)$ time, but the shift takes $O(n)$ in the worst case. The shift is a fast memory move, and it is short when events are only slightly late.
   - **Guaranteed scaling:** A balanced tree with subtree sizes gives $O(\log n)$ for both operations. A plain Java `TreeMap` is not enough, because it does not store sizes, and counting a submap walks over its entries.
   - **Known set of times:** If all times are known in advance, a segment tree or a Fenwick tree over the sorted times also gives $O(\log n)$. A segment tree that creates its nodes on demand works without that knowledge, and its cost is then the logarithm of the time range.
   - **Bounded lateness:** If events are at most $d$ seconds late, hold them in a small heap. Release them in order once the newest time has moved more than $d$ past them. Queries must also check the heap.
   - **Why $O(\log n)$ is needed:** Insert $n$ distinct times and ask for the rank of each one. The ranks sort the input, so a comparison-based method needs $\Omega(n \log n)$ time for these $2n$ operations.
2. **Many threads:** One lock around both methods is correct, and it is the version to write first. The next step is one lock per type, plus a short lock for adding a new type. The order rule then needs care. If two threads take timestamps and then race to call `receive`, a valid event can arrive late and be rejected. Either assign the timestamp under the lock, or check the order per type and accept late events with variant 2. In a language without a global interpreter lock, a reader must also never see an array while it is being resized.
3. **Limited memory:** There are three choices, and each one costs something different.
   - **Repeated timestamps:** Store each distinct time once with a running total. Answers stay exact, and space depends on the number of distinct times.
   - **Retention:** Drop events older than a fixed age. Queries that reach further back must fail or be marked as partial.
   - **Buckets:** Store one running total per minute. Counts are exact only when the range lines up with minute edges.
4. **Why not the general structure anyway:** The sorted list is shorter to write, uses one compact array and has a cheaper append. The order guarantee makes the tree's extra work pointless. I would switch only when the guarantee is dropped.
5. **Query time after every record:** All kept records then qualify. Keep a frequency map that `record` updates, and remove a key when its count reaches 0. The unique count is the size of the map, so it takes $O(1)$ time. For the most frequent key, also keep the set of keys at each frequency. One arrival or one eviction moves a key by one level, so the top frequency is easy to maintain. The smallest-key tie rule then needs an ordered set at each level, which adds a $\log m$ factor.
6. **Many machines:** Partition by event type, so one machine answers each query. If one type is too hot, split it further by a hash of the event id, and add the partial counts at query time. Addition works because the parts do not overlap. For long histories, store sorted files with minimum and maximum times and a row count for each block. A range query then adds the counts of fully covered blocks and opens only the blocks at the two edges.

**Pitfalls:**

- Using `bisect_left` for both edges loses the events exactly at the end time.
- A `defaultdict` lookup in `count` creates an empty list for every unknown type, so queries make memory grow.
- Without the check for a start after the end, the difference can be negative.
- Slicing the list and taking its length returns the right number, but it copies up to $n$ values.
- The order check must cover all types, because the promise in the problem is about the whole stream.
- In variant 1, the eviction happens after the append and only when the size is above $m$. An eviction at exactly $m$ keeps one record too few.
- Subtree sizes in a tree must be repaired from the bottom up after a split.

**How to say it in the interview:**

1. "Let me confirm the rules. Both ends count, timestamps never decrease, and an unknown type or an empty range gives 0."
2. "A scan of all events for each query is correct but takes linear time. I want to use the fact that events arrive in order."
3. "I keep one list of timestamps per type. Each append keeps it sorted, so the events in a range are one contiguous block."
4. "Two binary searches find the edges. I use the right version for the end and the left version for the start, because both ends count."
5. "I will run the sample, then test events exactly at both ends, repeated timestamps, an unknown type and a reversed range."
6. "If events can come late, I replace the list with a balanced tree that stores subtree sizes. The two-count subtraction does not change."
