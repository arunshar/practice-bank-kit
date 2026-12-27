# a118 solution: smallest time gap between a user's orders and ad events

The source gives only a two-sentence summary, so there is no source example to check. The interface and the examples are mine.

**Clarifying questions:**

- Are both streams of a user sorted, and are all times in the same unit?
- What should I return for a user who has no orders or no ads? I choose `None`.
- Can an ad after the order count? The summary says absolute difference, so yes.
- Do you want only the gap, or also the two events?
- Are the two streams of a user similar in length, or is one much longer?

**Brute force:** Compare every order with every ad of the same user and keep the smallest gap. With $n$ orders and $m$ ads this takes $O(nm)$ time and $O(1)$ extra space. For $10^5$ events in each stream it needs $10^{10}$ comparisons.

**Optimal approach:** Use two pointers, one at the start of each stream.

1. Measure the gap between the two current events, and keep it if it is the smallest so far.
2. Move the pointer of the earlier event forward by one.
3. Stop when one stream ends, or as soon as the gap is 0.

The key insight is that the earlier event is finished. Suppose the current order is at time $o$, the current ad is at time $a$, and $o \le a$. Every later ad is at time $a$ or after it, so its gap to $o$ is at least $a - o$. We have already measured $a - o$, so we can drop $o$ safely. The same argument holds with the roles swapped. Each step drops one event, and no dropped event could have produced a smaller gap with an event that is still ahead.

For all users, run this once for each user in the union of the two dictionaries.

Here is a trace for orders `[10, 40, 90]` and ads `[25, 47, 200]`.

| Order | Ad | Gap | Best | Move |
|---|---|---|---|---|
| 10 | 25 | 15 | 15 | order |
| 40 | 25 | 15 | 15 | ad |
| 40 | 47 | 7 | 7 | order |
| 90 | 47 | 43 | 7 | ad |
| 90 | 200 | 110 | 7 | order, and the stream ends |

**Why it is optimal:** For two streams of equal length, any correct algorithm must read every event in the worst case. Take orders at $10i$ and ads at $10i + 5$ for $i = 0, \dots, n - 1$. The smallest gap is 5. Suppose an algorithm never reads order $i$. Changing that order to $10i + 4$ keeps the stream sorted and makes the answer 1, but the algorithm sees the same values and still answers 5. If it never reads ad $i$, changing that ad to $10i + 1$ gives the same contradiction. So it needs at least $2n$ reads, and $O(n + m)$ is the best possible order for equal lengths. This argument does not cover streams of very different lengths, and follow-up 1 shows that we can do better there.

**Complexity:** One user takes $O(n + m)$ time and $O(1)$ extra space. All users together take $O(N + U)$ time, where $N$ is the total number of events and $U$ is the number of users. The result takes $O(U)$ space. The code first checks that each stream is sorted, which is also linear. In an interview you can state sortedness as a precondition and skip the check.

**Variants:**

1. **Return the pair:** Store the two times with the best gap, and update them only when the new gap is strictly smaller. Both pointers only move forward, so the first pair found among ties has the earliest order and then the earliest ad. A tied pair that the walk skips has the same two times as one that it visits. `min_time_gap` calls this function, so the walk is written once.
2. **The ad must come first:** For each order, the best ad is the latest one at or before it. A pointer moves over the ads while their time is at most the order time. The pointer never moves back, so the total is still $O(n + m)$. The comparison is `<=`, because an ad at the same time counts.
3. **Live events:** Keep three values for each user: the latest order time, the latest ad time and the best gap. A new order is compared only with the latest ad, because every older ad is at least as far away. A new ad works the same way. Each event takes $O(1)$ expected time, and memory is $O(U)$.

**Follow-ups:**

1. **One stream is far longer:** Binary search each event of the short stream in the long one. Only the neighbors on both sides of the insertion point can be closest. With $s$ events in the short stream and $\ell$ in the long one, this takes $O(s \log \ell)$ time. For 5 orders and 10 million ads, that is about $5 \times 24 = 120$ reads and two pointers need up to 10 million. For similar lengths, two pointers are better because they avoid the log factor. This only helps when the long stream supports random access. `min_time_gap_uneven` implements it.
2. **Unsorted streams:** Sort both and run the same walk, for $O(n \log n + m \log m)$ time. Another option is to sort only the shorter stream and binary search each event of the longer one in it. That takes $O((s + \ell) \log s)$ time and sorts less data.
3. **Late events:** The latest time of each kind is no longer enough, because a late event may fall between two old ones. Keep a sorted structure of times for each user and kind, and compare a new event with its neighbors on both sides in the other kind. A balanced tree takes $O(\log n)$ for each event. If events are late by at most $L$ seconds, buffer them in a min-heap, release those older than the newest time minus $L$, and use the simple tracker on the released events. The answer is then delayed by $L$.
4. **Data on many machines:** Partition both streams by user id, sort by user and time inside each partition, and run the live tracker over the merged events. No pair crosses users, so partitions are independent. One very active user can overload a partition. Split that user's events into time ranges, and have each range report its best gap plus its first and last event of each kind. When neighboring ranges are merged, the new candidates are the last order of the left range with the first ad of the right range, and the last ad with the first order.

**Pitfalls:**

- Moving both pointers after each comparison skips valid pairs. For orders `[1, 50]` and ads `[20, 51]` it happens to work, but for orders `[10, 40]` and ads `[38, 60]` it compares 10 with 38 and 40 with 60. It misses the pair of 40 and 38, so it returns 20 and the right answer is 2.
- Moving the later event breaks the argument that a dropped event is finished.
- Returning 0 or a large number for a user without a pair hides missing data. Zero is a real answer here.
- Looping only over users who have orders drops the users who have only ads.
- `if best_gap:` treats a gap of 0 as missing. Compare with `None` explicitly.
- In the binary search version, checking only the insertion point misses the neighbor on the left.

**How to say it in the interview:**

1. "Users are independent, so I will solve one user and then loop over the union of users."
2. "Comparing every pair is $O(nm)$. The streams are sorted, so I can do better."
3. "I keep one pointer in each stream, record the gap, and move the pointer at the earlier event. Later partners are only farther from that event, so I can drop it."
4. "Each step drops one event, so it is $O(n + m)$ time and constant extra space. For equal lengths, every event must be read in the worst case, so this is optimal."
5. "Let me trace `[10, 40, 90]` and `[25, 47, 200]`. The best goes from 15 to 7. An empty stream gives `None`, and equal times give 0."
6. "If one stream is much shorter, I would binary search instead. If events arrive live, I would keep only the latest order, the latest ad and the best gap for each user."
