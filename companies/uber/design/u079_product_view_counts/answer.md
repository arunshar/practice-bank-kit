# u079 answer: Product page view counting

**Short version:** The browser sends each page open to a collector, which stores it in a durable log. A stream job removes duplicates, adds up views in two stages, and writes absolute daily counts to a key-value store. Reads come from a cache with a short lifetime. A daily batch job recounts each finished day from the raw events. All numbers are practice assumptions, because the prompt gives none.

## **Clarify:**

| Question | Default if the interviewer leaves it open |
|---|---|
| Does the count mean all opens or unique people? | All opens. I also keep a second count with a limit per viewer. |
| How fresh must it be? | 30 seconds at p95 |
| Does money depend on it? | No, so eventual consistency is acceptable. |
| Where is it shown? | On product pages and on listing pages |
| Is it a lifetime count? | Yes, with a daily history |
| Must the page wait for it? | No. The page loads without the count if the read fails. |

**Requirements to write on the board:** Record each open once, read a count by product, survive a hot product, and never slow down the page.

## **Scale:**

**Writes:**

- The average is 1,000,000,000 / 86,400 = about 11,600 views per second.
- The normal peak is 5 times that, or about 58,000 per second. A major sale reaches about 116,000, so I size the pipeline for 120,000.
- At 200 bytes per event, the sale peak is about 23 MB per second. The number of events matters more than the bandwidth.

**Reads:**

- Product pages read 1 billion counts per day.
- Listing pages read 500 million x 20 = 10 billion counts per day.
- The total is 11 billion per day, or about 127,000 counts per second on average and 637,000 at the normal peak.
- A listing page asks for 20 counts in one call. The peak is therefore about 87,000 calls per second.
- With a 90 percent cache hit rate, about 64,000 counts per second reach the store at peak.

**Storage:**

- **Raw events:** 1 billion x 200 bytes = 200 GB per day. In 90 days this is 18 TB, or about 4.5 TB at 4 to 1 compression.
- **Log:** 200 GB x 7 days x 3 replicas = 4.2 TB before compression.
- **Current counts:** 500 million x 200 bytes = 100 GB, or 300 GB with 3 replicas.
- **Daily history:** 100 million rows x 40 bytes = 4 GB per day, or 1.6 TB for 400 days.

**Duplicate state:**

- Event IDs stay for 25 hours. This is about 1.04 billion IDs x 40 bytes = 42 GB, or about 650 MB on each of 64 workers. It fits in an on-disk state store such as RocksDB.
- The viewer limit keeps an entry for 35 minutes. At a constant 58,000 per second this is 122 million entries x 64 bytes = 7.8 GB, or about 122 MB per worker.

**Conclusion:** The data is small. The hard parts are the hot product, the retries, and a read rate about 11 times the write rate.

## **API:**

```text
POST /v1/products/{product_id}/views
  { "event_id": "uuid", "opened_at": "...", "sent_at": "..." }
  202 { "status": "accepted" }     the log has stored the event
  400  the request is malformed
  429 or 503  try again later with the same event_id

GET /v1/products/{product_id}/view-count
  200 { "product_id": "P1", "count": 48213, "metric": "views", "as_of": "..." }

GET /v1/view-counts?ids=P1,P2,...            up to 100 products
  200 { "counts": [ { "product_id": "P1", "count": 48213 } ], "missing": [] }

GET /v1/products/{product_id}/view-history?from=2026-05-01&to=2026-05-07
  200 { "days": [ { "day": "2026-05-01", "views": 910, "qualified_views": 702, "final": true } ] }
```

- **Who sends the write:** The browser or the app sends it after the page opens. A content delivery network (CDN) may serve the page from its cache, so the origin server would miss some opens.
- **Retry:** The client creates `event_id` once per open and reuses it on every retry.
- **Viewer:** The collector reads the viewer from the signed session. The client cannot choose a viewer in the body.
- **Meaning of 202:** The event is safe, but the count may not include it yet.
- **Access:** The history endpoint checks that the caller owns the product.

## **Data model:**

| Store | Key | Fields |
|---|---|---|
| `view_events` (log, then archive files) | log partition and offset | event_id, product_id, viewer_hash, opened_at, received_at, user agent class |
| `product_counts` (key-value store) | product_id | base_views, base_qualified, closed_through, open_days, writer_epoch, updated_at |
| `daily_views` (history) | product_id, day | views, qualified_views, final |

The row in `product_counts` separates finished days from open days:

