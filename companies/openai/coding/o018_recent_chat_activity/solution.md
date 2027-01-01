# o018: Solution

**Clarifying questions:**

- Is the window 15 minutes, and does a message exactly 15 minutes old count? I assume yes to both.
- Does the window end at the newest timestamp in the whole system, or at the newest one for this user and chat? I assume the whole system.
- Are the timestamps in order over the whole system? May two events share a minute?
- What does constant space mean here? I read it as no history beyond the window. The optimality argument below shows that exact answers need memory for every pair inside the window.
- Can a chat become active again after an `"end"`?
- How late may an event be in Part 3?

**Brute force:** Keep every event in one list. A query finds the newest timestamp and scans the list for matching recent events. With $n$ events so far, a query costs $O(n)$ time and the memory is $O(n)$. The answers are right, but the memory grows without limit, and the interviewer rejects it for that reason.

A better first version keeps one deque of timestamps per (user, chat) pair and trims every deque on each event. This removes the old history. It still touches all $K$ stored pairs on each event, so ingestion costs $O(K)$.

Trimming only the deque of the incoming pair is faster, but it is wrong here. The other pairs keep old entries, so their counts are too high and silent chats stay in memory forever.

**Optimal approach:** All pairs share one window, so old entries expire in the same order for everyone. One shared queue ordered by time is therefore enough, and it can hold one bucket per minute.

- `totals[pair]` holds the number of messages of the pair inside the window.
- `buckets` is a deque of `(minute, {pair: count})`, with the oldest minute first.
- On an event at minute $t$, pop every front bucket with minute $< t - W$. Subtract its counts from `totals`, and delete each pair that reaches zero. Then add the new message to the last bucket and to `totals`.
- A query is one dictionary lookup.

After each event, `totals` equals the sum of the kept buckets, and the kept buckets are exactly the minutes in $[t - W, t]$. So each lookup returns the right count.

**Why it is optimal:** Each event must be read, so constant time per event cannot be beaten by more than a constant factor. For memory, take $K$ possible pairs. Any subset of them can be the set with a message in the window, and queries tell all $2^K$ subsets apart. An exact solution therefore needs at least $K$ bits, so memory must grow with the number of pairs inside the window. It does not need to grow with old pairs or old events, and this solution does not.

**Complexity:** Let $K$ be the number of distinct pairs in the window and $W$ the window in minutes.

| Class | Event | Query | Memory |
|---|---|---|---|
| `RecentMessageCounter` | $O(1)$ amortized | $O(1)$ | $O(WK)$ worst case |
| `ActiveChatTracker` | $O(1)$ amortized | $O(1)$ | $O(WK)$ worst case |
| `LateMessageCounter`, `LateActiveChatTracker` | $O(\log W)$ amortized | $O(1)$ | $O(WK)$ worst case |
| `PairAnchoredCounter` | $O(1)$ amortized | $O(1)$ | $O(W)$ per pair ever seen |

These are expected times, because they use hash tables. The memory bound for `ActiveChatTracker` holds for `allow_reopen=True`. With `allow_reopen=False`, the tracker also keeps every pair that has ever ended. Each bucket entry is created once and removed once, which gives the amortized bound. One single event can still trigger a large cleanup after a quiet period. The window covers at most $W + 1 = 16$ distinct minutes, so with $W$ fixed the memory is $O(K)$. Many messages of one pair in one minute share one bucket entry.

**Variants:**

- **Part 2, active chats:** Store `last_interact[pair]` for active chats only, the number of active chats per user, and a deque of `(minute, set of pairs)`. When a bucket for minute $m$ expires, close a pair only if `last_interact[pair] == m`. A different value means that the chat was used again later. An `"end"` removes the pair and lowers the user's number at once. The old bucket entry stays behind and does no harm, because the comparison with $m$ rejects it.
- **Part 3, message count:** A late event may belong to a minute in the middle, so a queue that grows only at the end no longer works. Keep the buckets in a dictionary by minute, and keep the minutes in a min-heap to find the oldest one. The newest time is the maximum seen so far. An event outside the window on arrival can be dropped for good, because the newest time never falls. This is exact with no limit on lateness.
- **Part 3, active chats:** Give each event the key (minute, arrival number). Keep only the largest `"interact"` key and the largest `"end"` key for each pair. The chat is active when its `"interact"` key exists and is larger than its `"end"` key. An `"end"` may be forgotten when its minute expires, because every `"interact"` that it could cancel is at least as old and has expired too.
- **Other window lengths:** The constructor takes the length. Only the comparison $minute < t - W$ uses it.
- **Pair's own anchor:** Each pair has its own window, so one shared queue does not work. `PairAnchoredCounter` keeps one small deque of `[minute, count]` groups per pair and trims it when that pair speaks. Here the newest message of a pair always counts, so every pair ever seen has an answer of at least 1. Exact memory must then grow with all pairs ever seen. Say this to the interviewer, and ask whether silent pairs may be dropped after some time.
- **Ended for good:** `allow_reopen=False` keeps a set of ended pairs. That set never shrinks, because a later `"interact"` must still be refused. This cost is a good reason to prefer reopening, or to ask that chat ids are never reused after an end.

