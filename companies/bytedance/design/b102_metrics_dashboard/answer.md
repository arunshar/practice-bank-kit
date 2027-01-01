# b102 answer: Low-latency metrics dashboard with alerts

**Core idea:** Put a durable log in the middle and let four independent consumers read it: a live aggregator, a raw store, a rollup job and an alert evaluator. Store latency as mergeable histograms, aggregate common groups before anyone asks, and limit the number of series at the door.

**Clarify:**

Ask these first, and state the default if the interviewer has no preference.

| Question | Default used here |
|---|---|
| When does the 10-second clock start? | At the timestamp of the point. It stops when the chart draws the point, measured at the 95th percentile. |
| Can sources send histograms, or only finished percentiles? | They send histograms. Finished percentiles cannot be combined correctly. |
| What does "five minutes in a row" mean? | Five consecutive one-minute windows all break the threshold. |
| Is losing some points acceptable? | Yes in a disaster, but the gap must be visible on the chart. |
| If load must be shed, what goes first? | Slow historical queries go first, then live charts. Alerts go last. |
| Is this one team or many? | Many teams share it, each with a quota and access rules. |

The non-functional targets are 5 million points per second at peak, 10 seconds of freshness, a P95 query time below 2 seconds, 7 days of raw data and 13 months of rollups.

**Scale:**

The rates and retention come from the question. The byte sizes and per-node figures below are planning estimates, and a load test should replace them.

*Series and ingestion*

- Active series at peak = 5M points/s x 10 s = 50M. At average load, there are 25M.
- Wire size after compression is about 25 B for a number and 150 B for a histogram.
- Peak bytes = 4.75M x 25 B + 0.25M x 150 B = 119 + 37.5 = about 156 MB/s, which is 1.25 Gbit/s. With three copies, the log writes 469 MB/s.
- Without compression, at about 200 B per point, the same load would be 1 GB/s.
- 256 log partitions, chosen by a hash of the tenant and the series, give about 19,500 points/s each. The limit on a partition is consumer CPU, and this leaves room for uneven tenants.
- A log buffer of 24 hours at peak rate = 156 MB/s x 86,400 s = 13.5 TB, or 40.5 TB with three copies.

*Storage at average load*

| Tier | Arithmetic | One copy | Three copies |
|---|---|---|---|
| Raw, 7 days | 1.512 trillion points: 95% x 2 B + 5% x 150 B = 2.9 + 11.3 TB | 14.2 TB | 42.6 TB |
| 1-minute, 30 days | 23.75M x 1,440 x 12 B + 1.25M x 1,440 x 200 B = 410 + 360 GB/day | 23.1 TB | 69.3 TB |
| 1-hour, 395 days | 23.75M x 24 x 16 B + 1.25M x 24 x 400 B = 9.1 + 12 GB/day | 8.3 TB | 25.0 TB |
| Total | | 45.7 TB | 137 TB |

Histograms are 5% of the points and about 80% of the raw bytes, so histogram encoding matters most. Keeping the 1-minute tier for all 13 months would take 304 TB per copy, or 913 TB with three copies. The 1-hour tier therefore carries the long history. Group rollup rows, index size and series churn come on top of these totals. Group rows add only a few percent, because there are about 100 series per group.

*Memory for recent data*

- Assume 3 KB per series for labels and index, and keep the last two hours (720 samples) in memory.
- Numbers: 47.5M x (3 KB + 720 x 2 B) = 211 GB. Histograms: 2.5M x (3 KB + 720 x 150 B) = 278 GB.
- One copy needs about 488 GB, and three copies need about 1.47 TB. At 32 GB of usable memory per node, that is 46 nodes, so start with 60.
- The number of active series drives this cost, which is why cardinality limits are part of the core design.

*Reads*

- 10,000 dashboards x 20 charts = 200,000 open charts. Polling every 10 seconds would cost 20,000 queries/s.
- With push, 200,000 charts updated every second at 500 B each is 200,000 chart updates/s and 100 MB/s. One event can carry all 20 charts of a dashboard, so that is 10,000 events/s.

