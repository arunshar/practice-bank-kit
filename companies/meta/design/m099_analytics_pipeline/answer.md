# m099 answer: Data pipeline from ingestion to consumption

**Short version:** Put every event into one durable log. Copy it unchanged into a raw layer, clean and deduplicate it into event tables, and build small summary tables for dashboards. Use a stream only where someone acts within minutes. Make every write safe to repeat, and publish a table only after its checks pass.

**Plan for the round:** This part probably gets about 15 minutes. Spend 2 minutes on scope, 1 on arithmetic, 4 on the diagram, 4 on correctness, 3 on tuning and 1 on monitoring. Leave space for the tuning question, because the candidate's account names it.

The source gives no numbers. Every number below is an assumption or is computed from one.

**Five-minute spoken answer:**

> I start with the consumers. Live operations need numbers within 2 minutes, analysts need tables within 30 minutes, and finance needs correct daily revenue. Clients send events to a collector, which writes them to a replicated log. Purchases come from the payments database through change data capture, because that database is the truth for money.
>
> One job copies the log into a raw layer that nobody edits. A second job runs every 15 minutes. It checks the schema, removes duplicates by event id, and merges rows into clean tables partitioned by event date. Daily jobs then build facts, dimensions and summary tables. Dashboards read the summaries, and analysts read the facts.
>
> A small streaming job feeds the live charts, and those numbers are marked as provisional. Late events update the correct past day for 48 hours. A retry writes the same result, because merges use stable keys and commits are atomic.
>
> For speed, I partition by date, cluster by game, store data in columns, compact small files, and send repeated queries to summaries. I monitor freshness, completeness, a daily match against payments, and cost per table.

**Clarify:**

I would ask these questions and then state a default for each.

1. Who uses the data, and what decision do they make? I assume live operations, analysts, finance and a few services.
2. How old may the data be for each user? I assume 2 minutes, 30 minutes, and 06:00 UTC for the previous day.
3. Which numbers must be exact? I assume revenue must be exact, and activity counts may move by up to 0.5% while a day is open.
4. How late can data arrive? I assume most events arrive within minutes, and phones that were offline can report a day or two later.
5. Which data is personal, and how fast must a deletion request finish? I assume user ids are personal, and the privacy team sets the deadline.
6. What is out of scope? I leave out model training, experiment analysis and the dashboard product itself.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Events per day | 100M users x 100 events | 10B |
| Average rate | 10B / 86,400 s | about 116K per second |
| Peak rate | 116K x 3 | about 347K per second |
| Peak input | 347K x 500 B | about 174 MB/s |
| Uncompressed volume | 10B x 500 B | 5 TB per day |
| Log storage | 5 TB x 3 days x 3 copies | 45 TB |
| Raw layer at 3:1 compression | 5 TB / 3 x 90 days | about 150 TB |
| Clean layer at 5:1 in columns | 1 TB per day x 400 days | 400 TB |
| Queries per day | 5,000 users x 40 | 200K |

**Log partitions:** I plan for 5 MB/s per partition. The peak needs 174 / 5 = 35 partitions, and double headroom needs 70. I would start with 128, which also leaves room for more parallel readers.

**Small files:** Suppose 128 writers each commit a file every 5 minutes. They create 128 x 288 = 36,864 files per day. The raw layer takes 5 TB / 3 = 1.67 TB per day, so each file holds about 45 MB. Compaction to 512 MB leaves about 3,300 files.

**Why summaries matter:** One day of clean data is 1 TB. A query that reads 10% of the column bytes for one day scans 100 GB. If all 200K daily queries did that, they would scan 20 PB per day.

A daily summary has at most 200 games x 200 countries x 3 platforms x 10 app versions = 1.2M rows. At 100 bytes each, that is 120 MB per day. The same queries would then scan at most 24 TB, which is about 830 times less.

**API:**

Clients send events in batches.

```text
POST /v1/events:batch
{
  "schema_version": 7,
  "sent_at": "2026-09-02T09:00:00Z",
  "events": [
    {"event_id": "E2", "event_type": "level_complete", "event_time": "2026-09-01T23:50:00Z",
     "session_id": "s9", "session_seq": 41, "game_id": 12, "payload": {...}}
  ]
}

200 {"accepted": ["E2"], "rejected": []}
429 with a Retry-After header when the collector is overloaded
```

