# u068 answer: Top-K popular items

**Short version:** Events go to a durable log. Stream workers remove duplicates, combine counts, and send them to the one worker that owns each item. Each owner keeps exact minute buckets and publishes its local top 100 every minute, both globally and for each city. Mergers combine those lists and write the results to Redis, so a read never touches the counting state. A batch job recounts from the raw archive and checks the totals.

The arithmetic below shows that exact counting for one hour needs only a few gigabytes. For that reason the main design is exact, and the sketch is an option for larger problems.

## **Clarify:**

Ask these questions first, and say which answer you will use if the interviewer has no preference.

| Question | Choice used here | Why it matters |
|---|---|---|
| What is an item? | One menu entry of one restaurant | A brand that spans restaurants needs a different key. |
| Is it views or orders? | Orders by default, views as a second metric | Views are about 100 times as many. |
| Which window? | Last hour, moving each minute | It sets the amount of state. |
| Global or per city? | Both | It sets the number of lists to publish. |
| How fresh must it be? | Preliminary in seconds, final after about 2 minutes | It sets the wait for late events. |
| Are counts exact? | Yes, for events at most 2 minutes late | It decides between full counts and a sketch. |
| How large is K? | At most 100 | Every worker can publish a short list. |

The load figures are practice values and did not come from the interview. The byte sizes are my own estimates.

**Requirements to write on the board:**

- The service returns the top K items and their counts for a scope, a metric and a window.
- Each accepted `event_id` counts once.
- Every result says whether it is preliminary or final, and it gives its age.
- Read latency is below 50 ms at p99. A slightly old list is better than an error.

## **Scale:**

**Ingest:**

- 100,000 events/s x 3,600 s = 360 million events per hour. Of these, 3.6 million are order lines.
- 100,000 events/s x 86,400 s = 8.64 billion events per day.
- 100,000 events/s x 200 bytes = 20 MB/s on average, and 60 MB/s at the 3x peak.
- One day of log is 1.73 TB, or about 5.2 TB with three replicas.

**Counting state for one hour:**

- The item table holds 10 million entries x about 100 bytes = 1.0 GB. An entry has the item ID, the city, the totals and overhead.
- Most items are active in only a few minutes. With 8 active minutes on average, there are 80 million item-minute pairs. At 16 bytes each, they take 1.28 GB.
- The pairs cannot outnumber the events. The worst case is 360 million pairs x 16 bytes = 5.76 GB.
- The total is about 2.3 GB in the typical case and 6.8 GB in the worst case.
- Deep dive 1 keeps about 64 minutes of buckets, which adds at most about 7% to the pairs.

**Duplicate state:** If IDs stay for 5 minutes, there are 100,000 x 300 = 30 million IDs. At 40 bytes each, they take 1.2 GB.

**Conclusion:** With 64 workers, each one holds about 156,000 items and at most about 106 MB of counts. Exact counting is affordable here.

**Ranking and serving:**

- Each worker scans 156,000 items once a minute and feeds a heap for the global list and a heap for each city.
- There are 501 scopes x 2 metrics x 2 statuses = 2,004 results per minute.
- One result has 100 rows x about 60 bytes = 6 KB, so one minute of results is about 12 MB.
- Two hours of results take 120 x 12 MB = 1.44 GB in Redis.
- 1,000 reads/s x 6 KB is at most 6 MB/s.

## **API:**

```text
GET /v1/top-items?scope=city:sf&metric=orders&window=1h&k=10&status=preliminary

200 OK
{
  "scope": "city:sf",
  "metric": "orders",
  "window_start": "2026-04-07T17:00:00Z",
  "window_end":   "2026-04-07T18:00:00Z",
  "status": "preliminary",
  "version": 1,
  "computed_at": "2026-04-07T18:00:04Z",
  "age_seconds": 12,
  "partitions_included": 64,
  "partitions_total": 64,
  "items": [
    {"rank": 1, "item_id": "burger", "count": 120},
    {"rank": 2, "item_id": "ramen", "count": 90}
  ]
}
```

- An optional `end` parameter asks for an older window. The default is the newest result with the requested status.
- The service returns 400 if K is outside 1 to 100, if the scope or window is unsupported, or if `end` is not on a minute boundary.
- It returns 404 for a window that is no longer kept.
- The store holds one list of 100 for each result. A smaller K takes the first K rows.

