# j053 answer: Metric counter library design

**Short version:** Each series (one metric name plus one set of tags) has a single running total that only goes up. Threads add to it through striped cells, so they rarely contend. One background thread copies all totals into fixed-size rings every second. A window count is the total now minus the total at the window start. The same totals are exported every 10 seconds, so a failed send is repaired by the next one. Hard caps on series and tag values keep memory bounded.

**The one idea to say early:** "I will store running totals and subtract them. The write path then never needs the time, and windows, Prometheus and retries all use the same number."

All sizes below are assumptions from `question.md`, because the source gives none. Costs per operation are planning figures that need a benchmark.

**Plan for 60 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Questions and assumptions |
| 6 to 10 | Scale |
| 10 to 18 | Interface, tag semantics and the diagram |
| 18 to 32 | Windows, which is the main deep dive |
| 32 to 42 | Threads, cardinality and memory |
| 42 to 52 | Export, retries and the fleet view |
| 52 to 60 | Trade-offs, monitoring and questions |

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Does `getCount` cover one process or the fleet? | One process, and a central service covers the fleet | It decides whether a read needs the network |
| Is "last minute" sliding or the current clock minute? | Sliding, and it ends now | It decides the window state |
| Must counts be exact? | Totals are exact, and window edges may be estimated | It allows buckets in place of stored events |
| Does a read with no tags return the total? | Yes, and a partial tag set acts as a filter | It decides the index |
| How many writes and series are there? | 1M writes per second at peak and 10,000 series | It sizes CPU and memory |
| May we lose counts in a crash? | Up to 10 seconds | It avoids disk writes in the host service |
| Is this used for billing? | No | Billing needs a durable record per event |

## **Scale:**

**Raw events are too expensive to keep or send:**

```text
raw export at peak  = 1,000,000 events/s x 100 bytes   = 100 MB/s from one process
raw day window      = 100,000 events/s x 86,400 s      = 8.64 billion events
```

**CPU on the write path:** The target is 100 ns per increment.

```text
peak cost           = 1,000,000 x 100 ns               = 0.1 core, or 0.6% of 16 cores
```

**Window state for one series:** Each ring keeps one spare slot, which the deep dive explains.

```text
last minute         = 1 s steps:     60 + 2            = 62 slots
last hour           = 1 min steps:   60 + 2            = 62 slots
last day            = 15 min steps:  96 + 2            = 98 slots
total               = 222 slots x 8 bytes              = 1,776 bytes
```

**Memory at the cap:**

```text
one series          = 1,776 + 300 (key, map entry) + 64 (base cell) = 2,140 bytes
10,000 series       = 2,140 x 10,000                   = 21.4 MB
contended cells     = 10,000 x 16 cells x 128 bytes    = 20.5 MB, if every series is hot
worst case          = 21.4 + 20.5                      = 41.9 MB, under the 64 MB limit
```

**Background thread:** It reads 10,000 totals per second. At about 100 ns for each cache miss, one pass takes about 1 ms, which is 0.1% of a core.

**Export:** One point is about 100 bytes with its tags as text.

```text
one process         = 2,000 series x 100 bytes / 10 s  = 20 KB/s
fleet bytes         = 5,000 x 20 KB/s                  = 100 MB/s
fleet points        = 5,000 x 2,000 / 10 s             = 1,000,000 points/s
fleet requests      = 5,000 / 10 s                     = 500 batches/s
```

**Lesson from the numbers:** Local aggregation makes traffic depend on the number of series. It no longer depends on the number of events. Cardinality is therefore the main risk for memory and for network.

## **API:**

The required methods stay as they are. I add a handle for hot code and a detailed read for honest results.

```text
// required
void increment(name)
void increment(name, tags)
void increment(name, tags, value)
long getCount(name, window)
long getCount(name, tags, window)

// added
Counter c = metrics.counter(name, tags)      // resolve once, reuse forever
c.increment()    c.increment(value)

CountResult getCountDetailed(name, tags, window)
    { count, maxError, coveredSeconds, collapsedTags }

Metrics.start(config { exporter, flushInterval, maxSeries, maxSeriesPerMetric,
                       maxValuesPerTag, maxBytes, enabled })
Metrics.close(deadline)                      // final flush
```

**Rules of the contract:**

