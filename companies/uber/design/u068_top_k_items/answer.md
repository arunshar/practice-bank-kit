# u068 answer: Top-K popular items

**Short version:** Events go to a durable log. A streaming path removes duplicates and adds counts per restaurant, item and minute. It writes one compact row per restaurant and minute to a store that is split by `restaurant_id`. A batch path recounts closed hours and days from the raw archive. A query adds at most 140 rows of one restaurant, picks the top K, and caches the answer for a minute.

One menu has about 100 items, so its counts stay exact and no sketch is needed. A sketch becomes an option only for a wide slice, such as all search queries in the app.

**Two forms:** The main answer solves the reported question, which asks for the top K of one restaurant over any window from 5 minutes to 30 days. The section "Practice form" keeps this bank's older version, with one global list and city lists for the last hour. Its counting methods also serve the reported variants with wide slices.

## **Clarify:**

Ask the first three questions before you draw anything.

| Question | Choice used here | Why it matters |
|---|---|---|
| What does "popular" mean: views, orders or a weighted mix? | Orders by default, views as a second metric | It decides which counts we keep. |
| Which window? | Any N from 5 minutes to 30 days, ending now | It decides the time buckets and how long they stay. |
| Which slice: one restaurant, a city, a segment or everything? | One restaurant | It decides the split of the data. It also decides whether a sketch is useful. |
| How fresh must it be? | Seconds for the last minute, final after 2 minutes | It decides whether we need a stream at all. |
| Are counts exact? | Yes for one restaurant | One menu is small. |
| How large is K? | 10 to 100 | A short list can be cached as one value. |

**Requirements to write on the board:**

- The service returns the top K items of a restaurant with their counts, for a metric and a window.
- Each accepted `event_id` counts once.
- Every response states the window edges, its age, and the time up to which the counts are final.
- Query latency is within 100 to 500 ms at p99. A slightly old list is better than an error.

## **Scale:**

The event rate, the event size and the latency come from the question. The other figures are my planning assumptions.

**Ingest:**

- 1M events/s x 1 KB = 1 GB/s, and 1 GB/s x 86,400 s = about 86 TB of raw events a day.
- I plan for a peak of 3 times the average. At 10 MB/s for one log partition, 3 GB/s needs at least 300 partitions, and I choose 512.
- At 10,000 events/s for one worker, 3M events/s needs 300 workers.

**Minute rows:** The stream writes one row per restaurant and minute, with a small map from item to count.

- There are 1M restaurants, so the store gets at most 1M / 60 = about 16,700 rows/s. That is 60 times fewer writes than 1M events/s. The source says that this cut makes one relational database possible as the serving store, which I would confirm with a load test.
- If each row is written twice, once early and once final, the factor is 30.
- The factor depends on the key. With one row per item, I assume 20M active items in a minute. The reduction is then only 60M / 20M = 3 times, so I group the items of one restaurant into one row.

**Count store for views:** One item and count pair takes about 16 bytes.

| Rows | Kept for | Active pairs, assumed | Size |
|---|---|---|---|
| Minute | 25 hours = 1,500 minutes | 20M per minute | 20M x 1,500 x 16 bytes = 480 GB |
| Hour | 32 days = 768 hours | 50M per hour | 50M x 768 x 16 bytes = 614 GB |
| Day | 32 days | 80M per day | 80M x 32 x 16 bytes = 41 GB |

The total is about 1.1 TB, or 3.4 TB with three copies. I assume that orders are 1% of the events, so order rows add little.

**Queries:** I assume 50,000 queries/s. With 90% answered from the cache, 5,000 queries/s read the store. A 24-hour window ending now needs at most 83 rows. At up to 1.6 KB each, that is 133 KB for one query and about 665 MB/s in total. Spread over 64 store nodes, each one reads about 10 MB/s.

**Shopping home page form:** 200M clicks a day / 86,400 = about 2,300/s on average. A peak of 20 times the average is about 46,000/s. At 200 bytes for one event, the peak is about 9 MB/s. This form is small, and exact counts fit in the state of the stream job.

## **API:**

