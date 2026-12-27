# p070: Design answer

**Short version:** All three sources land in one immutable raw layer. Raw data is organized by arrival time, and curated data is organized by event time. Spark runs both the hourly batch path and a small streaming path, and both import the same metric code. Every write can be repeated safely. Each batch result is checked on an isolated branch and then published in one atomic step.

**Suggested pacing for 45 minutes:** Spend 5 minutes on questions, 4 on scale, 4 on the API and data model, 10 on the diagram, 16 on deep dives and 6 on failures and trade-offs. The report calls the questions fairly basic, so give a clear end-to-end path before any detail.

**Clarify:**

| Question | Default |
|---|---|
| Who uses the output, and for which decisions? | Analysts, dashboards and other services |
| Which metrics truly need fresh data? | About 10 metrics within 2 minutes, and the rest hourly or daily |
| Which numbers must be exact? | The certified daily tables, such as revenue |
| How late can data arrive? | Up to 7 days in normal operation |
| How far back must we recompute? | 400 days |
| Does the data contain personal information? | Yes, so we collect less of it and tokenize user IDs |
| Do sources accept a schema contract? | Internal teams do, and partners do so by agreement |

The freshness question matters most. It decides how much streaming we have to operate.

**Scale:**

These are planning figures from the Assumptions list. The report gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Events, average | 2B / 86,400 s | about 23,000 per second |
| Events, peak | 23,150 x 5 | about 116,000 per second, or 116 MB/s |
| Database changes, peak | 200M / 86,400 s x 10 | about 23,000 per second, or 23 MB/s |
| Raw data per day | 2 TB + 0.2 TB + 0.1 TB | 2.3 TB |
| Stored per day | 2.3 TB / 5 for compressed Parquet | about 460 GB |
| Raw layer, 400 days | 460 GB x 400 | 184 TB |
| Curated layer, 400 days | about the same size | 184 TB |
| Aggregates, 3 years | 5% x 460 GB x 1,095 | about 25 TB |
| Lake total | 184 + 184 + 25 | about 393 TB |
| Lake storage cost | 393,000 GB x $0.023 per GB-month (planning price) | about $9,000 per month |
| Message log, 7 days | 2.2 TB x 7 x 3 replicas | about 46 TB before compression |

**Fleet sizes:** The per-node rates are guesses that a load test must confirm.

- **Partitions:** At 5 MB/s per partition, 116 MB/s of events needs 24 partitions. I create 64 to leave room for growth.
- **Brokers:** Replication turns 139 MB/s into 417 MB/s of writes. At 100 MB/s per broker that needs 5 brokers. I run 9 over three zones, so the loss of a zone still leaves 6.
- **Stream workers:** At 10,000 records per second per core, a peak of 139,000 needs 14 cores. I run 48, for a capacity of 480,000 per second.
- **Catch-up:** A one-hour outage at peak leaves 500 million records. The spare capacity is 341,000 per second, so the job catches up in about 25 minutes.
- **Backfill:** Ninety days of events is 36 TB of Parquet. At 20 MB/s per core, the scan takes 500 core-hours. I plan for three times that because of shuffles, so 500 cores need about 3 hours.

**Live freshness budget:** The trigger wait is at most 30 seconds, processing takes about 20, the serving write takes 5, and the dashboard refreshes every 30. The total is about 85 seconds, which fits inside 2 minutes.

**API:**

```text
POST /v1/events                          (gzip, batched)
  {"events": [{"event_id", "event_type", "schema_version",
               "event_time", "user_id?", "payload"}]}
  202 {"accepted": 98, "quarantined": 2}   sent only after the durable write
  429 or 503 with Retry-After              the client keeps the batch

PUT  /v1/datasets/{name}/contract
  {"owner", "schema", "keys", "freshness_sla", "sensitivity", "retention_days"}
  409 if the schema change is not compatible

POST /v1/backfills
  {"dataset", "from", "to", "code_version", "reason", "dry_run": true}
  202 {"backfill_id", "estimated_cost", "downstream_datasets": [...]}
POST /v1/backfills/{id}/publish            needs passed checks and an owner

GET  /v1/metrics/{name}?from=&to=&group_by=
  200 {"rows": [...], "metric_version": 3,
       "certified_through": "2026-08-10T00:00Z", "as_of": "..."}
```

Partner files arrive in a landing bucket. Each file comes with a manifest that holds its row count and checksum. The loader waits for the manifest, so it never reads a file that is still uploading.

The metric response always carries `certified_through`. A reader can then tell final numbers from live numbers.

**Data model:**

