# f082: Distributed metrics system, design answer

**The design in brief:** Agents push batches to stateless gateways, and the gateways append them to a replicated log. Storage nodes read the log, keep recent samples in memory and on SSD, and write immutable blocks to object storage. A compactor builds 5-minute and hourly rollups from those blocks. The query layer picks the coarsest resolution that still gives a correct answer. A strict cap on label cardinality keeps the index small.

All sizes come from the assumptions in `question.md`. Rates per node and bytes per sample are planning figures that need a benchmark.

**Time plan for a 60-minute round:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Scope and scale questions, because the prompt leaves both open |
| 6 to 11 | Scale arithmetic |
| 11 to 16 | API and data model |
| 16 to 28 | Full path: collect, aggregate, store, serve |
| 28 to 50 | Two or three deep dives that the interviewer picks, with lock pseudocode ready |
| 50 to 60 | Failures, trade-offs and a last check of the requirements |

## **Clarify:**

I would ask these questions and state a default for each one.

1. **Is alerting in scope?** The prompt names four jobs, and alerting is not one of them. I assume it is outside the core, and I can add it in five minutes (deep dive 9).
2. **Are these numeric metrics or raw events?** I assume counters, gauges and histograms with labels. Logs and traces go to other systems.
3. **How fresh must the data be?** I assume a record can be queried within 10 seconds.
4. **How fine must a chart of old data be?** I assume that old data has a coarser floor. Nobody needs 1-second points from last year.
5. **May a label hold a user ID or a request ID?** I assume it may not. I say this early: "We cap each label at 20,000 values per metric."
6. **How large is the fleet, and how often does it report?** I assume 10,000 hosts with 1,000 series each, reported every 10 seconds.
7. **How long do we keep data?** I assume 30 days raw, 90 days at 5 minutes and 1 year at 1 hour.
8. **Who reads the data?** I assume internal engineers through dashboards. External customers would need stricter isolation.
9. **Must the numbers be exact?** I assume exact counts and sums for accepted data, and approximate percentiles.

## **Scale:**

**Input:**

```text
series    10,000 hosts x 1,000 series = 10,000,000 active
average   10,000,000 / 10 s           = 1,000,000 records/s
average   1,000,000 records/s x 200 B = 200 MB/s
peak      5,000,000 records/s x 200 B = 1 GB/s
per day   200 MB/s x 86,400 s         = 17.28 TB
30 days   17.28 TB x 30               = 518.4 TB
3 copies  518.4 TB x 3                = 1.56 PB
```

This size assumes that every sample repeats its labels. The key saving is to store the labels once per series and then store only timestamps and values.

**Raw storage after encoding:** I assume 2 bytes per scalar sample with delta and XOR encoding, and 60 bytes per sparse histogram. I would check both figures on real data.

```text
samples per day      1,000,000 x 86,400        = 86.4 billion
scalars (90%)        77.76 billion x 2 B       = 155.5 GB/day
histograms (10%)     8.64 billion x 60 B       = 518.4 GB/day
raw total                                      = 673.9 GB/day
30 days, one copy                              = 20.2 TB
```

Histograms are 10 percent of the records and 77 percent of the bytes. They deserve their own quota.

**Rollup storage:** There are 9 million scalar series and 1 million histogram series. I assume 20 bytes per scalar rollup row and 200 bytes per histogram rollup row.

```text
5-minute  9M x 288 x 20 B + 1M x 288 x 200 B = 109.4 GB/day, 90 days  = 9.8 TB
1-hour    9M x 24 x 20 B  + 1M x 24 x 200 B  = 9.1 GB/day,   365 days = 3.3 TB
all tiers, one copy                          = 20.2 + 9.8 + 3.3       = about 33 TB
```

**Why there is no 1-minute tier:** Six raw scalar samples take about 12 bytes, while one 1-minute rollup row takes about 20 bytes. For scalars, that tier would cost more space than the raw data. A 5-minute row replaces 30 samples, or about 60 bytes, so it saves space and read work.