```text
GET /v1/restaurants/{restaurant_id}/top-items?window=24h&k=10&metric=orders&lang=es

200 OK
{
  "restaurant_id": "r_81",
  "metric": "orders",
  "window_start": "2026-03-23T17:30:00Z",
  "window_end":   "2026-03-24T17:30:00Z",
  "final_until":  "2026-03-24T17:28:00Z",
  "computed_at":  "2026-03-24T17:30:06Z",
  "items": [
    {"rank": 1, "item_id": "burger", "name": "Hamburguesa", "count": 120},
    {"rank": 2, "item_id": "ramen",  "name": "Ramen",       "count": 90}
  ],
  "next_cursor": null
}

GET /v1/home/popular-products?segment=global&limit=20     shopping home page form
    -> items with item_id, score, rank, title, image and price
```

- The service returns 400 if the metric is unknown, if `k` is outside 1 to 100, or if the window is outside 5 minutes to 30 days.
- The home page call never counts anything. It reads a list that the stream job has already stored in Redis.

**Event contract:** One action sends one event.

```text
{ event_id, item_id, restaurant_id, city_id, type: view | add_to_cart | order | cancel,
  user_id or null, session_id, country, category, device: web | ios | android,
  event_time, source_page }
```

Views come from clients through a collector, which replies only after the log has stored the batch. A client that times out sends the same events again with the same IDs. Order events come from the order service through an outbox table, so a client cannot invent an order.

**Log key:** I key the log by a hash of `(user or session, item_id)`. Two copies of one event then reach the same worker, and so do repeated clicks of one visitor on one item. A hot item is still spread over many workers. Another common answer is `item_id` alone. It keeps all events of an item in order on one partition, and it overloads that partition when the item is hot.

## **Data model:**

```text
Count row (wide-column store, partition key = restaurant_id)
  restaurant_id, metric, grain (minute | hour | day), bucket_start, source (stream | batch)
      -> { item_id: count, ... }, version

Batch boundary (one row per grain)
  grain -> B, the end of the newest bucket that the batch path has published
           run_id of the batch output that is in use

Cached answer (Redis)
  topk:{restaurant_id}:{metric}:{window} -> ranked item IDs with counts, kept for 60 s

Wide list (Redis), one per segment and window
  popular:{segment_key}:{window} -> top 200 of (item_id, score, rank), version
```

The rows hold absolute counts. Writing the same row twice therefore leaves the same value, and a retry does no harm.

## **Architecture:**

The source advises candidates to draw this picture in less than 3 minutes.

```text
   views (collectors)        orders (outbox of the order service)
            \                 /
             v               v
      +-----------------------------------+
      | event log, key = (user, item)     |
      +--------+------------------+-------+
               |                  |
   batch path  v                  v   streaming path
      +----------------+   +------------------------------+
      | raw archive    |   | stage 1: dedup, bot filter,  |
      | object storage |   | sums of 1 s per item, minute |
      +--------+-------+   +--------------+---------------+
               |                          | shuffle by restaurant_id
               v                          v
      +----------------+   +------------------------------+
      | recount of each|   | stage 2: one owner for each  |
      | closed hour and|   | restaurant, writes minute    |
      | day            |   | and hour rows                |
      +--------+-------+   +--------------+---------------+
               | rows before B            | rows from B on
               v                          v
      +---------------------------------------------------+
      | count store, split by restaurant_id               |
      +-------------------------+-------------------------+
                                v
      +---------------------------------------------------+
      | query service: add rows, rank, drop unavailable   |<-- Redis answers, 60 s
      +-------------------------+-------------------------+<-- catalog cache: names,
                                v                              price, availability
                             caller
```

**Walk through one order:**

1. The restaurant accepts the order. The order service writes one outbox row for each order line, and a relay puts it in the log.
2. A stage 1 worker drops the event if its ID was already seen. Otherwise it adds 1 to a small sum for that restaurant, item and minute.
3. About once a second, stage 1 sends its sums to the owner of the restaurant.
4. The owner updates the open minute. When the minute ends, it writes the row, and it writes the row again when the minute is final.
5. A query for that restaurant reads the new row after its cached answer expires.

**Simplest first version:** For a small service, write minute sums to one relational table and rank on read. I would say this first and then show which number breaks it.

## **Deep dives:**

### 1. Split by restaurant, and count one menu exactly

The whole query concerns one restaurant, so `restaurant_id` is the partition key everywhere after stage 1. One query then reads one partition.