- The client creates `event_id` once and keeps it on every retry.
- The collector takes the user from the login token, and it adds the receive time itself.
- The collector returns 200 only after the log has stored the batch on enough replicas.
- `session_seq` rises by one per event, so a gap shows that the client lost data.

Two internal calls complete the interface.

```text
GET  /v1/metrics/net_revenue?game_id=12&from=2026-09-01&to=2026-09-07&group_by=country
     -> rows, data_as_of, status (provisional | final), metric_version

POST /v1/backfills
     {"table": "fact_event", "from": "2026-08-01", "to": "2026-08-03",
      "code_version": "a1b2c3", "reason": "parser fix"}
```

The metrics call returns `data_as_of` and `status`, so a reader can always tell whether a number can still change.

**Data model:**

| Layer | Table | Grain (what one row means) | Partition and layout |
|---|---|---|---|
| Raw | `raw_event` | one received message, with duplicates | ingest date and hour |
| Raw | `raw_payment_change` | one change from the payments database | ingest date |
| Clean | `fact_event` | one unique `event_id` | event date, clustered by `game_id` and `event_type` |
| Clean | `fact_payment` | one purchase or one refund entry | transaction date, clustered by `game_id` |
| Clean | `dim_user` | one version of one user, with valid-from and valid-to times | bucketed by `user_key` |
| Clean | `dim_game` | one game | small, no partition |
| Analytics | `user_game_day` | one user, game, platform and date | event date, bucketed by `user_key` |
| Analytics | `agg_game_daily` | one date, game, country, platform and app version | event date |
| Control | `partition_status` | one table and partition | state, row count, checks, code version |

Key choices:

- **Raw data uses ingest time:** The writer only appends, so a replay by arrival window is simple. The clean layer uses event time, because people ask what happened on a given day.
- **Payments are separate from events:** A client event can be lost or faked. `fact_payment` comes from the payments database, and the client event is used only for behavior.
- **Refunds are new rows:** A refund has a negative amount and points to the original purchase. History is never edited.
- **Money keeps its currency:** I store integer minor units and a currency code. A table of daily exchange rates gives the converted value.
- **Dimensions keep history:** A user who moves from Brazil to Spain keeps Brazil on old rows, because the join uses the version valid at event time.
- **Distinct counts cannot be added:** One person can use two platforms, so summing daily active users across platforms counts that person twice. I count from `user_game_day` for each grouping that a dashboard needs. For free slicing, I store approximate distinct-count sketches in a coarser table and label the result as approximate.

**Architecture:**

```text
 game clients --> collector ----+
 server logs  --> log agent ----+--> durable log ----+--> stream job --> live store --> live charts
 payments DB  --> change capture+   (3-day replay)   |    (1-min windows)              (provisional)
 partner files -> file loader --------------+        |
                                            v        v
                                         RAW LAYER (unchanged, 90 days)
                                              |
                              every 15 min    v
                        parse -> validate -> dedupe -> merge ----> quarantine (with reason)
                                              |
                                              v
                                         CLEAN LAYER (facts and dimensions)
                                              |
                              hourly / daily  v
                        build to staging -> run checks -> publish atomically
                                              |
                                              v
                                       ANALYTICS LAYER (summaries)
                                  |           |              |
                             dashboards   analyst SQL   metrics API / export to services

 beside every step: orchestrator, schema registry, catalog and lineage, access control, monitoring
```

Common tools for these roles are Kafka for the log, Debezium for change capture, and Flink for the stream job. Spark can run the batch jobs, Iceberg can hold the tables on object storage, and Airflow can schedule them. The live store can be ClickHouse or Druid. I would accept the company's own tools for each role.

**Batch or stream:** I choose by the action that depends on the number.

| Consumer | Needed freshness | Path | Reason |
|---|---|---|---|
| Live operations | 2 minutes | stream | A broken store button costs money every minute. |
| Analysts | 30 minutes | 15-minute micro-batch | It is cheaper to run and easier to replay. |
| Finance | next morning | daily batch | Correctness matters more than speed. |
| Partner files | daily | batch | The data arrives once a day anyway. |

Both paths read the same log and use the same metric definitions. A daily job compares them, and the batch result is the one that counts.

**Path of one event:** The client sends E2, and the collector stores it in the log. The stream job adds it to the live chart if its window is still open. The raw writer appends the message. The next 15-minute run validates E2 and merges it into its own event date. That date is marked as changed, and its summary is rebuilt.