**Log:** I target at most 10 MB/s per partition, so the 1 GB/s peak needs at least 100 partitions. I choose 256, which gives about 4 MB/s each at peak. One day of log data is 17.28 TB before compression and replication.

**Agent:** One host produces 1,000 / 10 = 100 samples per second. A 2-second batch holds 200 samples, or 40 KB before compression. The fleet sends 10,000 / 2 = 5,000 requests per second. One hour of disk buffer needs 100 x 200 B x 3,600 s = 72 MB per host.

**Storage nodes:** I assume that one node can ingest 250,000 samples per second. With two replicas, the peak is 10 million sample writes per second. That needs 40 nodes at full load, which leaves no room for a failure. I choose 60 nodes.

```text
peak per node       5M x 2 / 60   = 167,000 samples/s, or 67% of capacity
average per node    1M x 2 / 60   = 33,000 samples/s
series per node     10M x 2 / 60  = 333,000, or 1.3 GB at about 4 KB each
SSD for 2 days      674 GB x 2 x 2 / 60 = 45 GB per node
```

**Reads:** 2,000 open dashboards with 10 panels each, refreshed every 30 seconds, give about 670 queries per second. The table shows the work for one query that touches 1,000 series.

| Range | Resolution | Points read |
|---|---|---|
| 5 minutes | raw, 10 s | 30,000 |
| 30 days | raw, 10 s | 259 million |
| 30 days | 5-minute rollup | 8.6 million |
| 30 days | 1-hour rollup | 720,000 |
| 1 year | 1-hour rollup | 8.8 million |

Recent queries are cheap on raw data. Long queries need rollups.

## **API:**

**Write:**

```text
POST /v1/metrics:write
  auth:  tenant credential
  body:  producer_id, sequence_number,
         samples: [{name, type, labels, timestamp_ms, value | histogram}]
  200:   the batch is replicated in the log. It may not be queryable yet,
         and a storage shard can still refuse a new series over the cap.
  207:   the gateway rejected some samples, with a reason for each group
  429:   over quota, with a Retry-After value
```

**Query:**

```text
POST /v1/metrics:query
  body:  metric, label filters (=, !=, in, prefix), start, end, step,
         function (rate, increase, avg, min, max, sum, quantile),
         group_by labels
  200:   a stream of chunks, one series or part of a series in each chunk
         metadata: effective_step, resolution_used, is_partial, warnings
```

- **Streaming to the viewer:** The query service sends each chunk when it is ready, so the viewer can draw early. For a live chart, the viewer asks only for the time after its last point. A server-sent event stream can carry the same updates.
- **Label lookup:** `GET /v1/labels` lists label names and values for the query editor.
- **Ownership:** The viewer uses only this API. We can then change the storage engine without changing the viewer.

## **Data model:**

**Series:** A series is a tenant, a metric name and a sorted set of labels. The platform hashes this key into a 128-bit `series_id`. Two samples with the same labels in a different order belong to the same series.

| Data | Key | Contents |
|---|---|---|
| Series table | `series_id` | tenant, name, labels, type, first and last seen |
| Label index | tenant, label key, label value | sorted list of matching series IDs |
| Raw chunk | `series_id`, chunk start | compressed timestamps and values |
| 5-minute and 1-hour rollup | `series_id`, bucket start | the fields below, by type |
| Block manifest | tenant, time block | block files, resolution, version |

**Rollup fields by type:**

- **Gauge:** The row keeps count, sum, min, max and last. The average is sum divided by count.
- **Counter:** The row keeps the increase inside the bucket after reset handling. It also keeps the first and last readings.
- **Histogram:** The row keeps a merged histogram with the same bucket layout.

**Label filter:** To match `service=api` and `status=500`, the query service reads two sorted lists and intersects them. It then reads only the chunks of the matching series.

## **Architecture:**