*Alerts*

- Assume 100,000 rules with 20 label groups each. That is 2M alert states, or about 400 MB at 200 B each.
- Evaluating each rule every 10 seconds is 10,000 rule evaluations/s. With 20 label groups per rule, that is 200,000 state checks/s.

**API:**

```text
POST /v1/ingest                       (agent to gateway, compressed batch)
  { agent_id, boot_id, seq,
    series:  [ {id, metric, type, tags} ],         # sent once, then referred to by id
    samples: [ {series_id, ts, value | histogram} ] }
    # counters and histograms carry the increase since the last sample
  -> 202 { accepted, rejected: [{series_id, reason}] }   | 429 with Retry-After

POST /v1/query
  { metric, filters, group_by, agg: "p99", from, to, max_points }
  -> { query_id, seq, resolution, series: [...], watermark, partial: false }

GET  /v1/live?query_ids=...           (SSE stream)
  -> { query_id, seq, window_start, values, final: true | false }

POST /v1/alert-rules
  { name, metric, filters, group_by, agg, op: ">", threshold: 500, window: "1m",
    for_windows: 5, min_count, no_data: "keep" | "alert" | "ok", notify, severity }
GET  /v1/alerts?state=FIRING          POST /v1/silences          GET /v1/usage/series
```

- The gateway answers 202 only after the log has confirmed the write. The agent keeps the batch until then.
- The query response names the resolution and the watermark, and it says whether any shard was missing. The chart shows a partial result as partial.
- The tenant comes from the login token. It is never taken from the request body.

**Data model:**

- **Series:** `series_id = hash(tenant, metric, sorted tags)`. The metadata record holds the type (counter, gauge or histogram), the unit and the tags.
- **Raw block:** The key is `(tenant, shard, time block, series_id)`. Timestamps are stored as differences of differences and values are XOR-compressed. A block covers two hours.
- **Index:** Each block has an inverted index from `tag=value` to a compressed list of series. A filter becomes an intersection of lists.
- **Rollup row for numbers:** `(series_id, window_start) -> min, max, sum, count, last`. The average is `sum / count` at read time.
- **Rollup row for latency:** `(series_id, window_start) -> merged histogram`.
- **Group rollup row:** `(tenant, metric, group tags without instance, window_start) -> the same values`. This is the row that most dashboards read.
- **Alert state:** `(rule_id, rule_version, group hash) -> state, breach streak, last window, firing_since, last_notified`.
- **Relational tables:** Dashboards, rules, silences, quotas and access rules live in a replicated SQL database, because they are small and need transactions.

**Architecture:**

```text
 agents / SDKs (batch 2 s, compress, retry buffer)
        |
        v
 regional gateway  -- auth, schema, tag cleanup, quotas, series limits
        |
        v
 durable log, 256 partitions, 3 copies, 24 h
        |
        +--> raw writer ------> raw store: 2 h in memory, 7 d in blocks ----+
        |                                                                   |
        +--> rollup job ------> 1-min rows (30 d) and 1-h rows (13 mo) -----+--> query service
        |                                                                   |    planner, cache,
        +--> live aggregator -> hot group store, 10-s windows, 24 h --------+    coordinator
        |          |                                                                |
        |          +----------> push gateway (SSE) ----------------------+          |
        |                                                                v          v
        +--> alert evaluator --> state store, checkpoints            dashboard in browser
                   |
                   +-----------> notifier: group, dedupe, silence, retry --> pager / chat

 separate small monitor in another failure domain --> watches lag, freshness and heartbeats
```

*Write path:* An agent sends a batch every 2 seconds. The gateway checks it and appends it to the log. Each consumer reads at its own speed, so a slow raw store cannot delay an alert.

*Read path:* The browser loads a snapshot from the query service. It then opens one stream per dashboard for new windows.

**Deep dives:**

*1. The freshness budget*

| Step | Budget |
|---|---|
| Agent batching | 2 s |
| Gateway and log | 1 s |
| Live aggregation, which emits every 1 s | 2 s |
| Push delivery | 1 s |
| Browser redraw | 2 s |
| Total | 8 s, which leaves 2 s spare |

