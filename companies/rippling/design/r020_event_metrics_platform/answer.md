# r020 answer: User behavior events and metrics aggregation platform

**Main idea:** Write each event to a durable log before anything else. One stream job removes duplicates, adds context and counts events by minute. Dashboards read only the small count table. Heavy questions go to a warehouse built on the archived events, and a daily job corrects the live counts from that archive.

**Time plan for 60 minutes:** Spend 6 minutes on questions, 5 on scale, 6 on the API and schema, 12 on the diagram, 22 on deep dives, 6 on failures and 3 on a summary. Draw a box for the warehouse in the first 25 minutes, because that part is the easiest one to miss.

**Clarify:**

| Question | Default |
|---|---|
| What can a dashboard filter on? | Product, event type, platform and time |
| How fresh must a chart be? | 30 seconds at P95 after receipt |
| May a past minute change? | Yes, and the chart shows how far the data is complete |
| How late can an offline phone report? | 24 hours on the live path and 7 days through the batch job |
| Does anyone bill from these counts? | No in the base case, yes in the ad variant |
| How many event types exist? | At most 10,000, and each one is registered |
| Which personal data may we keep? | User id as a token, with IP address and exact coordinates for 30 days only |

I would then say the key split aloud. The dashboard question is narrow and fixed, so I compute its answer in advance. The warehouse question is open, so I keep detailed rows for it.

**Scale:**

- **Average rate:** 1,000,000,000 / 86,400 = about 11,600 events per second.
- **Planned rate:** 11,600 x 3 = about 35,000 events per second.
- **Bandwidth:** 35,000 x 1 KB = about 35 MB per second.
- **Requests:** If the SDK sends 10 events per batch, the API sees about 1,160 requests per second on average and 3,500 at the planned rate.
- **Raw input:** 1 billion x 1 KB = 1 TB per day.
- **Archive:** 1 billion x 200 bytes = 200 GB per day, or about 79 TB for 395 days. The enriched copy is about the same size.
- **Log:** 1 TB x 7 days x 3 replicas = 21 TB before compression.
- **Dedupe state:** 25 hours of ids is about 1.04 billion keys. At 64 bytes each this is about 67 GB, or 2.1 GB on each of 32 tasks. It fits in an embedded on-disk store such as RocksDB.

**Size of the minute table:** The table has one row for each event type, platform and minute.

```text
minutes in a week        7 x 1,440              = 10,080
rows, upper bound        10,000 x 3 x 10,080    = 302 million
size at 29 bytes a row   302 million x 29       = 8.8 GB before compression
rows for one chart       3 x 10,080             = 30,240
```

**Why a raw scan fails:** One week holds 7 billion raw events. Even if a count reads only 10 compressed bytes per event, that is 70 GB. A cluster that scans 50 GB per second needs 1.4 seconds for one chart with no other user. Sorting raw events by type helps a rare event. It does not help much for page loads, which could be 40 percent of the data.

**Why the minute table works:** One chart reads about 30,000 rows, which is less than 1 MB before compression. The rows sit side by side inside each of at most 8 daily partitions. That is a few milliseconds of work, and it leaves most of the 500 ms for the network and for queueing.

The size of the minute table depends on event types and minutes. It does not grow with the number of events. The same table would still work at 100 times the traffic.

**API:**

```text
SDK
  init(write_key, consent)
  track(name, attributes)        returns at once and puts the event in a local queue
  flush()

POST /v1/events:batch            header: Authorization: write key
  { "batch_id": "uuid", "sdk_version": "2.1.0", "sent_at": "...",
    "events": [
      { "event_id": "uuid", "name": "page_load", "schema_version": 3,
        "created_at": "...", "anonymous_id": "...", "user_id": "...",
        "session_id": "...", "attributes": { "path": "/home" } } ] }
  202 { "accepted": 9, "rejected": [ { "event_id": "...", "reason": "unknown_name" } ] }
  400 for a malformed batch, 401 for a bad key, 413 when too large
  429 or 503 with Retry-After. The SDK keeps the batch and tries again.

GET /v1/counts?product_id=p1&event=install&from=...&to=...&bucket=1m&platform=ios
  200 { "points": [ { "t": "2026-11-02T10:00:00Z", "count": 3 } ],
        "complete_through": "2026-11-02T10:03:00Z" }
  The range may be at most 7 days for bucket=1m.

POST /v1/queries                 { "sql": "...", "max_scan_gb": 500 }
  202 { "query_id": "q9", "status": "queued" }
GET  /v1/queries/q9
  200 { "status": "done", "bytes_scanned": 0, "result_location": "..." }
DELETE /v1/queries/q9            cancels the query
```