**Write side:** Views come from clients through `POST /v1/events` in batches, and a collector replies only after the log has stored the batch. A client that times out sends the same events again with the same IDs. Order events come from the order service through an outbox table, so a client cannot invent an order.

## **Data model:**

```text
Event (durable log)
  event_id, item_id, city_id, type (view | order | cancel),
  event_time, receive_time, user_key

Dedup state (stage 1, key = event_id)
  event_minute -> set of event_id

Count state (stage 2, key = item_id, one set per metric)
  city_id
  buckets      : sparse map minute -> net count
  prelim_total : count in the newest preliminary window
  final_total  : count in the newest final window

Local snapshot (one per owner, scope, metric, window and status)
  window_end, version, owner_id, top 100 of (item_id, count)

Published result (Redis)
  topk:{scope}:{metric}:1h:{status}:{window_end} -> 100 rows, TTL 2 h
  topk:{scope}:{metric}:1h:{status}:latest       -> window_end, version
```

The raw events also go to object storage as files partitioned by hour. The batch path reads from there.

## **Architecture:**

```text
 clients (views)      order service (accept, cancel)
      |                        |
      v                        v
 +------------+          +-----------+
 | collectors |          |  outbox   |
 +-----+------+          +-----+-----+
       +-----------+-----------+
                   v
           +----------------+     +---------------------------+
           | Kafka, keyed   |---->| stage 1 workers           |
           | by event_id    |     | dedup by event_id, then   |
           +-------+--------+     | sum (item, minute) for 1s |
                   |              +-------------+-------------+
                   v                            | shuffle by hash(item_id)
           +----------------+                   v
           | object storage |     +---------------------------+
           | raw archive    |     | stage 2 owners (64)       |
           +-------+--------+     | minute buckets, totals,   |
                   |              | local top 100 per scope   |
                   v              +-------------+-------------+
           +----------------+                   | snapshots
           | batch recount  |                   v
           | hourly, daily  |     +---------------------------+
           +-------+--------+     | mergers, split by scope   |
                   |              +-------------+-------------+
                   | corrected result           | versioned write
                   v                            v
           +--------------------------------------------------+
           | Redis: immutable results + latest pointer        |
           +------------------------+-------------------------+
                                    v
                        API servers, 1 s local cache
```

**Walk through one order:**

1. The restaurant accepts the order. The order service writes one outbox row for each order line, and a relay puts it in the log.
2. A stage 1 worker drops the event if its ID was already seen. Otherwise it adds 1 to a small in-memory sum for that item and minute.
3. About once a second, stage 1 sends its sums to the owner of each item.
4. The owner updates the minute bucket and the totals.
5. At each minute boundary, the owner emits its top 100 for each scope, and a merger builds each final list.

**A simpler first version:** Key the log by `item_id`, so one worker both removes duplicates and counts. This is a good starting point, and a repeated event still reaches the same worker. The two-stage version costs one extra shuffle, and it spreads a popular item over all stage 1 workers.

## **Deep dives:**

### 1. Minute buckets and the sliding hour

Each owner keeps two totals per item and metric. One serves the preliminary window that ends at T. The other serves the final window that ends at F, which is about 2 minutes behind T.

```text
prelim: when the clock reaches T
  prelim_total += bucket[T-1]
  prelim_total -= bucket[T-61]

late but allowed event for minute m already inside the prelim window
  bucket[m]    += 1
  prelim_total += 1

final: when the watermark reaches F
  final_total  += bucket[F-1]
  final_total  -= bucket[F-61]
  then bucket[F-61] can be deleted
```

Here `bucket[m]` covers the minute that starts at m. Because F trails T, an owner must keep about 64 minutes of buckets. Keeping only 60 would delete data that the final window still needs.

### 2. Why a small running heap is wrong

A common mistake is to keep a heap of K items and update it only when an event arrives. Counts also fall when an old minute leaves the window. In Example 2, `ramen` takes first place without a single new order.

The owner therefore keeps every active count. At the minute boundary it scans those counts and uses heaps of 100 for that one scan. The cost is O(N log 100) for N about 156,000. An ordered index would also work, but it would pay on every update for a result that is published once a minute.

### 3. Why the top 100 from each owner is enough

