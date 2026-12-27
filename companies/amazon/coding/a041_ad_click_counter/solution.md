# a041: Recent ad-click counter, solution

**Clarifying questions:**

- Is `k` fixed for the whole run, or does each query choose it? This answer decides the data structure.
- What unit do the timestamps use, and is `k` in the same unit?
- Does a click exactly `k` old count? I propose the window `(now - k, now]`.
- Do clicks arrive in time order? If not, how late can one be?
- Does "current time" come from the caller or from the system clock? A caller-supplied `now` makes the code testable.
- Can the same click be delivered twice, and does a click carry an id?
- How many ads and how many clicks per window should I plan for?

**Brute force:** Keep every click in one list. For a query, scan the list and count the clicks with the right ad and a time in the window. With $n$ clicks so far, a query costs $O(n)$ and the memory is $O(n)$, and both grow for as long as the stream runs.

**Optimal approach:** This is the fixed-window case, and it matches what the candidate in the report used.

- Keep one deque of `(time, ad_id)` pairs for all ads, with the oldest click on the left.
- Keep one hash map from `ad_id` to the number of its clicks in the deque.
- When the clock moves to `now`, pop from the left while `time <= now - window`. Lower the count of each popped ad, and delete the entry when it reaches zero.
- A new click goes on the right and raises its count. A query then reads one number from the map.

The key insight is that clicks leave the window in the same order in which they arrived. The clock only moves forward, so a click that left can never come back, and it is safe to forget it. The invariant is that, after each call, the deque holds exactly the clicks later than `now - window`, and the map holds their counts for each ad.

I expire old clicks inside `record` as well as inside `count`. The source page expires only before a query. In that version, memory keeps growing during a long period with no queries.

One shared deque also has an advantage over one deque per ad. With separate deques, an ad that nobody queries keeps its old clicks until someone touches that ad.

**Why it is optimal:** Every click can change a later answer, so an exact counter must read each one. A stream of $n$ calls therefore needs $\Omega(n)$ time, and the deque uses expected $O(n)$.

The memory argument is about what the state must be able to tell apart. Suppose that no more clicks arrive, and that we query one ad at every later time. The answer at $t + W$ is smaller than the answer at $t + W - 1$ by exactly the number of clicks at time $t$. The future answers therefore reveal the full set of live click times for that ad. Two different sets need two different states, so an exact counter must encode all live times. It may still encode them compactly, for example as `(time, count)` pairs.

**Complexity:** Let $A$ be the number of clicks that are still in the window. With a varying window, the lookback limit plays that role.

| Class | `record` | `count` | Memory |
|---|---|---|---|
| Fixed window | $O(1)$ amortized expected | $O(1)$ amortized expected, $O(e + 1)$ when $e$ clicks expire | $O(A)$ |
| Flexible window | $O(1)$ amortized expected | $O(\log n_{ad})$ plus amortized $O(1)$ expiry | $O(A)$ with a lookback limit, $O(n)$ without one |
| Late clicks | $O(\log A + n_{ad})$ worst case, with a small constant on the $n_{ad}$ shift | $O(\log n_{ad})$ plus $O(\log A)$ for each expired click | $O(A)$, where $A$ counts every kept click later than the latest query time minus the lookback |

Here $n_{ad}$ is the number of times in the list of that one ad. The amortized bounds hold because each click is added once and removed once.

**Variants:**

- **A different k for each query:** `FlexibleClickCounter` keeps a sorted list of times for each ad. The answer is `bisect_right(times, now) - bisect_right(times, now - k)`. Using `bisect_right` on both ends gives the `(now - k, now]` rule. When all times arrive in order, the first search returns the end of the list, so one search is enough. I keep both because the late class shares the helper and may hold later clicks.
- **Expiry with a lookback limit:** A shared deque gives the expiry order over all ads. Each expired click moves a `start` index in its ad's list. The dead prefix is cut when it reaches half of the list, so the cut costs amortized $O(1)$ for each click. The physical list can briefly hold up to about twice the live times.
- **Search cost:** The answer to a flexible query can take $n_{ad} + 1$ different values. Any method that only compares times therefore needs at least $\log_2(n_{ad} + 1)$ comparisons in the worst case, and the binary search matches that up to a constant.
- **Late clicks:** `LateClickCounter` inserts each time into sorted order with `insort`. A min-heap replaces the shared deque, because arrival order no longer equals expiry order. Only queries move the clock. The cost of this choice is that memory grows during a period with no queries, so a real service should also advance the clock on a timer.