- **SDK batching:** The SDK sends a batch at 50 events, after 10 seconds, or when the app goes to the background. A web page uses a `fetch` request with `keepalive` when it closes, because a beacon request cannot set the `Authorization` header.
- **SDK storage:** Events wait on the device for up to 7 days and 10,000 events. The SDK counts what it drops and reports that number.
- **SDK retries:** The SDK creates `event_id` inside `track`. Every retry carries the same id and a fresh `sent_at`, because the clock correction in deep dive 4 needs the time of the attempt that arrived. Retries back off with random delay.
- **Trust:** The write key ships inside the app, so anyone can read it. It can only write, it has rate limits, and it is never proof that an event is real.
- **Acknowledgment:** The API answers 202 only after the log has stored the batch on its replicas.

**Data model:**

The event envelope has fixed columns, and anything specific to one event type goes into `attributes`.

| Field | Set by | Purpose |
|---|---|---|
| `event_id` | SDK | Dedupe key |
| `product_id`, `platform`, `app_version` | API and SDK | Dashboard filters |
| `name`, `schema_version` | SDK | Must match the event registry |
| `created_at`, `sent_at`, `received_at` | SDK, SDK, API | Used to compute `event_time` |
| `user_id`, `anonymous_id`, `session_id` | SDK | Behavior analysis |
| `device`, `ip`, `lat`, `lon` | SDK and API | Hints for enrichment |
| `attributes` | SDK | Values described by the registry |
| `country`, `region`, `context_tags`, `compliance_tags`, `enrichment_version` | Stream job | Added context |

| Table | Store | Partition | Sort order |
|---|---|---|---|
| `events_raw` | Iceberg table on object storage, append only except for privacy rewrites | Receive date and hour | Arrival |
| `events_enriched` | Iceberg table on object storage | Event date | `name`, `country`, `region` |
| `event_minute` | ClickHouse | Event date | `product_id`, `name`, `minute`, `platform` |
| `event_hour` | ClickHouse | Event date | `product_id`, `name`, `hour`, `platform`, `country` |
| `event_region_day` | Warehouse | Event date | `name`, `country`, `region`, `event_date` |
| `user_hour` | Warehouse | Event date | `user_id`, `hour` |
| `event_registry` | PostgreSQL | None | `product_id`, `name`, `schema_version` |

```sql
CREATE TABLE event_minute (
  product_id  UInt32,
  event_name  UInt32,      -- id from the registry; id 0 means all events
  minute      DateTime,
  platform    UInt8,
  count       UInt64,      -- the full total for this row, never a delta
  version     UInt64       -- job epoch in the high bits, revision in the low bits
) ENGINE = ReplacingMergeTree(version)
PARTITION BY toDate(minute)
ORDER BY (product_id, event_name, minute, platform);

SELECT minute, sum(c) AS count
FROM (
  SELECT minute, platform, argMax(count, version) AS c
  FROM event_minute
  WHERE product_id = 1 AND event_name = 42
    AND minute >= now() - INTERVAL 2 HOUR
  GROUP BY minute, platform)
GROUP BY minute ORDER BY minute;
```