```text
 service processes
   |  SDK aggregates in process, agent batches and compresses
   v
 [ingestion gateways]  auth, validation, rate limits, series_id
   |
   v
 [replicated log]  256 partitions, 3 replicas, 24 h retention
   |
   v
 [storage nodes, 2 replicas per partition]
   |  memory: open chunks + label index      ---- recent data ----+
   |  SSD:    last 2 days                                         |
   |  uploads immutable 2 h blocks                                |
   v                                                              |
 [object storage] <--> [compactor]                                |
   |  raw 30 d            removes duplicates, merges late data,   |
   |  5 min 90 d          builds rollups, expires old blocks      |
   |  1 h 1 yr                                                    |
   v                                                              |
 [query service]  planner, resolution, fan-out, merge, cache <----+
   |
   v
 dashboards and viewers (draw charts, own no data)

 [control plane]  tenants, quotas, retention, shard map, block manifests
```

**Write path:**

1. The SDK adds up counter increments and histogram buckets inside the process. A busy endpoint still sends one sample every 10 seconds.
2. The agent batches for about 2 seconds, compresses the batch and pushes it. It keeps a bounded buffer on disk for short outages.
3. The gateway checks quotas, splits the batch by partition and appends to the log. It answers success after at least two of the three log replicas have the batch.
4. Both replicas of a storage shard read the same log partitions. Each one updates its open chunks and its label index.
5. Every 2 hours the node closes a block and uploads it to object storage.

**Freshness:** The agent adds about 2 seconds, and the gateway and log add under 1 second. The storage node adds about 1 second. The total is near 4 seconds, which is inside the 10-second target.

**Read path:**

1. The planner checks the query budget and picks a resolution.
2. It asks the storage nodes for the recent part and the block readers for the older part.
3. Each shard computes a partial aggregate, such as a sum by region. Raw samples stay on the shard.
4. The query service merges the partial results and streams them to the viewer.

## **Deep dives:**

### 1. Label cardinality

I raise this before the interviewer does, because it is the most common way to break such a system.

**Why it hurts:** The cost of this storage engine grows with the number of series. Each new series needs an index entry, an open chunk and memory. Suppose a service with 10,000 requests per second adds a `request_id` label. It creates 10,000 new series per second, or 36 million per hour. The whole platform was sized for 10 million active series.

**What the failure looks like:** Memory on the storage nodes rises first. Chunks then hold one sample each, so compression stops working. The label index grows, compaction falls behind, and queries on that metric time out.

**How to cap it:**

- Each label key has at most 20,000 values per metric, and each metric has at most 100,000 active series.
- Each tenant has a total quota for active series and for new series per minute.
- The storage shard enforces the limit, because it knows which series already exist. Each shard gets an equal part of the metric limit, and hashing keeps the parts close to even.
- Existing series continue to work after a breach. Only new series are rejected. The gateway has already acknowledged the batch by then, so the write response cannot show this. The shard counts the rejected samples and reports the metric and the label at fault to the owner.

**How to detect it early:** The gateways keep a HyperLogLog sketch for each metric and label key. With 4,096 registers, the standard error is about 1.6 percent. A report shows the owner the labels that grow fastest.

**What users should do for IDs:** Event-level IDs belong in logs, traces or a wide event table in a column store. A histogram bucket can also carry a few example trace IDs, so a user can move from a slow chart to one slow request.

**A subtle point:** It is tempting to fold extra values into one `other` series. That is wrong for cumulative counters, because readings from different series would look like constant resets. The SDK can do the folding safely, because it owns the counters and can add them before it reports.

### 2. Query step and the choice of resolution

The planner picks the coarsest tier that divides the step and still covers the range.

| Age of the data | Tiers available | Steps served exactly |
|---|---|---|
| 0 to 30 days | raw, 5 min, 1 h | any multiple of the reporting interval |
| 30 to 90 days | 5 min, 1 h | any multiple of 5 minutes |
| 90 days to 1 year | 1 h | any multiple of 1 hour |