- **Exact is cheaper here:** A menu has about 100 items. A plain map takes 100 x 16 bytes = 1.6 KB. A sketch with a width of 1,000, a depth of 5 and 4-byte counters takes 20 KB, and it is only approximate.
- **What that sketch promises:** Its error bound is $e / 1000$, or about 0.27% of all events in the stream, with a failure chance of about $e^{-5}$ = 0.7% for one item. This is good for the largest items and poor for the many small ones.
- **Shards:** A plain `restaurant_id % shard_count` moves most keys when the shard count changes. I hash the ID into 1,024 fixed logical shards and move whole logical shards between nodes.
- **No list in advance:** There are millions of restaurants, and most of them are not read in a given minute. I compute an answer on the first read and cache it for 60 seconds. I publish lists in advance only when a few lists have very many readers, as on a home page.

### 2. Any window from 5 minutes to 30 days

A query adds buckets of three sizes. It uses day rows for whole days, hour rows for the remaining whole hours, and minute rows at the edges.

| Window | Rows to read at most |
|---|---|
| 1 hour | 60 |
| exactly 24 hours | 60 minutes + 23 hours = 83 |
| any N up to 24 hours | 118 minutes + 22 hours = 140 |
| exactly 30 days, start rounded to the hour | 112 |
| any whole number of hours from 25 hours to 30 days | 133 |

I checked these limits with a small script that tried every end minute of a day for every window in the table.

- **Rounded start:** Minute rows are kept for 25 hours only. A longer window therefore starts on a full hour, and the response states that start.
- **Top K per bucket is not enough:** The top lists of 24 separate hours cannot be merged into a correct daily list, because a steady item can miss every hourly list. The rows keep all items of the menu, so the sum is correct.
- **Raw scans:** Reading the raw events of the last N hours for each query or each update would repeat the same work, so nothing on the query path touches raw events.

**Tumbling and sliding windows:** A tumbling window covers fixed hours, such as 12:00 to 13:00. It needs one counter per item, and the result jumps at each hour. A sliding window ends now and moves each minute. Its oldest minute must be subtracted, so the system has to keep the count of each minute. A 24-hour window has 1,440 of them. Minute buckets with a rolling sum give a sliding window in steps of one minute, and that is enough here.

### 3. Batch and stream together, or stream only

This is the main choice that the interviewer wants to hear. Running both paths is often called the Lambda architecture, and the source names it as the standard strong answer.

| Point | Batch plus stream | Stream only |
|---|---|---|
| Fresh counts | The stream gives them. | The stream gives them. |
| Late events | The batch adds them when it recounts the hour. | They are lost after the allowed delay, or the state must wait longer. |
| New ranking rule or a bug | Run the batch again over the archive. | Replay the log through a second copy of the job. |
| Code | Two paths can drift apart. | One path. |
| Cost | Two systems run all the time. | One system runs, plus spare capacity for a replay. |

I choose both paths for this question, because the window reaches 30 days and events keep arriving late. The batch owns closed hours and days, and the stream owns the recent part. Both paths use one shared library for validation and counting rules, so they do not drift apart.

**When I would choose the stream alone:** The longest window is about a day, or the team accepts small errors in old hours. A replay must then be affordable. With capacity for 3M events/s and live traffic of 1M/s, 2M/s are spare. One day holds 86.4 billion events, so a replay of one day takes 43,200 seconds, or 12 hours.

**When batch alone is enough:** The result may be a day old. A nightly job reads the archive, writes one list per restaurant, and needs no stream at all.

**Batch cost:** One hour of raw events is 3.6 TB. With 200 readers at 100 MB/s each, the scan takes 180 seconds. An hourly job is realistic.

### 4. The batch result must not replace fresher counts

Suppose that the batch job for 12:00 to 13:00 finishes at 13:40 and writes a top list directly to Redis. The list on the page then goes back to 13:00. I would name three possible rules and pick one.

1. **Repair only:** The batch output is used for backfill and for corrections. The stream feeds all reads.
2. **Base plus changes:** The batch gives a starting count, and the stream adds the events after it.
3. **Merge by watermark:** The query reads batch rows before a boundary B and stream rows from B on.

I choose the third rule. B is the end of the newest hour that the batch has published completely.

- Batch rows and stream rows are stored separately, so neither path overwrites the other.
- B lies on a bucket edge, so each bucket comes from exactly one path and no event is counted twice.
- The job writes all rows of the hour first. It then moves B in one small update, and it never moves B back. A bad run is repaired by pointing to a new `run_id`.
- Minute rows always come from the stream. The two edges of a window can therefore miss events that arrived more than 2 minutes late.
- When the batch is late, B stays where it is, and the query reads more stream hours. The stream keeps its hour rows for 3 days to allow this.

**Why the archive stays:** The raw events let the batch recount after a bug, apply a new ranking rule, and rebuild the store or Redis after a loss.