- **Reason for this sort order:** Every chart fixes the product and the event type, and then reads a time range. These three columns in this order place the needed rows side by side.
- **Reason for `argMax`:** The store merges old versions in the background, so two versions of a row can exist for a while. The query picks the newest one itself.
- **Reason for daily partitions:** The batch job replaces one corrected day at a time, so a day must be its own partition in every table that the job rewrites.
- **Size of the hour table:** With 200 countries, its upper bound is 10,000 x 3 x 24 x 200 = 144 million rows per day. Most of those combinations never occur, so I would measure the real count and drop country for rare event types if needed.
- **Row for all events:** A chart of total traffic would otherwise read every event type. The job writes a separate total row under id 0.

**Architecture:**

```text
  web SDK        ios SDK        android SDK
      \             |              /
       v            v             v
  +------------------------------------+      +----------------+
  | Collector API, stateless, 3 zones  |<-----| Event registry |
  | key, size, schema, consent checks  |      +----------------+
  +------------------------------------+
        | acknowledge after replicas store the batch
        v
  +------------------------------------+      +--------------------+
  | Kafka topic, key = event_id        |----->| events_raw         |
  | 64 partitions, 7 days              |      | object storage     |
  +------------------------------------+      +--------------------+
        |                                          |        |
        v                                          |        | replay
  +------------------------------------+           |        v
  | Flink job                          |           |  +-------------+
  |  1 dedupe by event_id              |           |  | Daily batch |
  |  2 enrich from local geo data      |           |  | reconcile   |
  |  3 count by event minute           |           |  +-------------+
  +------------------------------------+           |    |       |
     |               |            |                |    |       |
     | totals        | rows       | too late       |    |       |
     v               v            v                |    |       |
  +-----------+  +-----------------+  +---------+  |    |       |
  | ClickHouse|  | events_enriched |  | late    |  |    |       |
  | minute,   |  | Iceberg         |  | output  |  |    |       |
  | hour      |  +-----------------+  +---------+  |    |       |
  +-----------+      ^     |                       |    |       |
     ^   |           +-----|-----------------------|----+       |
     |   |                 v                       |            |
     |   |           +-----------------+           |            |
     |   |           | Query engine,   |<----------+            |
     |   |           | async job queue |  offline jobs          |
     |   |           +-----------------+                        |
     |   v                                                      |
     | Counts service, cache, dashboards                        |
     +-------- corrected days, swapped in one step -------------+
```

1. The collector checks the batch, adds `received_at` and `ip`, and writes to Kafka.
2. A small consumer copies the topic to `events_raw` without changes. This copy is the source for every repair.
3. The Flink job does the live work and writes new totals every 10 seconds.
4. The same job adds enriched rows to `events_enriched`, with one table commit per checkpoint.
5. The batch job rebuilds past days from `events_raw` and replaces both the enriched rows and the counts.

The freshness budget after receipt is about 1 second for the log, 5 for partial counts, 10 for the write cycle and 2 for the store. The total is about 18 seconds, which is inside the 30 second goal. Time spent in the SDK queue comes before receipt and is measured on its own.

**Deep dives:**

**1. Kafka partition key:** I use `event_id`.

| Key | Good | Bad |
|---|---|---|
| `event_id` | Spreads evenly and sends all copies of an event to one task | Gives no order for one user |
| `user_id` | Keeps one user's events together for sessions | A bot or shared account overloads one partition |
| `name` | Makes counting simple | Page loads overload one partition |
| `product_id` | Isolates products | A few products hold most of the traffic |

Counts do not depend on order, so I give up order for one user. Session analysis can sort by `session_id` and time in the warehouse. If a live feature later needs user order, a second job can re-key the stream by `user_id`.

**2. Duplicates:** Phones and collectors retry, so duplicates are normal. I handle them in two places.

- **Live path:** The job keeps each `event_id` for 25 hours after it is first received. It drops a second copy.
- **Safe limit:** The job sends an event more than 24 hours old to the late output. A copy that arrives after its key has expired is always older than 24 hours, so it cannot be counted twice. The extra hour covers small differences between the corrected times of two copies.
- **Batch path:** The daily job groups by `event_id` over an 8 day receive window. It keeps the copy with the earliest `received_at`, so every rerun picks the same row.
- **Bloom filter:** A Bloom filter would save memory. A false positive would drop a real event, so I use it only as a first check in front of exact state.