- A 7-minute step on data from last week reads raw samples, because 5 does not divide 7. If the raw read exceeds the budget, the step becomes 10 minutes.
- A 7-minute step on data that is 60 days old also becomes 10 minutes. The response reports `effective_step=10m`, so the change is visible.
- Daily points are computed from hourly rows at query time. A user can then pick the time zone in which a day starts, for zones with a whole-hour offset.
- A range that crosses tiers uses one step for the whole chart. Otherwise the line would change its meaning in the middle.

### 3. Correct aggregation by type

**Counters:** Compute the increase for each series first, and then sum across series. If a reading is lower than the one before it, the process restarted, and the new reading is itself the increase. For the readings 100, 130, 170, 20 and 50, the increase is 30 + 40 + 20 + 30 = 120. Summing across hosts first would hide the reset.

**Bucket edges:** The first delta in a bucket needs the last reading of the bucket before it. The compactor carries that reading across block edges, so the bucket increases add up correctly.

**Percentiles:** Never average them. Suppose host A serves 1,000 requests at 10 ms and host B serves 10 requests at 1,000 ms. The two P99 values are 10 ms and 1,000 ms, and their average is 505 ms. The true P99 over all 1,010 requests is 10 ms.

**Histograms:** All producers use one exponential bucket layout, so merging means adding counts. With a 5 percent relative error, each bucket is about 1.105 times as wide as the one before it. The range from 1 ms to 100 s then needs about 116 buckets. Most are empty, so a sparse encoding is small.

### 4. Duplicates and late data

**Duplicates:** Delivery is at least once. A sample is identified by `series_id` and timestamp. A repeated sample goes to a small side buffer, and readers and the compactor keep one value for each timestamp. If two values differ, the one with the higher log offset wins. Both replicas agree because they read the same log.

**Delta values:** Some producers can send only increments. For these, the storage shard remembers the highest sequence number for each producer and log partition for 1 hour. The agent sends the next batch only after the last one is acknowledged, so a retry never arrives behind a newer batch. It stores this state with its log offset. A retry after 1 hour can be counted twice, and the API documents that limit.

**Late data:** All windows use the event timestamp.

1. If the 2-hour block for the sample's time is still open, the sample goes into the open chunks in memory.
2. If that block has closed and the sample is at most 24 hours late, it goes into a separate late block. The compactor merges it and rebuilds only the affected rollup buckets.
3. After 24 hours, the sample is rejected and counted.

**Safe rollups:** Rollups are built from blocks that already have duplicates removed, so a replay cannot count a sample twice. The compactor writes a new block version and then switches the manifest in one step. A query sees the old version or the new one, never a mix. Until a rollup exists, the planner reads raw data.

### 5. Sharding and replica policy

**Shard key:** I partition the log and the storage by a hash of the tenant and `series_id`. This keeps the samples of one series in order and spreads one large metric across shards. The cost is that a query must ask many shards.

- **Shuffle sharding:** Each tenant uses a subset of the partitions, sized by its quota. Small tenants then query few shards, and a bad tenant can harm only its own subset.
- **Hot series:** One series sends at most one sample per second, because the SDK aggregates in process and each series has a `host` label. A hot series appears only when many producers share one label set. The platform adds a hidden producer label in that case and merges the parts at query time.

**Replicas:** The log has three replicas in three zones and accepts a write after two of them store it. Each of the 256 storage partitions has two owners in different zones. Both owners read the same log in the same order, so they reach the same state without a quorum between them. A query uses one owner and prefers the one with less lag. If that owner is slow, the query service asks the other one.

**What this gives up:** Two owners can differ by their lag, so a refresh may briefly show an older last point. The query service avoids most of this by staying with one replica for each dashboard session.

**Moving a partition:**

