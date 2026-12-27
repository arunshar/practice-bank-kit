# u074 answer: Stock price alert notification system

**Short version:** Partition everything by symbol. One evaluator owns a symbol, and it reads quotes and alert changes from a single ordered log. For fixed prices, it keeps alerts sorted by threshold, so a quote becomes a range query over the prices that were just crossed. For rolling percentages, all users share one price history per symbol, and subscriptions are grouped by window. Triggers go to a second log, and separate workers deliver them with stable IDs.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 15 on the diagram and the matching rule, 20 on deep dives, and 10 on failures and questions.

## **Clarify:**

| Question | Answer that I assume |
|---|---|
| Is the condition a fixed price or a percentage move? | I build the fixed price first and then add the percentage form. |
| Does an alert fire on each quote or on each crossing? | It fires once per crossing, and it re-arms when the price goes back. |
| What if the condition is already true at creation? | A fixed-price alert waits for a new crossing. |
| For percentages, what is the reference price? | It is the last price at or before the window start. |
| Do after-hours quotes count? | Yes, because each quote names its session. |
| Do we connect to exchanges? | No. A normalized feed exists. |
| Where does the 3-second target end? | It ends when the trigger is durable in the trigger topic. |

**Out of scope:** Order matching, trade execution, options and portfolio rules are out.

**The sentence to say aloud:** "I notify the user when the price passes the line, and I stay quiet while it remains on that side."

## **Scale:**

**Why a scan fails:**

- The average symbol has 50M / 8,000 = 6,250 alerts.
- A scan per quote costs 40,000 x 6,250 = 250 million checks per second on average.
- At peak it costs 200,000 x 6,250 = 1.25 billion checks per second. Popular symbols make this worse, because they have more alerts and more quotes.

**Alert state:**

- Durable rules take 50M x 200 B = 10 GB before indexes and replicas.
- An index entry holds a price, an ID, a sequence and tree overhead. At about 64 B, the total is 50M x 64 B = 3.2 GB across the cluster.

**Quote traffic:**

- Ingress is 40,000 x 120 B = 4.8 MB/s on average, and 200,000 x 120 B = 24 MB/s at peak.
- A regular session has 6.5 x 3,600 = 23,400 seconds. That gives 936 million quotes and about 112 GB per day.
- Seven trading days of log take about 786 GB, or 2.4 TB with three copies.
- With 128 partitions, the average partition sees 200,000 / 128 = about 1,560 quotes per second at peak.

**Trigger burst:**

- If 0.5% of alerts fire in one sharp move, that is 250,000 triggers.
- If the move takes 10 seconds, the trigger rate is 25,000 per second.
- Suppose that push providers accept 10,000 sends per second from us. Then 250,000 pushes take 25 seconds, so a queue is required.

**Price history for the rolling form:**

| Choice | Arithmetic | Size (one copy, 16 B per point) |
|---|---|---|
| Every quote for a year | 936M x 252 days x 16 B | 3.8 TB |
| One price per second for a year | 8,000 x 23,400 x 252 x 16 B | 755 GB |
| One price per second for 2 sessions | 8,000 x 23,400 x 2 x 16 B | 6.0 GB |
| One price per minute for a year | 8,000 x 390 x 252 x 16 B | 12.6 GB |

I keep the last two rows, which total 18.6 GB. Storing 16 hours per day to cover after-hours trading multiplies this by about 2.5, to 46 GB. Both sizes fit in the evaluators' local state.

**Availability:** The market is open about 6.5 x 21 = 136.5 hours per month. A 99.9% target allows about 8 minutes of downtime in those hours, so failover must be automatic.

## **API:**

```text
POST   /v1/alerts                      Idempotency-Key: <uuid>
       {symbol, condition_type: price_above|price_below, threshold_price, channels}
       {symbol, condition_type: pct_move, window: {unit, value}, threshold_pct,
        direction: up|down|either, channels}
       -> 201 {alert_id, status: "active", current_price, expires_at?}

PATCH  /v1/alerts/{alert_id}           {status: "paused" | "active"}
DELETE /v1/alerts/{alert_id}
GET    /v1/users/{user_id}/alerts?status=active&cursor=...
GET    /v1/users/{user_id}/alerts/history?cursor=...&limit=20
```