A dedupe key cannot fix one case. If a developer calls `track` twice, the two events have different ids. The registry owner has to find that bug from a jump in the count for one app version.

**3. Exactly-once effect:** Delivery is at least once, but each event changes the result once.

- One Flink checkpoint holds the Kafka offsets, the dedupe keys and the open counts. After a crash, all three return to the same point.
- The sink writes the full total for a row. Writing the total 3 twice still gives 3, while adding 1 twice gives a wrong answer.
- The version holds a job epoch that rises on each restart, so an old job that is still running cannot overwrite a new one.
- After a restart, a recent total could drop for a short time while the job reads old events again. The job holds its writes until it passes its last known position.

Kafka transactions into a second topic would also work. They add delay and more moving parts, and the totals approach does not need them.

**4. Events out of order:** I count by the time the event happened. Device clocks can be wrong, so I correct them.

```text
event_time = received_at - (sent_at - created_at)
```

Both times inside the brackets come from the same clock, so a constant clock error cancels. The rule breaks if the clock changes while an event waits. I clamp the result so that it is never after `received_at`, and I flag a negative wait or a wait above 7 days.

- **Watermark:** The watermark is the job's estimate of how far event time has moved. It runs 2 minutes behind the newest event time. A quiet partition is marked idle so that it does not hold back the others.
- **Label:** The watermark sets `complete_through` for the chart. It does not close the count.
- **Allowed lateness:** A minute stays open for 24 hours. A late event raises the total and produces a new version of the row.
- **Too late:** Older events go to the late output, which I count and watch. They are already in `events_raw`.
- **Reconciliation:** The daily job runs at 03:00 UTC and rebuilds days D-2 to D-8 when they have new data. The live job is finished with day D-2 by then, so the two never write the same row. Minute counts stay for 8 days, so for day D-8 the job corrects only the hour counts and the enriched rows.

The sample data shows each case. The event e4 changes minute 10:00 from 2 to 3 within seconds of its arrival. The event e5 arrives at 02:01:30 on D+2, and the 03:00 run changes minute 10:01 from 1 to 2.

**5. Hot event types:** At 40 percent of traffic, page loads arrive at about 4,600 per second. I count in two stages, so this never lands on one task. Each of the 32 dedupe tasks keeps a partial count and sends it every 5 seconds. The final task for one row then gets at most 32 small messages every 5 seconds.

**6. Enrichment:** I split enrichment by how the data behaves.

| Kind | Example | Where it runs |
|---|---|---|
| Must happen first | Consent and compliance tags | SDK and collector. An event with no consent for analytics is not stored |
| Small and stable lookup | IP or coordinates to state | Flink task memory, from a file that is updated weekly |
| Changes over time | Customer plan, team | A dimension table with validity dates, joined in the warehouse |
| Slow or outside our control | A paid lookup service | A separate asynchronous job that writes a side table |

- **Local lookup:** At 35,000 events per second, a network call for each event would tie dashboards to another service. A local file avoids that.
- **Coordinates:** The job maps coordinates to a grid cell and then to a state. Cells on a border need a polygon check. An IP address gives only a rough place, so I store `geo_source` beside the result.
- **Unknown place:** The job writes `unknown` and never blocks or drops the event.
- **Changing an enrichment:** Enrichment never edits raw rows. A new `enrichment_version` is computed from raw into new partitions, and the table switches to them in one commit.

**7. Fast dashboard queries:** The minute table does most of the work. These steps protect the P99.

- The service accepts only fixed query shapes. No user SQL reaches the ClickHouse cluster that serves dashboards.
- Each shard has two replicas. If one is slow, the service asks the other after 50 ms.
- Closed minutes are cached for 60 seconds, and only the newest minutes are read again.
- A 5 minute or 1 hour bucket is a sum of minute rows. A one week chart defaults to 5 minute buckets, which is 2,016 points in place of 10,080.
- With 500 open dashboards, 10 charts each and a refresh every 30 seconds, the service sees about 167 queries per second. A small cluster can carry that load, and I would prove it with a load test.

