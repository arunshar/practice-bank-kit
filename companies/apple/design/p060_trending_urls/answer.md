# p060 answer: Top K most visited URLs over a time window

**Short version:** Collectors write visits to a durable log. Stream workers remove duplicates, combine counts, and send them to the one worker that owns each URL. Each owner keeps exact minute buckets and publishes its top 100 every minute. A merger combines those lists and writes the result to Redis, so a read never touches the counting state.

The sizing below shows that exact counting for one hour needs only a few gigabytes. For that reason the main design is exact, and the sketch is an option for larger windows.

## **Clarify:**

Ask these questions first, and say which answer you will use if the interviewer has no preference.

| Question | Choice used here | Why it matters |
|---|---|---|
| Is it the last hour or the last 24 hours? | Last hour, moving each minute | It sets the amount of state. |
| How fresh must it be? | Early result in seconds, final result after about 2 minutes | It sets the wait for late events. |
| Are counts exact? | Yes, for events at most 2 minutes late | It decides between full counts and a sketch. |
| What is the load? | 100,000 writes and 1,000 reads per second | Writes dominate, so reads must be precomputed. |
| How large is K? | At most 100 | Every worker can publish a short list. |
| Does "top" mean volume or growth? | Volume | Growth needs a baseline for each URL. |
| Which URLs are the same page? | A versioned normalization rule | It changes the counts themselves. |

The load and lateness figures are practice values, and they did not come from the interview. The 200-byte event and the other sizes below are my own estimates.

**Requirements to write on the board:**

- The service returns the top K URLs and their counts for a named window.
- Each accepted `event_id` counts once.
- Every result says whether it is preliminary or final, and it gives its age.
- Read latency is below 50 ms at p99. A stale result is better than an error.

## **Scale:**

**Ingest:**

- 100,000 events/s x 3,600 s = 360 million events per hour.
- 100,000 events/s x 86,400 s = 8.64 billion events per day.
- 100,000 events/s x 200 bytes = 20 MB/s on average, and 60 MB/s at a 3x peak.
- One day of log is 1.73 TB, or about 5.2 TB with three replicas.
- The average URL gets 360 million / 10 million = 36 visits per hour.

**Counting state for one hour:**

- The URL table holds 10 million entries x about 180 bytes = 1.8 GB. An entry has the URL, a hash, two totals and overhead.
- Most URLs are active in only a few minutes. With 8 active minutes on average, there are 80 million URL-minute pairs. At 16 bytes each, they take 1.28 GB.
- The pairs cannot outnumber the events. The worst case is 360 million pairs x 16 bytes = 5.76 GB.
- The total is about 3.1 GB in the typical case and 7.6 GB in the worst case.

**Duplicate state:** If IDs stay for 5 minutes, there are 100,000 x 300 = 30 million IDs. At 40 bytes each, they take 1.2 GB.

**Conclusion:** With 64 workers, each one holds about 156,000 URLs and well under 200 MB. Exact counting is affordable here.

**Ranking and serving:**

- Each worker scans 156,000 totals once a minute with a heap of 100. That is light work.
- The merger reads 64 x 100 = 6,400 candidates per result.
- One result with 100 URLs is about 12 KB. One day of preliminary and final results is 1,440 x 2 x 12 KB, or about 35 MB.
- 1,000 reads/s x 12 KB is at most 12 MB/s.

## **API:**

```text
GET /v1/top-urls?window=1h&k=10&status=preliminary
GET /v1/top-urls?window=1h&k=10&status=final&end=2026-10-07T18:00:00Z

200 OK
{
  "window_start": "2026-10-07T17:00:00Z",
  "window_end":   "2026-10-07T18:00:00Z",
  "status": "final",
  "version": 1,
  "computed_at": "2026-10-07T18:02:04Z",
  "age_seconds": 12,
  "partitions_included": 64,
  "partitions_total": 64,
  "items": [
    {"rank": 1, "url": "/a", "visits": 120},
    {"rank": 2, "url": "/b", "visits": 90}
  ]
}
```

- `end` is optional, and the default is the newest result with the requested status.
- The service returns 400 if K is outside 1 to 100, if the window is unsupported, or if `end` is not on a minute boundary.
- It returns 404 for a window that is no longer kept.
- The store holds one list of 100 for each window. A smaller K takes the first K rows.

The write side is `POST /v1/visits` with a batch of events. The collector replies only after the log has stored the batch. A client that sees a timeout sends the same events again with the same IDs.

## **Data model:**