| Layer | Content | Partitioned by | Write rule |
|---|---|---|---|
| Bronze (raw) | The record as received after tokenization, with its source position, arrival time and schema version | Arrival date and source | Append only |
| Silver (curated) | Typed, valid, deduplicated rows | Event date, or key buckets for current-state tables | Merge by key |
| Gold (aggregates) | Metrics and consumer tables | Event date | Replace whole partitions |
| Quarantine | Rejected records with a reason code | Arrival date and source | Append only, short retention |

**Format:** I use compressed Parquet files with Apache Iceberg as the table format. Parquet reads only the needed columns. Iceberg adds atomic commits, schema evolution, snapshots and branches.

**Why the time columns differ:** Bronze uses arrival time, so each run can read exactly what is new. Silver uses event time, because analysts filter on it. The hourly job is the bridge between the two, and it knows which event dates it touched.

**Identity of a record:**

- An event is identified by `event_id`.
- A database change is identified by the table, the primary key and the log position.
- A file is identified by the partner, the logical file name and the checksum. A new checksum under the same name is a correction, and it replaces the rows from the older version.

**Metadata:** The catalog stores the owner, schema versions, sensitivity labels, retention, freshness SLA and lineage of each dataset. A run table stores this record for every job.

```text
run(run_id, dataset, data_interval, code_sha, config_version,
    input_snapshot_ids, output_snapshot_id, rows_in, rows_out,
    duplicates, quarantined, cost, status)
```

These fields let us repeat an old run with the same inputs and the same code.

**Architecture:**

```text
 Databases          Apps and services        Partners
     |                     |                     |
 CDC connector       Ingest gateway        Landing bucket
 (Debezium)          (auth, quota)         (file + manifest)
     |                     |                     |
     +---- contract check, tokenize user IDs ----+----> Quarantine
     |                     |                     |
     v                     v                     |
  +-------------------------------+              |
  |   Message log (Kafka, 7 days) |              |
  +-------------------------------+              |
     |                         |                 |
     | live metrics only       | every 5 min     | per file
     v                         v                 v
 Spark streaming        +-------------------------------+
     |                  | Bronze: append only, by arrival|
     |                  +-------------------------------+
     |                                 | hourly, Airflow
     |     shared transform            v
     |     and metric library --> Spark batch
     |          |                      |
     |<---------+                      v
     |                         Silver: by event time
     |                                 |
     |                                 v
     |                         Gold on a branch
     |                                 | checks pass
     |                                 v
     |                         Gold published
     v                                 |
  Fast serving store <-----------------+-----> Warehouse queries
  (ClickHouse)                         |
     |                                 +-----> Data API, extracts
  Dashboards

 Across all layers: catalog, lineage, quality, access control, cost, alerts
```

**The path of one event:**

1. The gateway checks the credentials and the schema, tokenizes the user ID and writes to the log. It then returns 202.
2. The streaming job reads the event within 30 seconds and updates the live metric.
3. The bronze writer appends the event to the raw table within 5 minutes.
4. The hourly job merges the event into silver. It then rebuilds the gold partitions that changed.
5. Checks run on the branch. A pass publishes the new version and moves `certified_through` when a day closes.

**Component choices:**

| Need | Choice | Reason | When I would change it |
|---|---|---|---|
| Durable buffer | Kafka | Several readers, replay and order within a key | A managed equivalent for a small team |
| Compute | Spark for batch and streaming | One engine and one library | Flink if freshness must be under about 10 seconds |
| Orchestration | Airflow | Dependencies, retries and runs by data interval | Any scheduler with the same features |
| Table format | Iceberg | Atomic publish and branches | Delta Lake if the platform already uses it |
| Dashboard store | ClickHouse | Low latency at 500 queries per second | Query the warehouse directly if load is low |

**Deep dives:**

### 1. One definition on two paths

Most of these systems drift because two teams write the same metric twice. I prevent that in three ways.

- **Shared code:** `clean_event(df)` and `net_revenue(df)` live in one versioned library. The batch job and the streaming job both import them. Only the wrappers for state, windows and output differ.
- **Parity test:** CI sends one fixed input through both paths. The input holds duplicates, late rows and nulls. The results must match once all data is inside the lateness limit.
- **Daily comparison:** A job compares live and certified values for each closed hour. A gap above 0.5% that late data does not explain opens an alert.

The dashboard view uses certified gold up to `certified_through` and live values after it. It never adds the two together. Both sides must have the same `metric_version`, so a new definition switches them at the same moment.