- The user comes from the session token. The service rejects a path with another user's ID.
- The idempotency key makes a retried create return the first alert.
- The create response shows the current price. The app can then warn that a fixed price is already passed, or that a percentage alert may fire at once.
- The service caps alerts per user, for example at 200, to limit abuse.

**Internal events:**

```text
quote            {symbol, price, quote_ts, source_sequence, event_id, market_session}
alert_changed    {alert_id, version, op: upsert|remove, rule fields, armed_after_sequence}
alert_triggered  {trigger_id, alert_id, user_id, symbol, threshold, observed_price,
                  reference_price?, quote_ts, source_sequence}
```

## **Data model:**

| Store | Contents | Key and reason |
|---|---|---|
| Relational DB (alerts) | `alert_id, user_id, symbol, condition_type, threshold_price DECIMAL(18,6), window_s, threshold_pct, direction, channels, status, version, armed_after_sequence, created_at, expires_at` | It is sharded by `user_id`, because every user query is per user. An index on `(status, expires_at)` serves expiry. |
| Relational DB (preferences) | Channel switches and quiet hours | `user_id` |
| Evaluator log | Quotes, alert changes, heartbeats and corporate actions in one order | It is partitioned by symbol. |
| Evaluator state | Last quote, sorted thresholds, window groups and price history | It is local to the symbol's owner, for example in memory backed by RocksDB, with checkpoints. |
| Trigger log | `alert_triggered` events | It is partitioned by `user_id`, so one user's limits are applied in one place. |
| Trigger and delivery tables | Trigger rows, and one row per channel with `status, attempts, provider_message_id` | They are sharded by `user_id`. The unique keys are `trigger_id` and `(trigger_id, channel)`. |

**Trigger IDs:** A fixed-price trigger uses `alert_id:source_sequence`, because the same alert may fire again later. A one-shot trigger uses the `alert_id` alone, because it may fire only once in its life.

**Prices:** Prices are integers in millionths of a dollar. Floating point would make the boundary test unreliable.

**Status:** A fixed-price alert is active, paused or deleted. A rolling subscription is `ACTIVE`, and then it ends as `TRIGGERED`, `EXPIRED` or `CANCELLED`.

## **Architecture:**

```text
 Market feed (A and B copies)              Phone or web app
        |                                        |
        v                                        v
 +----------------+                       +-------------+     +---------------+
 | Normalizer     |                       | Alert API   |---->| Alerts DB     |
 | validate, dedup|                       +-------------+     | + outbox/CDC  |
 | reorder 200 ms |                                           +-------+-------+
 +-------+--------+                                                   |
         | quotes, heartbeats                     alert changes       |
         +------------------------+     +-----------------------------+
                                  v     v
                     +--------------------------------+
                     | Evaluator log, key = symbol    |  one order per symbol
                     +---------------+----------------+
                                     v
                     +--------------------------------+     +----------------+
                     | Evaluators (one owner/symbol)  |<--->| Checkpoints in |
                     | last quote, sorted thresholds, |     | object storage |
                     | window groups, price history   |     +----------------+
                     +---------------+----------------+
                                     v
                     +--------------------------------+
                     | Trigger log, key = user        |   <- the 3 s target ends here
                     +---------------+----------------+
                                     v
                     +--------------------------------+     +----------------+
                     | Notification orchestrator      |---->| Triggers and   |
                     | dedupe, state change, prefs    |     | deliveries DB  |
                     +---+-----------+------------+---+     +----------------+
                         v           v            v
                       push        email         SMS     (one queue per channel,
                      workers     workers      workers    retries, dead letters)
```

**Path of a new alert:**

1. The API checks the symbol, the threshold and the channels.
2. It reads the latest sequence for the symbol and stores it in `armed_after_sequence`.
3. One transaction writes the alert row and an outbox row.
4. The outbox publisher appends `alert_changed` to the evaluator log under the symbol.
5. The evaluator adds the alert to its index when it reads that record.

**Path of a quote:**