Unique users cannot be summed over minutes, because one person can appear in many of them. The prompt asks only for event counts. If unique users are added later, I store a mergeable sketch such as HyperLogLog and label the result as an estimate.

**8. Warehouse queries:** The example query reads `events_enriched`.

```sql
SELECT region, count(*) AS page_loads
FROM events_enriched
WHERE name = 'page_load' AND country = 'US'
  AND event_date >= current_date - INTERVAL '90' DAY
GROUP BY region;
```

- At 40 percent of traffic, 90 days hold about 36 billion page loads. The date partition removes other days, and the sort order skips other names and countries. The engine reads only a few columns.
- The query runs from a queue with a scan limit, a time limit and a quota for each team.
- If people run it every day, I read `event_region_day`. The answer then needs 90 days x 51 regions = 4,590 rows, counting the District of Columbia.
- A nightly job merges small files, because late events create many of them.
- **Joins:** Facts join to dimension tables on a key and on the validity dates. The result then shows the plan that a customer had at the time of the event.

**9. Top K active users in 24 hours:** The `user_hour` table holds one count per user and hour. If a user is active in 5 hours of the day, 10 million users give 50 million rows for 24 hours. A job runs every 5 minutes, sums by user and stores the top 1,000. If the data is split by `user_id`, each part can find its own top K, and the merged list is exact for the hours it covers. The oldest hour is partial, so I state that the window moves in steps of one hour.

**10. Privacy and deletion:** User ids become keyed tokens at the collector. The table that maps a person to a token has strict access. For a deletion request, I delete that mapping and remove the user's rows from the raw and enriched tables in a weekly rewrite. I then expire the older snapshots, because Iceberg keeps the replaced files until no snapshot refers to them. A separate daily rewrite removes IP addresses and exact coordinates from the day of data that reaches the 30 day limit, and it also expires the older snapshots. A weekly job could keep those values for almost 37 days. Raw data therefore needs a table format that supports row deletes. These privacy rewrites are the only changes that raw data ever gets. The counts by minute hold no user data and do not change.

**11. A smaller first version:** The company is young, and 11,600 events per second is a moderate load. With three engineers, I would build in this order.

1. Build the SDK, the collector, a managed Kafka service and the raw archive. Lost raw data can never be recovered.
2. Add a managed Flink job and the minute table.
3. Use a pay-per-query engine on the archived files as the warehouse.
4. Add the daily reconciliation, and then add more enrichment.

ClickHouse can also read from Kafka and count with a materialized view, which removes Flink. A simple view adds up inserted rows, so retries would be counted twice. I would accept that only if the company accepts approximate counts.

**12. Variant with 1M events and 10K types:** The missing time period decides the design.

- **Per day:** The rate is about 12 events per second. One PostgreSQL database with a count table is enough, and I would say so.
- **Per second:** The rate is 86.4 billion events per day and 1 GB per second. That is 86 times the base case.
- **What changes at 1M per second:** Kafka needs more partitions, the stream job needs about 86 times the state, and raw retention gets shorter or uses sampling for noisy types.
- **What stays the same:** The minute table still has at most 302 million rows per week.

**13. Variant with exact ad counts:** At 100M events per day, the rate is about 1,160 per second, so accuracy is affordable.

- **Key:** The ad server issues a signed impression id. It catches retries even when the app creates a new `event_id`. An impression, its click and its install are different types, so the key is the pair of type and impression id. This rule counts at most one click per impression, so I would confirm it. If repeat clicks count, the ad server must sign an id for each click.
- **Longer memory:** Seven days of keys is 700 million keys, or about 45 GB at 64 bytes. The live path also raises its late limit to 7 days, so it can remove duplicates over that whole period.
- **No drops:** The collector never samples. It answers success only after the log stores the event. If the log is down, it writes to a local disk queue and does not claim success to the SDK.
- **Two numbers:** The dashboard shows a live count. Reports use a closed count that the batch job produces after the 7 day window. Later changes are separate adjustment rows.
- **Proof:** For each hour, received events must equal counted events plus duplicates plus rejected events. A gap opens an incident.
- **Honest limit:** No server can count an event that never left a phone. The promise is that each acknowledged event is counted once.
- **Search over history:** Lookups by campaign and date use the enriched table, sorted by campaign for this variant.