**Deep dives:**

**1. Duplicates and retries:**

I do not claim exactly-once delivery. Delivery is at least once, and the writes are idempotent, which means that repeating them changes nothing.

- **Client to log:** Retries keep the same `event_id`, so the log and the raw layer may hold repeats.
- **Log to raw:** The writer saves its log offsets in the same atomic commit as the files. After a crash, it continues from the last committed offset.
- **Raw to clean:** A merge on `event_id` inserts only new events.

```sql
-- new_raw holds the raw rows added since the last committed run.
MERGE INTO fact_event t
USING (
  SELECT * FROM (
    SELECT r.*, ROW_NUMBER() OVER (
             PARTITION BY event_date, event_id
             ORDER BY received_at, log_partition, log_offset) AS rn
    FROM new_raw r
    WHERE is_valid      -- events past the 48-hour limit go to the late table instead
  ) x
  WHERE rn = 1
) s
ON  t.event_date = s.event_date
AND t.event_id   = s.event_id
WHEN NOT MATCHED THEN INSERT
  (event_id, event_date, event_time, user_key, game_id, event_type,
   country, platform, app_version)
VALUES
  (s.event_id, s.event_date, s.event_time, s.user_key, s.game_id, s.event_type,
   s.country, s.platform, s.app_version);
```

The `event_date` condition limits the merge to a few partitions. It is safe only if a retry always has the same event date. A server that corrects the clock from each send time can break this rule, because two sends may give two different dates near midnight. I therefore make the client fix its clock offset once, before the first upload, and store that offset with the event.

The stream job cannot remember every id. Two days of ids at 50 bytes each would need 10B x 2 x 50 B = 1 TB of state. It keeps 10 minutes of ids, which is 347K x 600 x 50 B = about 10 GB at peak. The rare later repeat is removed by the batch path.

**2. Late data:**

- **Stream:** A watermark is the job's estimate of how far event time is complete. The live chart closes a one-minute window about one minute after it ends. Later events skip the live number and still reach the clean layer.
- **Batch:** Each merge records which event dates changed, and the orchestrator rebuilds only those dates.
- **Closing a day:** A day is provisional for 48 hours and then becomes final. An older event goes to a late table, which triggers an alert if it passes a set size. An engineer then decides on a backfill.
- **Finance:** A refund that arrives next week is a new row dated next week, so a closed day does not change.

A longer open period catches more events, but it means that people see numbers move for longer. I would measure the arrival delay and choose the period from that curve.

**3. Schema changes:**

Each event type has a versioned contract and an owner in a schema registry. A change that breaks readers fails in the producer's build, before release.

- Adding an optional field is safe.
- A rename takes three steps. The producer writes both fields, the readers move, and then the old field is removed.
- A change of meaning, such as dollars to cents, gets a new field name. No type check can catch that change.
- Old phone apps stay in use for months, so the parser must support every version that still sends data.
- An unknown field stays in the raw message, so I can recover it later.

**4. Bad data and failed retries:**

| Failure | Action |
|---|---|
| Timeout or lost worker | Retry with growing, randomized waits and a maximum count. |
| One bad record | Send it to quarantine with the reason and its log offset, and continue. |
| Many bad records, for example over 1% | Stop publishing and page the owner, because the producer or the parser is probably broken. |
| Job fails after all retries | Keep the last good version visible, show its age, and page the on-call engineer. |

Every table follows three steps: write to staging, check, then publish in one atomic commit. Readers never see a half-written table. The checks cover these points:

- Keys are unique and required fields are present.
- Volume is close to the same weekday in recent weeks.
- Every `game_id` exists in `dim_game`.
- Value distributions have not moved sharply.
- Net revenue equals the payments database for each currency and day.

A check on key uniqueness or revenue blocks publishing. A volume or distribution check first warns, because a holiday can cause a real change.

**5. Transformation and serving:**

The summary job rebuilds each changed date in full. A rebuild is simpler than adding differences, and a second run gives the same answer.

```sql
-- Runs once per changed date and replaces that whole partition.
INSERT OVERWRITE agg_game_daily PARTITION (event_date = :d)
SELECT game_id, country, platform, app_version,
       COUNT(*)                                         AS events,
       COUNT(DISTINCT user_key)                         AS active_users,
       SUM(CASE WHEN event_type = 'store_open' THEN 1 ELSE 0 END) AS store_opens
FROM fact_event
WHERE event_date = :d
GROUP BY game_id, country, platform, app_version;
```

