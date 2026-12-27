# u029: Solution

**Clarifying questions:**

- Do events arrive in timestamp order? This answer decides the data structure, so ask it first.
- If a click arrives late, may it change a conversion that is already decided?
- Which click wins when two clicks of one user share a second?
- Are both ends of the window included? The source says yes.
- Does `getCampaignConversions` return a list or only a count? What should `getUserAttribution` show for an unattributed conversion?
- Can one click earn several conversions?

**Brute force:** Keep one list of all events. For each conversion, scan every click, keep those of the same user in $[t - w, t]$, and take the latest. One conversion costs $O(n)$ for $n$ clicks. If each campaign query also redoes this work for all $m$ conversions, it costs $O(nm)$.

**Optimal approach:** When events arrive in time order, only the newest click of each user matters.

Suppose a user has an older click $a$ and a newer click $b$, so $a \le b$. Every later conversion has $t \ge b$, so both clicks are at or before it. Click $b$ is at least as recent, so it wins whenever the window allows it. If $b$ is too old, then $a$ is too old as well. Click $a$ can therefore be forgotten.

The tracker keeps three dictionaries:

1. `last_click` maps a user to one `(time, campaign)` pair. A new click overwrites it, so the later click wins a tie.
2. `by_campaign` maps a campaign to its list of `(user, time)` pairs.
3. `by_user` maps a user to a list of `(time, campaign or None)` pairs.

A conversion reads one pair, checks `click_time >= t - window`, and appends to the two result lists. The check `click_time <= t` holds because the events are ordered. The two queries read a finished list, so they never rescan events. The source suggests an append-only list of clicks with a scan from the back. That also works, but the argument above shows that one pair per user is enough.

**Why it is optimal:** Each call must at least read its arguments, so constant time per event cannot be beaten. A query that returns $k$ conversions must write $k$ results, so $O(k)$ is the least possible time for it. The stored results are needed because the queries can ask for any of them.

**Complexity:** Let $U$ be the number of users with a click, $m$ the number of conversions, $n_u$ and $m_u$ the clicks and conversions of one user, and $k$ the size of a query result. Dictionary costs are expected costs.

| Version | recordClick | recordConversion | Campaign query | User query | Space |
|---|---|---|---|---|---|
| Ordered events | $O(1)$ | $O(1)$ amortized | $O(k)$ copy | $O(k)$ copy | $O(U + m)$ |
| Any order, fixed | $O(\log n_u)$ search plus $O(n_u)$ shift | $O(\log n_u)$ search plus result inserts | $O(k)$ | $O(k)$ | $O(n + m)$ |
| Any order, corrected | the same, plus $O(\log m_u + c)$ for $c$ conversions in its range | $O(\log n_u)$ search plus $O(m_u)$ shift | $O(k \log k)$ | $O(k)$ | $O(n + m)$ |

The source calls the campaign query $O(1)$. That is true for finding the list, or for returning a count. Copying out $k$ rows still takes $O(k)$.

**Variants:**

1. **Events in any order, fixed decisions:** One click per user is no longer enough, because a conversion may arrive that is older than the newest click. Keep each user's clicks sorted by time. `bisect_right(times, t) - 1` gives the last click at or before $t$, and one comparison checks the window. If that click is too old, all earlier ones are too old, so no further scan is needed. `bisect_right` on insertion puts a tied click after the existing ones, so the later-recorded click wins. A search that only compares timestamps has $n_u + 1$ possible outcomes, so it needs at least $\log_2(n_u + 1)$ comparisons in the worst case. The insertion shifts a Python list, which costs $O(n_u)$ but is a fast memory move. A balanced tree or a skip list makes the insertion $O(\log n_u)$.
2. **Events in any order, corrected decisions:** A new click at $c$ can only win conversions from $c$ up to $\min(c + w, \text{next click} - 1)$. Every conversion in that range previously had an older or tied click, or none, so the new click takes all of them. Conversions outside the range keep their winner. Keep each user's conversions sorted, find the start of the range with binary search, and walk to its end. Moving a conversion between campaigns needs a cheap removal, so the campaign index is a dictionary keyed by a conversion number. The query sorts the rows when it is called.

**Follow-ups:**

1. **Memory:** With ordered events, the tracker stores one click per user. It can also drop that click once the clock passes `click_time + window`, because no later conversion can use it. A queue of clicks in time order supports this cleanup in amortized $O(1)$. With out-of-order events, agree on a maximum lateness $L$. The tracker can then drop clicks older than `newest_time - L - window`. The result lists still grow, so move old results to a database or keep only counts.
2. **Threads:** A single lock around each call is correct and simple. For more throughput, split users into shards by hash and give each shard its own lock, because a decision only needs one user's clicks. The campaign index crosses users, so it needs its own lock per campaign shard. Take the user lock first and the campaign lock second in every call, so that two threads cannot deadlock. A correction in Variant 2 touches two campaigns, so take their locks in a fixed order, such as by shard number. The base class also keeps one clock for all users, and it must become one clock per user, because each decision needs order only within a user.
3. **Many machines:** Partition the event stream by user id, so one worker sees all events of a user and can decide alone. Each worker sends `(campaign, conversion)` results to a second stage that is partitioned by campaign. A very large campaign can use partial counts on several workers that are added at read time. Workers save their state in checkpoints and replay the log after a crash. Late events are handled with a watermark, which is an estimate of how far event time has progressed.
4. **Duplicate events:** Give each event a unique id at its origin. The tracker keeps the ids that it has seen and skips repeats. The set of ids can expire after the longest delay with which the queue can redeliver. Do not use `(user, timestamp)` as the id, because two real conversions can share a second.
5. **A window per campaign:** The simple rule breaks here. The newest click may have a short window and be expired, while an older click of another campaign is still valid. For ordered events, keep the newest click for each pair of user and campaign. A conversion then checks that user's campaigns and picks the latest valid click. Its cost grows with the number of campaigns that the user clicked.
6. **Other credit models:** First-click attribution needs the oldest click in the window. With ordered events, keep a queue per user, drop expired clicks from the front, and read the front. Shared credit uses all clicks in the same queue, for example $1/j$ for each of $j$ clicks. Store the credit with each campaign result, so a campaign total becomes a sum of fractions.

**Pitfalls:**

- Writing `>` in place of `>=` at the window edge loses the click at `t - 300`. The interviewer checks this edge.
- With binary search, a result of `-1` means that no click exists. Reading index `-1` in Python silently returns the last click, which lies in the future.
- `bisect_left` in place of `bisect_right` misses a click in the same second as the conversion.
- Forgetting to store unattributed conversions makes `getUserAttribution` incomplete.
- Reading from a `defaultdict` in a query adds empty entries for unknown ids. Use `.get`.
- In Variant 2, a moved conversion must also leave its old campaign, or it is counted twice.
- Returning the internal list lets a caller damage the tracker.

**How to say it in the interview:**

1. "First I want to know whether events arrive in time order, and whether a late click may change an old decision. I will assume ordered events and then drop that assumption."
2. "With ordered events, a newer click beats every older click of the same user, so I store one click per user."
3. "A conversion checks that click against t minus 300, with both ends included. I record the result under the campaign and under the user, so queries do not rescan."
4. "Let me write the class, and then test t minus 300, t, t minus 301, and no click at all."
5. "If events can be out of order, I keep each user's clicks sorted and use binary search for the last click at or before t."
6. "If late clicks must correct history, a new click only affects conversions between itself and the next click, inside its window. I would update just those."