**14. Variant for an ML engineer:** The pipeline now feeds a news feed recommender.

- **Framing:** The model ranks about 500 candidate stories for a user. It predicts the chance of a useful read, such as a click followed by 30 seconds of reading. A plain click target would reward misleading headlines.
- **Labels:** Each impression is one example. It is positive if a useful read follows within 30 minutes, and negative otherwise. Training waits until that window and the usual late events have passed. The feed must log the position, the model version and the features shown.
- **Features:** User features include reads by topic over 1 hour, 1 day and 30 days. Story features include age, topic, publisher and recent click rate. Context features include device, hour and region.
- **Point in time:** A training row may use only values that were known when the feed was shown. Logging the features at serving time is the safest method. A dated join on the archive serves as the backup for new features.
- **Baseline:** The baseline ranks by recent popularity, with a decay for age. Gradient boosted trees come next. A two-tower retrieval model and a neural ranker follow only if they beat the trees.
- **Offline metrics:** I use NDCG at 10, recall at 500 for retrieval, log loss and calibration. I split by time, because a random split leaks the future.
- **Online metrics:** An A/B test measures useful reads per user and return visits. Guardrails are latency, hides, reports and the share of traffic for small publishers.
- **Training:** A daily pipeline reads a fixed table snapshot. The model registry stores the snapshot id, code version, feature list and metrics. A new model runs in shadow, then on 1 percent of traffic, and can be rolled back.
- **Serving:** The budget is 150 ms at P99. It gives 10 ms to load user features, 30 to retrieval, 20 to story features, 50 to ranking and 20 to final rules, with 20 left over.
- **Batch or streaming features:** Long windows come from a daily batch job. Only session topics and story click rate use streaming, because they lose value within minutes. I keep a streaming feature only if a test shows a gain that justifies its cost.
- **Skew:** One feature definition produces both the offline and online values. A daily check compares logged online values with recomputed offline values.
- **Two uses of one store:** Story counts from the minute table can feed online features. Training reads the enriched archive, joined to the feed logs. Counts that were corrected later must not appear as features, because the model did not have them at serving time.
- **Feedback loops:** The model sees results only for stories it showed. I keep a small random slice of traffic and correct for position in training.
- **Safety:** Policy filters run after ranking, with limits on repeats from one publisher. Sensitive traits are not features, and users with no consent get the popularity baseline.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Counting | In advance, by minute | A new filter needs a new table and a backfill | Direct queries, if the data were 1,000 times smaller |
| Dashboard store | ClickHouse | One more system to run | A time-series extension of PostgreSQL, if few event types are active |
| Processing | Stream plus daily batch | Two paths can disagree | Stream only, if late events are rare |
| Job layout | One Flink job for three steps | An enrichment bug can stop counting | Two jobs, once enrichment changes often |
| Late limit | 24 hours live | 67 GB of state | 7 days, when exact live counts matter |
| Country in minute table | Left out | Charts by country use hours | Add it for a few chosen event types |
| Schema | Fixed envelope plus registered attributes | Developers must register events | Free-form events in a test project only |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Kafka does not accept writes | The API cannot promise storage | It returns 503, and the SDK keeps the events and retries |
| Flink is down for 1 hour | Charts are stale, and no data is lost | The backlog is about 42 million events. With 3 times capacity, 2 times the average is spare, so recovery takes about 30 minutes |
| ClickHouse loses a node | One replica serves its part | The new node copies from the replica. If both are lost, a replay rebuilds 8 days |
| A record always crashes the job | The job restarts forever | The job sends the record to a dead-letter queue and raises an alert |
| A client clock is far ahead | The watermark could jump | The clamp keeps event time at or before receive time |
| A name contains a user id | The minute table grows without limit | The registry rejects unknown names, and a cap applies to each product |
| An SDK release stops sending | Totals fall slowly | Alerts compare each app version and platform with last week |
| A heavy warehouse query | Other queries wait | Quotas and scan limits stop it. Dashboards use a separate cluster |

