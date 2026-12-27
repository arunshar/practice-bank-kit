# c040 solution: Route applications to exchanges and alert on overload

**Clarifying questions:**

- Does the alert measure new sign-ups in the window, or the subscriptions that are still active? The base problem counts sign-ups, and variant 1 counts the active ones.
- Is a count equal to the limit already too many? Here the count must be greater than the limit.
- Should an overload raise one alert, or an alert on every new subscription? Here it raises one per crossing.
- Does a repeated subscription by the same application count? Here it does nothing.
- Do timestamps come from the caller, and are they in order? Here they are integers that never decrease.
- Does each exchange have its own limit? One shared limit is used here, and a map from exchange to limit would extend it.

**Brute force:** Store every event in one list, and rescan the list on each call to count the sign-ups inside the window. With $m$ events so far, each call costs $O(m)$, so $m$ calls cost $O(m^2)$. The list also grows forever.

**Optimal approach:** The class does two separate jobs, and each job gets its own data.

1. **Routing table:** Keep one map from exchange to its set of applications, and a second map from application to its set of exchanges. Every change updates both maps. Each direction of lookup is then direct.
2. **Window count:** Keep one queue of sign-up times per exchange, oldest first. Times never decrease, so expired entries are together at the front. Each call removes them from the front and adds the new one at the back. The length of the queue is the count.

The key insight is that a sign-up enters its queue once and leaves at most once. Cleaning up is therefore cheap when it is averaged over all calls.

The alert rule needs no extra flag. The count changes by exactly one per sign-up, so it crosses the limit exactly when the new count equals `limit + 1`. If the count was already higher, the overload was reported before. Between two sign-ups the count can only fall, so checking at the next sign-up misses no crossing.

The code uses an `OrderedDict` as the queue. It removes from the front in constant time, and variant 1 can also delete an entry from the middle.

**Why it is optimal:** Every call must read its arguments, so constant time per call cannot be beaten by more than a constant factor. The update calls reach that bound on average.

The memory for exact counts is also needed. Suppose two different sets of times lie in the current window. Some cutoff has a different number of times after it in the two sets. A later call to `recent_count` can place the window edge at that cutoff, and it must then return two different answers. A correct program must therefore be in a different state for each possible window content. The timestamps in the window cannot be thrown away while `recent_count` must stay exact. Variant 3 drops that method, and then less memory is enough.

**Complexity:** Let $n$ be the number of entries in one window, and let $S$ be the number of active subscriptions.

| Method | Time |
|---|---|
| `subscribe`, `recent_count` | $O(1)$ amortized, expected because of hashing |
| `unsubscribe` | $O(1)$ expected |
| `apps_of`, `exchanges_of` | $O(k \log k)$ for $k$ results, because of the sort |

One single call can still take $O(n)$ when many entries expire together. Memory is $O(S)$ for the routing table, plus the queue entries.

**Variants:**

1. **Only live subscriptions count:** Use the application name as the key of the queue entry. An unsubscribe deletes that key directly in $O(1)$. An application can hold only one live subscription per exchange, so the key is unique. A new sign-up after an unsubscribe goes to the back, so the order by time still holds. The entry may have expired before the unsubscribe, and the delete must accept that.
2. **Alerts with a cooldown:** Store the time of the last alert per exchange. Raise an alert when the count is above the limit and the last alert is at least `cooldown` old. This rule also reminds the operators during a long overload, which the crossing rule does not do.
3. **Alerts with little memory:** The question is only whether the count before the arrival equals `limit`. That holds when the `limit`-th newest earlier arrival is inside the window and the one before it is absent or expired. A ring of the newest `limit + 1` times answers both checks. Memory is $O(L)$ for limit $L$, and each call takes $O(1)$ time in the worst case. This version cannot report the exact count during a large burst, and it cannot support variant 1.

**Follow-ups:**