1. The normalizer validates the quote, removes the duplicate from the second feed, and fixes small order errors.
2. It appends the quote to the symbol's partition.
3. The evaluator finds the crossed alerts and appends one trigger for each.
4. The orchestrator removes repeats, applies preferences and queues one send per channel.

**Latency budget at P95:**

| Step | Budget |
|---|---|
| Normalizer, including the reorder wait | 250 ms |
| Append to the evaluator log and read it | 100 ms |
| Match | 50 ms |
| Append the trigger durably | 100 ms |
| Total | 500 ms, which leaves 2.5 seconds for bursts and short pauses |

## **Deep dives:**

### 1. Matching a fixed price without a scan

Each symbol has its last price and two sorted maps, one for `above` alerts and one for `below` alerts. The key is `(threshold, alert_id)`.

```text
on quote(q):
    if q.seq <= last.seq: ignore
    if q.price > last.price:                      # crossed upward
        hits = above.range(last.price < T <= q.price)
    elif q.price < last.price:                    # crossed downward
        hits = below.range(q.price <= T < last.price)
    for a in hits:
        if a.armed_after_sequence < q.seq: emit trigger(a, q)
    last = q
```

The cost is O(log n + k) for n alerts on the symbol and k alerts that fire. Most quotes cross nothing, so k is usually zero.

**Re-arming needs no extra flag:** An `above` alert at 220 matches only when the last price was below 220. While the price stays above, the range never contains 220. After a fall below 220, the next rise contains it again.

**A jump is handled:** A move from $215 to $223 covers the range (215, 223], so the alerts at 216, 220 and 222 all fire.

**Flapping:** A price that moves between 219.99 and 220.00 creates many true crossings. I would offer a cooldown per alert, such as one notification per 5 minutes. This is a product rule, so I would ask first and still record each crossing in the history.

### 2. Rolling percentage move

**The rule:** Let P be the current price and B(w) the last price at or before `event_time - w`. The change is `(P - B(w)) / B(w) * 100`. An "up" subscription with threshold x fires when the change is at least x, and a "down" subscription fires when the change is at most -x.

**The main idea:** The history belongs to the symbol. Subscriptions with the same symbol and window also share the same reference price. I therefore group them by `(symbol, window)` and sort each group by threshold.

```text
state per symbol:
    history: 1-second prices (2 sessions), 1-minute prices (1 year)
    groups[w]: cursor into history, up = sorted by x, down = sorted by x

fire_up(w)   = B(w) * (1 + smallest up x in w / 100)
fire_down(w) = B(w) * (1 - smallest down x in w / 100)
upper = min of fire_up(w) over all w
lower = max of fire_down(w) over all w

on quote or heartbeat at time t with price P:
    if the second changed: advance the cursors, recompute upper and lower
    if lower < P < upper: return                  # O(1) for most quotes
    for each w that is hit: pop subscriptions while the change reaches x
    emit triggers, then recompute upper and lower
```

An added or removed subscription also updates its group and the two bounds. An "either" subscription sits in both sorted lists, and it leaves both when it fires.

**Cost:** The menu has 104 windows. If every symbol uses all of them, the refresh costs 8,000 x 104 = 832,000 small steps per second for the whole cluster. Each quote between refreshes costs two comparisons. The number of subscriptions matters only when some of them fire.

**A price can trigger without a new quote:** The reference moves as time passes, even when the current price is still. Suppose that the price is $100, and the price 5 minutes ago changes from $97 to $94 as the window slides. The change rises from 3.1% to 6.4%, so a 5% alert must fire. The normalizer therefore writes a heartbeat each second, during trading hours, for symbols that had no quote. Heartbeats are in the log, so a replay sees them too.

**A year of history is needed on day one:** Subscriptions live for only 30 days, but a one-year window looks back one year from its first evaluation. The history cannot start when the user subscribes. A backfill job loads it for new symbols.

**Weekends:** A one-day window at 10:00 on Monday starts at 10:00 on Sunday. The rule returns the last price before that time, which comes from Friday. This is why the per-second tier keeps two sessions and does not expire by clock age.

### 3. Architectures compared by storage and latency