**Follow-ups:**

1. **What changes when k varies?** One running count answers only one window length. After a short query, a longer one may need clicks that a short window would have dropped. I keep sorted times for each ad and use binary search. I also ask for a maximum lookback, because without one no click can ever be deleted safely.
2. **What changes when clicks arrive late?** Popping from the left stops being correct. A late click appended on the right sits behind newer clicks, so it leaves too late and is counted for too long. I insert it in time order and take expiry order from a heap. A click with `time <= latest_now - max_lookback` can be dropped without changing any later answer, because `now` never goes back and `k` never exceeds the limit. Answers that were already returned are not corrected, so the team must choose between waiting for a grace period and publishing corrections.
3. **How do you keep the slowest call short?** One query after a quiet period can pop $e$ clicks at once. A bounded number of pops for each call does not work by itself, because the count would still include expired clicks. A background timer that advances the clock every second spreads the work. The timer must follow the time of the stream, because a clock that runs ahead makes the next click look late. It also needs a lock if it runs in its own thread. Another choice is a ring of time buckets for each ad, where the cost of a step depends on the number of buckets and not on the number of clicks.
4. **How do you cut memory for a hot ad?** First, group equal timestamps into `(time, count)` pairs. This stays exact, and with one-second timestamps a 5-minute window needs at most 300 pairs for each ad. Coarser buckets save more. With buckets of width $b$, only the bucket that crosses the left edge is uncertain, so the error is at most the number of clicks in that one bucket.
5. **How do you scale out and handle repeats?** I partition the stream by `ad_id`, so one worker owns all the clicks of one ad and answers its queries. A very hot ad can be split into sub-keys, and a query then adds up the parts. For repeats, each click needs an id. The worker keeps the ids it has seen for the retry period and skips a click whose id is already there. Two clicks with the same ad and time can both be real, so that pair is not a safe id. After a crash, the worker reloads a snapshot and replays the log from that point.

**Pitfalls:**

- Popping while `time < now - window` keeps the click on the left edge. The agreed rule needs `<=`.
- Using `bisect_left` for either end breaks an edge. It would count a click exactly `k` old, or miss a click at `now`.
- Leaving zero counts in the map leaks memory, because the map then grows with every ad ever seen.
- Reading `counts[ad_id]` on a `defaultdict` creates an entry for an unknown ad. Use `get` with a default of 0.
- Expiring data by the `k` of a short query destroys clicks that a longer query needs. Expire by the maximum lookback only.
- Mixing minutes and seconds is an easy mistake here, because the prompt says minutes and the timestamps may not.
- Letting `record` move the clock in the late class is risky. One click with a wrong future date would then expire good data.

**How to say it in the interview:**

1. "I will first settle four points: whether k is fixed, the time unit, the edge rule, and whether clicks arrive in order." State the assumptions and write them at the top of the editor.
2. "The simple version scans all history for each query. It is correct, and I will use it as my test oracle."
3. "With a fixed window and ordered clicks, clicks leave in the order they came. I use one queue for all ads and one map of counts."
4. Write `record`, `count` and the shared expiry step. Say the invariant aloud while you write the loop.
5. Trace two cases by hand: a click exactly on the left edge, and a query after a long idle period. Then state amortized $O(1)$ time and $O(A)$ memory.
6. "If k changes per query, I keep sorted times for each ad and subtract two binary searches. If clicks can be late, I insert in order and agree on a lookback limit." More than half of the hour went to other topics in the report, so keep the code short.

**Check on the source:** The page shows no examples, so there was nothing to disagree with. Its fixed-window method and its complexity claims are correct under the assumptions that it states.
