# d038: Real-time monitoring system (answer)

**Main idea:** The number of distinct time series sets the cost of this system more than the number of samples does. Agents push samples through Kafka to in-memory ingesters, which serve recent data and write compressed blocks to object storage. Alert rules read the ingesters, so a page does not depend on the slower history path.

**Suggested pacing for 75 minutes:** Spend 7 minutes on questions, 6 on scale, 10 on the API and data model, 12 on the diagram, 30 on deep dives and 10 on failures. The round may open with 20 to 25 minutes on a system you built. In that case, cut the deep dives to two, and pick cardinality and alerting.

**Clarify:**

- Ask whether the scope is metrics only. This answer leaves out logs and traces.
- Ask how many instances run, how many series each exposes and how often they report.
- Ask how quickly a page must go out. This answer uses 60 seconds plus the rule's hold time.
- Ask how long raw data must stay and how far back charts go.
- Ask whether losing a few samples is acceptable. This answer accepts small, reported losses, because billing does not use this data.
- Ask who writes the rules and who gets paged. This answer assumes that each service team owns its own rules.
- Ask whether business metrics, such as orders per minute, share the platform. This answer allows them as ordinary metrics.

**Scale:**

Every input is an assumption from question.md.

| Quantity | Arithmetic | Result |
|---|---|---|
| Active series | 50,000 instances x 400 | 20M |
| Samples, average | 20M / 10 s | 2M/s |
| Samples, peak at 2x | 2M x 2 | 4M/s |
| Samples per day | 2M x 86,400 | 172.8 billion |
| Network at 40 bytes a sample | 2M x 40 B | 80 MB/s average, 160 MB/s peak |
| Kafka storage for 6 hours, 3 copies | 80 MB/s x 21,600 s x 3 | about 5.2 TB |
| Dashboard queries | 2,000 x 20 / 30 s | 1,333/s |
| Rule evaluations | 20,000 / 15 s x 2 evaluators for each rule | 2,667/s |

Storage uses 2 bytes for a compressed raw sample and 8 bytes for a rollup point, which holds several values. Both sizes are estimates to test on real data.

| Tier | Points per day | Bytes per day | Retention | Total |
|---|---|---|---|---|
| Raw, 10 s | 172.8B | 346 GB | 14 days | 4.8 TB |
| 1 minute | 20M x 1,440 = 28.8B | 230 GB | 90 days | 20.7 TB |
| 1 hour | 20M x 24 = 480M | 3.8 GB | 395 days | 1.5 TB |

- **Total:** The three tiers hold about 27 TB before the storage system makes its own copies. This is a modest amount for object storage.
- **A surprise in the table:** The 1 minute tier is the largest. If it drops the instance label, about 100 instances of a service merge into one series. The tier then falls from 20.7 TB to about 0.2 TB, but old charts for one instance are lost.
- **Index:** 60M series a day at 200 bytes each is 12 GB a day. Churn grows the index even when traffic is flat.
- **Memory:** 20M series at an assumed 4 KB each needs 80 GB for one copy. This is why active series are the main limit.
- **Conclusion:** One machine cannot hold this load, so ingest must be sharded. Object storage handles the history easily.

**API:**

```
POST /v1/write                 (compressed batch from an agent)
  {series: [{metric, type, labels{}, samples: [{ts_ms, value}]}]}
  -> 202 accepted | 400 bad batch | 429 over quota, with Retry-After

POST /v1/query_range           {expr, start, end, step}
  -> {series: [{labels, points: [[ts, value]]}], resolution, partial: false}
GET  /v1/labels/{name}/values?metric=...&prefix=...

PUT  /v1/rules/{rule_id}       {expr, op, threshold, hold_s, no_data, severity, route, version}
GET  /v1/alerts?state=firing
POST /v1/silences              {matchers, starts_at, ends_at, reason}
PUT  /v1/dashboards/{id}       {panels[], version}
```

- The write call returns 202 only after Kafka confirms the batch. An agent can resend a batch safely, because series plus timestamp identifies a sample.
- The tenant comes from the agent's credentials. The request body never supplies it.
- `partial` tells the reader that some shards did not answer. A chart shows a warning, and an alert rule treats the result as unknown.
- `version` stops two editors from overwriting each other.

**Data model:**