- `increment` never blocks, never does I/O and never throws into the caller. Bad input adds one to an internal error counter.
- `increment("x")` writes the series with no tags. `getCount("x", w)` sums every series of `x`.
- An unknown metric returns 0. The detailed read lets a caller tell "unknown" from "zero" by its coverage.
- `getCount` is for local decisions and debug pages. Dashboards should read the central store.

## **Data model:**

```text
SeriesKey     { metric, tags }                     immutable, hash precomputed
Series        { key, id, startTime, cells[], retired }   cells hold the running total
SeriesMap     SeriesKey -> Series                  concurrent hash map
MetricIndex   metric -> [Series]                   serves reads with a tag filter
TagBudget     (metric, tagKey) -> admitted values  at most 100

SecondRing    long[62][series]   + time[62]
MinuteRing    long[62][series]   + time[62]
QuarterRing   long[98][series]   + time[98]

ExportState   { processId, seq }                   each point carries its series startTime
```

- **Tag order does not matter:** The hash adds up the hashes of the individual pairs, so a lookup needs no sort. The library copies the map only when it creates a series.
- **Rings hold totals:** A slot stores the running total at a tick. It does not store the events of that second.
- **Rings are stored by row:** One tick writes one row of 10,000 longs, or 80 KB in order, which is friendly to the CPU cache.
- **Ticks carry real times:** All series share the time array, so a late tick is recorded as late.
- **New series need no backfill:** The old slots of a new series are zero, and its total was zero at those times. When a retired series frees its column, the ticker clears that column before a new series may use it.

## **Architecture:**

```text
 HOST PROCESS
 +-------------------------------------------------------------+
 |  request threads                                            |
 |     | increment(name, tags, value)                          |
 |     v                                                       |
 |  +-----------------+  miss   +---------------------------+  |
 |  | series map      |-------->| admission: caps on series |  |
 |  | (lock-free get) |         | and on values per tag     |  |
 |  +--------+--------+         +---------------------------+  |
 |           v                                                 |
 |  +-----------------+                                        |
 |  | striped cells   |  one running total per series          |
 |  +---+---------+---+                                        |
 |      | 1 s     | 10 s                                       |
 |      v         v                                            |
 |  +--------+  +-----------+        getCount()                |
 |  | ticker |  | exporter  |        = total now               |
 |  +---+----+  +-----+-----+          - total at window start |
 |      v             |                      ^                 |
 |  +--------------+  |                      |                 |
 |  | rings: 1 s,  |--|----------------------+                 |
 |  | 1 min, 15 min|  |                                        |
 |  +--------------+  |                                        |
 +--------------------|----------------------------------------+
                      | push totals, or be scraped
                      v
            +-------------------+     +---------------------+
            | gateway: auth,    |---->| aggregators, split  |
            | quota, skew check |     | by series hash      |
            +-------------------+     +----------+----------+
                                                 v
                                      +---------------------+
                                      | time-series store   |--> dashboards,
                                      | 10 s, 1 min, 1 hour |    fleet getCount
                                      +---------------------+
```

**Write path:** Find the series, then add to one cell. There is no clock call and no lock. A handle skips the lookup too.

**Read path:** Find the series that match the tags. For each one, read the ring first, then the live total, and subtract. The cap of 1,000 series per metric bounds the work.

## **Deep dives:**

### 1. Time windows

**Tumbling window:** Time is cut into fixed, separate pieces, such as 12:00 to 12:01. The state is one counter and one start time. The weakness appears at the boundary. Suppose 60 errors arrive at 12:00:59 and a caller asks at 12:01:01. The current tumbling minute says 0, but the last 60 seconds hold 60 errors.

**Sliding window log:** Store the time of every event. The answer is exact, but memory grows with traffic, as the raw numbers above show.

**Sliding window over buckets (my choice):** Keep small steps and drop the oldest one as time moves. Memory is fixed, and only the edge step is uncertain.

| Type | Memory | Error | Good use |
|---|---|---|---|
| Tumbling | 1 counter | Up to a full window at the boundary | Export intervals, daily reports |
| Sliding log | 1 record per event | None | Low rates and strict limits |
| Sliding buckets | 1 slot per step | At most one step of events | `getCount` |

**How the read works:** Let the window start fall between two ticks. The library assumes that events in that one step were spread evenly.

```text
total at tick 0 s = 1,000     total at tick 1 s = 1,010     total now = 1,700
now = 60.4 s, so the window starts at 0.4 s
total at start    = 1,000 + 0.4 x (1,010 - 1,000) = 1,004
count             = 1,700 - 1,004                 = 696
```

