# l057: Metrics and monitoring platform, design answer

**The design in brief:** Agents push batches to stateless gateways, and the gateways append them to a replicated log. Storage nodes read the log, keep recent samples in memory and on SSD, and write immutable blocks to object storage. A compactor builds 5-minute and hourly rollups from those blocks. The query layer picks the coarsest resolution that still gives a correct answer. A strict cap on label cardinality keeps the index small.

**Time plan for the 60-minute round:** The source advises that you practice the whole path in under 25 minutes.

| Minutes | Topic |
|---|---|
| 0 to 5 | Scope, with alerting excluded and the cardinality cap stated |
| 5 to 10 | Scale arithmetic |
| 10 to 15 | API and data model |
| 15 to 30 | Full path: ingest, buffer, storage, query, downsampling, retention |
| 30 to 50 | Two or three deep dives that the interviewer picks |
| 50 to 60 | Failures, trade-offs and one variant |

A common failure is to spend 20 minutes on relational columns for severity tags and never reach storage tiering. Keep the talk at the level of indexes and the read path.

## **Clarify:**

I would ask these questions and state a default for each one.

1. **Is alerting in scope?** I assume it is not. I will leave a clean read API that an alerting team could use later, and I will not design more than that.
2. **Are these numeric metrics or raw events?** I assume counters, gauges and histograms with labels. Logs and traces go to other systems.
3. **How fresh must the data be?** I assume a record can be queried within 10 seconds.
4. **What does "any granularity" mean for old data?** I assume that old data has a coarser floor. Nobody needs 1-second points from last year.
5. **May a label hold a user ID or a request ID?** I assume it may not. I say this early: "We cap each label at 10,000 values per metric."
6. **Must the numbers be exact?** I assume exact counts and sums for accepted data, and approximate percentiles.

## **Scale:**

**Input:**

```text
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

**Storage nodes:** I assume that one node can ingest 250,000 samples per second. The peak needs 5M / 250k = 20 nodes, and two replicas make 40 nodes. Each node then holds 10M x 2 / 40 = 500,000 active series. At about 4 KB each, that is 2 GB of memory for active series.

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
- **Variant endpoints:** `POST /v1/topk:query` takes a window, K and a group. `GET /v1/labels` lists label names and values for the query editor.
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

**Label filter:** To match `service=feed-api` and `status=500`, the query service reads two sorted lists and intersects them. It then reads only the chunks of the matching series.

## **Architecture:**

```text
 service instances
   |  SDK aggregates in process, agent batches and compresses
   v
 [ingestion gateways]  auth, validation, rate limits, series_id
   |
   v
 [replicated log]  256 partitions, 3 replicas, 24 h retention
   |            \
   |             \--> [top-K stream job] --> top-K panes store --\
   v                                                             |
 [storage nodes, 2 replicas per shard]                           |
   memory: open chunks + label index                             |
   SSD:    last 2 days                                           |
   |  upload immutable 2 h blocks                                |
   v                                                             |
 [object storage] <--> [compactor]                               |
   raw 30 d             removes duplicates, merges late data,    |
   5 min 90 d           builds rollups, expires old blocks       |
   1 h 1 yr                                                      |
   |                                                             |
   v                                                             v
 [query service]  planner, resolution choice, fan-out, merge, cache
   |
   v
 external viewer (draws charts, owns no data)

 [control plane]  tenants, quotas, retention, shard map, block manifests