1. The control plane names a new owner in the shard map, in state `loading`.
2. The new owner loads the blocks and replays the log from the last snapshot offset.
3. When its lag is below 5 seconds, the map changes to `active` with a higher epoch.
4. Queries carry the epoch. An old owner that receives a newer epoch refuses the query, and the query service reads the map again.
5. The old owner deletes its copy after a delay.

**Adding partitions:** A change from 256 to 512 partitions moves half of the series to a new partition. I make the change at a 2-hour block boundary and record it in the shard map. A query for an earlier time uses the old mapping, and a query across the boundary uses both. The gateway routes a late sample by its event time, so it also reaches the owner that the old mapping names. No old block has to be rewritten.

### 6. Lock contention inside a storage node

**Where the contention comes from:** Ingest threads append samples, queries read the same open chunks, and a background job closes blocks. I start with the arithmetic.

```text
one global lock, 0.2 microseconds per append
  167,000 appends/s x 0.2 us          = 3.3% of each second
one query that holds that lock while it decodes 100,000 series at 1 us each
  hold time = 100 ms, and samples waiting = 167,000 x 0.1 = 16,700
```

The lesson is that the length of a hold matters more than the number of appends. No thread may decode, encode, use the disk or use the network while it holds a lock.

**Locks:** The series map has 256 stripes, and each stripe has a read-write lock. Each series has its own small mutex. The label index has one read-write lock.

**Lock order:** A thread takes the stripe first, and then the index or the series. No thread takes them in the reverse order, so a deadlock cannot form.

```text
append(key, ts, value, offset):             # samples over 24 h late were refused earlier
  loop:
    s = find_or_create(key)
    if s == REJECTED: count_rejected(key); return
    s.lock.acquire()
    try:
      if s.removed: continue             # cleanup won the race, so look again
      if ts > s.last_ts:
        s.open.append(ts, value)
        s.last_ts = ts
      else:                              # repeated or out of order
        s.late.put_if_higher_offset(ts, offset, value)
      return
    finally:
      s.lock.release()                   # also runs on continue and return

find_or_create(key):
  st = stripes[hash(key) % 256]
  st.rw.acquire_read()
  try:
    s = st.map.get(key)
  finally:
    st.rw.release_read()
  if s exists: return s
  if quota.is_full(key.metric): return REJECTED    # no write lock on this path
  st.rw.acquire_write()
  try:
    s = st.map.get(key)                  # check again, another thread may have won
    if s exists: return s
    if not quota.try_reserve(key.metric): return REJECTED
    s = new Series(key)
    st.map[key] = s
    index.add(key.labels, s.id)          # takes and releases the index write lock
    return s
  finally:
    st.rw.release_write()
```

**The early quota check matters:** A runaway label sends thousands of new keys per second. Without that check, every rejected sample would take a write lock and slow the healthy series in the same stripe.

```text
seal(s):                                 # runs when a 2-hour block ends
  s.lock.acquire()
  try:
    part = s.move_open_and_late_to_sealing()   # pointer swap, still readable
  finally:
    s.lock.release()
  write_and_upload(part)                 # slow work, no lock held
  manifest.commit(part)
  s.lock.acquire()
  try:
    s.sealing.remove(part)
  finally:
    s.lock.release()

read(filters, start, end):
  ids = index.match(filters)             # copies the IDs under the index read lock
  for id in ids:
    s = lookup(id)                       # stripe read lock, released at once
    if s is missing: continue
    s.lock.acquire()
    try:
      parts.add(s.snapshot(start, end))  # references, lengths, and copies of the
                                         # last partial word and the late buffer
    finally:
      s.lock.release()
  blocks = manifest.list(start, end)     # after the memory snapshot, never before
  return merge_by_series_and_timestamp(decode(parts), decode(blocks))
```

**Why the read order is safe:** A sealed part leaves memory only after the manifest lists it. A reader that checks memory first can see the part twice but can never miss it. The merge keeps one value for each timestamp, so a part that is seen twice does no harm. The real implementation seals many series into one block, and the same rule holds.

