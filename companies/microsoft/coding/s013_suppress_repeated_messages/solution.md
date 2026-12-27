# s013 solution: Suppress repeated messages inside a K-second window

**Clarifying questions:**

1. Does a suppressed message restart the window, or does only an accepted one? This is the main ambiguity. The reported version says only an accepted message counts.
2. Is a message exactly `k` seconds after the last acceptance accepted? I assume yes, so I suppress only when `t - last < k`.
3. Do timestamps ever go backward? I assume they never decrease.
4. Are texts compared exactly, with case and spaces kept?
5. Should I return the whole list, or answer one call at a time?

**Brute force:**

For each message, scan all earlier messages. Suppress it when an earlier accepted message has the same text and is less than `k` seconds old. This takes $O(n^2)$ comparisons and $O(n)$ space for the decisions.

**Optimal approach:**

Only one fact about a text matters, and that is the time of its latest acceptance. Any older acceptance of the same text has a larger gap, so it cannot suppress a message that the latest one lets through.

Keep a hash map from text to its last accepted time. Process the messages in order. Accept a message when its text is not in the map, or when `t - last >= k`. On acceptance, store `t` for that text. On suppression, leave the map alone.

The source example runs like this with `k = 10`.

| Time | Text | Stored time before | Gap | Decision |
| --- | --- | --- | --- | --- |
| 1 | foo | none | none | accepted |
| 2 | bar | none | none | accepted |
| 3 | foo | 1 | 2 | suppressed |
| 8 | foo | 1 | 7 | suppressed |
| 11 | foo | 1 | 10 | accepted |

**Why it is optimal:**

The output holds $n$ decisions, so writing it takes $\Omega(n)$ time. The hash map solution takes $O(n)$ expected time when text length is bounded, so it matches that bound.

The map is correct because of one invariant. Before each message, the map holds the latest accepted time of every text that was accepted so far. An acceptance updates the one entry that changed, and a suppression changes no acceptance time.

**Complexity:**

Let $n$ be the number of messages, $u$ the number of distinct texts, and $L$ the longest text length.

| Code | Time | Extra space |
| --- | --- | --- |
| `accept_messages` | $O(n)$ expected for bounded $L$, or $O(nL)$ in full | $O(u)$ entries, plus $O(n)$ for the output |
| `accept_messages_with_refresh` | same | same |
| `MessageGate.allow` | $O(1)$ amortized expected per call for bounded $L$ | one entry per text accepted in the last `k` seconds |

**Variants:**

1. **Suppressed messages refresh the window:** Store `t` on every arrival. The stored time now means "last seen". Trace a text that repeats every 9 seconds with `k = 10`. The base rule gives accepted, suppressed, accepted, suppressed, accepted. The refresh rule accepts only the first one, and it keeps suppressing until the text stays quiet for `k` seconds.
2. **Blocked boundary:** Suppress when `t - last <= k`. The code uses integer times, so it raises the needed gap from `k` to `k + 1`. With fractional times, write the `<=` test directly.
3. **One call at a time:** `MessageGate` keeps the same map between calls and drops the texts whose windows have ended.

**Follow-ups:**

1. **Bounded memory:** A text whose last acceptance is at least `k` seconds old cannot suppress anything, so its entry can go. Times never decrease, so entries are added in time order and the oldest is always at the front. `MessageGate` uses an `OrderedDict` and removes expired entries from the front on each call. Each entry is added once and removed once, so the cost is $O(1)$ amortized. One call can still be slow when many texts expire together. A real service could remove a few entries per call to spread that cost, and it would then also compare the stored time during the lookup.
2. **Out-of-order arrival:** First agree on the rule for a late message. One reasonable rule is that only acceptances at or before its own time can suppress it. A single stored time per text is then too little, because the latest acceptance may lie in the message's future. Keep a sorted set of accepted times per text, and look up the largest one that is at most `t`. A balanced tree does this in $O(\log m)$ for $m$ stored times. Another choice is a short reorder buffer, which adds delay and keeps the simple map.
3. **Many threads:** The check and the update must be one atomic step. Otherwise two threads can both see no entry and both accept. Start with one lock. If it becomes a bottleneck, split the texts by hash into shards, and give each shard its own lock and map. Threads may also reach the lock out of time order, so take the timestamp inside the lock or accept the rule from follow-up 2.
4. **Many servers:** Route each text to one owner by hashing the text, so a single server decides for it. The other choice is a shared store with an atomic "set if absent, with expiry" command. In Redis this is `SET key value NX PX milliseconds`, and the message is accepted when the set succeeds. That expiry follows the store's clock and ignores the event's own timestamp. The team must also choose what happens when the store is down. Accepting everything risks duplicates, and suppressing everything risks losing alerts.
5. **When to refresh:** The base rule suits logs and alerts, because a problem that keeps happening is reported again once per window. The refresh rule suits debouncing, where one burst should produce one event however long the burst lasts. Its risk is that a steady fault stays hidden after its first report.

**Pitfalls:**

- Do not update the stored time on suppression in the base version. A text that repeats every `k - 1` seconds would then be accepted only once.
- Do not test the stored time for truth, as in `if last_accepted.get(text)`. A stored time of 0 is a real acceptance, so compare with `None`.
- Say the boundary rule aloud, and test gaps of `k - 1`, `k` and `k + 1`.
- Do not share one stored time across different texts.
- When you add cleanup, use the same boundary for expiry and for acceptance. An entry expires exactly when `t - last >= k`.

**How to say it in the interview:**

1. "Before I code, does a suppressed message restart the window? I will assume that only accepted messages do."
2. "I will also accept a message exactly `k` seconds after the last acceptance, and I will assume that times never decrease."
3. "The brute force scans back through accepted messages. Only the latest acceptance of each text matters, so I will keep a map from text to that time."
4. Write the loop in a few lines, and point at the update inside the accepted branch.
5. Trace the example. Then trace a text that repeats every `k - 1` seconds under both refresh rules.
6. "This is $O(n)$ expected time and one map entry per distinct text. For an endless stream, I would drop entries older than `k`."

This question was the third of three in one reported round, so aim to finish it in under 10 minutes.