The aggregator must not wait for a 10-second window to close. It sends the open window every second marked `final: false`, and it sends the final value once the watermark passes. The watermark is the system's estimate that all points up to a given time have arrived. The chart draws an open window with a lighter mark, so users do not read a half-full window as a drop in traffic.

*2. Percentiles that merge correctly*

Suppose instance A serves 9,950 requests at 100 ms each, and instance B serves 50 requests at 2,000 ms each. The average of the two p99 values is 1,050 ms. The true p99 over all 10,000 requests is 100 ms, because the 9,900th fastest request took 100 ms.

- Each agent sends a histogram with logarithmic buckets, in the style of DDSketch or HDR histogram. With 1% relative error, the range from 1 ms to 60 s needs at most about 550 buckets, and most are empty.
- A merge adds bucket counts. The result does not depend on the order, so instances, shards and time windows all combine exactly at the bucket level.
- t-digest is a good alternative with a small, accurate tail. Its merge is approximate and can depend on order, which makes replays harder to compare.
- Error rate has the same trap. Store errors and requests separately, then compute `sum(errors) / sum(requests)`.

*3. Answering p99 over 24 hours in under 2 seconds*

Take a service with 200 instances and 10 endpoints, read at 1-minute resolution.

- From per-instance rows, the query reads 200 x 10 x 1,440 = 2.88M histograms, which is 576 MB.
- From group rows without the instance tag, it reads 10 x 1,440 = 14,400 histograms, which is about 5.8 MB at 400 B each.

The group row cuts the bytes by a factor of 100, so it is the default source. The planner first checks that the user may read the metric. It then picks the source from the time range and the chart width as follows:

| Range | Resolution | Points per line |
|---|---|---|
| Last hour | 10 s | 360 |
| Last 24 hours | 1 min | 1,440 |
| Last 30 days | 1 h | 720 |

A query that filters on one instance goes to the per-series rows, where few series match. The planner also joins tiers, because the newest hour of a 30-day chart is not in the 1-hour tier yet.

A P95 budget is 50 ms for planning and cache lookup, 800 ms for the slowest shard, 150 ms for merging and 300 ms for transfer and drawing. That is 1.3 s. Three measures protect it:

- Each tenant is placed on a subset of shards, so a query does not wait for all 256 partitions' data.
- The coordinator sends a second copy of a slow shard request to another replica.
- The cache key is the normalized query, the resolution and the time block. Closed blocks are reused, and identical requests in flight share one result.

*4. Live aggregation with hot groups*

A service with 10,000 instances would overload the one worker that owns its group. The aggregator therefore works in two stages. Stage one is partitioned by series and merges a partial result per group. Stage two is partitioned by group and merges the partial results, so it receives at most one update per stage-one worker each second.

With about 100 series per group, there are 500,000 groups. A day of 10-second windows takes about 49 GB for numbers and 86 GB for histograms, per copy. That fits on a few nodes with memory and local SSD.

*5. Duplicates and late points*

- Agents resend batches after a timeout. Every consumer that adds values remembers the last sequence numbers per `(agent_id, boot_id)` in its first stage and drops repeats. A batch that is reloaded from disk after a restart keeps its old `boot_id` and `seq`, because a new number would make it look new. This matters because adding the same histogram twice would double its counts.
- Workers save their state and their log offsets in one checkpoint. After a crash they replay from that offset and rebuild the same windows.
- Sinks write the whole value of a window under a version number. They never add to a stored value, so a replay is safe.
- Windows close 10 seconds after their end. Later points still go to the raw store. The rollup job rebuilds a window for up to one hour after it closes, and points later than that are only counted in a metric.

*6. Alert evaluation*

```text
 OK -- window breaks threshold --> PENDING -- 5 in a row --> FIRING
 ^                                    |                        |
 |<------ a window is healthy --------+                        | healthy for the clear period
 +<----------------------- RESOLVED <--------------------------+
```