**Follow-ups:**

1. **Full log:** The answers are right, but memory grows with time and never comes back. A service that runs for weeks would run out of memory while it needs only the last 16 minutes.
2. **`list.pop(0)`:** Python shifts every remaining element, so one removal costs $O(n)$ for a list of length $n$. `deque.popleft()` is $O(1)$. A list with a moving start index also works, if the used front part is cut off from time to time.
3. **Checking every pair on each event:** This costs $O(K)$ per event even when nothing expires. The shared minute buckets touch only the entries that do expire, and each entry expires once.
4. **Memory and the number of chats:** Memory depends on the pairs with a message in the window. It does not depend on how many chats have ever existed. The code deletes a pair when its count reaches zero, because a leftover zero or an empty deque per old chat is a slow leak. I also state the limit plainly: exact answers need memory for each pair in the window.
5. **Order of the timestamps:** Order over the whole system allows one queue with removal from the front. Order only per user or per chat means that the combined stream is out of order, so I use the Part 3 classes. If the anchor is also the pair itself, order per pair is enough for `PairAnchoredCounter`.
6. **Reopening:** The report does not settle it, so I ask. My default lets a later `"interact"` reopen the chat, because the reported design deletes the chat's state on `"end"`, and then a new message starts fresh.
7. **Hard memory limit:** By the bound above, no solution can then give exact answers for unlimited traffic. One option is a Count-Min sketch per minute. It is a small fixed table of hashed counters, and a query sums the 16 live tables. Its counts can be too high and never too low. Another option is to cap the number of tracked pairs and reject or evict beyond the cap, with a metric that reports it.
8. **Many threads or machines:** On one machine, a lock around each call is the simple start. Across machines, partition by user id, because both queries name one user. The difficulty is the newest timestamp, which is shared by the whole system. Each partition can publish its own maximum, and every partition uses the largest published value. Answers may then lag by the publishing delay. If the product accepts a window per user, this exchange is not needed.

**Pitfalls:**

- Read Part 1 twice before coding. One candidate misread it and lost most of the hour, and passing the tests late did not save the round.
- Using `<=` in the eviction test drops the message that is exactly 15 minutes old.
- An `"end"` event also moves time forward, so it can expire other chats.
- Expiring an old bucket must not close a chat that spoke again later.
- An `"end"` and a new `"interact"` in the same minute leave the chat active.
- A second `"end"`, or an `"end"` for an unknown chat, must not lower the user's number again.
- Validate before changing any state. Otherwise a rejected event still moves the newest time.
- In Part 3, the arrival number matters only for ties. Comparing only minutes gives the wrong answer when an `"end"` and an `"interact"` share a minute.

**How to say it in the interview:**

1. "I want to confirm the window first. It is 15 minutes, a message exactly 15 minutes old counts, and it ends at the newest timestamp in the whole system."
2. "Keeping the full log gives right answers, but memory grows forever. I will keep only what is inside the window."
3. "Everyone shares one window, so I use one queue of minute buckets and a running total per pair. When a minute expires, I subtract its counts and delete pairs that reach zero."
4. "Each entry goes in once and out once, so an event is amortized constant time and a query is one lookup. Memory follows the pairs in the window, and exact answers cannot avoid that."
5. "For active chats I store the last interaction of each open chat. An expiring bucket closes a chat only if that bucket holds its last interaction."
6. "For late events I index the buckets by minute and use the largest timestamp seen as the newest time. I drop events that are already too old, because they can never count again. Then I test the edge, ties and a random comparison with the full log."