Suppose that an item is outside its owner's top 100. At least 100 items on that owner rank above it, so it cannot be in the overall top 100. The argument needs three conditions:

- One owner holds the full count of each item.
- Every owner uses the same order, including the tie rule.
- All lists describe the same scope, metric, window and status.

The first condition breaks if an item is split. Take K = 1, and let `burger` have 60 orders on each of two workers. Let `ramen` have 70 orders on the first worker. The first worker reports `ramen` with 70, and the second reports `burger` with 60. The merger picks `ramen`, but `burger` has 120. Partial counts must therefore be added before ranking.

### 4. Hot items and partition skew

Assume that a promotion sends 20% of the traffic to one item, or 20,000 events per second. If the log is keyed by item, a normal partition gets 80,000 / 64 = 1,250 events per second. The hot partition gets 21,250, which is 17 times as much.

In the two-stage design, 64 stage 1 workers share that item. Each one sends a single sum per second, so the owner receives about 64 messages per second for it. The long tail gains little, because most tail items appear at most once per second.

If the design keeps the item key, a detected hot item can be salted across workers. Salting must use `event_id`, so that a repeated event reaches the same worker. A later step must add the parts before ranking.

Partitioning by city would be worse, because one large city would overload one worker. Hashing by `item_id` spreads every city over all owners.

### 5. One list for each city

An item has one city, so its owner already holds the full count that the city list needs. The same scan fills the global heap and the heap of the item's city.

With 500 cities, an owner holds about 156,000 / 500 = 312 items per city on average. It publishes at most 100 of them for each city. All owners together send at most 64 x 501 x 100 x 2 metrics = 6.4 million rows per minute for one status. At 24 bytes each, that is about 154 MB, so the mergers are split by scope.

A brand list is different. The same burger brand has many item IDs on many owners, so the job must shuffle by brand and add the counts before it ranks.

### 6. Duplicates and cancellations

Stage 1 stores the IDs that it has accepted, grouped by event minute. Once the watermark closes a minute, any later copy of an event from that minute is rejected as too late. The IDs of that minute are then no longer needed. The sizing uses 5 minutes, which leaves room for a slow watermark.

Pre-summing must come after this step. Once events have been added together, the IDs are gone and a repeat cannot be found. A Bloom filter would use less memory, but a false positive would drop a real order.

A cancellation is its own event with its own ID and time, and it adds -1 to the minute when it happens. This rule keeps every bucket additive, and a cancellation never changes a published final result. The cost is a small mismatch, because an order can leave the window before its cancellation does. The owner treats a negative total as zero when it ranks. If the product needs perfect netting, it should count completed deliveries, which makes the list about one delivery time older.

### 7. Late and out-of-order events

- The watermark is the event time that the system believes it has fully received. Each source partition takes its highest event time, caps it at the current clock time, and subtracts 2 minutes. A worker takes the minimum across its inputs.
- An event that is out of order but still allowed goes into its own minute bucket.
- A preliminary result comes from a clock timer. The final result comes from the watermark.
- An event whose minute is closed goes to a late-event metric. It is still in the archive.
- A quiet partition would hold back the minimum forever, so the worker marks it as idle after a short timeout.
- A phone with a fast clock could close minutes too soon. The cap prevents this, and the collector rejects events that are more than 30 seconds in the future.
- Stage 1 must send its pending sums before it forwards a watermark. Otherwise those sums reach the owner after the minute has closed.

### 8. The batch path for correct totals

An hourly job reads the raw archive, removes duplicates over the whole hour, and recounts each item. It includes the events that the stream rejected as too late. It has two uses:

- **Audit:** It compares its top 100 and counts with the published final result, and it reports the difference.
- **Repair:** If the difference is above a set limit, it publishes the same window again with a higher version.

The stream and the batch job should share one library for validation and counting rules. Two separate versions of the rules would drift apart, and the audit would then report differences that are not data problems. The home page reads the stream result. Reports and restaurant payments should read the batch result.

### 9. Recovery without double counting

Workers save their state and their log offsets in one checkpoint. After a crash they restore both and read the log again from that offset. The dedup set and the counts return to the same moment, so a replayed event is counted once.

A replay can publish the same snapshot twice. The merger keys snapshots by owner, scope, metric, window, status and version, so a repeat replaces the same row. The result is written under a fixed key first, and then a small Redis script moves the `latest` pointer. The script moves it only forward, so an old merger that wakes up cannot bring back an older window.