```text
P1: base_views = 47,300     closed_through = 2026-05-08
    open_days  = { 05-09: 610, 05-10: 303 }
    count      = 47,300 + 610 + 303 = 48,213
```

- **Stream job:** It sets the value of an open day. It never adds to it, so repeating the write is harmless.
- **Batch job:** It moves one finished day into `base_views` in a single atomic update.
- **State size:** Stream workers only remember the open days. They do not hold lifetime totals for 500 million products.
- **Sharding:** The store hashes `product_id`. Reads and writes touch one row, so no request spans shards except a batched read.

I choose a key-value store with atomic conditional updates on one row, such as DynamoDB. The access pattern is a lookup by key, and no query needs a join.

## **Architecture:**

```text
 WRITE PATH
 browser / app
      | POST view (does not block the page)
      v
 +-------------+     +--------------------------------------+
 | Collector   |---->| Durable log, 128 partitions          |
 | validate,   |     | key = hash(product_id, viewer_hash)  |
 | rate limit  |     +--------------------------------------+
 +-------------+          |                         |
                          v                         v
              +------------------------+     +--------------+
              | Stage 1 (64 workers)   |     | Raw archive  |
              | drop repeated event_id |     | 90 days      |
              | apply 30-minute limit  |     +--------------+
              | sum for 5 seconds      |            |
              +------------------------+            v
                          | partial sums     +--------------+
                          | key = product_id | Daily batch  |
                          v                  | exact recount|
              +------------------------+     | close day    |
              | Stage 2 (owner)        |     +--------------+
              | total per open day     |            |
              | write every 5 seconds  |            |
              +------------------------+            |
                          | set open day            | add to base
                          v                         v
              +--------------------------------------------+
              | product_counts (key-value, by product_id)  |
              +--------------------------------------------+
 READ PATH                ^
 page / listing --> Count service --> Redis (10 s) --> store
                    (1 s local cache)
```

**Walk through one view:**

1. The page opens and sends `e1` for product P1.
2. The collector checks it, adds the receive time, and replies after the log has stored it.
3. The log key combines product and viewer. All copies of `e1` go to the same partition while the session stays the same. If the viewer signs in between two tries, the copies can land on different partitions. The live count is then one too high until the batch job removes the repeat.
4. A stage 1 worker sees a new `event_id` and adds one to its partial sum for P1 and that day.
5. Within 5 seconds it sends the partial sum to the one stage 2 worker that owns P1.
6. The owner adds it to the total for that day and writes the new total.
7. The next cache refresh shows the new count.

**Freshness budget:** The log takes about 0.5 seconds, each stage waits up to 5 seconds, the store write takes about 0.5 seconds, and the cache is up to 10 seconds old. The local cache adds at most 1 second. The worst normal case is about 22 seconds, which is inside the 30-second goal.

## **Deep dives:**

### 1. Correct counts under concurrency

Two servers can both read 500 and both write 501, and then one view is lost. There are four ways to fix this:

| Option | Strength | Weakness |
|---|---|---|
| `UPDATE ... SET views = views + 1` | It is simple and correct for simultaneous requests. | Every view of a hot product waits for the same row lock. |
| Redis `INCR`, copied to a database later | It is very fast. | A crash can lose recent counts, and one key still lives on one node. |
| Sharded counter with N rows per product | It spreads the writes. | Every read must sum N rows. |
| Log and stream aggregation | It absorbs bursts, allows a recount, and combines hot writes. | It has more parts, and the count is some seconds old. |

I choose the log and stream job at this scale. An atomic increment has a second weakness that is easy to miss: it is **not idempotent**. If the reply is lost and the client tries again, the counter goes up twice. The `event_id` solves this problem, and the increment alone does not.

### 2. Counting a retry once

- **In the log:** Delivery is at least once, so copies are expected.
- **In stage 1:** The worker keeps each `event_id` for 25 hours. An event more than 24 hours late is not counted. A copy is therefore either recognized or too old, and the extra hour covers small clock differences.
- **In stage 2:** Input positions, duplicate state and totals belong to the same checkpoint. After a crash, the job restores all of them together and reads the log again from that point.
- **In the store:** The owner writes "05-10 is 303". A replay writes the same value again and does no harm.

A restored owner is behind for a short time, so it could write 290 over 303. To prevent this, a new owner reads the stored row first and never publishes a lower value for an open day. Each write also carries `writer_epoch`, and the store rejects an old owner that is still running.

### 3. The hot product