```

**Write path:**

1. The SDK adds up counter increments and histogram buckets inside the process. A busy endpoint still sends one sample every 10 seconds.
2. The agent batches for about 2 seconds, compresses the batch and pushes it. It keeps a bounded buffer on disk for short outages.
3. The gateway checks quotas and appends to the log. It answers success after at least two of the three log replicas have the batch.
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

This is the question that separates strong answers, so I raise it before the interviewer does.

**Why it hurts:** The cost of this storage engine grows with the number of series. Each new series needs an index entry, an open chunk and memory. Suppose a service with 10,000 requests per second adds a `request_id` label. It creates 10,000 new series per second, or 36 million per hour. The whole platform was sized for 10 million active series.

**What the failure looks like:** Memory on the storage nodes rises first. Chunks then hold one sample each, so compression stops working. The label index grows, compaction falls behind, and queries on that metric time out.

**How to cap it:**

- Each label key has at most 10,000 values per metric, and each metric has at most 100,000 active series.
- Each tenant has a total quota for active series and for new series per minute.
- The storage shard enforces the series limits, because it knows which series already exist. Each shard that serves the tenant gets an equal part of each series limit, which works because the hash spreads series almost evenly. The label value limit cannot be split this way, because one value can appear on many shards. For that limit, the control plane merges the gateway sketches described below and tells the shards to refuse new series that use a label over the cap. This check is approximate and acts after a short delay.
- Existing series continue to work after a breach. Only new series are rejected. The gateway has already acknowledged the batch by then, so the write response cannot show this. The shard counts the rejected samples and reports the metric and the label at fault to the owner.

**How to detect it early:** The gateways keep a HyperLogLog sketch for each metric and label key. With 4,096 registers, the standard error is about 1.6 percent. A report shows the owner the labels that grow fastest.

**What users should do for IDs:** Event-level IDs belong in logs, traces or a wide event table in a column store. A histogram bucket can also carry a few example trace IDs, so a user can move from a slow chart to one slow request.

**A subtle point:** It is tempting to fold extra values into one `other` series. That is wrong for cumulative counters, because readings from different series would look like constant resets. The SDK can do the folding safely, because it owns the counters and can add them before it reports.

### 2. Any granularity and the choice of resolution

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

**Duplicates:** Delivery is at least once. A sample is identified by `series_id` and timestamp, so a retried sample overwrites itself. If two values differ, the one with the higher log offset wins, and both replicas agree because they read the same log. Cumulative counters add more safety, because a repeated reading adds nothing.

**Delta values:** Some producers can send only increments. For these, the storage shard remembers the highest sequence number for each producer and log partition for 1 hour. The agent sends the next batch only after the last one is acknowledged, so a retry never arrives behind a newer batch. It stores this state with its log offset. A retry after 1 hour can be counted twice, and the API documents that limit.

**Late data:** All windows use the event timestamp.

1. If the 2-hour block for the sample's time is still open, the sample goes into the open chunks in memory.
2. If that block has closed and the sample is at most 24 hours late, it goes into a separate late block. The compactor merges it and rebuilds only the affected rollup buckets.
3. After 24 hours, the sample is rejected and counted.

**Safe rollups:** Rollups are built from blocks that already have duplicates removed, so a replay cannot count a sample twice. The compactor writes a new block version and then switches the manifest in one step. A query sees the old version or the new one, never a mix. Until a rollup exists, the planner reads raw data.

### 5. Partitioning and hot spots

I partition the log and the storage by a hash of the tenant and `series_id`. This keeps the samples of one series in order and spreads one large metric across shards. The cost is that a query must ask many shards.

- **Shuffle sharding:** Each tenant uses a subset of the shards, sized by its quota. Small tenants then query few shards, and a bad tenant can harm only its own subset.
- **Hot series:** With in-process aggregation and a `host` label, one series sends at most one sample per second. A hot series appears only when many producers share one label set. The platform adds a hidden producer label in that case and merges the parts at query time.

### 6. Bursts and backpressure

The log absorbs short bursts. Storage nodes read at their own speed, so lag grows and no data is lost.

**Catch-up arithmetic:** Suppose storage stops for 10 minutes at the average load. The backlog is 600 million samples. Capacity is 5 million per second and new data takes 1 million, so 4 million per second is spare. The backlog clears in 150 seconds. At peak load there is no spare capacity, so autoscaling must start from lag and not from CPU alone.

**Overload policy, in order:**

1. Return 429 to the tenants that are over quota. Clients back off with random jitter.
2. Slow down expensive queries.
3. Drop samples from metrics that their owners marked as low priority, and count every drop.
4. Protect the metrics of the most critical services until the end.

The agent drops its oldest data when its disk buffer is full. Metrics must never block the service that they measure.

### 7. Variant: top-K exceptions in a rolling window

**First question:** How many distinct keys exist? Error classes such as `TimeoutException` may number only a few thousand. An exact hash map per window is then small and correct, and no sketch is needed. A sketch becomes useful when the key is a stack trace fingerprint or a message template.

**Design with a sketch:**

1. The stream job splits time into 10-second panes. Each parallel worker keeps one Space-Saving summary with 1,000 counters for each pane.
2. A pane is merged across workers and stored.
3. A 5-minute window merges the last 30 panes. The window moves forward every 10 seconds.
4. The service returns the top K with an error bound for each count.

**Error bound:** For N events and m counters, a count is too high by at most N/m. With 60 million events in the window and m = 1,000, the error is at most 60,000. Any key above 60,000 events is certain to be in the summary. The merge keeps this bound.

**The two suggestions in the sources:**

| Method | Good for | Weak point |
|---|---|---|
| Space-Saving or Misra-Gries per pane | It holds the candidate keys itself and gives a strict window. | Old events leave in 10-second steps. |
| Count-min sketch with decay | It gives smooth recency with a fixed size. | It needs a separate heap of candidates, and its window has no clear edge. |

I choose Space-Saving, because the question asks for a rolling window and for the keys. If the interviewer wants the top exceptions inside each class, I keep one summary per class, since the number of classes is capped.

### 8. Variant: severity histogram over time

This needs no new system. The metric is a counter `log_events_total` with the labels `service` and `severity`. Severity has about six values, so cardinality stays low. The query takes the increase for each step, grouped by severity, and the viewer draws stacked bars. The word "histogram" here means bars over time, and no latency sketch is involved.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason and cost |
|---|---|---|---|
| Collection | Push through an agent | Pull by scraping | Push fits short jobs, event streams and closed networks. Pull shows at once when a target is down, so I add a heartbeat metric. |
| Buffer | Replicated log | Direct writes to storage | The log absorbs bursts and allows replay. It adds cost and about a second of delay. |
| Storage engine | Time-series engine with blocks in object storage | Column store such as ClickHouse or Druid | The time-series engine is very compact for known labels. A column store handles high-cardinality filters and free-form SQL better. |
| Rollups | Compactor reads finished blocks | Stream job plus a batch correction job | One code path cannot disagree with itself. The most recent hours have no rollups, but raw reads are cheap there. |
| Replicas | Two storage replicas plus the log | Three storage replicas | The log already makes data durable. During a node failure, only one copy serves the newest data. |
| Partition key | Tenant and series hash | Tenant and metric name | The hash avoids hot metrics. Queries touch more shards. |

**About the Lambda design:** The source suggests a stream layer in Flink or Spark for recent data and a batch layer that corrects history. It also suggests row buffers for ingest and a column store for queries. That answer is valid, and I would offer it if users need heavy pre-aggregation. Its cost is two versions of the same logic. My stream job exists only for top-K results, and it can also pre-compute a few very popular dashboards.

**About the pull and push labels:** The source lists Datadog with pull systems. The Datadog agent collects locally and then pushes to the backend. In the interview I would say "agent collection" and avoid an argument about product names.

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
| A region is lost | Its local view is gone | Other regions continue. A global query reports the missing region. |

**Recovery arithmetic for one storage node:** The node ingests 1M x 2 / 40 = 50,000 samples per second on average. Two hours of replay is 360 million samples. With 200,000 per second of spare capacity, replay takes 1,800 seconds, or 30 minutes. Regular snapshots of the open chunks make this shorter.

**Query budgets:** An interactive query may touch at most 100,000 series and 50 million points, and it may run for 10 seconds. Each tenant also has a limit on parallel queries.

**Signals to watch on the platform itself:**

- **Ingest:** accepted, rejected and dropped samples, by tenant and reason
- **Freshness:** log lag, and the age of the oldest sample that was not processed
- **Storage:** active series, new series per minute, block upload age and compaction backlog
- **Query:** P50, P95 and P99 latency by range, budget rejections and partial results
- **End to end:** a probe that writes a known sample every 10 seconds and reads it back

A small separate instance holds these signals. The platform must not be the only tool that can explain its own outage. Paging on these signals stays out of scope here.

## **Follow-ups:**

1. **How does the storage engine handle user IDs or request IDs?** It does not index them. The cap rejects them, and the data goes to logs, traces or a column store. Deep dive 1 gives the numbers.
2. **How do you find a runaway label?** HyperLogLog sketches estimate the distinct values for each label key. A sharp rise in new series per minute points to the same metric.
3. **Why push?** Short jobs can end before a scrape. Tagged event streams already flow through a log, and the services need no open port. The cost is that silence is ambiguous, so each agent sends a heartbeat.
4. **How do you avoid counting a retry twice?** The series and the timestamp form an idempotent key. Delta values use the producer ID and sequence number inside a 1-hour window.
5. **How do you handle late data?** The platform accepts it for 24 hours and rebuilds only the affected buckets.
6. **How do you get P99 across all hosts for 30 days?** Merge the hourly histograms and read the percentile from the merged counts. The error stays near 5 percent.
7. **What if ingestion exceeds capacity?** The log buffers first. Quotas then push back on tenants that are over their limit. If that is not enough, the platform drops low-priority metrics and counts each drop.
8. **How do you isolate tenants?** Each tenant has write, series and query quotas, and shuffle sharding limits the damage. Very large tenants get their own cell.
9. **How do you delete old data?** Each block covers one time range and one resolution. Expiry deletes whole blocks, so no row-level deletes are needed.
10. **How would you migrate an old system?** Send each sample to both systems, compare query results, move dashboards team by team, and keep the old system until its retention ends.
11. **What would you cache?** The query service caches results for closed time ranges and keys them by block version. Late data creates a new version, so stale results are never served.
12. **What changes at 10 times the load?** I would add independent cells and more aggregation in the SDK. Histograms and new series would need tighter limits first, because they drive the cost.

## **What a strong answer shows at each level:**

**Mid level:** The candidate draws a working path from agent to log to storage to query. The answer includes rollups and retention, and it names a time-series store with a reason.

**Senior:** The candidate does all of that without help and shows the arithmetic. The cardinality cap comes up without a prompt. Counters, late data, retries and merged percentiles are handled correctly. Alerting stays out of the design.

**Staff:** The candidate treats this as a platform for many teams. The answer covers quotas, cost per tenant, cells, migration, and who owns a bad label. It also questions the inputs, for example by showing that histograms dominate storage and that a 1-minute tier saves no space for scalars. Reports about this loop say that a design confined to one service caps the result at Senior.

**Mistakes that lower the result:**

- The candidate spends a long time on relational columns and normal forms.
- The candidate designs a pager after hearing that alerting is out of scope.
- The candidate averages percentiles or sums raw counter readings.
- The candidate accepts any label and mentions cardinality only when asked.
- The candidate uses a sketch for top-K without asking how many keys exist.