**Removing idle series:** The cleanup job takes the stripe write lock and then the series lock. It checks that nothing is left to seal, sets `removed`, and deletes the series from the map and the index. It also gives the reserved quota back, or the metric would stay full forever. An append that already holds a reference then sees `removed` and looks again.

**A design with fewer locks:** One thread can own each log partition, so a series has a single writer. Writers then never compete, and only readers and the seal job need the series mutex. I would start here, because the log already divides the work. The risk is one busy partition that a single core cannot handle, and more partitions fix that.

### 7. Batching and backpressure

**The first rule:** Metrics must never block the service that they measure. The application only adds to in-memory counters, and the agent does all slow work.

```text
offer(sample):                           # called by the agent's reader
  mu.acquire()
  try:
    while queue.bytes + sample.size > LIMIT and queue is not empty:
      queue.drop_oldest(); dropped += 1
    queue.push(sample)
    if queue.bytes >= BATCH_BYTES: ready.signal()
  finally:
    mu.release()

sender():                                # one thread, one batch in flight
  loop:
    mu.acquire()
    try:
      deadline = now() + 2 s
      while queue.bytes < BATCH_BYTES and now() < deadline:
        ready.wait(mu, deadline - now()) # releases mu while it waits
      batch = queue.take(BATCH_BYTES)
    finally:
      mu.release()
    if batch is empty: continue
    batch.seq = next_seq()               # a retry keeps the same number
    attempt = 0
    while true:
      result = post(batch)               # no lock held during the network call
      if result is accepted or permanently_rejected: break
      wait = random(0, min(60 s, 1 s x 2^attempt))
      sleep((result.retry_after or 0) + wait)   # jitter on top, so agents spread out
      attempt += 1
```

The listing shows an in-memory queue. The real agent also writes its queue and the batch in flight to disk, so a restart keeps the data and the sequence number.

**Batch size:** A larger batch compresses better and costs fewer requests, but it adds delay. At 40 KB every 2 seconds, the request rate is only 5,000 per second. I would not wait longer, because the freshness target is 10 seconds.

**What happens at each layer when the next one slows down:**

| Layer | Bound | Behavior at the bound |
|---|---|---|
| Agent | 1 hour of disk | Drops the oldest samples and counts them |
| Gateway | Bytes in flight for each tenant | Returns 429 with `Retry-After` |
| Log | 24 hours of retention | Grows in lag, and alerts the platform team long before the limit |
| Storage node | Fixed queue for each partition | Stops reading the log until the queue drains |

**Catch-up arithmetic:** Storage can take 60 x 250,000 / 2 = 7.5 million distinct samples per second.

```text
10-minute stop at average load: backlog 600M, spare 6.5M/s, clears in 92 s
10-minute stop at peak load:    backlog 3B,   spare 2.5M/s, clears in 1,200 s
```

**Replay after a gateway outage:** All agents reconnect at once, so each agent limits its replay to three times its normal rate. A 10-minute outage then clears in 5 minutes. The total is 3 million samples per second, which is below the peak. The agent sends in order, so charts recover from the oldest point forward. Sending the newest data first would refresh charts sooner, but it would break the simple sequence check for delta values.

**When capacity is still short:** The gateway first limits tenants that are over quota. It then slows expensive queries. After that it drops metrics that their owners marked as low priority, and it counts every drop.

### 8. Fast queries

- **Push work down:** Each shard returns partial sums or merged histograms, so raw samples do not cross the network.
- **Cache closed ranges:** The cache key includes the block version. A refresh then reads only the newest minutes.
- **Budget:** An interactive query may touch at most 100,000 series and 50 million points, and it may run for 10 seconds.
- **Slow shard:** The query service asks the second replica when the first one is late. If both fail, the answer carries `is_partial=true`. A chart that silently loses a shard looks like a real fall in traffic.
- **Popular dashboards:** A rule can compute a common group-by once and store it as a new series.