The true answer lies between 690 and 700. The error can never exceed the events in the edge step. With steady traffic, that step holds 1/60 of the minute or hour window (1.7%) and 1/96 of the day window (1.0%). A burst inside the edge step is the worst case, and `maxError` reports it.

**Core code:** This short Python sketch shows one ring for one series. I ran it against a brute-force count on random bursty traffic, with late ticks and with a seven-second gap in the ticks. Every error stayed within the edge step, plus one for rounding.

```python
from bisect import bisect_right

class Ring:
    def __init__(self, step, slots):
        self.step, self.slots = step, slots
        self.rows = [(0.0, 0)]            # (tick time, running total)

    def tick(self, now, total):
        if now // self.step > self.rows[-1][0] // self.step:   # one row per clock step
            self.rows.append((now, total))
            self.rows = self.rows[-self.slots:]      # a real ring overwrites in place

    def count(self, now, width, total):
        start = now - width
        i = bisect_right(self.rows, (start, float("inf"))) - 1
        if i < 0:
            return total - self.rows[0][1]           # history is shorter than the window
        t0, c0 = self.rows[i]
        t1, c1 = self.rows[i + 1] if i + 1 < len(self.rows) else (now, total)
        share = (start - t0) / (t1 - t0) if t1 > t0 else 0.0
        return round(total - (c0 + share * (c1 - c0)))
```

**Why the tick test uses clock steps:** A test for "at least one second since the last row" looks natural, but it fails with real timers. A tick that is 20 ms late makes the next punctual tick look early, so that row is skipped and the edge step doubles to two seconds.

**Why the slot count is 62 and not 60:** Sixty steps need 61 tick marks. The extra slot lets the ticker fill a new row while readers still use the oldest valid row. The ticker publishes the new row index only after the row is complete.

**Why I avoid one counter per second:** That common design makes each writer read the clock and reset an old bucket. Two threads can race on the reset and lose counts. Running totals remove the reset completely.

### 2. Many threads writing at once

- **A plain `count++` is wrong:** It is a read, an add and a write, so two threads can overwrite each other.
- **One atomic counter is correct but slow when shared:** All cores fight over one cache line.
- **Striped cells solve it:** Each thread usually adds to its own padded cell, and a reader sums the cells. Java's `LongAdder` works this way, and it creates extra cells only under contention.

**Is the sum correct?** The sum is not an instant snapshot. A concurrent add may be missed by this read, but the next read sees it. Every cell only grows, so later sums by the same thread never go down. Each event is counted exactly once in the total. A reader takes the ring value before the live total, so the difference is never negative.

**Slow readers:** A reader checks the published tick index before and after it reads the ring. If the index moved by more than one, the reader tries again.

**Series creation:** `computeIfAbsent` makes one series per key. Threads reserve a place under the cap with an atomic counter before they create it.

### 3. High tag cardinality

A user ID tag with one million users would need 2,140 bytes x 1,000,000, or 2.1 GB. Three layers prevent that.

1. **Prevention:** A lint rule and code review reject known bad keys, such as user ID, request ID and email. These values may also be personal data, so they do not belong in metrics.
2. **Collapse one key:** When a tag key passes 100 values in a metric, new values become `__other__`. The other tags, such as region and status, keep working.
3. **Collapse the series:** When a metric reaches 1,000 series, new tag sets go to one overflow series. The process-wide cap of 10,000 works the same way. Each admitted metric reserves its own overflow series inside that cap.

**What stays true:** The total with no tags is still exact, because every event lands somewhere. One exception is a new metric name that arrives after the process-wide cap. It shares one global overflow series, so its own total is unknown and the read says so. A filter on a collapsed tag may be too low. `getCountDetailed` reports the collapsed keys, because a plain `long` cannot say so.

**When estimates help:**

| Question | Structure | Cost and error |
|---|---|---|
| How many distinct users? | HyperLogLog with 4,096 registers | About 3 KB, and a standard error of about 1.6% |
| How many events for this user? | Count-Min Sketch, 5 rows x 2,719 counters | 109 KB, and with 99% probability it is too high by at most 0.1% of all events |
| Who are the top users? | Count-Min Sketch plus a small heap, or Space-Saving | Bounded by the size you pick |

Count-Min counters are plain sums, so subtracting two copies gives a sketch of the window. The minute ring would cost 62 x 109 KB, or 6.7 MB, for one metric. I would therefore turn it on only for chosen metrics. HyperLogLog cannot be subtracted, so it needs one sketch per step and a merge at read time.