Distinct counts need care, because daily users cannot be added into monthly users. The live path stores mergeable HyperLogLog sketches. The certified path computes the exact count when the metric needs it.

### 2. Reliable delivery

I promise at-least-once delivery and correct results after repeated writes. I do not promise that each message moves exactly once.

- **Gateway:** It answers 202 only after the log confirms the write on at least two replicas. A client that sees a timeout sends the same `event_id` again.
- **Bronze writer:** The table commit records the streaming batch number. A restarted job sees that the batch is already there and skips it.
- **Silver:** The job merges by key, so a repeated input changes nothing.
- **Gold:** The job replaces complete partitions. It never adds to an existing number.
- **Live metrics:** The job writes the full value for a (metric, window, dimensions) key. A replay writes that value again under a higher write version, and queries read the highest version.

Retries use exponential backoff with jitter and a limit. They apply only to temporary errors such as timeouts. A record that cannot be parsed will fail every time, so it goes to quarantine after the first failure.

### 3. Database changes

The first load is a consistent snapshot at a known log position. All later changes follow from that position. Changes are keyed by primary key in the log, so one row stays in order.

```sql
MERGE INTO silver.orders t
USING (
  SELECT order_id, status, amount, is_deleted, epoch, lsn, seq
  FROM (
    SELECT *, row_number() OVER (
      PARTITION BY order_id ORDER BY epoch DESC, lsn DESC, seq DESC) AS rn
    FROM new_changes)
  WHERE rn = 1
) s
ON t.order_id = s.order_id
WHEN MATCHED AND struct(s.epoch, s.lsn, s.seq) > struct(t.epoch, t.lsn, t.seq)
  THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
```

- The inner query keeps one change per key, because a merge fails when two source rows match one target row.
- The position check ignores old changes during a replay.
- A delete sets `is_deleted` and keeps the row and its position. In the sample data, the delete at 130 stays, and the replayed update at 120 loses. Consumers read a view that hides deleted rows.
- `epoch` increases when the source fails over to a server with a different log. The numbers `lsn` and `seq` are comparable only inside one epoch.

A separate history table keeps each version with its valid time range. Facts can then join to the customer record that was true at the event time.

Replay from bronze also needs a starting snapshot. I take a new full snapshot every quarter, so a rebuild never depends on changes older than the 400-day retention.

### 4. Duplicates and late data

**Duplicates:** A retry has the same `event_id` and the same `event_time`, so both copies belong to the same silver partition. The merge therefore checks only the touched dates. The live job remembers IDs for 2 hours. At peak that is 116,000 x 7,200, or about 835 million IDs. At 40 bytes each this is about 33 GB, or 0.7 GB per core, so it stays in a disk-backed state store.

**Late data:** The live job has a watermark of 2 hours, which is its limit for waiting. The hourly batch job reads new bronze rows and lists the event dates in them. It merges those dates and rebuilds only the affected gold partitions.

**The sample data:** The live value becomes 150, because the second e2 is dropped and e3 is in quarantine. The event e4 arrives at 14:05, after the live watermark has passed. The next hourly run merges it and rebuilds the partition, so the final value is 180.

Data between 2 hours and 7 days late is corrected automatically. A closed certified day that changes gets a new version and a note to its consumers. Data older than 7 days is stored and counted, and the owner decides on a backfill.

Device clocks can be wrong. An event time more than 5 minutes in the future is flagged and replaced with the arrival time. The original value is kept. Two copies of a flagged event can fall on different days, so the merge for flagged rows also checks the neighboring days.

### 5. Schema changes and broken records

| Change | Action |
|---|---|
| New optional field | Accept it and add a nullable column |
| Wider type, such as int to long | Upgrade all readers first, and then accept it as a reviewed exception |
| Removed optional field | Accept it, and keep the old column as null |
| Rename, narrower type or new meaning | Reject it. The owner publishes a new field or a new version, and both run during a migration |

The registry checks full compatibility against all earlier versions. Old app versions keep sending for months, and a replay reads old data, so both directions matter. Full mode in a registry rejects int to long for Avro, because a reader with the old schema cannot read a long. That is why the wider type needs the reviewed step. The same check runs in the source team's CI, which stops most problems before release.

A new database column has no sensitivity label. The connector holds it back until the owner labels it, so personal data cannot enter by accident.

Broken records go to quarantine with a reason, a source position and the schema version. A fixed parser can process them again. If more than 1% of a source is broken, the job stops publishing that source, because the fault is then in the source or the parser. A partner file is accepted or rejected as a whole at the same 1% limit.

### 6. Backfills