- **Service goals:** I track dashboard P99 under 500 ms, freshness P95 under 30 seconds and collector success of 99.9 percent.
- **Health signals:** I watch consumer lag, checkpoint age, duplicate rate, late rate, dead-letter rate and the share of unknown locations.
- **Accuracy signal:** For each day, I compare the live count with the rebuilt count using the same receive cutoff. I start with an alert at 0.1 percent and tune it on real data.
- **Test event:** A synthetic client sends a known number of events each minute, and a check reads the count back from the dashboard API.
- **Tests:** One test shuffles, repeats and delays a set of events, and expects the same final counts. Another test kills the job between a write and a checkpoint.

**Follow-ups:**

1. **Out of order:** I use corrected event time, a watermark for the label, 24 hours of allowed lateness and a daily rebuild. See deep dive 4.
2. **Duplicates:** The SDK sets the id once. The stream keeps ids for 25 hours, and the batch job checks 8 days. See deep dive 2.
3. **Fast dashboards:** Each chart reads about 30,000 sorted rows of ready counts, and a cache covers closed minutes. See deep dive 7.
4. **Schema and partition key:** The Kafka key is `event_id`. The tables partition by date and sort by the fields that queries filter on. See the data model and deep dive 1.
5. **Exactly-once or at-least-once:** I use at-least-once delivery, one checkpoint for all state and writes of full totals. See deep dive 3.
6. **Size of the minute table:** It has at most 302 million rows and 8.8 GB per week. The raw scan reads 70 GB and takes at least 1.4 seconds on the assumed cluster.
7. **Buckets and product breakdown:** Larger buckets are sums of minutes. A breakdown for one product groups by `event_name` on `event_hour`, because a full week by minute would read every type.
8. **Top K users:** The answer comes from hour counts by user, refreshed every 5 minutes. See deep dive 9.
9. **Warehouse joins:** Events join to dimension rows that were valid at the event time. See deep dive 8.
10. **Late data plan:** Lateness is 24 hours, later events go to a side output, and the 03:00 job rebuilds past days.
11. **Wrong locations for 10 days:** I load the right file, recompute 10 days from raw with a new `enrichment_version` and compare the change by state. Then I switch partitions and rebuild `event_region_day` and the hour counts by country. The minute counts have no location, so they stay. This works because the raw IP address is kept for 30 days.
12. **User deletion:** I delete the identity mapping and rewrite the files that hold the user's rows. See deep dive 10.
13. **Three engineers:** I build collection and raw storage first, and I use managed services. See deep dive 11.
14. **User id in an event name:** The number of rows in the minute table grows with the number of users. The registry check rejects the name at the collector.

**What a strong answer shows at each level:**

The reports have no level tags, so these bands are coaching judgment.

- **Mid-level:** The candidate covers all six requirements in one diagram. The candidate picks a stable event id, uses event time and knows why dashboards need prepared counts.
- **Senior:** The candidate sizes the minute table without being asked and shows the sort order that makes it fast. The candidate explains duplicates from the phone to the sink, defends the partition key and gives a full plan for late events. The warehouse gets a real table layout.
- **Staff:** The candidate starts with what the company can afford and what can wait. The candidate plans for changes in enrichment, deletion requests, ownership of event names and proof that counts are right. The candidate asks about the missing time period in variant 1 because it changes the design.
- **Weak at any level:** The candidate names Kafka and Flink but gives no schema. Another weak sign is a claim of exactly-once delivery with no word about the sink. A third is running out of time before the warehouse.