A series is one metric name plus one exact set of labels. For example, `http_requests_total{service="cart", region="west", status="500", instance="i-17"}` is one series.

```
Time-series blocks (each covers 2 hours, immutable, in object storage)
  postings   label=value -> sorted list of series refs
  series     series_ref  -> labels, chunk offsets
  chunks     compressed (timestamp, value) runs, one series at a time

Rollup point (one series, one window)
  gauge      min, max, sum, count, last
  counter    increase in the window, last
  histogram  increase for each bucket, sum, count

PostgreSQL (small, needs transactions)
  rules(rule_id PK, tenant_id, expr, op, threshold, hold_s, no_data, severity, route_id, version)
  alert_state(rule_id, label_hash, state, pending_since, last_eval, PK(rule_id, label_hash))
  silences(silence_id PK, tenant_id, matchers, starts_at, ends_at, created_by, reason)
  dashboards(dashboard_id PK, tenant_id, definition, version)
  tenant_limits(tenant_id PK, max_series, max_samples_per_s)
```

- A query for `service="cart"` and `status="500"` intersects two posting lists, and then reads only the matching chunks.
- Timestamps in a series are evenly spaced, and values change slowly. Storing the differences makes the data small.
- A general SQL table would repeat the labels or the index entry for every sample, so this answer uses a time-series layout.

**Architecture:**

```
 services --> agent on each host (scrape, batch, disk buffer)
                      |
                      v
              ingest gateway (auth, validate, rate limit)
                      |
                      v
              Kafka, 128 partitions, key = hash(tenant, series)
                 |                          |
                 v                          v
        ingesters, zone A          ingesters, zone B      (same partitions)
        last ~3 hours in memory    last ~3 hours in memory
                 |        \            /    |
                 |         \          /     |
     2-hour blocks          v        v       2-hour blocks
                 |     +------------------+ |
                 |     | query service    | |
                 |     | (reads one copy) | |
                 |     +------------------+ |
                 v        ^     ^      ^    v
              object storage ---+      |    +--> same object storage
                 ^                     |
                 |                     +---- dashboards, via result cache
        compactor (dedupe, rollup, expiry)
                          |
     rule evaluators -----+  (reserved query pool, recent data)
           |
           v
     notifier (dedupe, group, silence, route) --> pager, chat, email
           |
           +--> steady heartbeat --> external watchdog
```

1. The agent collects samples every 10 seconds. It adds the host labels and sends a batch.
2. The gateway checks the batch and writes it to Kafka.
3. One ingester in each of two zones reads every partition, so recent data has two copies.
4. Every 2 hours, an ingester writes a compressed block to object storage and then commits its Kafka position.
5. The query service reads recent data from ingesters and older data from blocks. It removes the overlap.
6. Rule evaluators query recent data every 15 seconds and send state changes to the notifier.

**Ingester sizing:** Each partition holds about 20M / 128 = 156,000 series. One ingester owns 8 partitions, so it holds 1.25M series and needs about 5 GB for them. Each zone has 16 ingesters, and the two zones have 32. Each receives 125,000 samples a second on average and 250,000 at peak. Churned series stay in memory until their block closes, so plan for a 32 GB machine.

**Deep dives:**

**1. Shard key:** The key is a hash of the tenant and the full label set.

| Key | Benefit | Problem |
|---|---|---|
| Metric name | A query for one metric reads one shard | A popular metric makes one shard hot |
| Service | Data for one team stays together | A large service makes one shard hot |
| Full series hash (chosen) | Load spreads evenly | A query reads many shards |
| Time | Old data expires easily | All current writes hit one shard |

- A fleet-wide query fans out to the 16 ingesters in one zone. Each ingester computes a partial sum, so little data crosses the network.
- The cost of this choice is real. Dashboards and rules send 1,333 + 2,667 = 4,000 queries a second. If every query is fleet-wide and nothing is cached, each ingester sees half of them, or 2,000 a second, when both zones share the reads. It sees all 4,000 when one zone is down. The result cache, recording rules and the partition subsets below must reduce this, so I would load test it early.
- A small tenant can be limited to a subset of partitions. Its queries then touch fewer machines, and its mistakes affect fewer neighbors.
- Time still matters as a second level. Blocks are split by time, so expiry deletes whole blocks.
- Adding partitions moves some series to a new owner. Queries merge both owners during the change, so history is not lost.