- The evaluator is its own consumer of the durable log, and it uses the same two-stage merge as the live aggregator. It does not query the store, so a slow query cluster or a crashed live aggregator cannot block alerts.
- For the sample rule, it builds one-minute p99 values from merged histograms and counts consecutive breaches. A healthy window resets the count.
- **Timing:** If every window from 12:00 to 12:05 breaks the threshold, the last window ends at 12:05:00. It closes 10 seconds later, and the notice leaves at about 12:05:13. A breach that starts just after a minute begins can take almost one more minute.
- **Little traffic:** One slow request at night can set the p99. The `min_count` field makes such a window count as "not enough data".
- **Missing data:** The rule states what a missing window means. A silent service needs its own heartbeat rule, because a threshold rule sees nothing.
- **Notices:** The notifier uses the key `(rule_id, group hash, firing_since, transition)` to remove duplicates. It groups related alerts, applies silences and cooldowns, and retries with a second channel.
- **Flapping:** The clear period can be longer than one window, and the clear threshold can be lower than the firing threshold.

*7. Cardinality control*

One metric with 5 status codes, 50 endpoints, 5 regions and 1,000 instances can already reach 1.25M series. A user ID tag multiplies that by the number of users.

- **Limits at the gateway:** Each tenant has limits on active series, new series per minute, tags per series and tag length. The shard that owns a series keeps the exact count, and gateways use a copy that is a few seconds old.
- **Over the limit:** Existing series keep working. For a new series, the offending tag value becomes `__overflow__`, and only the detail is lost. Totals stay right for counters and histograms, because each sample is an increase and the gateway adds the increases that share the overflow series. They would be wrong for running totals, which cannot share one series. Adding gauges from different sources is rarely useful, so their overflow series supports only the minimum, the maximum and the average. The tenant sees a warning at 80% of the limit.
- **Finding the cause:** A HyperLogLog sketch per tenant, metric and tag estimates distinct values cheaply. The usage page names the tag that grew.
- **A place for IDs:** Request and user IDs go to logs or traces. A histogram bucket can hold one sample trace ID as a link.
- **Query limits:** The planner estimates series and bytes before it runs. It rejects or downsamples a query over the limit and says why.

*8. Live updates to the browser*

The browser loads a snapshot that carries a sequence number, then subscribes from that number. If it sees a gap, it fetches only the missing windows. Server-Sent Events suit this case because data flows one way and the browser reconnects by itself. The push gateway keeps one upstream subscription per distinct query. When a client is slow, the gateway keeps only its newest value per chart.

**Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Path between gateway and stores | Durable log | Direct writes | The log adds up to 1 s. It isolates consumers and allows replay. |
| Latency data | Log-bucket histogram | Finished percentiles | Histograms cost more bytes and give correct service-wide values. |
| Group rollups | Computed before the query | Computed at query time | They cost extra work on write and reduce the main read by about 100 times. |
| Long history | 1-hour rows | 1-minute rows for 13 months | The choice saves about 273 TB per copy (304 against 31.4) and loses detail after 30 days. |
| Live updates | Push | Polling every 10 s | Push keeps connections open. Polling would cost 20,000 queries/s. |
| Alert input | Stream | Repeated store queries | The stream is faster and isolated. Rules over long ranges still need the store. |
| Window close delay | 10 s | 60 s | Alerts are faster. More late points need correction afterwards. |
| Over the series limit | Collapse the tag | Drop the points | Counter and histogram totals stay right, and the user still sees that something is wrong. |
| Consistency | Eventual, with a visible watermark | Strong | Monitoring needs availability during incidents, which is when it is used. |