```text
Visit event (durable log)
  event_id, raw_url, url, event_time, receive_time, norm_version

Dedup state (stage 1, key = event_id)
  event_minute -> set of event_id

Count state (stage 2, key = url)
  buckets      : sparse map minute -> count
  prelim_total : visits in the newest preliminary window
  final_total  : visits in the newest final window

Local snapshot (one per owner, window and status)
  window_end, status, version, owner_id, top 100 of (url, visits)

Published result (Redis)
  topk:{1h}:{status}:{window_end}  -> list of 100 plus metadata, TTL 24 h
  topk:{1h}:{status}:latest        -> window_end and version
```

The raw events also go to object storage as files partitioned by hour. Offline correction and audits read from there.

## **Architecture:**

```text
 clients
    |
    v
 +------------+   +----------------+   +---------------------------+
 | collectors |-->| Kafka, keyed   |-->| stage 1 workers           |
 | validate,  |   | by event_id    |   | dedup by event_id, then   |
 | normalize  |   +-------+--------+   | sum (url, minute) for 1 s |
 +------------+           |            +-------------+-------------+
                          v                          | shuffle by hash(url)
                 +----------------+                  v
                 | object storage |    +---------------------------+
                 | raw archive    |    | stage 2 owners (64)       |
                 +-------+--------+    | minute buckets, totals,   |
                         |             | local top 100             |
                         v             +-------------+-------------+
                 +----------------+                  | 64 snapshots
                 | offline        |                  v
                 | recount        |    +---------------------------+
                 +-------+--------+    | merger: global top 100    |
                         |             +-------------+-------------+
                         | corrected result          | versioned write
                         v                           v
                 +-------------------------------------------------+
                 | Redis: immutable results + latest pointer       |
                 +------------------------+------------------------+
                                          v
                              API servers, 1 s local cache
```

**Walk through one visit:**

1. The collector checks the event, normalizes the URL, and writes it to the log.
2. A stage 1 worker drops it if the ID was already seen. Otherwise it adds 1 to a small in-memory sum for that URL and minute.
3. About once a second, stage 1 sends its sums to the owner of each URL.
4. The owner updates the minute bucket and the totals.
5. At each minute boundary, the owner emits its top 100, and the merger builds the global list.

**A simpler first version:** The reported outline keys the log by URL hash, so one worker both removes duplicates and counts. That is a good starting point, and a repeated event still reaches the same worker. I key by `event_id` because a popular URL then spreads over all stage 1 workers. The price is one extra network shuffle.

## **Deep dives:**

### 1. Minute buckets and the sliding hour

Each owner keeps two totals per URL. One serves the preliminary window that ends at T. The other serves the final window that ends at F, which is about 2 minutes behind T.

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

Here `bucket[m]` covers the minute that starts at m. Because F trails T, an owner must keep about 64 minutes of buckets. Keeping only 60 would delete data that the final window still needs. A URL with no buckets left is removed.

Minute buckets are exact because every window starts and ends on a minute. They are not exact for a window that starts at an arbitrary second. That case needs smaller buckets with a stated error, or the individual timestamps.

### 2. Why a small running heap is wrong

A common mistake is to keep a heap of K URLs and update it only when an event arrives. Counts also fall when an old minute leaves the window. A URL outside the heap can then enter the top K without receiving any new visit.

The owner keeps every active count. At the minute boundary it scans those counts and uses a heap of 100 for that one scan. The cost is O(N log 100) for N about 156,000. An ordered index would also work, but it would pay on every update for a result that is read once a minute.

### 3. Why the top 100 from each owner is enough

Suppose that a URL is outside its owner's top 100. At least 100 URLs on that owner rank above it, so it cannot be in the global top 100. The argument needs three conditions:

- One owner holds the full count of each URL.
- Every owner uses the same order, including the tie rule.
- All lists describe the same window and the same status.

The first condition breaks if a URL is split. Take K = 1, and let `/x` have 60 visits on each of two workers. Let `/y` have 70 visits on the first worker. The first worker reports `/y` and the second reports `/x` with 60. The merger picks `/y` with 70, but `/x` has 120. Partial counts must therefore be added before ranking.

### 4. Hot URLs and skew

Assume that one URL takes 20% of the traffic, or 20,000 events per second. If the log is keyed by URL, a normal partition gets 80,000 / 64 = 1,250 events per second. The hot partition gets 21,250, which is 17 times as much.

In the two-stage design, 64 stage 1 workers share that URL. Each one sends a single sum per second, so the owner receives about 64 messages per second for it. The long tail gains little, because most tail URLs appear once per second at most.

If the design keeps the URL key, there are two repairs. Collectors can pre-sum for a short time, or a detected hot URL can be salted across workers. Salting must use `event_id`, so that a repeated event reaches the same worker. A later step must add the parts before ranking.

### 5. Duplicates

Stage 1 stores the IDs that it has accepted, grouped by event minute. The lifetime of a group follows from the lateness rule. Once the watermark closes a minute, any later copy of an event from that minute is rejected as too late. The IDs of that minute are then no longer needed.