### 9. Extension: alerting

I add this part only if the interviewer puts it in scope.

- **Evaluation:** An evaluator runs each rule every 15 seconds as a query on recent data. A rule has an expression, a threshold and a hold time, such as "error rate above 1% for 5 minutes".
- **States:** An alert moves from OK to pending to firing to resolved. Missing data gives a separate "no data" state, and it never counts as healthy.
- **Ownership:** Rules are split into groups. An evaluator holds a lease with an epoch for each group. It writes alert state with compare-and-set on the version and the epoch, so an old owner cannot overwrite a new one.
- **Delivery:** The state change and the message row are written in one transaction. A notifier sends the row and retries it. A rare duplicate message is acceptable, and a lost page is not.
- **Fast rules:** A target of a few seconds needs 1-second samples and a stream job that reads the log directly.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason and cost |
|---|---|---|---|
| Collection | Push through an agent | Pull by scraping | Push fits short jobs, event streams and closed networks. Pull shows at once when a target is down, so I add a heartbeat metric. |
| Buffer | Replicated log | Direct writes to storage | The log absorbs bursts and allows replay. It adds cost and about a second of delay. |
| Storage engine | Time-series engine with blocks in object storage | Column store such as ClickHouse or Druid | The time-series engine is very compact for known labels. A column store handles high-cardinality filters and free-form SQL better. |
| Rollups | Compactor reads finished blocks | Stream job plus a batch correction job | One code path cannot disagree with itself. The most recent hours have no rollups, but raw reads are cheap there. |
| Replicas | Two storage replicas plus the log | Three storage replicas | The log already makes data durable. During a node failure, only one copy serves the newest data. |
| Partition key | Tenant and series hash | Tenant and metric name | The hash avoids hot metrics. Queries touch more shards. |
| Locks | Striped map with one mutex per series | One global lock | A global lock is simple and may be fast enough for appends alone. Long holds by readers make it risky. |
| Overload | Drop the oldest data at the agent | Block the producer | A gap in a chart is better than a slow service. Billing data needs a different, lossless path. |

**What I would remove at small scale:** For 100 machines, one time-series database with a replica is enough. The log, the custom rollups and the shard map add work without a benefit at that size.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| An agent loses the gateway | Data waits on local disk | The agent retries with jitter and drops the oldest data at the limit. |
| A gateway dies | Some requests fail | Clients retry on another gateway. Duplicates are harmless. |
| A log broker dies | Partitions move to new leaders | Writes need two live replicas, so no acknowledged batch is lost. |
| A storage node dies | One replica of its shards is gone | The other replica serves reads. The new node loads blocks and replays the log. |
| Both replicas of a shard die | Recent data for that shard is missing | Queries return `is_partial=true`. The log refills the shard. |
| The compactor falls behind | Rollups are late | The planner reads raw data, and an operator adds compaction workers. |
| A bad deployment adds a new label | New series grow fast | The cap rejects the new series and names the label. |
| A query is too large | It could starve other users | The budget stops it. Separate queues protect small queries. |
| A zone is lost | A third of the nodes are gone | Every partition keeps at least one owner, and the log keeps two replicas. At peak, 40 nodes have no room to rebuild every lost copy, so the rebuild waits for new nodes. |
| A region is lost | Its local view is gone | Other regions continue. A global query reports the missing region. |

**Recovery arithmetic for one storage node:** The node owns about 512 / 60, or 8 to 9 partition copies. They go to different nodes, and each partition copy adds at most 5M / 256 = 20,000 samples per second at peak. A receiving node rises from 167,000 to 187,000 samples per second, which is below its limit of 250,000.

A new owner replays at most 2 hours for its partition, and the load decides how long that takes.

```text
average load: 1M / 256 x 7,200 s = 28M samples,  spare 250k - 37k  = 213k/s, about 2 minutes
peak load:    5M / 256 x 7,200 s = 141M samples, spare 250k - 187k =  63k/s, about 37 minutes
```