### 5. Wide slices: cities, search queries and the home page

A wide slice has far more items than one menu. I use two keyed stages.

1. **Count:** Key by `(segment_key, item_id)`, and keep minute buckets and a rolling sum for each item.
2. **Rank:** Each counting worker sends its local top 200 of each segment once a minute. One ranking worker per segment merges them and writes `popular:{segment_key}:{window}` to Redis. Part P4 of the practice form explains why the local lists are enough.

**Segment key:** One string names the slice, such as `global`, `country:US`, `visitor:signed_in` or `country:US:category:electronics`. The read API builds the same string from the query parameters. The stream copies each event into every segment that it belongs to, before the counting stage. At the home page peak, 5 segments per event give 46,000 x 5 = 230,000 updates/s. Four dimensions have 16 combinations per event, so I support only the segments that a page shows.

- **Restaurants per city:** The item is now the restaurant. Its owner already has the total of its menu, so it sends one number per minute to the ranking worker of its city.
- **Search queries:** The key is free text and has no fixed limit. I clean it first with one rule for case, spaces and Unicode form, and I keep a separate list for each language. A query appears only after a minimum number of different people used it, because a rare query can contain personal data. This is the slice where a sketch is worth its error.

### 6. Exact counts or a sketch

A count-min sketch is a table with d rows and w counters per row. Each event adds 1 to one counter in every row, and the estimate is the smallest of the d values. With additions only, it never undercounts, but shared counters can make it overcount.

With N events, w = e / epsilon and d = ln(1 / delta), the extra count is at most epsilon x N with probability at least 1 - delta. That statement is about one item at a time.

**Sizing for one hour of the practice form, which has 360 million events:**

- Let epsilon be 0.00001. Then w is about 271,829.
- With d = 5, delta is about 0.7%.
- With 4-byte counters, one sketch takes about 5.4 MB, and 60 minute sketches take about 326 MB.
- The error bound is 0.00001 x 360 million = 3,600 events.

**Does that error matter?** Assume that events follow a Zipf law with exponent 1 over 10 million items. The item at rank 100 then has about 215,600 events, and rank 101 has about 213,500. The gap is about 2,100, which is smaller than the 3,600 bound. The sketch can therefore swap items near rank 100, although the top few are safe.

**Four limits to mention:**

- The sketch cannot list its items. It needs a candidate heap or a structure such as Space-Saving beside it.
- Minute sketches can be added or subtracted only if they share the same size and hash functions.
- Cancellations break the "never undercounts" promise when a net count in the window goes negative. Orders are few, so count them exactly and use the sketch only for views.
- Lists for many cities or segments need candidates for each one, so part of the memory saving disappears.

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

This code was run for this entry. On Example 2 with K = 2, a width of 1,000 and 5 rows, it returned `burger` with 120 and `ramen` with 90. With one row of only 2 counters and seed 0, `burger` and `salad` share a counter. Adding `burger`, `ramen` and then `salad` returned `salad` with 160 in first place, which shows how an overcount can change the ranking.

A second run drew 200,000 events over 20,000 items with Zipf weights, using w = 4,096 and d = 5. It found all 10 of the true top 10 for each of three random seeds.

**Choose by the slice:**

| Slice | Method | Reason |
|---|---|---|
| One menu | Exact map | 1.6 KB per row is less than the sketch. |
| Home page with 200M clicks a day | Exact counts in the stream state | A day has at most 200M pairs of product and minute. At 16 bytes each, that is 3.2 GB for each copy of the events. |
| Ten million items in an hour | Exact counts over 64 workers | The practice form needs at most 6.8 GB. |
| All search texts or ad clicks at web scale | Sketch plus a heap | The number of keys has no useful limit. |

The small sketch of deep dive 1 does not fit a global list. At 1M events/s, one hour has 3.6 billion events, and 0.27% of them is 9.8 million. Under the Zipf law used above, only about the top 22 items have more events than that bound.

**Update step of the streaming path:** Interviewers sometimes ask for pseudocode. This is the exact version for one slice, and the class above is the sketch version.