**First limit:** Assume that one partition of the store accepts about 1,000 writes per second. A product with 20,000 views per second needs 20 times that, although the cluster as a whole is almost idle.

- **Log:** The key includes the viewer, so the views of one product spread over all 128 partitions. With `product_id` alone, one partition and one worker would receive all 20,000 per second.
- **Stage 1:** Each of 64 workers sends at most one partial sum per product and day every 5 seconds. The owner receives about 64 / 5 = 13 messages per second.
- **Store:** The owner writes one row every 5 seconds. That is 0.2 writes per second for 100,000 views.
- **Reads:** Each count server keeps very popular counts in memory for 1 second. With 40 servers, Redis sees at most about 40 reads per second for that product.

**Limit of batching:** Batching helps the hot products and does little for the rest. A product with one view in 5 seconds still needs one write. The worst case is close to one store write per view, or 58,000 per second at the normal peak and 116,000 in a sale. I would size the store for the normal peak. During a sale, products with few views can flush every 60 seconds. Their counts then miss the 30-second goal, so I would agree on that exception with the product team first.

**If the interviewer prefers sharded counters:** 20,000 / 1,000 = 20 rows, so I would use 32 for some room. Only hot products should have them, because the reader must know N and sum the rows.

### 4. Limiting repeated views

- **Rule:** A view qualifies when the viewer has no qualified view of that product in the last 30 minutes. The state is one timestamp for each pair of viewer and product.
- **Placement:** The log key already sends one viewer and product to one worker, so the check is a local lookup.
- **Late views:** A view that arrives more than 5 minutes after it was opened counts in `views` at once. The batch job decides whether it qualifies, because it can sort all events by time.
- **Alternative:** Redis with `SET key NX EX 1800` gives the same rule in a small system. At this scale it adds one remote call per view. A crash between that call and the increment would also lose the view.

This limit stops refreshing. It does not stop a person who uses many sessions. For that, the collector limits the rate per address and account, and known bots are labeled. The batch job can remove flagged traffic from `qualified_views` later. I would keep `views` as the plain number of opens.

### 5. Read path and caching

- The count service checks its local cache, then Redis, then the store.
- Redis entries live for 10 seconds with a small random change, so that they do not all expire together.
- When a popular entry expires, one request refreshes it and the others receive the old value.
- A missing row means zero views. The service caches the zero too, because many products have no views.
- I do not delete cache entries on every write. Counts change all the time, so deletion would empty the cache for exactly the hottest products.
- The page allows 50 ms for the count. After that it hides the number and continues.

### 6. Fresh counts against cheaper counts

| Choice | Delay | Cost |
|---|---|---|
| Increment the store in the request | almost none | The page depends on the counter, and hot rows block. |
| Stream job with 5-second sums and a 10-second cache | about 22 seconds at worst | A log and a stream job must run all the time. |
| Hourly batch job | over one hour | It is the cheapest and easiest to repeat. |

Nobody can tell whether 48,213 is 20 seconds old, so I take the middle option. If a seller must see each view at once, I would shorten the two sums to 1 second and skip the cache for that screen.

### 7. Closing a day with an exact recount

1. Day D ends at midnight UTC. Late events may arrive for 24 hours, so the job starts 26 hours after the end.
2. The job checks that the archive is complete for that period.
3. It removes repeated IDs, sorts by open time, applies the 30-minute rule, and counts. The rule crosses midnight, so the job also loads the last qualified time of each viewer and product from the final 30 minutes of the day before.
4. For each product with views on D, it adds the exact number to the base, removes D from `open_days`, and sets `closed_through = D`. This is one conditional update that requires `closed_through < D`.
5. A second run finds that D is already closed and changes nothing. The job closes days in order, so no day is skipped.

The update covers 100 million rows. Over 4 hours that is about 7,000 writes per second, at a time of low traffic. The stream job may only write days after `closed_through`. The count can drop slightly when the live value was too high, so I alert when the difference passes 0.1 percent.

## **Trade-offs:**

- **Log key:** Product plus viewer spreads hot products and keeps duplicates together. The price is a second stage that joins the partial sums.
- **Absolute writes against increments:** Absolute values make replays safe. The price is one owner per product and a guard against an old owner.
- **Two counts:** `views` matches the prompt, and `qualified_views` is harder to inflate. The price is more state and the need to explain two numbers.
- **Client events against server events:** Client events see pages that the CDN serves. They miss browsers that block scripts, and they are easier to forge.
- **Raw archive:** It costs about 4.5 TB, and it allows a recount after a bug.