Snapshots of the open chunks every 10 minutes cut the peak case to about 3 minutes, plus the time to load the snapshot. A node saves its log offset only when all earlier data is in an uploaded block or a snapshot.

**Signals to watch on the platform itself:**

- **Ingest:** accepted, rejected and dropped samples, by tenant and reason
- **Freshness:** log lag, and the age of the oldest sample that was not processed
- **Storage:** active series, new series per minute, block upload age and compaction backlog
- **Query:** P50, P95 and P99 latency by range, budget rejections and partial results
- **End to end:** a probe that writes a known sample every 10 seconds and reads it back

A small separate instance holds these signals and pages the platform team. The platform must not be the only tool that can explain its own outage.

## **Follow-ups:**

1. **Where is the lock contention?** It is between long reads and short appends. I use a striped map, one mutex per series and no slow work under a lock. Deep dive 6 has the pseudocode.
2. **How does the agent batch, and what if the backend slows down?** It sends every 2 seconds or at 40 KB. It retries the same batch with random backoff, keeps one hour on disk, and then drops the oldest data.
3. **How do you choose the shard key and replicas?** I hash the tenant and series, and I keep two storage owners in different zones behind a three-way log. New partitions start at a block boundary, so old data stays in place.
4. **What does a request ID label break?** Memory for active series fails first, and then compression, the index and compaction. The cap rejects new series and names the label to its owner.
5. **How do you treat retries and late samples?** The series and timestamp form an idempotent key. Delta values use the producer ID and sequence number inside a 1-hour window. Late samples are accepted for 24 hours, and only the affected rollup buckets are rebuilt.
6. **How do you get P99 across all hosts for 30 days?** Merge the hourly histograms and read the percentile from the merged counts. The relative error stays near 5 percent.
7. **How does a one-year query return quickly?** It reads 1-hour rollups. For 1,000 series that is 8.8 million rows, and closed ranges come from the cache.
8. **What if a storage node dies at peak?** The other owner serves reads at once. The lost copies go to several nodes, which stay under their limit, and snapshots let a new copy catch up in a few minutes.
9. **How do you add alerting?** Rule evaluators query recent data and keep alert state in a strongly consistent store. Deep dive 9 has the details.
10. **What monitors this system?** A small separate instance watches it, and a probe writes a known sample every 10 seconds and reads it back.
11. **What if customers can see their metrics?** The gateway takes the tenant from the credential and never from the request body. The query service adds the tenant filter itself. Large customers get their own cell, and access is written to an audit log.
12. **How do you serve many regions?** Each region is independent and keeps its own data. A thin global layer sends the query to each region, merges partial aggregates and names any region that did not answer.
13. **What changes at 10 times the load?** I would add independent cells and more aggregation in the SDK. Histograms and new series need tighter limits first, because they drive the cost.

## **What a strong answer shows at each level:**

The listing has no level tag, so these levels are our own guide.

**Mid level:** The candidate asks about scope and scale before drawing. The answer has a working path from agent to log to storage to query. It includes rollups and retention, and it names a time-series store with a reason.

**Senior:** The candidate does this without help and shows the arithmetic. The cardinality cap comes up without a prompt. Counters, retries, late data and merged percentiles are correct. The candidate can write the lock code and explain the lock order.

**Staff:** The candidate treats this as a platform for many teams. The answer covers quotas, cost per tenant, cells, resharding, migration and who owns a bad label. It also questions the inputs, for example by showing that histograms use most of the raw storage.

**Mistakes that lower the result:**

- The candidate starts to draw before asking about scope and scale.
- The candidate averages percentiles or sums raw counter readings.
- The candidate says "add Kafka" and does not explain what happens when it falls behind.
- The candidate says "use a lock" and cannot say what it protects or how long it is held.
- The candidate accepts any label and mentions cardinality only when asked.