| Design | Storage | Alert latency | Verdict |
|---|---|---|---|
| A job scans the subscriptions each minute and queries a time-series DB | Small: rules plus history | Up to 60 s plus the scan, and it misses spikes between runs | It is a fair prototype. |
| Each subscription keeps its own window | A one-hour window has 3,600 x 16 B = 57.6 KB. For 50M subscriptions that is 2.9 PB. | Low | The storage rules it out. |
| Shared history with every quote kept | 3.8 TB per year for one copy | Low, with an exact reference | Choose it only if the reference must be exact to the quote. |
| Shared history in two tiers, plus grouped subscriptions | 18.6 GB for one copy | Low, with a reference that is up to 1 second or 1 minute old | I choose this one. |

The chosen design gives up some precision. For windows longer than a day, the reference can be up to one minute older than the exact start. I would state this in the product text. If the interviewer rejects it, the evaluator can use the minute price as a filter and read the exact quote from the archive only when a threshold is close.

### 4. A new alert against a new quote

A user creates an alert while a quote is in flight. Two separate streams would make the outcome depend on timing.

- Quotes and alert changes share one log per symbol, so their order is fixed and a replay repeats it.
- An alert is active only after its record appears in that log.
- `armed_after_sequence` covers the opposite case. The app may have shown a newer price than the evaluator has processed. The alert then ignores quotes that the user had already seen.
- Each change carries a `version`, and the evaluator ignores a lower one. A delayed "resume" cannot undo a later "delete".

A pause removes the alert from the index, and a resume adds it with a fresh `armed_after_sequence`. A crossing during the pause is not reported later.

### 5. Duplicate and late quotes

- **Duplicates:** The evaluator ignores a sequence that is not greater than the last one, unless the normalizer marked the quote as late. This also removes repeats after a producer retry.
- **Small disorder:** The normalizer waits up to 200 ms when it sees a gap in the sequence. It writes to the log only after that. The wait uses the wall clock, so it must happen before the log. Everything after the log is then deterministic.
- **Later than 200 ms:** The normalizer marks the quote as late. The evaluator uses it to correct the price history, because that second may become a reference later. It does not fire or withdraw alerts.
- **The cost of this rule:** A brief crossing that exists only in a late quote is missed. I would count these quotes and report the rate.
- **Bad prices:** A wrong print can notify 100,000 people, and nobody can recall those messages. The normalizer holds a quote that jumps past a limit, such as 10%, until a second quote confirms it.

### 6. One alert, even after a crash

The evaluator saves its state and log position in checkpoints. After a crash, a new owner loads the last checkpoint and reads the log again. It may emit some triggers twice.

- **Same input, same ID:** The log order is fixed, so a replay produces the same trigger IDs. The unique key in the triggers table drops the repeats.
- **Why I do not wait for a checkpoint:** A sink that publishes only when a checkpoint commits would add the checkpoint interval to the latency. Stable IDs let me publish at once.
- **One-shot subscriptions:** The orchestrator uses one transaction. A fixed-price alert skips the status update and relies on the unique trigger ID.

```sql
UPDATE alerts SET status = 'TRIGGERED', version = version + 1
 WHERE alert_id = :id AND status = 'ACTIVE' AND :quote_ts < expires_at;
-- continue only if one row changed
INSERT INTO triggers (trigger_id, ...) VALUES (:id, ...);     -- unique key
INSERT INTO delivery_outbox (trigger_id, channel, ...) ...;
```

- **A weak key to avoid:** A unique key on `(subscription_id, trigger_event_id)` alone allows two alerts from two different events. The status check, or a unique key on the subscription, closes that gap.
- **Database load:** Workers group about 500 triggers per transaction. The alerts, triggers and outbox rows share the `user_id` shard, so the transaction stays local.

**Trigger against expiry:** The rule uses event time. A quote before `expires_at` can trigger, and a later quote cannot. The expiry job runs 5 minutes late to let slow triggers arrive, and it changes only rows that are still `ACTIVE`. The first successful change wins. The API hides a subscription as soon as `expires_at` passes.

### 7. Delivery and bursts