The sizing uses 5 minutes, which leaves room for a slow watermark. Pre-summing must come after this step. Once visits have been added together, the IDs are gone and a repeat cannot be found.

A Bloom filter would use less memory, but a false positive would drop a real visit. Exact IDs cost about 1.2 GB, so I keep them.

### 6. Late and out-of-order events

- The watermark is the event time that the system believes it has fully received. Each source partition takes its highest event time, caps it at the current clock time, and subtracts 2 minutes. A worker takes the minimum across its inputs.
- An event that is out of order but still allowed goes into its own minute bucket. Its arrival position does not matter.
- An early result for T comes from a clock timer. The final result comes from the watermark.
- An event whose minute is closed goes to a late-event metric. It is still in the archive.
- A quiet partition would hold back the minimum forever. The worker marks it as idle after a short timeout.
- A device with a fast clock could push the watermark ahead and close minutes too soon. The cap at the current time prevents this. The collector also rejects events that are more than 30 seconds in the future.
- Stage 1 must send its pending sums before it forwards a watermark. If it does not, those sums reach the owner after the minute has closed.

### 7. Recovery without double counting

Workers save their state and their log offsets in one checkpoint. After a crash they restore both and read the log again from that offset. The dedup set and the counts return to the same moment, so a replayed event is counted once.

A replay can publish the same snapshot twice. The merger keys snapshots by owner, window, status and version, so a repeat replaces the same row. The result is written under a fixed key first, and then a small Redis script moves the `latest` pointer. The script moves it only forward, so an old merger that wakes up cannot bring back an older window.

### 8. The approximate version

A Count-Min Sketch is a table with d rows and w counters per row. Each visit adds 1 to one counter in every row, and the estimate is the smallest of the d values. With visits only added, it never undercounts, but shared counters can make it overcount.

With N visits, w = e / epsilon and d = ln(1 / delta), the extra count is at most epsilon x N with probability at least 1 - delta. That statement is about one URL at a time.

**Sizing for the hour:**

- Let epsilon be 0.00001. Then w is about 271,829.
- With d = 5, delta is about 0.7%.
- With 4-byte counters, one sketch takes about 5.4 MB, and 60 minute sketches take about 326 MB.
- The error bound is 0.00001 x 360 million = 3,600 visits.

**Does that error matter?** Assume that visits follow a Zipf law with exponent 1 over 10 million URLs. The URL at rank 100 then has about 215,600 visits, and rank 101 has about 213,500. The gap is about 2,100, which is smaller than the 3,600 bound. The sketch can therefore swap URLs near rank 100, although the top few are safe.

**Three limits to mention:**

- The sketch cannot list its URLs. It needs a candidate structure beside it, such as Space-Saving.
- Minute sketches can be added or subtracted only if they share the same size and hash functions. Conservative update lowers the error, but it breaks that property.
- The hash functions of the rows must be independent. The code below shows why.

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

    def add(self, url, n=1):
        cells = []
        for salt, row in zip(self.salts, self.rows):
            digest = hashlib.blake2b(url.encode(), digest_size=8, salt=salt).digest()
            i = int.from_bytes(digest, "big") % self.width
            row[i] += n
            cells.append(row[i])
        self.candidates[url] = min(cells)
        if len(self.candidates) > 4 * self.k:
            self.candidates = dict(self._best(2 * self.k))

    def _best(self, n):
        return heapq.nsmallest(n, self.candidates.items(),
                               key=lambda p: (-p[1], p[0]))

    def top(self):
        return self._best(self.k)