```python
from collections import Counter, deque
import heapq

class RollingTopK:
    """Exact counts of one slice over the last `size` full minutes."""

    def __init__(self, size, k):
        self.size, self.k = size, k
        self.open = Counter()    # the minute that is still filling
        self.closed = deque()    # the full minutes inside the window
        self.total = Counter()   # sum of the closed minutes

    def add(self, item, n=1):
        self.open[item] += n     # n = -1 for a cancellation

    def end_minute(self):
        """Close the minute, slide the window and return the new top k."""
        self.total.update(self.open)
        self.closed.append(self.open)
        self.open = Counter()
        if len(self.closed) > self.size:
            self.total.subtract(self.closed.popleft())
        self.total = Counter({i: c for i, c in self.total.items() if c})
        positive = (p for p in self.total.items() if p[1] > 0)
        return heapq.nsmallest(self.k, positive, key=lambda p: (-p[1], p[0]))
```

I ran this class against a recount of the raw events on 300 random streams with cancellations, and the lists matched. On Example 3 it returned `burger` with 120 and, 5 minutes later, `ramen` with 90.

### 7. Hot items and partition skew

Assume that one item in a large city gets 20% of the traffic, or 200,000 events per second. With a log keyed by `item_id`, a normal partition gets 800,000 / 512 = about 1,560 events per second. The hot partition gets about 201,560, which is 129 times as much.

- **At the log and stage 1:** The key `(user, item)` spreads that item over all partitions. Each stage 1 worker sends one message per restaurant and second, so 300 workers send at most 300 messages per second to the owner.
- **With an item key:** A detected hot item can get a random or hashed prefix, such as `{0..15}:item_id`. A later step must add the 16 parts before anything is ranked. Duplicates must be removed before a random prefix is used, or the prefix must come from a hash of `event_id`.
- **At the cache:** A viral restaurant is read very often. API servers keep its answer in local memory for a few seconds, and only one request recomputes an expired answer.
- **Limit:** The long tail gains little from the sums of one second, because most tail items appear at most once in that second.

### 8. Window choice, blends and weights

**Window:** The last hour shows trends and changes fast. The last 24 hours is steady and covers lunch and dinner. Seven days is usually too old for a home page, and it fits a "most loved" list better.

**Blend:** The source suggests a score such as 0.7 x last hour + 0.3 x last 24 hours. Raw sums hide a problem, because a steady item has 24 times as many events in a day as in an hour. The day part is then 7.2 / 7.9 = 91% of its score.

| Item | Last hour | Last 24 hours | Blend of sums | Blend of hourly rates |
|---|---|---|---|---|
| Steady item | 100 | 2,400 | 70 + 720 = 790 | 70 + 30 = 100 |
| Item that just went viral | 500 | 500 | 350 + 150 = 500 | 350 + 6.25 = 356.25 |

I therefore divide the 24-hour count by 24 before I blend. The viral item then comes first, which is the purpose of the blend.

**Weights:** With 10 for a purchase, 3 for an item added to the cart and 1 for a click, a product with 4 purchases, 10 adds and 60 clicks scores 40 + 30 + 60 = 130. I store one count for each signal and apply the weights when I rank. A change of the weights then needs no recount.

### 9. Duplicates, bots and cancellations

Stage 1 stores the IDs that it has accepted, grouped by event minute. Once the watermark closes a minute, any later copy from that minute is rejected as too late, and the IDs of that minute can go. At 1M events/s and 5 minutes of IDs, there are 300M IDs. At 40 bytes each, they take 12 GB over all workers.

Pre-summing must come after this step. Once events have been added together, the IDs are gone and a repeat cannot be found. A Bloom filter would use less memory, but a false positive would drop a real order.

**Abuse:** I use four filters, from cheap to strict.

1. Drop known bots, internal accounts and test traffic at the collector.
2. Count at most one view per visitor and item in a short interval, for example 10 minutes. The log key sends both views to the same worker, so this needs only local state.
3. Rank by orders where money is at stake, because an order costs money and a click does not.
4. Ask for a minimum number of different customers before an item can appear. The batch path removes the events of accounts that were flagged later.

**Cancellations:** A cancellation is its own event with its own ID and time, and it adds -1 to the minute when it happens. This rule keeps every bucket additive, and a cancellation never changes a closed bucket. The cost is a small mismatch, because an order can leave the window before its cancellation does. A negative total counts as zero in the ranking. If the product needs perfect netting, it should count completed deliveries, which makes the list about one delivery time older.

### 10. Late and out-of-order events