**2. Cardinality:** Cardinality is the number of distinct series. Labels multiply, so one histogram with 100 instances, 20 endpoints, 5 status codes and 12 buckets creates 120,000 series. A user ID label could create millions.

- The gateway rejects labels on a deny list, such as `user_id` and `order_id`. It also limits samples per second for each tenant.
- The ingester enforces the series limit, because only it knows which series already exist. Each partition gets an equal share of the tenant's limit.
- Above the limit, the ingester drops new series and keeps updating existing ones. Existing alerts keep working during a bad deploy.
- Every drop adds to a counter that the owning team can see and alert on.
- A person who needs detail for one order should use logs or traces.

**3. Counters, percentiles and rollups:**

- Services send counters as running totals. If one sample is lost, the next total still includes the missed events.
- A total that falls means the process restarted. The query treats the new value as the increase since zero.
- The order of operations matters. Compute the rate of each series first, and then add the rates. A sum taken first would hide a restart.
- Percentiles cannot be averaged across hosts. Services send histogram buckets, the query adds matching buckets, and the percentile comes from the merged histogram. The result is an estimate whose error depends on the bucket width.
- The compactor builds rollups only from closed blocks. Averages come from `sum / count`, so they remain correct when windows merge.

**4. Query path and dashboards:**

- The query service chooses the coarsest tier that still satisfies the step. A 30 day chart reads 720 hourly points per series. Raw data would need 259,200.
- Results are cached by expression, step and time slice. Closed slices do not change, so a refresh computes only the newest slice.
- Many people open the same dashboard during an incident. The service merges identical running queries into one.
- Each query has limits on series, samples and time. An expensive query fails with a clear message and does not slow others.
- A recording rule computes a common heavy expression once per interval and saves the result as a new series.

**5. Alerting:**

- **States:** An alert moves from inactive to pending, then to firing, and then to resolved. The hold time separates pending from firing.
- **Delay budget:** The worst case is 10 s to collect, 5 s to batch, 5 s to ingest, 15 s until the next evaluation and 5 s to send. The total is 40 s, which fits the 60 s target.
- **Two evaluators for each rule:** Both evaluate and both send. The notifier removes repeats with the rule and label set as the key. A duplicate page is possible after a failure, and this is better than a missed page.
- **State across restarts:** The evaluator saves `pending_since`, so a restart does not reset the hold time.
- **No data:** Each target has an `up` series. A rule states what to do when its data disappears, and paging rules default to "no data" as a problem.
- **Grouping:** The notifier groups alerts by service and region, so an outage across 500 instances sends one page with a list. An alert on a shared dependency can mute the alerts below it.
- **What to page on:** Page on symptoms that users feel, such as errors and latency. Send causes, such as high CPU, to a dashboard or a ticket.
- **Burn-rate example:** Take a 99.9% target over 30 days. A burn rate of 14.4 for one hour uses 14.4 / 720 = 2% of the error budget. The rule pages when the error ratio exceeds 1.44% over both one hour and five minutes. In a total outage with steady traffic, the one hour window crosses that level after about 52 seconds of failures.

**6. Why Kafka is in the path:**