- **Separate queues:** Each channel has its own queue and workers, so a slow SMS provider cannot delay push. A webhook, which one report lists as a channel, is one more queue with its own workers.
- **Retries:** Workers retry with exponential backoff and random jitter. After the last attempt, the message moves to a dead letter queue with the reason.
- **Expiry of a message:** A push that is older than a limit, such as 10 minutes, says when the price was reached. Users should not read an old price as a current one.
- **Combining:** If ten alerts of one user fire within a few seconds, one push can list them. The history still shows ten entries.
- **Order of sacrifice:** Under pressure, push goes first. Email can wait, and SMS is limited because it is slow and costs money. Detection is never slowed down.

**Why exactly-once stops at the provider:** A worker may send a push and crash before it records the result. It cannot know whether the user saw the message. A resend risks a duplicate, and no resend risks a miss. I resend price alerts, and I pass the `trigger_id` as the provider's idempotency or collapse key where one exists. The promise is at-least-once inside the system, with rare duplicates for the user.

### 8. Hot symbols

Suppose that AAPL has 2% of all alerts, which is 1 million, and 5% of peak quotes, which is 10,000 per second. The index takes about 64 MB. At about 10 microseconds per lookup, matching uses 10% of one core. Normal quotes are therefore not the problem.

The burst is the problem. Users like round numbers, so 200,000 alerts may sit at exactly $200. If one core emits 200,000 triggers per second, one quote blocks the symbol for a full second.

| Step | What it does | Limit |
|---|---|---|
| Dedicated partition for the symbol | It protects the other symbols. | One core still emits everything. |
| Shards by threshold range | A quote goes only to the shards in its range. | One round number still lands in one shard. |
| Shards by hash of `alert_id` | With 16 shards, the $200 burst becomes 12,500 triggers each, or about 63 ms. | Every quote goes to all 16 shards. |

I use the hash for the few hottest symbols. The normalizer writes each of their quotes to 16 sub-partitions, and each alert lives in exactly one of them. Order still holds inside each sub-partition. At 10,000 quotes per second this is 160,000 small writes per second, so I limit it to a short list.

**Changing the shard count:** New shards load the alerts and the last quote, and they run beside the old ones for a short time. Both sets produce the same trigger IDs, so the overlap causes no duplicate alerts.

### 9. Replay and audit

A user says, "The price passed $220 and you did not tell me." The log answers this.

1. Load a checkpoint from before that time into a separate evaluator.
2. Replay the quotes and the alert changes with the fixed code.
3. Write the results to an audit topic that has no path to the senders.
4. Compare the expected triggers with the triggers and deliveries tables.
5. Decide with the product team whether a late message helps the user.

The log keeps seven trading days, and checkpoints cover the same period. Older quotes go to object storage.

### 10. Stock splits

After a 4-for-1 split, a $400 stock opens near $100. Without a correction, every `below` alert between $100 and $400 fires.

- A `corporate_action` record enters the symbol's log before the first new quote.
- The evaluator divides the last price, the thresholds and the stored history by 4. It can keep one factor per symbol and apply it at lookup, so the change is immediate.
- A background job rewrites the rows in the alerts DB and tells the users.
- If the ratio is not confirmed, the symbol's alerts are paused until it is.

## **Trade-offs:**

| Decision | I choose | What I give up |
|---|---|---|
| Partition key | Symbol, because all matching state is per symbol | Hot symbols need special handling. |
| Alert store | A relational DB off the quote path | An outbox and a second copy in the evaluators |
| Quote and change order | One shared log | Alert changes depend on the health of the quote log. |
| Publishing triggers | At once, with stable IDs | The next stage must remove repeats. |
| Price history | Two tiers, shared by all users | An exact reference for long windows |
| Late quotes | A 200 ms wait and then a fixed order | Rare crossings seen only in very late quotes |
| Delivery | At-least-once, with a provider key | A rare duplicate on the phone |