- The watermark is the event time that the system believes it has fully received. Each source partition takes its highest event time, caps it at the current clock time, and subtracts 2 minutes. A worker takes the minimum across its inputs.
- An event that is out of order but still allowed goes into its own minute bucket.
- The first write of a minute row comes from a clock timer. The final write comes from the watermark.
- An event whose minute is closed goes to a late-event metric. It is still in the archive, so the batch recount includes it.
- A quiet partition would hold back the minimum forever, so the worker marks it as idle after a short timeout.
- A phone with a fast clock could close minutes too soon. The cap prevents this, and the collector rejects events that are more than 30 seconds in the future.
- Stage 1 must send its pending sums before it forwards a watermark. Otherwise those sums reach the owner after the minute has closed.

### 11. Items that are unavailable or removed

The counts measure demand, and the response must show only items that a customer can order now. The read path fetches about 2K candidates, drops the unavailable ones with a catalog cache, and cuts the list to K. For a limit of 20 it reads 40. If fewer than 20 remain, it reads the rest of the stored list.

For one restaurant the whole menu is ranked anyway, so the filter has no extra cost.

- **Removed in the middle of a window:** Its old counts stay in the buckets, and the filter hides it at once. If it comes back, its counts are still correct.
- **Filter in the stream:** The ranking job can also read catalog changes and skip removed items. This makes the list cleaner. It reacts only once a minute, so the check on read stays.
- **Short list:** If too few items remain, the response holds fewer than K items and does not fill the gap with unavailable ones.

### 12. Paging, languages and other API details

**K above 100:** The stream publishes more rows, for example 1,000, in blocks of 100. The cursor holds the version of the list and the next rank. All pages of one visit read the same version, so a refresh between two pages cannot repeat or skip an item. Old versions stay for 10 minutes. A caller who needs the full ranking gets a file from the batch path.

**Languages:** Count by `item_id` and never by name, because one dish can have names in several languages and a name can change. The API adds the name from the catalog by `(item_id, language)`, and it falls back to the default language of the restaurant. Cached answers hold IDs and counts, so one cached answer serves every language.

### 13. Recovery without double counting

Stream workers save their state and their log offsets in one checkpoint. After a crash they restore both and read the log again from that offset. The dedup set and the counts return to the same moment, so a replayed event is counted once.

A replay can write the same row twice. Each row holds an absolute count and a version, and the store keeps the higher version. A repeated write therefore changes nothing. The batch job writes its rows under a new `run_id`, so a job that runs twice does not add to its earlier output.

**Audit:** After each batch run, a check compares the stream rows of that hour with the batch rows. A small difference is expected, because the batch includes the late events. A large one means that one of the paths has a bug.

## **Practice form: global and city lists for the last hour:**

This part solves variant 7 of `question.md`, which is this bank's own. Its numbers are 100,000 events/s, 10 million active items in an hour, 500 cities and 1,000 reads/s. Use it when the interviewer asks for one list over all items.

### P1. Scale, API and data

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
- Part P2 keeps about 64 minutes of buckets, which adds at most about 7% to the pairs.

**Duplicate state:** If IDs stay for 5 minutes, there are 100,000 x 300 = 30 million IDs. At 40 bytes each, they take 1.2 GB.

**Conclusion:** With 64 workers, each one holds about 156,000 items and at most about 106 MB of counts. Exact counting is affordable here.

**Ranking and serving:**

- Each worker scans 156,000 items once a minute and feeds a heap for the global list and a heap for each city.
- There are 501 scopes x 2 metrics x 2 statuses = 2,004 results per minute.
- One result has 100 rows x about 60 bytes = 6 KB, so one minute of results is about 12 MB.
- Two hours of results take 120 x 12 MB = 1.44 GB in Redis.
- 1,000 reads/s x 6 KB is at most 6 MB/s.

**What changes in the picture:** The log and stage 1 stay as they are. Stage 1 shuffles by `item_id`, so each of 64 owners holds the full count of its items. Each owner publishes its local top 100 every minute, both globally and for each city. Mergers combine those lists and write the results to Redis, so a read never touches the counting state.

```text
 stage 1 --> 64 owners by item_id --> local top 100 per scope --> mergers, split by scope
                                                                      |
                                       API servers, 1 s cache <-- Redis: fixed results
                                                                  + latest pointer
```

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

```text
Count state (stage 2, key = item_id, one set per metric)
  city_id
  buckets      : sparse map minute -> net count
  prelim_total : count in the newest preliminary window
  final_total  : count in the newest final window

Local snapshot (one per owner, scope, metric, window and status)
  window_end, version, owner_id, top 100 of (item_id, count)

Published result (Redis)
  toplist:{scope}:{metric}:1h:{status}:{window_end} -> 100 rows, TTL 2 h
  toplist:{scope}:{metric}:1h:{status}:latest       -> window_end, version
```