1. **Distributed control plane:** I would separate the control plane, which owns the subscriptions, from the data plane, which forwards messages.
   - **Ownership:** Partition the state by exchange. One leader owns each partition, so the window count of an exchange lives in one place and stays exact.
   - **Durability:** The leader writes each change to a replicated log, for example with Raft, before it confirms the call. A new leader replays the log and rebuilds both the table and the queues. The leader stamps the time into the log entry, so every replica computes the same counts. A new leader never stamps a time below the last one in the log, because its clock may be behind.
   - **Reverse lookup:** `exchanges_of` crosses partitions. I would build that index from the logs and accept that it is slightly behind.
   - **Distribution:** Routers load a versioned snapshot and then follow a stream of changes. A router that sees a gap in the versions loads a new snapshot.
   - **Failure:** Routers keep forwarding with their last known table when the control plane is down. New subscriptions wait, and existing traffic continues. Old leaders are blocked by a term number that grows with each election.
   - **Retries:** Each request carries an id, so a retry does not count twice. Alerts go through the same log and carry a key of exchange and log position. The receiver uses that key to drop repeats.
2. **One very popular exchange:** Split its subscriptions over $k$ shards by a hash of the application. The global count is the sum of the shard counts for the same window. If the sum exceeds $L$, at least one shard holds more than $L/k$. A shard can therefore stay quiet until it passes $L/k$. While any shard is above that level, an aggregator keeps asking all shards for their counts. One question is not enough, because the arrival that crosses $L$ can land on a quiet shard. The alert can be late by one polling interval. Clock differences and message delay blur the window edge, so I would state that error to the interviewer. Shards can send counts per small time bucket to save traffic. The error is then at most the content of the one bucket that the window edge cuts.
3. **Threads:** Start with one lock around the whole class, because each call is short. If the lock becomes a bottleneck, give each exchange to one worker thread and send it messages. A lock per exchange also works, but the map from application to exchanges is shared and needs its own protection. The time must be read inside the lock, or else timestamps can arrive out of order.
4. **Late events:** Choose a maximum delay and hold events in a min-heap until that delay has passed. Release them in time order into the same class. The cost is that alerts arrive later by the same delay. Events that are later than the maximum go to a counter for monitoring. If the arrival time at the server is good enough, use it and avoid the problem.
5. **Rejecting subscriptions:** An alert informs people, and a rejection changes behavior. I would keep them as two limits, with the rejection limit higher. A rejected call needs a clear error and a retry time. It should not enter the window, because clients that retry would otherwise keep the exchange blocked. During a market event a rejection can do more harm than the load, so the business owner should make that choice.
6. **Choosing the numbers:** Take the limit from the measured capacity of the exchange connection, and check it against past traffic at the market open. The window should be as long as the time in which a burst causes harm. To stop repeats, use the cooldown from variant 2, or use a second, lower limit that must be reached before a new alert is possible.

**Pitfalls:**

- A timestamp exactly `window` old must be removed, so the comparison is `<=` against `time - window`.
- Removing expired entries after the crossing check gives wrong alerts, because the old count is too high.
- Updating only one of the two routing maps makes `apps_of` and `exchanges_of` disagree.
- Expiry from the window must not end the subscription itself.
- A `defaultdict` creates an entry whenever someone asks about an unknown name, so reads would grow memory.
- A plain Python list as a queue makes each removal from the front $O(n)$.
- An exchange that nobody touches keeps its old queue in this code. A long-running service should clean idle exchanges from time to time.
- The crossing rule can repeat quickly when the count moves around the limit. Say this before the interviewer does, and offer the cooldown.

**How to say it in the interview:**

1. "I see two jobs here. One is a subscription table, and the other is a count of recent sign-ups per exchange."
2. "Before I code, I want to fix the alert rule. I count new sign-ups, I alert when the count goes above the limit, and I alert once per crossing."
3. "The simple version rescans the history on every call. That is linear per call, and it repeats work."
4. "Times arrive in order, so I keep a queue per exchange and drop old entries from the front. Each entry goes in once and out once, so a call is constant time on average."
5. "I will test the window edge, equal timestamps, a duplicate subscription and a second overload after a quiet period."
6. "To distribute it, I partition by exchange, so each count has one owner. Routers keep a local copy of the table and continue to work when the control plane is down."

**Notes on the source:** The source gives a short summary without examples, so there was no source example to check. The interface, the numbers and the alert rule are choices of this bank.