**A simpler first version:** With 100,000 alerts, one evaluator process with a standby and a relational DB is enough. The sorted index and the trigger IDs stay the same, so the design can grow without new rules.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| An evaluator crashes | Its symbols pause. | A standby loads the checkpoint and reads the backlog. Crossings arrive late, and none is lost. |
| One feed copy stops | No effect if the other is healthy | The normalizer uses both copies and removes repeats by sequence. |
| Both feeds stop | No alerts are possible. | Page the on-call engineer, and show a "prices delayed" note in the app. |
| The alerts DB is down | Creates and edits fail. Matching continues, but one-shot state changes wait. | Triggers stay in the trigger log until the DB returns. |
| A provider is down | One channel is late. | Back off, open a circuit breaker, and offer another channel that the user has enabled. |
| A bad message blocks a worker | Its queue stops. | Move it to the dead letter queue after a few attempts. |
| A whole zone is lost | Some partitions move. | The log has copies in three zones, and checkpoints are in shared storage. |

**Metrics to watch:**

- **Input:** feed gaps, late and duplicate rates, seconds since the last quote per active symbol, and held prices.
- **Matching:** evaluator lag in seconds, time from quote receipt to durable trigger, triggers per second, and reference lookup time.
- **State:** outbox backlog, failed state changes, expiry backlog and checkpoint age.
- **Delivery:** success rate, retries and age of the oldest message per channel, and dead letter depth.

**Pages:** Page when P95 trigger latency passes 3 seconds for 2 minutes during market hours, or when a busy symbol has no quote for 10 seconds.

**End-to-end check:** A fake symbol crosses a fake alert every minute, and a test device must receive it. A second job samples real quotes, computes the expected triggers in a simple way, and compares them with the real ones.

## **Follow-ups:**

**1. When does an alert fire again?** A fixed-price alert fires again after the price returns to the other side and crosses once more. A rolling subscription never fires again, because it is removed.

**2. Which architecture is best for the rolling form?** I choose one shared history per symbol, with subscriptions grouped by window. It takes 18.6 GB, while one window per subscription takes petabytes. A periodic scan is small but slow.

**3. What do you do about a hot symbol?** I give it its own partition first. If bursts still block it, I split its alerts by a hash of the alert ID and send its quotes to every shard.

**4. Does a quote count if it arrives with the alert?** The shared log decides. Only quotes after the alert's record count, and only if their sequence is above `armed_after_sequence`.

**5. How do you deliver 250,000 alerts?** The evaluator only appends triggers. Each channel drains its own queue at the provider's rate, and push has priority. At 10,000 per second, the last push leaves after about 25 seconds.

**6. Why not exactly-once?** The provider is outside our transaction. A lost reply leaves the result unknown, so the honest promise is at-least-once with stable IDs.

**7. How do you find missed alerts after a bug?** I replay the log through the fixed evaluator into an audit topic, and I compare the result with the delivery records.

**8. What about repeated or late quotes?** The sequence removes repeats, a 200 ms wait repairs small disorder, and later quotes correct only the history.

**9. What happens in a split?** A record in the log rescales the thresholds, the last price and the history before the first new quote.

**10. Trigger or expiry?** Event time decides which one is valid, and a conditional update lets only one of them succeed.

**11. What if the move is measured from the lowest or highest price in the window?** An "up" alert then compares P with the window minimum, and a "down" alert uses the maximum. Each `(symbol, window)` group keeps a monotonic deque, which gives the minimum in O(1) amortized time. Long windows use the low and high of each minute. The history then stores a low and a high per minute as well, so that tier doubles to about 25 GB when each value takes 8 B.

**12. How would you add portfolio rules?** A portfolio spans many symbols, so symbol partitions do not fit it. A second stage keyed by user would read price changes for the held symbols. I would limit how often it recomputes.

## **What a strong answer shows at each level:**

| Level | What the interviewer should see |
|---|---|
| SDE II (the reported level) | You ask about crossing or level, partition by symbol, replace the scan with a sorted index, and send notifications through a queue. You handle repeats and retries. For the rolling form, you share the history and explain its storage. |
| Senior | You also fix the order of alerts and quotes, give triggers stable IDs, settle the trigger and expiry race, and size the burst on a round price. You compare designs with numbers before you are asked. |
| Staff | You also set the product rules for bad prices, splits and late messages. You plan replay, audit and resharding, name the precision that you gave up, and describe a small first version that can grow. |

**Mistakes that cost the most:**

- You query the database for every alert on each quote.
- You fire on each quote that satisfies the condition.
- You call a push provider from the quote path.
- You keep a separate price window for each subscription.
- You spend the time on order books and trading.