### P2. Minute buckets and the sliding hour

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

### P3. Why a small running heap is wrong

A common mistake is to keep a heap of K items and update it only when an event arrives. Counts also fall when an old minute leaves the window. In Example 3, `ramen` takes first place without a single new order.

The owner therefore keeps every active count. At the minute boundary it scans those counts and uses heaps of 100 for that one scan. The cost is O(N log 100) for N about 156,000. An ordered index would also work, but it would pay on every update for a result that is published once a minute.

### P4. Why the top 100 from each owner is enough

Suppose that an item is outside its owner's top 100. At least 100 items on that owner rank above it, so it cannot be in the overall top 100. The argument needs three conditions:

- One owner holds the full count of each item.
- Every owner uses the same order, including the tie rule.
- All lists describe the same scope, metric, window and status.

The first condition breaks if an item is split. Take K = 1, and let `burger` have 60 orders on each of two workers. Let `ramen` have 70 orders on the first worker. The first worker reports `ramen` with 70, and the second reports `burger` with 60. The merger picks `ramen`, but `burger` has 120. Partial counts must therefore be added before ranking.

### P5. One list for each city

An item has one city, so its owner already holds the full count that the city list needs. The same scan fills the global heap and the heap of the item's city.

With 500 cities, an owner holds about 156,000 / 500 = 312 items per city on average. It publishes at most 100 of them for each city. All owners together send at most 64 x 501 x 100 x 2 metrics = 6.4 million rows per minute for one status. At 24 bytes each, that is about 154 MB, so the mergers are split by scope.

A brand list is different. The same burger brand has many item IDs on many owners, so the job must shuffle by brand and add the counts before it ranks.

### P6. Publishing and repair

A replay can publish the same snapshot twice. The merger keys snapshots by owner, scope, metric, window, status and version, so a repeat replaces the same row. The result is written under a fixed key first, and then a small Redis script moves the `latest` pointer. The script moves it only forward, so an old merger that wakes up cannot bring back an older window.

If one owner is slow, the preliminary result goes out with 63 of 64 partitions shown, and the final result waits. An hourly batch recount checks each finished window. If the difference is above a set limit, it publishes the same window again with a higher version.

### P7. From one hour to 24 hours

Assume 100 million distinct items and 2 billion non-empty pairs of item and 5-minute bucket. The pairs take 2 billion x 16 bytes = 32 GB, and the item table takes 100 million x 100 bytes = 10 GB. The 42 GB total is about 656 MB per worker, so I would keep it in an on-disk state store. This job reads the minute sums from the first job.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Paths | Batch plus stream, merged at B | Stream only, with replay | The longest window is short, or the team wants one code path |
| Counting, one menu | Exact map | Sketch | It does not win for a menu of 100 items |
| Counting, very many keys | Sketch plus a heap | Exact counts over more workers | The counts must be audited |
| Answer for a restaurant | Computed on read, cached 60 s | Published each minute | A few lists have very many readers |
| Row shape | One row per restaurant and minute | One row per item and minute | Single items are read or updated alone |
| Log key | `(user, item)` | `item_id` | Order of events per item matters, and traffic is even |
| Window start | Rounded to the hour above 24 hours | Exact to the minute | Contracts need exact edges, and minute rows can stay for 30 days |
| Finality | Wait 2 minutes | Wait longer or shorter | Late data is more common, or speed matters more |
| Signal | Accepted orders | Completed deliveries or a weighted mix | Cancellations are common, or orders are rare |

**What exactness costs:** It costs memory for every active item and every recent ID, a shuffle, larger checkpoints, and the 2-minute wait. The result is still exact only for accepted events.

**When an estimate is fine:** A "popular now" row on the home page can accept small errors near the cutoff. Payments, contracts and reports to restaurants should use the batch counts.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A collector stops | Clients time out | Clients retry with the same IDs through another collector |
| The outbox relay stops | Order counts stop growing | Alert on its lag, and let it resume from its last position |
| A stream worker stops | The newest minutes of its restaurants are missing | Restore the checkpoint and replay the log. The field `final_until` shows the gap. |
| The batch job is late | B does not move | Queries read more stream hours, and an alert fires before the 3-day limit |
| The batch job has a bug | Closed hours are wrong | Point to the earlier `run_id`, repair the job and run it again |
| One count store node is down | Some restaurants lose their source | Read a replica, and serve the cached answer with its age |
| Redis is down | All queries reach the store | The load rises from 5,000 to 50,000 queries/s, so each server keeps a local cache and limits recomputation |
| The late-event rate jumps | Recent counts are too low | Alert, find the source, and let the batch recount the hours |
| A restaurant repeats events with new IDs | A false item ranks high | Count one view per visitor and interval, and rank by orders |