1. Fix the code and give it a new version.
2. Run a dry run that lists the partitions, the cost and the downstream datasets.
3. Record the current input snapshot S. Read bronze up to S and write to an isolated branch.
4. Use a separate compute pool with a limit, so the hourly jobs keep their capacity.
5. Run the quality checks. Compare old and new values by day, and ask the metric owner to approve the difference.
6. Pause the hourly job for this table, process the changes that arrived after S, and run the checks again.
7. Publish the rebuilt partitions in one atomic step, restart the hourly job, and then rebuild the downstream tables in dependency order.
8. Keep the old snapshot for 7 days, so a rollback is a pointer change.

Step 7 has a trap. Iceberg can fast-forward the main table to a branch only if main has no new commits since the branch was cut. During a long backfill the hourly job has added some. I therefore replace the affected partitions on main with one overwrite commit, or I build a new table and switch the view to it.

An Iceberg commit is atomic for one table. When several tables must change together, consumers read views that point to a release number. The release number changes once, after all tables are ready.

A streaming job with new state cannot always use its old checkpoint. I start the new version next to the old one from an earlier log offset. It writes under the new `metric_version`, and the dashboard switches after it has caught up.

### 7. Partitioning, small files and skew

**Small files:** The bronze writer commits every 5 minutes, or 288 times per day. With 48 tasks that is about 13,800 event files per day, at about 29 MB each. If each task also wrote 50 event types into separate partitions, there would be 691,000 files of about 0.6 MB. I therefore partition bronze by date and source only, and I sort by event type inside the files. A compaction job rewrites closed hours into files of 512 MB, which leaves about 800 files per day.

**Partition choice:** I never partition by a column with many values, such as the user ID. A bucket on the key handles that case.

**Skew:** Suppose one customer has 20% of the events, or 400 million rows in a day. With 2,000 shuffle partitions the average is 1 million rows, so the task for that customer has 400 times the normal work.

- Sums and counts are safe, because Spark combines rows on the map side before the shuffle.
- A small dimension table is broadcast, so the join needs no shuffle.
- For large joins, adaptive query execution splits the skewed partitions.
- If that is not enough, I add a salt of 0 to 63 to the hot keys only. The hot customer becomes 64 groups of 6.25 million rows. The matching rows on the other side are copied 64 times.
- A very large customer can have its own job.

### 8. Quality, lineage and access

| Check | Example | Action on failure |
|---|---|---|
| Schema and types | The amount is a decimal | Quarantine the row |
| Nulls and ranges | The amount is present and inside the agreed limits | Quarantine the row |
| Uniqueness | One row per `event_id` | Block the publish |
| References | Every order has a customer | Warn, and block above 0.1% |
| Volume | Rows are within the normal range for that weekday | Block critical tables, warn for others |
| Reconciliation | The revenue equals the source total at the same log position | Block the publish |

One accounting rule covers every silver run. The rows read from bronze equal the rows merged, plus the duplicates, plus the stale changes, plus the quarantined rows. Any other result means that data was lost silently.

A blocked publish leaves yesterday's correct version in place and marks it as late. Readers see old data with a warning, and they never see bad data.

**Lineage:** Each job reports its input and output snapshots and its columns. This answers two questions during an incident. We can find which source caused a bad number, and we can list every dashboard that shows it.

**Access:** Roles follow least privilege. Few people and jobs can read bronze and quarantine. Sensitive columns are masked by policy, data is encrypted in transit and at rest, and every read of sensitive data is logged.

**Deletion:** User IDs are keyed tokens from the first write. A weekly job finds the token of each deletion request, rewrites the affected files in every layer and expires the old snapshots. This is the only change allowed in bronze, and it is audited. Every backfill also applies the deletion list, so it cannot bring a user back. A record that cannot be parsed cannot be tokenized, so quarantine is encrypted and expires after 14 days.

### 9. Cost control

- Every job and table has an owner tag, a budget and a monthly report.
- Ad hoc queries have a scan limit and must filter on the partition column of large tables.
- Batch jobs and backfills use interruptible machines, because their writes are safe to repeat.
- A table that nobody has read for 90 days is reported to its owner for removal.
- A new streaming metric needs a written reason why hourly data is too slow.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Keep raw, curated and aggregate copies | Replay, audit and safe backfills | About twice the storage of the raw layer alone |
| Stream only a few metrics | Little to operate at night | Most tables are up to 90 minutes old |
| Spark for both paths | One definition and one skill set | Freshness is in tens of seconds, and Flink would be faster |
| At-least-once delivery with repeatable writes | Simple recovery | Every sink needs a key and a version |
| Block on failed checks | Users do not see bad numbers | Data is sometimes late |
| Merge files at write time for silver | Fast reads | Updates rewrite files, so tables with many updates need merge-on-read |
| A separate dashboard store | Low latency for many users | One more copy to load and compare |