**What I would build first:** For one million views per day, the average is 12 per second. One database is enough. In one transaction, I insert `event_id` into a table with a unique key and increase the counter only when the insert is new. I add the log and the stream job when a hot row or the total write rate becomes a measured problem.

## **Failure modes and monitoring:**

| Failure | What users see | Response |
|---|---|---|
| The collector is down | The page works, and new views wait. | Apps retry with the same ID. Some browser events are lost. |
| The log rejects writes | The page works. | The collector returns 503 and never replies "accepted". |
| A stream worker crashes | Some counts pause. | The job restores its checkpoint and reads the log again. |
| The stream job stops for an hour | Counts stay still. | The log keeps 7 days of events. |
| Redis is down | Reads are slower. | Local caches and a request limit protect the store. |
| The store is down | Counts are old or hidden. | Redis serves old values, and stream writes wait. |
| A release counts wrongly | Counts are wrong for some days. | Recount those days from the archive and write a correction. |

**Catch-up time:** One hour at the average rate leaves about 42 million events. The job can process 120,000 per second and live traffic uses 11,600, so 108,400 are free. The backlog clears in about 6.4 minutes.

**Metrics to watch:**

- Watch the age of the oldest unprocessed event. Page someone when it stays above 2 minutes.
- Compare accepted events with counted, repeated and late events. The totals must match.
- Track the gap between the live count and the batch count for each day.
- Track the share of repeated IDs. A sudden rise often means a client bug.
- Track the busiest log partition and the busiest store partition, because averages hide a hot key.
- Send test views to a hidden product every minute, and measure how long they take to appear.

## **Follow-ups:**

**How do you avoid a lost update?** Never read, add and write back in the application. Use an atomic increment in a small system. In this design, one owner per product does all the writing.

**How do you avoid counting a retry twice?** The client reuses `event_id`, and stage 1 keeps it for longer than the longest allowed delay.

**What breaks first at 20,000 views per second on one product?** The single store row breaks first. The two-stage sum turns those views into one write every 5 seconds.

**What does a fresher count cost?** Shorter sums mean more messages and more store writes. A shorter cache life means more store reads. The gain is invisible on a product page.

**What about a seller who runs a script?** The 30-minute limit handles one session. Rate limits and bot labels handle many sessions, and the batch job removes what is found later. Search ranking should never use the raw `views` number.

**What happens when the stream job stops for an hour?** Counts stay at their last value and the page still works. The job then clears the backlog in about 6.4 minutes without a double count.

**How do you prove that the counts are right?** Compare the live count with the daily recount. Also check that accepted events equal counted plus repeated plus late events. Neither check finds a view that the browser never sent, so the test views and a comparison with page server logs cover that gap.

**How do you count unique viewers?** Use one HyperLogLog sketch per product. With 16,384 registers of 6 bits it takes 12 KB and has a standard error of about 0.8 percent. Full sketches for 500 million products would take 6 TB, so small products keep an exact set until it grows. Sketches of different days can be merged, but daily unique counts cannot be added.

**How do you show the last 24 hours?** Keep 24 hourly counts for each active product, plus the current hour. The answer is accurate to the hour. Use 5-minute counts if the edge must be sharper, and pay for 12 times as many buckets.

**What changes with several regions?** Each region runs its own pipeline and writes its own row per product. The rows are copied to the other regions, and a reader sums them. A viewer who changes region within 30 minutes may count twice in the live number, and the global batch job corrects it.

**How do you delete the data of one person?** The archive holds a keyed hash, which still points to one person for anyone who has the key. The deletion job computes the hash and removes the matching events, and all raw events expire after 90 days. The totals name no person, so they stay.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate gives clear endpoints, estimates the traffic, and explains the lost update. They move writes to a queue, batch them, and add a cache.
- **Senior level (L5):** The candidate separates concurrency from retries. They solve the hot product with numbers, explain why writes are absolute, and describe recovery. They lead the discussion and state how old a count can be.
- **Staff level (L6):** The candidate agrees on the meaning of a view with the product team before the design. They make corrections and audits part of the data model. They say when one database is enough and what evidence would justify the larger system.

**Plan for a 45-minute round:** Use 5 minutes for questions, 5 for arithmetic, 5 for the API and data model, 10 for the diagram, 15 for the hot product and retries, and 5 for failures. This round was reported as the bar raiser round, so explain each decision and the option that you rejected.