### 4. Export and failed sends

**Local sums:** The library aggregates before it sends. Sending raw events costs 100 MB per second at peak from one process, against 20 KB per second for totals. The price is that single events are gone, so per-event questions belong in logs or traces.

**Send running totals every 10 seconds:** Each batch has `processId` and `seq`, and each point has the `startTime` of its series. Random jitter spreads the sends of the fleet.

| Event | With deltas | With running totals (my choice) |
|---|---|---|
| Send fails | The delta must be kept and retried | The next batch contains the missing amount |
| Reply is lost and the batch repeats | The count is added twice without deduplication | The same total is written again, with no effect |
| Batches arrive out of order | Harmless for a sum | The server keeps the highest `seq` |
| Process restarts, or a retired series returns | Harmless | The series has a new `startTime`, so the server counts it from zero |

**On failure:** The exporter allows one request at a time with a 2 second timeout. It backs off with jitter up to 60 seconds. It never queues work, because the newest totals replace the old ones. An outage loses detail over time, but the count survives while the process lives.

**What can still be lost:** A hard crash loses the counts since the last successful send. That is normally 10 seconds, and it is longer during an outage. A clean shutdown sends a final batch with a 2 second deadline.

### 5. Clocks

- **Inside the process:** Ticks and window lengths use the monotonic clock, so a clock correction cannot move a window backward.
- **Late ticks:** A long pause delays the ticker. The row carries its real time, so the read still finds the right edge. That edge step is wider, so the possible error grows, and `maxError` shows it.
- **Across machines:** Points are labeled with wall-clock time. The gateway compares the send time with its own receive time. If they differ by more than 5 seconds, it uses the receive time and counts the host as skewed.
- **Small skew:** An error under 5 seconds can move events into a neighboring 10 second bucket. The daily total barely changes, but a one-minute fleet view is slightly blurred.

### 6. Protecting the host application

- **Fixed budget:** The library allocates ring rows in blocks of 1,000 series and stops at `maxBytes`. New series then go to the overflow series.
- **No unbounded queue:** The write path has no queue at all.
- **Idle series:** After 24 hours without a change, the day window is empty and the total has been exported. The ticker then removes the series from the map and marks it retired.
- **The eviction race:** A thread may still hold a retired series. The ticker rereads it for a few more ticks and moves any late counts to the live series. A handle in use is never evicted.
- **Isolation:** The ticker and exporter are daemon threads that catch their own errors and restart. A config flag turns the library into a no-op.

### 7. The fleet view, or the "distributed metric counter"

Summing 5,000 processes on every read would be slow and would fail whenever one is down. The central path does the work before the read.

1. The gateway splits each batch by the hash of the metric and tags, and sends it to an aggregator partition.
2. The aggregator keeps the last total for each process and series. It turns two totals into a difference and adds that to a 10 second bucket.
3. It stores the last totals and the bucket changes together, so a replay after a crash does not count twice.
4. Rollups at one minute and one hour serve the longer windows.

**Hot metrics:** A busy metric does not overload its partition here. One popular series gets one point per process every 10 seconds. That is 5,000 / 10 = 500 points per second, whatever the event rate is. Local aggregation already absorbed the load.

**Freshness:** Ten seconds of flush delay plus a few seconds of processing gives about 15 seconds. The store marks a result as partial when processes are missing.

## **Trade-offs:**

| Choice | Alternative | Why I chose it | What it costs |
|---|---|---|---|
| Running totals with subtraction | One counter per time bucket | No clock call and no reset race on writes | A pass over all series each second |
| Three step sizes | 1 second steps for a day | 1,776 bytes, against 691 KB per series | Up to 15 minutes of blur at the day edge |
| Striped cells | One atomic value | Speed under contention | More memory for hot series |
| Collapse extra tags | Drop the event | Totals stay exact | Filters on that tag can be too low |
| Push running totals | Push deltas | Retries are safe and need no buffer | The server keeps state for each process |
| Local answers from memory | Ask the central store | Fast, and it works in an outage | It covers one process only |

**What I would leave out of version one:** I would skip sketches, custom window lengths and disk buffering. The caps already protect the host, and each of these can be added later without changing the interface.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Central store is down | Dashboards go stale, and local reads still work | Back off, and send newer totals later |
| Ticker stalls | Edge steps get wider | Rows keep real times, and an alert fires on tick lag over 5 seconds |
| Tag explosion after a deploy | Series reach the cap | Collapse the key, and name the metric and key in a rate-limited log line |
| Process crash | Up to 10 seconds of counts are lost | Accept it, and use a ledger for money |
| Whole fleet restarts | Many new series and first batches at once | Jitter the first send, and enforce quotas at the gateway |
| Library bug | Host service is at risk | Catch all errors, and use the kill switch |