- It absorbs bursts, so a slow ingester does not push back on services.
- It lets a restarted ingester rebuild its memory. Up to 3 hours of data may need replay, and the 6 hour retention leaves room.
- Replay of 3 hours is 125,000 x 10,800 = 1.35 billion samples for one ingester. At an assumed 1.5M samples a second, that takes 15 minutes, or a little over 16 with the live samples that keep arriving. A local snapshot shortens it, and the other zone serves queries meanwhile.
- It adds a system to operate. At a tenth of this load, agents could write directly to replicated ingesters.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Agent collects locally and pushes | Central servers pull from each instance | Short-lived instances and network borders are easier. The cost is that silence is ambiguous, so the `up` series is required |
| Time-series blocks in object storage | A wide-column database | Storage is cheap and expiry is simple. The cost is slower reads of old data |
| Two in-memory copies plus Kafka | Three copies with quorum writes | Kafka already protects the data, so a read needs only one healthy copy |
| Rules query the ingesters | A stream processor evaluates rules | One query language serves charts and alerts. A stream processor helps if the delay must be a few seconds |
| Drop new series over the limit | Accept everything | One team cannot take down the platform. The cost is missing data for that team |
| Favor availability with a `partial` flag | Fail the whole query | An engineer in an incident needs partial data, if it is labeled |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway is down | Agents cannot send | Each host sends about 400 samples/s, or 16 KB/s. One hour on disk is about 58 MB, so agents buffer and retry with random delays |
| Kafka is down | New data stops and alerts lose fresh data | Agents buffer. The staleness rule and the external watchdog page the platform team |
| One ingester or zone is lost | One copy of recent data is gone | Queries use the other zone. The replacement replays Kafka |
| Both copies of a partition are lost | Recent results are incomplete | Queries return `partial`, and rules move to "unknown" |
| Object storage is down | Old charts fail and blocks wait | Recent charts and alerts continue. Kafka retention gives about 3 hours of margin |
| Agents catch up after an outage | Old samples flood the ingesters | Limit the replay rate and send the newest data first. Samples outside the accepted time window are dropped and counted |
| Host clock is wrong | Samples land at the wrong time | The gateway rejects samples more than 5 minutes ahead and reports the host |
| Dashboard load spikes | Queries slow down | Rule evaluators have a reserved pool, so alerts continue |
| Notification provider fails | Pages do not arrive | Retry, then use a second channel |

- **Separation:** The platform uses its own Kafka cluster and database. It must not depend on the services that it watches.
- **External watchdog:** The notifier sends a steady heartbeat to a small system outside the platform. That system pages when the heartbeat stops.
- **Synthetic test:** A probe writes a known sample every 10 seconds, reads it back and checks a test alert. It measures the whole path.
- **Key metrics:** Watch ingest delay, Kafka lag, dropped samples by tenant, active series by tenant, late rule evaluations, query p99 and notification failures.

**Follow-ups:**

1. **Shard key and hot shards:** Hash the full series, as in deep dive 1. One series sends only one sample every 10 seconds, so one key cannot become hot.
2. **User ID as a label:** The deny list blocks known names, and the series limit stops the rest. The team sees a drop counter with the metric name.
3. **Kafka is down:** Agents buffer for about an hour. Alerts go to "unknown", and the watchdog pages through a separate path.
4. **One year chart:** The query uses the 1 hour tier. One year is 8,760 points per series, and the service merges them into wider steps for the screen.
5. **p99 across hosts:** Merge histogram buckets and then compute the percentile. Never average host percentiles.
6. **500 pages from one outage:** Group by service and region, mute dependent alerts and page on symptoms.
7. **Late, repeated and missing data:** The key of series and timestamp removes repeats. The ingester accepts late samples for up to 1 hour. Missing data becomes "no data".
8. **Watching the monitor:** Use the external watchdog and the synthetic test.
9. **Build or buy:** Start with an open-source or paid product for most companies. Build only when cost, scale or special needs justify a permanent team. Compare the yearly bill with the cost of the engineers and their on-call load.
10. **Business metrics (practice variant):** Compare orders per minute in a market with the same time in earlier weeks, because a fixed threshold fails at lunch and dinner. Require a minimum volume so that a small market does not page on noise. A market label is safe, but a store label multiplies the series count.
11. **Logs and traces (practice variant):** Store them in separate systems with their own indexes. Attach a sample trace ID to a histogram bucket, so that a chart links to a trace without a new label.
12. **Several regions (practice variant):** Keep ingest, storage and alerting inside each region. A global query service asks each region for partial sums and combines them. A cut link then affects only the global view.

**What a strong answer shows at each level:**

These are this bank's own expectations. The source does not give a rubric for this question.

- **Mid level:** The candidate draws the path from agent to alert and explains Kafka. They choose a time-series store, estimate the sample rate and describe rollups.
- **Senior:** The candidate finds that active series set the cost and defends a shard key with its query cost. They handle counter restarts, percentiles and missing data without a prompt. They add up the alert delay and keep alerts working when dashboards overload the system.
- **Staff:** The candidate also covers quotas, ownership of rules, cost by team and build or buy. They separate the platform from the systems it watches. They plan a rollout that starts with one team, runs beside the old tool and compares the alerts of both before the switch.