### 10. The approximate version: count-min sketch plus a heap

A count-min sketch is a table with d rows and w counters per row. Each event adds 1 to one counter in every row, and the estimate is the smallest of the d values. With additions only, it never undercounts, but shared counters can make it overcount.

With N events, w = e / epsilon and d = ln(1 / delta), the extra count is at most epsilon x N with probability at least 1 - delta. That statement is about one item at a time.

**Sizing for one hour of all events:**

- Let epsilon be 0.00001. Then w is about 271,829.
- With d = 5, delta is about 0.7%.
- With 4-byte counters, one sketch takes about 5.4 MB, and 60 minute sketches take about 326 MB.
- The error bound is 0.00001 x 360 million = 3,600 events.

**Does that error matter?** Assume that events follow a Zipf law with exponent 1 over 10 million items. The item at rank 100 then has about 215,600 events, and rank 101 has about 213,500. The gap is about 2,100, which is smaller than the 3,600 bound. The sketch can therefore swap items near rank 100, although the top few are safe.

**Four limits to mention:**

- The sketch cannot list its items. It needs a candidate heap or a structure such as Space-Saving beside it.
- Minute sketches can be added or subtracted only if they share the same size and hash functions.
- Cancellations break the "never undercounts" promise when a net count in the window goes negative. Orders are few, so count them exactly and use the sketch only for views.
- City lists need candidates for each city, so part of the memory saving disappears.

```python
import hashlib
import heapq

class CountMinTopK:
    """Insert-only sketch with a candidate set, for one time bucket."""

    def __init__(self, k, width, depth, seed=0):
        self.k, self.width = k, width
        self.salts = [f"{seed}-{r}".encode() for r in range(depth)]
        self.rows = [[0] * width for _ in range(depth)]
        self.candidates = {}

    def add(self, item, n=1):
        cells = []
        for salt, row in zip(self.salts, self.rows):
            digest = hashlib.blake2b(item.encode(), digest_size=8, salt=salt).digest()
            i = int.from_bytes(digest, "big") % self.width
            row[i] += n
            cells.append(row[i])
        self.candidates[item] = min(cells)
        if len(self.candidates) > 4 * self.k:
            self.candidates = dict(self._best(2 * self.k))

    def _best(self, n):
        return heapq.nsmallest(n, self.candidates.items(),
                               key=lambda p: (-p[1], p[0]))

    def top(self):
        return self._best(self.k)
```

This code was run for this entry. On Example 1 with K = 2, a width of 1,000 and 5 rows, it returned `burger` with 120 and `ramen` with 90. With one row of only 2 counters and seed 0, `burger` and `salad` share a counter. Adding `burger`, `ramen` and then `salad` returned `salad` with 160 in first place, which shows how an overcount can change the ranking.

A second run drew 200,000 events over 20,000 items with Zipf weights, using w = 4,096 and d = 5. It found all 10 of the true top 10 for each of three random seeds.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Counting | Exact counts | Count-min sketch plus a heap | State no longer fits, or a small error is fine |
| Log key | `event_id`, then a shuffle by item | `item_id` | Traffic is even and one stage is simpler |
| Ranking | Scan once a minute | Ordered index | Results must change every second |
| Finality | Wait 2 minutes | Wait longer or shorter | Late data is more common, or speed matters more |
| Signal | Accepted orders | Completed deliveries | Cancellations are common |
| Serving | Precomputed top 100 | Query a real-time analytics store | Callers need free filters or any window |
| Correction | Stream plus batch recount | Stream only, with replay | The team wants a single code path |

**What exactness costs:** It costs memory for every active item and every recent ID, a shuffle, larger checkpoints, and the 2-minute wait. The result is still exact only for accepted events.

**When an estimate is fine:** A "popular now" row on the home page can accept small errors near the cutoff. Payments, contracts and reports to restaurants should use exact counts.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A collector stops | Clients time out | Clients retry with the same IDs through another collector |
| The outbox relay stops | Order counts stop growing | Alert on its lag, and let it resume from its last position |
| A stream worker stops | Its items pause | Restore the checkpoint and replay the log |
| One owner is slow | The merge is incomplete | Publish the preliminary result with 63 of 64 partitions shown, and hold the final result |
| A merger stops | No new results for its scopes | A standby takes over, and versions make repeats harmless |
| Redis is down | Reads lose their source | API servers return their last cached list and its age |
| The late-event rate jumps | Final results miss events | Alert, find the source, and run the batch recount |
| A restaurant repeats events with new IDs | A false item ranks high | Cap the count per user and item, and rank by orders |

