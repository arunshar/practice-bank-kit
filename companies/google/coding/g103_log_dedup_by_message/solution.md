# g103: Batch and streaming log deduplication by message

**Clarifying questions:**

- Are messages compared exactly, or after trimming or lower-casing?
- Does "first" mean first to arrive or smallest timestamp?
- How are two kept logs with the same timestamp ordered?
- Does `get_next()` remove the log it returns? What does it return when nothing is kept?
- After a message has been emitted, may it appear again?
- How late can a log arrive?

My choices are listed under Assumptions in `question.md`.

**Brute force:** For each log, scan the list of kept logs for the same message, then sort. This costs $O(nk + k \log k)$ for $n$ logs and $k$ distinct messages. For the stream, scanning all kept logs on each `get_next()` costs $O(k)$ per call.

**Optimal approach:**

- Batch: keep a hash map from message to the kept log. Keep first writes only when the message is new. Keep latest also overwrites when the new timestamp is strictly greater. Then sort the values by (timestamp, message).
- Stream: keep the same map, plus a min-heap of (timestamp, message). A heap cannot cheaply delete an item from its middle. So a replaced item stays in the heap, and it is thrown away later when it reaches the top. It is outdated when it no longer equals the log stored in the map.
- The key insight is that the map holds the truth and the heap only proposes candidates.
- When outdated items outnumber live ones, rebuild the heap from the map. Every call that replaces, removes or emits a log runs this check. So the heap size stays at most $2k + 16$, where $k$ now counts waiting messages.

**Why it is optimal:** The batch algorithm must read all $n$ logs. When the $k$ messages have distinct timestamps, its output is those timestamps in sorted order. So in the comparison model it can sort $k$ values, which needs $\Omega(k \log k)$ comparisons. Bounded integer timestamps allow a radix sort that avoids this bound. For the stream, adding $k$ distinct messages and then calling `pop_next` $k$ times also sorts. So `add` and `pop_next` cannot both cost $o(\log k)$ amortized comparisons.

**Complexity:**

- Batch: $O(n + k \log k)$ expected time and $O(k)$ space. Hashing also costs time proportional to the message length.
- `add`: $O(\log k)$ amortized.
- `get_next` and `pop_next`: $O(\log k)$ amortized. A `get_next` with no outdated item on top is $O(1)$.
- `remove`: $O(1)$ amortized.
- `drain`: $O(r \log k)$ amortized for $r$ released logs.
- `expire`: $O(d)$ for $d$ remembered messages, because it scans them all.
- Space: $O(k + d)$.

The amortized argument has two parts. Each pushed item is popped at most once. A rebuild of size $s$ happens only when more than half of the $s$ items are outdated, and the earlier operations that outdated them pay for it.

**Variants:**

- **Keep first:** The map is written once per message. In the plain stream no item is ever replaced, so only `remove` creates outdated items.
- **Keep latest:** A strictly greater timestamp replaces the kept log and pushes a new heap item.
- **Removing read:** `pop_next` emits the log and remembers the message, so it is not emitted twice.
- **Settled output:** `drain(W, span)` releases a log when `timestamp + span < W`. For keep first, `span = 0` is enough, because the kept log of a message never changes. For keep latest, a later duplicate can replace the kept log. You need a bound `span` on the timestamp gap between duplicates. Without such a bound, no finite watermark settles a keep-latest result.
- **Normalization:** The map is keyed by the normalized text, and the stored log keeps the original text.

The proof of the release rule is short. A log with time $t$ is released when $t + \text{span} < W$. Every later log has time at least $W$, so none lies within `span` of $t$. No duplicate of it can still arrive. Every log released afterward has time at least $W - \text{span}$, which is above $t$, so the output stays in order.

The claim that no finite watermark works without a bound is also short. For any released log $(t, m)$ and any watermark $W$, the input may still send $(\max(W, t + 1), m)$.

**Follow-ups:**

- **Expiry windows:** Decide what a duplicate means after a time window $D$. Forget a remembered message once the watermark passes its timestamp by more than $D$. A real service would keep remembered messages in time order, so expiry does not scan everything.
- **Partitioning:** Route each log by a hash of the normalized message, so all duplicates reach one shard. Each shard emits in (timestamp, message) order, and a k-way merge combines them. The global watermark is the minimum of the shard watermarks, so one slow shard delays the output. A very frequent message makes one shard busy. You can collapse its duplicates upstream first, which is safe for keep latest. For keep first, the upstream step must preserve arrival order.
- **Exactly-once consumers:** The network can redeliver, so plan for at-least-once delivery. Both batch policies give the same kept value when the same log is applied twice. The output side still needs care. Commit the input offset and the emitted records in one transaction, or give each output record the message as an idempotency key (a key that lets the receiver ignore repeats). Checkpoint the map and the remembered set with the offset.
- **Heap compaction:** Rebuild when the heap holds more than twice the live count plus a small constant. A rebuild is linear, and it is amortized constant per operation. An indexed heap that updates items in place is the other choice, with more code.
- **Watermark and lateness:** If logs are at most $L$ late relative to the largest timestamp seen, set $W = \text{maxSeen} - L$. The order is final below $W$ for keep first. Keep latest also needs the duplicate bound. Logs that break the promise are dropped here. A real service would count them or send them to a side channel.
- **Amortized costs:** See Complexity above.

**Pitfalls:**

- Sorting all logs before deduplicating breaks keep first, which is defined by input order.
- The source suggests comparing the timestamp in the heap with the timestamp in the map. That works for exact comparison. With normalization, a log can be removed and added again at the same time with different text, so compare the whole log.
- Checking the rebuild rule only when a log is added or removed is a bug. Each `pop_next` lowers the live count, so outdated items can become the majority.
- Replacing on an equal timestamp pushes useless items and changes which text is kept under normalization.
- Forgetting an emitted message lets a later duplicate come out again.
- Calling the output final without a lateness guarantee is wrong.
- Releasing keep-latest logs with only a lateness bound is also wrong.

**How to say it in the interview:**

1. State the rules first: exact comparison, first by arrival, ties ordered by message, and `get_next` only reads.
2. Write the batch version with a map and one sort, and give $O(n + k \log k)$.
3. For the stream, explain that you need both lookup by message and smallest timestamp, so you use a map and a heap.
4. Explain lazy deletion: leave outdated items in the heap and check them against the map at the top.
5. Add the rebuild rule to bound memory, and give the amortized argument.
6. Finish with watermarks, the extra bound that keep latest needs, and sharding by message.