```

I ran this code while writing the entry. On the reported example with K = 2, a width of 1,000 and 5 rows, it returned `/a` with 120 and `/b` with 90. With one row of only 2 counters and seed 0, `/a` and `/c` share a counter. It then returned `/c` with 160 in first place, which shows how an overcount can change the ranking.

I also drew 200,000 visits over 20,000 URLs with Zipf weights, using w = 4,096 and d = 5. It found all 10 of the true top 10. An earlier draft used Python's built-in `hash((salt, url))` for each row, and one run found only 6 of the 10. The likely cause is that rows built that way tend to collide on the same URLs, so extra rows add little protection.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Counting | Exact counts | Count-Min Sketch with candidates | State no longer fits, or a small error is fine |
| Log key | `event_id`, then a shuffle by URL | URL hash | Traffic is even and one stage is simpler |
| Ranking | Scan once a minute | Ordered index | Results must change every second |
| Finality | Wait 2 minutes | Wait longer or shorter | Late data is more common, or speed matters more |
| Serving | Precomputed top 100 | Query a real-time analytics store | Callers need filters or arbitrary windows |
| Window | Minute steps | Event-level sliding window | A legal or billing rule needs exact seconds |

**What exactness costs:** It costs memory for every active URL and every recent ID, a shuffle, larger checkpoints, and the 2-minute wait. The result is still exact only for accepted events.

**When an estimate is fine:** A trending panel or a cache-warming job can accept small errors near the cutoff. Billing, contracts and abuse decisions should use exact counts.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A collector stops | Clients time out | Clients retry with the same IDs through another collector |
| A stream worker stops | Its URLs pause | Restore the checkpoint and replay the log |
| One owner is slow | The merge is incomplete | Publish the preliminary result with 63 of 64 partitions shown, and hold the final result |
| The merger stops | No new results | A standby takes over, and versions make repeats harmless |
| Redis is down | Reads lose their source | API servers return their last cached list and its age, and the merger republishes later |
| The late-event rate jumps | Final results miss visits | Alert, find the source, and run the offline recount |
| A bad normalization rule ships | Counts split or merge | Roll the rule back, and recount from the raw URL |
| A bot repeats visits with new IDs | A false URL ranks high | Filter in the collector by rate and client signals |

**Catch-up time:** Suppose that the job is down for 10 minutes and can process 300,000 events per second. The backlog is 60 million events. Live traffic uses 100,000 per second, so 200,000 per second remain. The job needs about 300 seconds to catch up.

**Metrics to watch:**

- Consumer lag and watermark lag, for each partition.
- Snapshot age for each status. Page someone if the preliminary result is more than 3 minutes old.
- Late events and duplicate drops, as a share of traffic.
- State size, checkpoint duration, and the ratio of the busiest worker to the median.
- API latency, error rate and cache hit rate.

**Correctness check:** An offline job recounts one finished hour from the archive every day. It compares the top 100 and the counts with the published final result. The accepted-event total should also equal the sum of the minute buckets.

**Privacy:** URLs can hold tokens, names or private document links. The collector removes known secret parameters, and the raw archive has a short retention time and strict access. A URL appears in public results only after it passes a minimum number of visits. This point is worth raising without a prompt at Apple.

## **Follow-ups:**

**How do you handle hot keys and skew?** Key the log by event ID, remove duplicates, and sum for one second before the shuffle to the URL owner. A URL with 20,000 visits per second then costs its owner about 64 small messages per second. If parts of a URL are split, add them before ranking.

**How do you handle late or out-of-order events?** Use event time and a watermark with a 2-minute allowance. Allowed events correct the minute buckets and the next result. Events that are too late go to a metric and the offline recount. The caller sees a preliminary or final label on every result.

**When are approximate counts acceptable?** They are acceptable when a small swap near rank K does no harm and exact state is too large. State the target first, for example a count error under 0.001% of all visits and a top 100 recall above 95%. Measure both against the offline recount.

**How do you count a repeated event once?** Keep accepted IDs until the watermark closes their minute. After that, the lateness rule rejects any copy.

**What changes for 24 hours?** Assume 100 million distinct URLs and 2 billion non-empty pairs of URL and 5-minute bucket. The pairs take 2 billion x 16 bytes = 32 GB, and the URL table takes 100 million x 180 bytes = 18 GB. The 50 GB total is about 780 MB per worker, so I would keep it in an on-disk state store. This job reads the minute sums from the first job, so it does not process raw events again. The top 100 lists of 24 separate hours cannot be merged into a correct daily list, because a steady URL can miss every hourly list.

**What if K can be 10,000?** Each owner must publish 10,000 rows, so a merge reads 640,000 rows. The method still works, but the API needs pages, and the result needs a compact format.

**What if the caller wants real trends?** Compare the current rate of each URL with its own normal rate, and require a minimum volume. This needs a stored baseline for each URL.

**What if the service runs in several regions?** Count in each region, and send URL sums to one global owner before ranking. Merging only regional top lists has the split-count problem from deep dive 3.

## **What a strong answer shows at each level:**

- **Mid level:** The candidate asks the four opening questions and draws the four stages of ingest, count, rank and serve. Reads come from a precomputed list. The candidate can explain a heap of size K and the overcount of a sketch.
- **Senior level:** The candidate shows with arithmetic that exact counting fits. They explain why the local top K is enough and when it fails. They cover expiry, the watermark, duplicates, hot URLs and checkpoint recovery without help.
- **Staff level:** The candidate makes the meaning of a result part of the API, with its status, version, age and completeness. They connect duplicate retention to the lateness rule, plan the daily recount, and raise privacy and abuse. They also say which parts they would leave out of the first release.

**Plan for a 45-minute round:** Use 5 minutes for questions, 5 for arithmetic, 10 for the four stages, and 20 for deep dives. Keep the last 5 for failures and your own questions.