**Catch-up time:** Suppose that the job is down for 10 minutes and can process 300,000 events per second. The backlog is 60 million events. Live traffic uses 100,000 per second, so 200,000 per second remain. The job needs about 300 seconds to catch up.

**Metrics to watch:**

- Consumer lag and watermark lag, for each partition.
- Snapshot age for each status. Page someone if a preliminary result is more than 3 minutes old.
- Late events and duplicate drops, as a share of traffic.
- State size, checkpoint duration, and the ratio of the busiest worker to the median.
- API latency, error rate and cache hit rate.
- Top 100 overlap and count difference between the final result and the batch recount.

## **Follow-ups:**

**How do you handle a hot item?** Key the log by event ID, remove duplicates, and sum for one second before the shuffle to the item's owner. An item with 20,000 events per second then costs its owner about 64 small messages per second.

**How do you handle late or out-of-order events?** Use event time and a watermark with a 2-minute allowance. Allowed events correct the minute buckets and the next result. Later events go to a metric and the batch recount. The caller sees a preliminary or final label on every result.

**When are approximate counts acceptable?** They are acceptable when a small swap near rank K does no harm and exact state is too large. State the target first, for example a count error under 0.001% of all events and a top 100 recall above 95%. Measure both against the batch recount.

**How do you count a repeated event once?** Keep accepted IDs until the watermark closes their minute. After that, the lateness rule rejects any copy.

**How does a cancellation change the count?** It adds -1 in its own minute. Deep dive 6 explains the small mismatch and the alternative of counting completed deliveries.

**How do you prove that the totals are correct?** The batch job recounts each finished hour from the archive. The number of accepted order events must also match the order database for that hour.

**What changes for city lists?** The count state does not change, because an item has one city. Each owner publishes one more short list per city, and the mergers are split by scope.

**What changes for 24 hours?** Assume 100 million distinct items and 2 billion non-empty pairs of item and 5-minute bucket. The pairs take 2 billion x 16 bytes = 32 GB, and the item table takes 100 million x 100 bytes = 10 GB. The 42 GB total is about 656 MB per worker, so I would keep it in an on-disk state store. This job reads the minute sums from the first job. The top 100 lists of 24 separate hours cannot be merged into a correct daily list, because a steady item can miss every hourly list.

**What if a restaurant pushes its own item?** Rank by accepted orders, because an order costs money and a view does not. Count each user at most a few times per item and window, and remove flagged accounts in the batch path. Require a minimum number of distinct customers before an item can appear.

**What if the product wants trending items?** Compare the current rate of each item with its own normal rate at that hour, and require a minimum volume. Lunch and dinner peaks would otherwise make every item look like it is trending.

**What if the list feeds itself?** Items on the list get more views because they are on the list. Tag each event with the page that caused it, and give less weight to events from the list.

**What if the service runs in several regions?** A city belongs to one home region, so its list needs no merge across regions. For the global list, each item also has one home region, so each region sends its exact top 100 and a global merger combines them.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate asks the opening questions and draws the four stages of ingest, count, rank and serve. Reads come from a precomputed list. The candidate can explain a heap of size K and the overcount of a sketch.
- **Senior level (L5):** The candidate shows with arithmetic that exact counting fits. They explain why the local top K is enough and when it fails. They cover expiry, the watermark, duplicates, hot items and recovery without help, and they lead the discussion.
- **Staff level (L6):** The candidate makes the meaning of a result part of the API, with its status, version, age and completeness. They connect duplicate retention to the lateness rule, plan the batch recount, and choose the signal with the product and fraud teams. They also say which parts they would leave out of the first release.

**Plan for a 45-minute round:** Use 5 minutes for questions, 5 for arithmetic, 10 for the four stages, and 20 for deep dives. Keep the last 5 for failures and your own questions. The interviewer may add a requirement in the middle, so leave room in the 20 minutes.