**Catch-up time:** Suppose that the stream is down for 10 minutes and can process 3M events per second. The backlog is 600 million events. Live traffic uses 1M per second, so 2M per second remain. The job needs about 300 seconds to catch up.

**Metrics to watch:**

- Consumer lag and watermark lag, for each partition.
- The distance between now and B. Page someone when it passes 6 hours.
- Late events, duplicate drops and filtered bot events, as a share of traffic.
- State size, checkpoint duration, and the ratio of the busiest worker to the median.
- API latency, error rate and cache hit rate.
- The share of responses that hold fewer than K items.
- The difference between stream rows and batch rows for the same hour.

## **Follow-ups:**

1. **How do you page past 100?** The cursor names the list version and the next rank, so all pages come from one fixed list. Deep dive 12 has the details.
2. **What about several languages?** I count by `item_id` and add the name on read. Search queries are the exception, because their key is text. They get one cleaning rule and one list for each language.
3. **What if an item leaves the menu in the middle of a window?** The counts stay, and the read path hides the item at once. It reads about 2K candidates so that the list still reaches K.
4. **How do you handle a hot item?** I key the log by user and item, and I sum for one second before the shuffle. An item with 200,000 events per second then costs its owner at most 300 messages per second.
5. **How do you protect fresh results from a late batch?** Batch rows and stream rows are separate, and the boundary B decides which one a query reads. The batch never writes a list to Redis.
6. **How do you keep the ranking honest?** I filter bots and staff, count one view per visitor and interval, and rank by orders. I also require a minimum number of different customers.
7. **Fixed or sliding window?** A fixed hour needs one counter per item and jumps at the hour. A sliding window must subtract its oldest part, so it keeps one count per minute.
8. **What is the update step?** Add the event to the open minute. At the end of the minute, add that minute to the total, subtract the minute that left, and rank the items with a positive total. Deep dive 6 has the code.
9. **How do you handle late or out-of-order events?** I use event time and a watermark with a 2-minute allowance. Allowed events correct their own minute row. Later events go to a metric, and the batch recount includes them.
10. **How do you count a repeated event once?** Stage 1 keeps accepted IDs until the watermark closes their minute. After that, the lateness rule rejects any copy.
11. **How does a cancellation change the count?** It adds -1 in its own minute. Deep dive 9 explains the small mismatch and the alternative of counting completed deliveries.
12. **How do you prove that the totals are correct?** The batch job recounts each closed hour from the archive, and I compare its rows with the stream rows. The number of accepted order events must also match the order database for that hour.

**Three more questions that fit here:**

- **What if the product wants trending items?** Compare the current rate of each item with its own normal rate at that hour, and require a minimum volume. Lunch and dinner peaks would otherwise make every item look like it is trending.
- **What if the list feeds itself?** Items on the list get more views because they are on the list. Each event names the page that caused it, and I give less weight to events from the list.
- **What if the service runs in several regions?** A restaurant belongs to one home region, so its list needs no merge across regions. For a global list, each item also has one home region, so each region sends its exact top 100 and a global merger combines them.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate agrees on the meaning of popular, the window and the slice before drawing. They write the read API and the event format without a reminder. They draw the log, the two paths, the store and the query service. They can explain a heap of size K and the overcount of a sketch.
- **Senior level (L5):** The candidate shows with arithmetic that one menu needs no sketch. They build any window from minute, hour and day rows, and they compare batch plus stream with stream only. They state one rule that keeps the batch from replacing fresh counts. They cover duplicates, hot items and late events without help.
- **Staff level (L6):** The candidate makes the meaning of a result part of the API, with its window edges, age and finality. They notice that a blend of raw sums favors old items, and that the 60-fold cut in writes depends on the row key. They choose the signal with the product and fraud teams, and they say which parts they would leave out of the first release.

**Plan for a 60-minute round:** Use 7 minutes for questions, 6 for arithmetic, 7 for the API and the event format, and 10 for the diagram. Spend 25 on deep dives, and keep the last 5 for failures and your own questions. The interviewer may add a requirement in the middle, so leave room in the 25 minutes.