**The library reports on itself:** It exports the active series, collapsed values, rejected calls, bytes used, tick lag, flush failures and the age of the last successful flush. Memory for these counters is reserved at startup, so they work when the caps are full. The central side alerts when a process that should report has gone silent.

**Rollout:** Benchmark the write path in CI and fail the build on a slowdown. Ship first to a few low-risk services, compare counts with their logs, and then widen the release.

## **Follow-ups:**

1. **Sliding or tumbling?** I use sliding buckets for reads and tumbling intervals for export. Deep dive 1 has the code and the boundary example.
2. **One tag value per user?** The key collapses to `__other__` after 100 values. If the team needs user counts, I offer HyperLogLog or a Count-Min Sketch.
3. **Many threads?** Striped cells give an exact total with little contention, and only one thread writes the rings.
4. **How often do batches go out, and what if one fails?** They go every 10 seconds with jitter. Totals make a retry harmless, and the next batch repairs a lost one.
5. **Wrong clock?** Local windows use the monotonic clock. The gateway replaces a timestamp that is off by more than 5 seconds.
6. **Local sums or raw events?** I use local sums. They cut 100 MB per second to 20 KB per second in our example.
7. **Memory is full?** The caps stop growth before that point. New series share an overflow series, and nothing throws.
8. **Prometheus or StatsD?** The exporter is a small plug-in.
   - **Prometheus** pulls from an HTTP endpoint and expects running totals, so our totals fit directly. The name becomes `api_requests_total`, because dots are not normal in its metric names. It computes windows on the server with `increase(api_requests_total[1m])`.
   - **StatsD** receives pushed deltas, usually over UDP, such as `api.requests:42|c`. The plug-in sends the change since the last flush. A lost packet is a lost count. Tags need an extension, such as the DogStatsD format.
   - **Micrometer** already offers this split. It is a facade with one registry for each backend, and it calls labels "tags". In a Java shop I would propose using it and adding only the local windows and the caps.
   - **Push or pull:** Pull shows at once that a target is down. Push suits short jobs and processes that cannot be reached from outside.
9. **Last day, two hours after a deploy?** The local answer covers two hours only, and `coveredSeconds` says 7,200. The central store has the full day, because it adds the old and new processes.
10. **How do you test it?** I inject a fake clock and drive the ticks by hand. A property test compares windows with a brute-force list of events. A stress test runs many threads and checks that the total matches exactly. Other tests cover the tag caps, a failing exporter, a repeated batch and a restart.

**Variants:**

- **Exact counts for billing:** I would not use this library. Each event needs a unique ID and a durable write, and the total comes from that record.
- **Coding version:** Write the `Ring` class above with a map from series key to total. Use one lock first, and explain striping as the next step.
- **Ad click aggregator:** The source says that this common design question uses the same pattern. It also counts events per time bucket and sums them before export. Clicks are billed, so that system needs event IDs and durable storage.
- **Forking server:** Each worker process has its own memory, so `getCount` covers one worker. The library must also restart its threads after a fork.

## **What a strong answer shows at each level:**

The question has no level tag, so these bars are our own judgment. One trend report says system design is for senior candidates.

- **Entry level:** The candidate defines the interface, uses a thread-safe map and counter, and keeps a ring of buckets. They can explain the boundary problem of a tumbling window.
- **Mid level:** The candidate also sizes memory per series, bounds the edge error, caps cardinality and sends batches with retries.
- **Senior level:** The candidate notices that the tag read is a filter and that a deploy shortens the local day window. They pick totals or deltas with a clear reason, protect the host service, and map the design onto Prometheus and StatsD.
- **Staff level:** The candidate asks whether to adopt an existing library first. They set cardinality budgets for each team, plan the rollout and kill switch, and separate operational counts from money.

**Common ways to fail:**

- The candidate designs a large central platform and skips the library.
- The candidate stores one timestamp per event and never bounds memory.
- The candidate resets buckets from many threads without noticing the race.
- The candidate caps cardinality silently, so callers trust a wrong number.
- The candidate says "use Kafka" and never says what happens in the process when a send fails.