Buying or adopting an existing time-series system is a fair first step below about one million points per second. The custom parts worth owning are the limits, the group rollups and the alert path.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway node dies | Agents see errors | Agents retry on another gateway with backoff and jitter, and buffer on disk. |
| Log is unavailable in one zone | Writes slow down | Copies are in three zones, and a write needs two of them. |
| Live aggregator crashes | Charts stop for seconds | A new worker restores the checkpoint and replays. The chart shows its last watermark. |
| Raw store falls behind | Old detail is delayed | Live charts and alerts continue, and the log holds 24 hours. |
| Hot group store is down | Short-range charts fail | The planner falls back to 1-minute rows, and the chart shows a stale label. |
| Alert evaluator crashes | Alerts could be late | A standby takes over the partition. State and offset return together, so the breach streak survives. |
| One source clock is wrong | Windows close early or late | The gateway rejects points far in the future. An idle or bad source is left out of the watermark. |
| One tenant floods the system | Others could slow down | Quotas, separate shard subsets and per-tenant query queues contain it. |
| A bad deploy breaks a consumer | Wrong rollups | The job is rolled back and the affected windows are rebuilt from raw data. |

Watch these signals about the system itself:

- **Freshness:** A synthetic point enters every region each second, and a test client measures when it appears. The page threshold is a P95 above 10 seconds.
- **Lag:** Track consumer delay in seconds for each partition, and the age of each watermark.
- **Loss:** Count rejected, late, duplicate and overflowed points per tenant.
- **Queries:** Track P50, P95 and P99 time, shard timeouts, cache hit rate and rejected queries.
- **Alerts:** Track the delay from window close to notice, and the notifier failure rate.
- **Independence:** The main system sends a heartbeat to a small monitor in another failure domain. That monitor pages when the heartbeat stops.

**Follow-ups:**

The sources report no follow-up. These answers match the practice follow-ups in `question.md`.

1. **Averaging p99 values:** A percentile depends on the whole distribution, so an average gives a quiet instance the same weight as a busy one. Store histograms, add the buckets, and read p99 from the sum. The example in deep dive 2 shows an error from 100 ms to 1,050 ms.
2. **User ID as a tag:** The new-series rate passes the limit within seconds. New user values collapse into `__overflow__`, existing charts keep working, and the owner gets a message that names the tag. After the fix, the extra series leave memory once their block closes.
3. **Crash in the fourth minute:** The checkpoint holds the streak and the log offset together. The standby replays the missing seconds and continues the count. The notice is late only by the recovery time, and the dedupe key prevents a second notice.
4. **A region returns after ten minutes:** The region evaluates its own alerts locally, so they keep working if the notifier has a local route. In the global view the region is marked as missing and does not hold back the watermark. Late points fill the raw store and correct the rollups. They do not fire old alerts, but the timeline shows the corrected values.
5. **Failure of the monitor:** Synthetic points measure real freshness, and the outside heartbeat catches a full outage. A chart that shows its watermark also stops people from trusting a frozen line.
6. **One-second freshness:** Agents must stream or batch at about 200 ms, and sources must sample at 1 second. For the same series, that means ten times the points. Offer it as a premium tier for a few metrics, held only in memory, with partial windows sent every 200 ms.
7. **Thirty minutes with an AI tool:** Build one process with an in-memory window store, a histogram merge, a query endpoint, an SSE stream, one chart and the alert state machine. Write the interfaces and test cases before the first prompt. Then check three things by hand: the merged p99 matches the example above, a duplicate batch changes nothing, and four breaches followed by a healthy window do not fire. Say clearly which parts the slice leaves out.

**What a strong answer shows at each level:**

The level names follow a rough map.

- **1-1 and 1-2 (new grad):** The candidate draws agent, queue, store, query and alert parts. They know that raw data is too large for a 30-day chart and that rollups fix this.
- **2-1 and 2-2:** The candidate shows the arithmetic, splits the 10 seconds across steps, and picks a resolution per range. They explain why percentiles need histograms and give the alert states.
- **3-1 and 3-2 (senior):** The candidate leads the discussion. They isolate alerts from queries, handle duplicates, late data and hot groups, make cardinality a core limit, and state what breaks in each failure.
- **4-1 and above:** The candidate also covers cost, tenancy, regional independence and rollout. They decide what to buy and what to build, define the service targets for the monitor itself, and plan how hundreds of teams move to histograms.

**Common mistakes:** Candidates average percentiles, evaluate alerts by polling the dashboard store, wait for windows to close before showing data, or mention cardinality only at the end.