Here `country`, `platform` and `app_version` are stored on `fact_event` as they were at event time. `active_users` is right for one row only, so a total across rows must come from `user_game_day`.

- **Dashboards** read summaries through a result cache whose key includes the table version. A new publish makes the old entry unused.
- **Analysts** query facts in a separate compute pool, with a scan limit per query. A heavy query then cannot slow the dashboards.
- **Services** read an exported copy in a key-value store. They should not query the warehouse on a user request.
- **Metric definitions** live in one reviewed place, so two teams cannot compute net revenue in two ways.

**6. Query and table optimization:**

This is the reported follow-up. I start with the query plan and the list of the most expensive queries. I then fix the causes in order: read less data, move less data, and repeat less work.

*Read less data:*

1. **Partition by event date:** Most queries filter on date. I avoid partitions by user, because millions of tiny partitions slow down planning.
2. **Cluster by the next filters:** Clustering by `game_id` and `event_type` keeps similar rows together. The engine can then skip files by their minimum and maximum values.
3. **Select only needed columns:** A columnar file lets the engine skip the other columns, and frequent payload fields become real columns.
4. **Compact files:** I aim for 256 MB to 1 GB per file, because each file adds open and planning cost.

*Move less data:*

5. **Aggregate before joining:** This shrinks the shuffle, which is the step that moves rows between machines. It also stops a one-to-many join from repeating revenue rows.
6. **Broadcast small tables:** `dim_game` has 200 rows, so every worker can hold a copy.
7. **Bucket large tables on the join key:** If `user_game_day` and `dim_user` share buckets on `user_key`, the engine can avoid a full shuffle.
8. **Fix skew:** Suppose one game has 40% of 10B events, and 2,000 tasks split the rows by `game_id`. One task gets 4B rows while the average is 5M, which is 800 times more. I use partial aggregation first. If a join is still skewed, I split the hot key with a random suffix and copy the matching rows of the other side.

*Repeat less work:*

9. **Build summaries for repeated questions:** I choose them from the query log, and I remove summaries that nobody reads.
10. **Transform incrementally:** Each run touches only the changed dates.

A worked example follows. The first query is slow, and it can also be wrong.

```sql
-- Before
SELECT g.genre, SUM(p.amount_minor)
FROM fact_event e
JOIN fact_payment p ON p.user_key = e.user_key
JOIN dim_game g     ON g.game_id = p.game_id
WHERE DATE(e.event_time) = DATE '2026-09-01'
GROUP BY g.genre;
```

- The date filter wraps `event_time` in a function, so many engines cannot skip partitions on `event_date`.
- A user with 100 events repeats each payment 100 times, so revenue is far too high.
- `fact_payment` has no date filter, so the query reads its full history.
- The sum mixes currencies.

```sql
-- After: revenue on 1 Sep per genre, for each currency
WITH pay AS (
  SELECT game_id, currency, SUM(amount_minor) AS net_minor
  FROM fact_payment
  WHERE transaction_date = DATE '2026-09-01'
  GROUP BY game_id, currency
)
SELECT g.genre, pay.currency, SUM(pay.net_minor) AS net_minor
FROM pay
JOIN dim_game g ON g.game_id = pay.game_id
GROUP BY g.genre, pay.currency;
```

I would compare the bytes scanned, the shuffle size, the slowest task and the run time before and after. I would also confirm that the new result is correct against the payments database.

**7. Backfills:** A backfill reads the raw layer with a fixed code version and writes to staging. I compare it with the live table, explain the differences, and then swap the partitions. It runs in its own compute pool so that daily jobs still finish on time. Raw data lasts 90 days, so an older rebuild must start from the clean layer.

**8. Privacy:** Event tables hold a random `user_key`, and a separate restricted table maps it to the account. A deletion request removes the mapping and starts a job that deletes the user's rows from the clean and analytics layers. Raw data is not edited in daily work, but deletion is an allowed exception. If the deadline is shorter than the 90-day retention, a job must also rewrite the raw files.

**Trade-offs:**