If every consumer accepted daily data, I would remove the streaming job and the live view. Kafka could stay for collecting events. The rest of the design would not change.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Kafka loses a zone | Six brokers remain, and writes continue | Replace the brokers and watch replication |
| The CDC connector stops | The source database keeps its log for us, and its disk can fill | Page early on retained log size. Drop the slot at a limit and take a new snapshot |
| The streaming job crashes | It restarts from its checkpoint and repeats some writes | Repeated writes are safe |
| The hourly job fails | Gold keeps the last good version | Retry temporary errors, then page the owner |
| A job runs twice | The second commit conflicts or writes the same result | The run table shows both runs |
| A partner file is missing | The daily table misses its SLA for that partner | Alert at the expected time and publish the rest with a flag |
| An app release drops events | All jobs succeed, but the numbers are wrong | The volume check by app version finds it |
| A bad definition is published | Dashboards show a wrong metric | Move back to the old snapshot, then backfill |
| The dashboard store fails | Live charts stop | Serve certified data from the warehouse and rebuild the store from gold |

**Signals and alerts:** The thresholds are starting points, and I would tune them with real data.

| Signal | Alert |
|---|---|
| Freshness, as now minus the newest complete event time | Page when a live metric is over 5 minutes old |
| Consumer lag in seconds | Page above 10 minutes, long before the 7-day log limit |
| Progress of the critical path to 06:00 UTC | Warn at 04:30 when the predicted finish is after 06:00 |
| Job failures and run time | Warn when the time is twice the median of the last 14 days |
| Rows in, rows out and the accounting rule | Page when the counts do not balance |
| Volume by source and app version | Alert outside the usual range for that weekday and hour |
| Quarantine rate | Warn at 0.1%, and block at 1% |
| Live value against certified value | Alert above 0.5% |
| Cost per dataset | Warn at 80% of the budget |

A job can succeed while its output is wrong or empty. Freshness, volume and reconciliation are therefore more important than the job status. Pages go to the dataset owner, and each page links to a runbook and to the lineage view.

**Follow-ups:**

1. **Exactly-once:** Delivery is at least once. The final state has each record once, because merges use keys and gold replaces partitions. The live value is approximate until the batch path certifies it.
2. **A wrong metric for 90 days:** I follow the backfill steps in section 6. The old version stays visible until the new one passes its checks. By the estimate above, the run takes about 3 hours on 500 cores.
3. **Live and daily numbers differ:** I check the metric version first, then the time zone and the hour boundary, then late events, then duplicates. The run table and the lineage show both input ranges, so I can compare the two sets of `event_id` for one bad hour.
4. **A renamed column:** The contract check in the source team's CI should stop it. If it does not, the connector sees one removed column and one new column without a label. The new column is held back, the required field is missing, and the publish is blocked. The last good version stays in place.
5. **One customer with 20% of the events:** Large joins and distinct counts suffer. Section 7 gives the fixes in order, from broadcast to salting.
6. **Deletion and an immutable raw layer:** Pipelines may not change raw data, but the audited deletion job may. It also covers old snapshots, and the message log expires after 7 days.
7. **The bill doubled:** I group the cost by owner tag and compare it with last month. The usual causes are full scans without a partition filter, repeated backfills, missing compaction, and snapshots that never expire.
8. **Only daily freshness:** I drop the streaming job, the live view and possibly the dashboard store. I keep bronze, the checks and the atomic publish.
9. **Consistency across tables:** Every table records the source log position it has reached. The job publishes all tables of one database at the lowest common position. A new order then never appears without its customer.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate draws a working path from sources to dashboards. The answer separates raw data from cleaned data, chooses Parquet and date partitions, and handles duplicates with a key. It names retries and basic alerts.
- **Senior:** The candidate asks about freshness and keeps streaming small. The answer explains repeatable writes at every sink, arrival time against event time, late data, and a backfill that does not disturb live jobs. It gives numbers for files, partitions and catch-up time.
- **Staff:** The candidate treats definitions, contracts and ownership as part of the design. The answer covers deletion requests, consistency across tables, silent data loss and cost by owner. It also says which parts to leave out and in which order to build the rest.

**Build order:** I would ship one database, one event type and one certified metric first, with checks and replay from the first day. Files and more sources come next. Streaming comes last, when a real consumer needs it.