| Choice | What I gain | What I give up | When I would change it |
|---|---|---|---|
| Micro-batch for analysts | lower cost and simple replay | up to 30 minutes of delay | Analysts act within minutes. |
| Stream and batch paths together | fast live charts and correct history | two jobs that can disagree | One stream engine can also do replays well enough. |
| Clean table by event date | correct past days | past partitions are rewritten | Consumers care only about arrival time. |
| Rebuild a whole changed date | simple and repeatable | extra compute | A daily rebuild becomes too slow. |
| Block publishing on key checks | wrong revenue is not shown | data can be late | A consumer prefers fresh data with a warning. |
| Summary tables | cheap and fast dashboards | fixed dimensions and more jobs | Queries become too varied to predict. |

**The simplest version:** At 1% of this traffic, I would drop the stream path. Hourly batch loads into one warehouse with scheduled SQL would meet the needs. I would add the log and the stream when a consumer needs data within minutes.

**Failure modes and monitoring:**

| Signal | Target or alert | What it catches |
|---|---|---|
| Freshness, as now minus the newest complete event time | 2 min live, 30 min clean, 06:00 UTC daily | late or stuck jobs |
| Completeness, as unique ids in clean plus quarantine over unique ids accepted | at least 99.9% per closed hour | loss inside the pipeline |
| Gaps in `session_seq` | alert on a rise per app version | loss on the client |
| Revenue difference from payments | zero for each closed day and currency | wrong joins, repeats or missed changes |
| Quarantine rate | alert above 0.1%, stop above 1% | bad releases and schema breaks |
| Log delay against its 3-day retention | page at 6 hours | data that could expire unread |
| Compute and bytes scanned per table and team | weekly review and a budget alert | waste and runaway queries |
| Dashboard query time | p95 under 3 seconds | bad layout or missing summaries |

A green job does not prove good data. A job can succeed on empty input, so I alert on the data as well as on the job.

| Failure | Effect | Response |
|---|---|---|
| The collector is down | Clients keep events on the phone and retry. | Use several zones, cap the client queue, and drop low-value events first. |
| The stream job is down | Live charts stop. | Show the data age, restart from the last checkpoint, and rely on the clean tables. |
| Change capture falls behind | Revenue is incomplete. | Hold the finance publish, and take a new snapshot if the change log has expired. |
| A bad parser is released | Clean rows are wrong. | Roll back the code and backfill the affected dates from raw. |
| Two runs process the same date | They compete to write. | Atomic commits let one succeed, and the other reads the new state and retries. |

Each table has an owner, a runbook and lineage, which is the record of its inputs and readers. Lineage shows who to warn when a table is wrong.

**Follow-ups:**

**Reported question. How would you optimize the queries and tables?** Use deep dive 6. Say the order aloud: read less, move less, repeat less. Then give one example with numbers, such as 20 PB against 24 TB per day.

The next questions are practice questions written for this bank.

1. **A dashboard shows a 20% drop in revenue. Is it real?** I first check freshness, completeness and the match with payments. I then split the drop by platform, country, app version and payment method. If payments agree and one version explains the drop, I treat it as a product problem.
2. **Why keep raw data at all?** A parser bug would otherwise destroy information. Raw data lets me fix the code and rebuild up to 90 days.
3. **How do you move the pipeline to a new system?** I run both systems on the same input and compare counts and metrics per day. I move one group of readers at a time and keep a way back.
4. **Traffic grows ten times. What breaks first?** The log needs more partitions, since the peak becomes 1.74 GB/s. Compaction and merges then grow, so I merge by the hour. Summaries barely grow, because they depend on the number of games and countries.
5. **How do you cut the cost by half?** I rank tables by cost and by readers. I delete unused tables, shorten retention, slow down jobs that nobody reads quickly, and then tune the top queries.
6. **When is approximate counting acceptable?** It suits exploration and large slices of activity. It does not suit revenue or a number that decides a payment.

**What a strong answer shows at each level:**

- **IC4:** The candidate names all the layers, chooses sensible partitions, removes duplicates by a stable key, and explains why a rerun is safe.
- **IC5:** The candidate starts from the consumers and sets a freshness target for each. The answer handles late data, schema changes, skew and backfills, and it uses arithmetic to justify summaries.
- **IC6:** The candidate also defines ownership, data contracts across teams and shared metric definitions. The answer covers migration, cost control and the decision about which parts not to build.

The reported target for this interview was IC6, and the rejection was about project impact and mentorship. Prepare the leadership round with the same care as this design. These level descriptions are coaching guidance and were not reported.
