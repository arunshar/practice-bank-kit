# x036: Design answer

**Short version:** Events land in a raw table by arrival time. Spark merges them by `event_id` into a fact table that is partitioned by `event_date` and sorted by `movie_id`. A small table with one row per user, movie, day, country and device feeds all metrics. Each run writes to a hidden branch, checks the result and only then publishes it. Late events cause a rebuild of the affected dates. Most of the skew disappears because the heavy aggregation is keyed by user and movie together.

**Suggested pacing for 12 minutes:** Spend 1 minute on the stack and the questions, 1 on scale, and about 2 on each of the four areas. Keep 2 minutes for interruptions. The reported round was fast, so give the decision first, then the reason, and then stop.

**Four answers of 20 seconds each:**

- **Quality:** "I block when a number is certainly wrong, such as duplicate keys or rows that vanish. I alert when a number is only surprising, such as a jump in volume."
- **Partitions:** "I partition by event date, because every query and every rebuild uses dates. I sort by movie inside a day, because 20,000 movies would give tiny partitions."
- **Late data:** "I read by arrival time and write by event time. I merge on the event ID, and I rebuild the dates that the new rows touch, up to 7 days back."
- **Skew:** "First I find the stage that is skewed. Sums and counts combine early and are safe. I broadcast the movie table, aggregate by user and movie first, and salt only what remains."

**Clarify:**

| Question | Default |
|---|---|
| Who reads the metrics, and for which decisions? | The launch team during the first week, and analysts later |
| How fresh must the numbers be? | Hourly, 30 minutes after the hour, with the full numbers for the previous day at 06:00 UTC |
| Is late data worse than wrong data? | Wrong data is worse, so failed checks keep the last good version |
| How late can events arrive? | 7 days automatically, because of offline viewing |
| Does an event ever change? | No, so a merge only inserts |
| Which upstream total can I compare with? | The count of events accepted by the ingest gateway |
| Which stack does the team run? | Spark, Iceberg and Airflow, with Kafka for ingest |

**Scale:**

Only the 100 million rows come from the interview. The other inputs are in the Assumptions list.

| Quantity | Arithmetic | Result |
|---|---|---|
| Normal rate | 100M / 86,400 s | about 1,160 events per second |
| Launch day average | 300M / 86,400 s | about 3,470 per second |
| Launch day peak, at 5 times the average | 3,470 x 5 | about 17,400 per second, or 8.7 MB/s |
| Fact table, normal day | 100M x 100 B | 10 GB |
| Fact table, launch day | 300M x 100 B | 30 GB |
| Files per normal day at 256 MB | 10 GB / 256 MB | about 40 |
| Fact table, 400 days | 400 x 10 GB | about 4 TB |
| User-movie-day rows, at 20 events per row | 100M / 20 | 5M rows, or 250 MB at 50 B each |
| Hot movie on launch day | 40% x 300M | 120M rows |

**What the numbers say:** The table is not large for Spark. The hard parts are correctness, late data and one hot key. A design with many clusters would be too much here.

**Compute check:** I assume 20 MB/s per core for reading and a factor of 3 for shuffles. An hourly run rebuilds today and yesterday, which is at most 60 GB around a launch. That needs 60,000 / 20 x 3 = 9,000 core-seconds, or about 4 minutes on 40 cores. The merge and the duplicate check also read the `event_id` column of the touched dates, as deep dive 3 explains. That adds about 3 minutes, so the run still fits in the 30-minute target. A load test must confirm these rates.

**API:**

A pipeline has three interfaces, namely the input contract, the job command and the read view.

```text
Input contract, checked in the producer's CI and at ingest
  watch_event v3: event_id*, user_id*, movie_id*, session_id*, event_type*,
                  event_time*, watch_seconds*, country*, device*, app_version
  (* = required. New optional fields are allowed. Renames need a new version.)

Job command, the same for hourly runs, retries and backfills
  launch_job --mode hourly|nightly|backfill
             --from-snapshot S1 --to-snapshot S2      (hourly input range)
             --dates 2026-03-01..2026-03-05           (nightly and backfill)
             --code-version <git sha> [--dry-run]

Read view for dashboards
  launch_metrics_v: metric_date, movie_id, country, device, play_starts,
                    viewers, watch_seconds, is_final, metric_version, updated_at
```

`is_final` becomes true when the 7-day correction window of that date has closed. Dashboards show it, so nobody compares a final number with an open one by accident.

**Data model:**

| Table | Grain | Partition | Sort order | Write rule |
|---|---|---|---|---|
| `raw_watch_event` | One received record | `ingest_date`, `ingest_hour` | none | Append |
| `fact_watch_event` | One `event_id` | `event_date` | `movie_id`, `user_id` | Merge, insert only |
| `user_movie_day` | User, movie, date, country, device | `event_date` | `movie_id`, `user_id` | Replace whole dates |
| `metrics_launch_daily` | Date, movie, country, device | `metric_date` | `movie_id`, `country` | Replace whole dates |
| `metrics_launch_cohort` | First-play date, movie, country | `cohort_date` | `movie_id`, `country` | Delete and insert the rows of recent launches, on the branch |
| `quarantine_watch_event` | One rejected record with a reason | `ingest_date` | none | Append |
| `late_watch_event` | One event that came more than 7 days late | `ingest_date` | none | Append |
| `dim_movie` | One movie | none | `movie_id` | Replace |
| `pipeline_run` | One run | none | none | Upsert by `run_id` |

`pipeline_run` stores the input snapshot range, the code version, the touched dates, all row counts, the check results and the published snapshot. It makes every number traceable, and it holds the point where the next run starts.

**Architecture:**

```text
 Player apps --> Ingest gateway --> Kafka (key = session_id)
                   | accepted counts        |
                   |                        v
                   |              raw_watch_event (by arrival hour)
                   |                        |
                   |      +-----------------+   Airflow, hourly and nightly
                   |      v
                   |   Spark: validate, dedupe, merge ---> quarantine
                   |      v
                   |   fact_watch_event  [audit branch]
                   |      v
                   |   user_movie_day    [audit branch] <-- broadcast dim_movie
                   |      v
                   |   metrics tables    [audit branch]
                   |      v
                   +-> blocking checks -- fail --> keep last good version, page
                          | pass
                          v
                      publish: fact, user_movie_day, metrics
                          v
                      launch_metrics_v --> dashboards, analysts
                          v
                      alert-only checks, compaction, run record
```

**Path of one hourly run:**

1. Airflow waits until the raw table is complete for the hour.
2. Spark reads only the raw rows that are new since the last successful run.
3. It rejects broken rows, removes duplicates and merges the rest into the fact branch.
4. It rebuilds the user-movie-day rows and the metrics for today and yesterday.
5. Blocking checks run on the branches. A pass publishes all tables, and a failure publishes nothing.
6. The run record moves the start point forward only after the last publish.

**Deep dives:**

### 1. Data quality: which checks block

**The rule:** A check blocks when two things are true. The failure proves that the output is wrong, and stale data hurts less than wrong data. Everything else sends an alert.

| Check | Implementation | Threshold | On failure |
|---|---|---|---|
| Schema | Compare the input with the contract | A required field is missing or has a new type | Block |
| Nulls and ranges, per row | `event_id`, `user_id`, `movie_id` not null, `watch_seconds` from 0 to 86,400, event time at most 5 minutes after arrival | Any bad row | Quarantine the row and continue |
| Quarantine share | Quarantined rows / rows read | Above 0.1% | Alert |
| Quarantine share | Same | Above 1% | Block, because the source or the parser is broken |
| Primary key, fact | Rows minus distinct `event_id` in the touched dates | Not 0 | Block |
| Primary key, metrics | Rows minus distinct grain | Not 0 | Block |
| Row accounting | Read = inserted + duplicates + quarantined + too late | Any difference | Block |
| Reconciliation with ingest | Raw rows against gateway accepted counts, per hour | Raw is short by more than 0.1% | Block the hour and retry, because rows are missing |
| Reconciliation between tables | Watch seconds in metrics against the fact table, per date | Not equal | Block |
| References | `movie_id` exists in `dim_movie` | Above 0.1% unknown | Alert. Block if a movie on the launch calendar is missing |
| Volume too low | Rows against the median of the same weekday and hour over 4 weeks | Below 50% | Block |
| Volume too high | Same | Above 200% | Alert only |
| Distribution shift | Share of rows by device, country and app version, compared with a population stability index | Above 0.2 | Alert |
| Business limits | Completed viewers are at most viewers, and no metric is negative | Any violation | Block |
| Missing start events | Viewers since launch against play starts since launch, per movie | Viewers are higher | Alert, because start events were lost |
| Freshness | Now minus the newest published complete hour | Above 120 minutes | Page. There is no new output to block |

Three details matter.

- **Launch day looks like an anomaly:** The movie itself changes volume and distributions. High volume therefore never blocks. The drift check also compares the other titles alone, so a launch does not hide a broken client.
- **Totals hide holes:** One television app version can stop sending events while the total still grows. I run the volume check by app version, device and country too, and those checks alert.
- **Overrides are recorded:** The owner on call can publish a blocked run with a written reason. The run record keeps the name and the reason.

**Write, audit, publish:** Iceberg branches let me test the real output before readers see it.

```sql
-- 1. Start from the current public version. A retry starts clean.
ALTER TABLE prod.fact_watch_event CREATE OR REPLACE BRANCH audit;

-- 2. The merge and the checks use the branch.
--    Write to prod.fact_watch_event.branch_audit
SELECT event_date, count(*) - count(DISTINCT event_id) AS duplicate_rows
FROM prod.fact_watch_event VERSION AS OF 'audit'
WHERE event_date IN (:touched_dates)
GROUP BY event_date
HAVING count(*) <> count(DISTINCT event_id);      -- must return no rows

-- 3. Publish by moving the main pointer. No data is copied.
CALL cat.system.fast_forward('prod.fact_watch_event', 'main', 'audit');
```

The jobs that build the next table read the audit branch of the previous one. A bad fact table therefore cannot leak into the metrics.

### 2. Partitioning and storage

**Fact table:** I partition by `event_date` for three reasons. Queries filter on dates, late data repairs dates, and retention deletes dates. One normal day is 10 GB, which is a healthy partition.

**Why movie is not a partition:** A day holds 10 GB and 20,000 titles, so an average partition would hold 0.5 MB. The hot movie would still be one very large partition. The result is many tiny files and no cure for the skew.

**Sort order:** Inside each day I sort by `movie_id` and then `user_id`. Parquet and Iceberg keep the minimum and maximum of each file, so a query for one movie skips most files. The second column lets the sort cut the hot movie into many files.

```sql
CREATE TABLE prod.fact_watch_event (
  event_id STRING NOT NULL, user_id BIGINT NOT NULL, movie_id BIGINT NOT NULL,
  session_id STRING, event_type STRING, event_time TIMESTAMP,
  watch_seconds INT, country STRING, device STRING, app_version STRING,
  ingest_time TIMESTAMP, event_date DATE
) USING iceberg
PARTITIONED BY (event_date)
TBLPROPERTIES ('write.target-file-size-bytes' = '268435456');

ALTER TABLE prod.fact_watch_event WRITE ORDERED BY movie_id, user_id;
ALTER TABLE prod.fact_watch_event
  SET TBLPROPERTIES ('write.distribution-mode' = 'range',
                     'write.merge.distribution-mode' = 'range');
```

The distribution mode needs attention. A hash mode groups rows by the partition value, so one day can land on one writer. The range mode uses the sort columns and spreads the day over many writers.

**Metrics table:** I partition by `metric_date` because the job replaces whole dates. A day has perhaps 2 million rows, or about 80 MB at 40 bytes each, so it is one file. I sort by movie and country, which match the dashboard filters. If small files became a problem, I would partition by month.

**When I would change this:**

| Situation | Change |
|---|---|
| Volume grows about 20 times (see x035) | Partition by hour, or add buckets on `user_id` |
| Many large joins on `user_id` | Bucket both tables on `user_id`, so the join needs no shuffle |
| Queries filter equally on movie and country | Use Z-order on both columns, at a higher rewrite cost |

**Small files:** Each hourly merge adds files, and late events add small files to old dates. A nightly `rewrite_data_files` call compacts the touched dates. It runs after the publish and under the same lock, because it also commits to the main table.

### 3. Late data, merges and backfills

**Two clocks:** The raw table is organized by arrival time, so a run knows exactly what is new. The fact table is organized by event time, so analysts see the correct day. The run computes the list of event dates in its new rows. I call them the touched dates.

**The merge:** Events never change, so the merge only inserts.

```sql
MERGE INTO prod.fact_watch_event.branch_audit t
USING (
  SELECT * EXCEPT (rn) FROM (
    SELECT *, row_number() OVER (
      PARTITION BY event_id ORDER BY ingest_time) AS rn
    FROM valid_new_rows)          -- null keys are already in quarantine
  WHERE rn = 1
) s
ON  t.event_id = s.event_id
AND t.event_date = s.event_date
AND t.event_date IN (:touched_dates)     -- literals, so old dates are skipped
WHEN NOT MATCHED THEN INSERT *;
```

- The inner query removes repeats inside the batch. The merge removes repeats of older rows.
- A retry keeps its `event_time`, so both copies fall on the same date. The merge can safely look only there.
- The literal date list matters for cost. Without it, the merge may scan all 400 days.
- `SELECT * EXCEPT` depends on the engine version. In older Spark, list the columns.

**What gets rebuilt:** Aggregates are replaced, and nothing is ever added to an old number. A repeated run then gives the same result.

```python
(user_movie_day_df
   .writeTo("prod.user_movie_day.branch_audit")
   .overwrite(F.col("event_date").isin(dates)))   # explicit date filter
```

The explicit filter is safer than dynamic partition overwrite. The dynamic mode replaces only partitions that appear in the output. If a date becomes empty, its old rows would stay.

**Which window, and why:** A few late events for each of the last 7 days arrive in almost every hour. Rebuilding everything each time would read 8 days x 10 GB x 24 runs, or 1,920 GB per day.

| Run | Dates rebuilt | Data read per normal day |
|---|---|---|
| Hourly | Today and yesterday | at most 20 GB x 24 = 480 GB |
| Nightly, 04:00 UTC | All touched dates in the last 7 days | at most 80 GB |
| Total | | 560 GB, which is 71% less |

The table counts only the rebuild reads. The merge and the duplicate check read `event_id` for all touched dates in every hourly run, whichever plan I choose. If that column takes 20 of the 100 bytes, each of the two adds 8 x 2 GB x 24 = 384 GB per day. The totals become 1,328 GB against 2,688 GB, so the real saving is about half. If this cost mattered, I would hold older late rows for the nightly merge.

The fact table receives late rows every hour. The aggregates of older dates catch up each night. In the example data, e4 reaches the metrics for 6 March in the next nightly run. The check between fact and metrics therefore covers only the dates that the run rebuilt.

**One late event can change several metric rows:**

- The daily metrics change only for the event date.
- Day 1 and day 7 return change for cohorts that started 1 or 7 days earlier.
- The first play of a user can move to an earlier date, so the user changes cohort.

I avoid clever tracking here. The nightly run rebuilds every cohort row of the movies launched in the last 35 days. It reads about 35 x 250 MB = 9 GB of `user_movie_day`, or a few times more around a big launch. Rows of older movies share the same date partitions, so the job must not replace whole dates here. It deletes and inserts the rows of the recent movies on the audit branch. Readers never see the gap between those two steps.

**Events more than 7 days late:** They go to a `late_watch_event` table and are counted by date. If one date is missing more than 0.1% of its rows, the owner starts a backfill.

**Backfill steps:**

1. Fix the code and raise `metric_version`. Run a dry run that lists dates and cost.
2. Rebuild the dates into a staging table with the same job command and the new code version.
3. Use a separate Airflow pool and Spark queue, so hourly runs keep their capacity.
4. Run the same blocking checks. Compare old and new values by date, and ask the metric owner to approve.
5. Take the publish lock and replace the dates in one commit per table.
6. Keep the old snapshots for 7 days. A rollback is then `rollback_to_snapshot`.

Backfilling 90 days reads 90 x 10 GB = 900 GB. That is 45,000 core-seconds of reading, or about 37 core-hours with the shuffle factor. With 100 cores it takes about 23 minutes.

Step 5 needs the lock for a reason. Fast-forward works only if the main table has not moved since the branch was made. If a backfill commits during an hourly run, the hourly publish is refused. That failure is safe, and the run starts again from a fresh branch. The lock only avoids the wasted work.

A backfill older than the 90-day raw retention starts from the fact table. It can repair metric formulas, but it cannot repair parsing errors.

### 4. Skew on one movie

**How bad it is:** On launch day the hot movie has 120 million rows. With 400 shuffle partitions, the average is 300M / 400 = 750,000 rows. The task that receives the movie gets about 160 times that. At 200,000 rows per second it runs for 10 minutes, while an average task needs 4 seconds.

**Find it first:** In the Spark UI I compare the maximum and the median of task time and shuffle read in the slow stage. Then I count rows by the shuffle key of that stage. The null key deserves its own look, because all null keys go to one task.

**Which operations are really at risk:**

| Operation keyed by `movie_id` | At risk? | Fix |
|---|---|---|
| Sum or count | No. Spark combines rows before the shuffle | Nothing |
| Join with `dim_movie` | Only as a shuffle join | Broadcast. The table is 20,000 rows x 200 B = 4 MB |
| Exact distinct users | Little. Spark shuffles by movie and user together first | Use `user_movie_day`, which also makes it cheap |
| Exact percentile of watch time | Yes. One task holds all values of the movie | Count users in fixed buckets, or use `percentile_approx` |
| Window function per movie | Yes. The rows cannot be split | Aggregate first, or change the window key |
| Join of two large tables on movie | Yes | Adaptive skew join, then salting |
| Kafka messages keyed by movie | Yes. One partition takes the load | Key by `session_id`, which also keeps session order |

**Fix 1, aggregate early on a better key:** This step solves most cases. The pair of user and movie spreads evenly, because no user has many rows.

```sql
-- user_movie_day: 300M launch-day events become about 15M rows
SELECT event_date, user_id, movie_id, country, device,
       sum(watch_seconds)                      AS watch_seconds,
       count_if(event_type = 'play_start')     AS play_starts
FROM fact_audit WHERE event_date IN (:dates)
GROUP BY event_date, user_id, movie_id, country, device;

-- metrics_launch_daily: totals are computed here, never by adding viewers up
SELECT event_date AS metric_date, movie_id,
       CASE WHEN grouping(country) = 1 THEN 'ALL' ELSE country END AS country,
       CASE WHEN grouping(device)  = 1 THEN 'ALL' ELSE device  END AS device,
       sum(play_starts) AS play_starts,
       count(DISTINCT CASE WHEN play_starts > 0 OR watch_seconds > 0
                           THEN user_id END) AS viewers,
       sum(watch_seconds) AS watch_seconds
FROM user_movie_day_audit WHERE event_date IN (:dates)
GROUP BY GROUPING SETS (
  (event_date, movie_id), (event_date, movie_id, country),
  (event_date, movie_id, device), (event_date, movie_id, country, device));
```

A person who watches on a phone and a television is one viewer. Adding the device rows would count two, so the `ALL` rows are computed directly.

A session that starts at 23:50 has a play start on one day and watch time on the next. Viewers can therefore exceed play starts on a single day. The check on missing start events uses a movie's total since launch for this reason.

**Fix 2, let Spark split skewed joins:** Adaptive query execution splits a large join partition into parts. It helps joins, and it does not split a window or a group.

```text
spark.sql.adaptive.enabled = true
spark.sql.adaptive.skewJoin.enabled = true
spark.sql.adaptive.skewJoin.skewedPartitionFactor = 5
spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes = 256MB
```

**Fix 3, salt only the hot keys:** I use this when both sides are large and the adaptive join is not enough. With 160 salts, the hot movie becomes 160 groups of 750,000 rows, which matches the average.

```python
SALTS = 160
hot = spark.table("ops.hot_movies").select("movie_id", F.lit(True).alias("hot"))

big = (events.join(F.broadcast(hot), "movie_id", "left")
       .withColumn("salt", F.when(F.col("hot"),
                   F.pmod(F.xxhash64("event_id"), F.lit(SALTS))).otherwise(F.lit(0))))

other = (movie_details.join(F.broadcast(hot), "movie_id", "left")
         .withColumn("salt", F.explode(
             F.when(F.col("hot"), F.sequence(F.lit(0), F.lit(SALTS - 1)))
              .otherwise(F.array(F.lit(0))))))

joined = big.join(other.drop("hot"), ["movie_id", "salt"]).drop("salt", "hot")
```

- The salt is a hash of `event_id`. A random salt can change when a lost task runs again, and rows could then be lost or repeated.
- The other side is copied 160 times, but only for the hot movies.
- A salted aggregation needs a second step that removes the salt. That works for sums, counts, minimum and maximum. It does not work for an exact median.

**Fix 4, split the job:** The launch calendar and the counts of the previous run fill `ops.hot_movies`. A hot movie can run as its own Spark application in its own queue. A failure there does not delay the other 19,999 titles. The price is one more job to operate, so I keep it for the few largest launches.

**Order of work:** I broadcast, aggregate early, turn on adaptive joins, salt, and split the job last. Each step costs more to maintain than the one before.

### 5. Orchestration and release

```python
with DAG("launch_metrics_hourly", schedule="@hourly", catchup=False,
         start_date=datetime(2026, 1, 1), max_active_runs=1,
         default_args={"retries": 3, "retry_exponential_backoff": True,
                       "pool": "launch_hourly"}) as dag:
    (wait_for_raw_hour >> acquire_lock >> build_fact >> check_fact >> build_user_movie_day
     >> build_metrics >> check_metrics >> publish_all >> record_run
     >> alert_only_checks >> release_lock)
```

`max_active_runs=1` prevents two hourly runs from merging at the same time. A pool limits single tasks, so it does not protect a whole run by itself. The lock around the run is a row in a small lock table with an expiry time. Hourly and nightly runs take it before they create a branch, and a backfill takes it before it publishes. Compaction belongs to the nightly run.

Retries are for temporary errors. A failed quality check does not retry, because the same data fails again. The check task raises `AirflowFailException`, which fails the task at once and skips the retries that are left. The one exception is the comparison with ingest counts, where missing rows may still arrive.

**Release plan:**

1. Unit tests run the SQL on small fixtures. They cover the example table, a repeated run and an empty date.
2. A replay of an earlier launch runs at three times normal volume.
3. The new pipeline runs next to the development version for one week, and I compare them each day.
4. The dashboards switch to the production view. A runbook and an on-call owner exist before that day.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Hourly batch in place of streaming | One code path and simple repairs | Numbers can be 90 minutes old |
| Block before publishing | Readers never see a number that is known to be wrong | Data is sometimes late |
| Replace whole dates in aggregates | Safe retries and simple code | More data is read than strictly needed |
| Sort by movie, partition by date | Few files and fast filters | Writes need an extra shuffle |
| Extra `user_movie_day` table | It fixes skew and makes viewer counts cheap | One more table to check and store |
| 7-day correction window | Most offline viewing is counted | Final numbers wait 7 days |
| Exact viewer counts | Easy to explain and reconcile | A sketch would be cheaper at far larger volume |

**Failure modes and monitoring:**

| Failure | What readers see | Response |
|---|---|---|
| A Spark task or job fails | The last good version | Automatic retry from a fresh branch, then a page |
| A blocking check fails | The last good version, with an old `updated_at` | Page the owner with the failed check and sample rows |
| A crash between two publish steps | New fact rows with older metrics | The retry repeats the same input and rebuilds the metrics |
| One client version stops sending | A total that looks plausible | The check by app version alerts |
| A producer renames a field | The last good version | The contract check blocks, and raw data is kept for replay |
| Kafka or raw ingest is delayed | Old numbers | The sensor waits, and the freshness alert fires |
| A wrong metric formula is published | Wrong numbers | Roll back the snapshot, then backfill |
| The hot movie runs out of memory | Late numbers | The skew ratio alert fires first, and the hot path moves to its own job |

**Signals:** I watch these values for every run.

- **Freshness:** This is the age of the newest published hour. It can reach 90 minutes in normal operation, so it pages at 120.
- **Deadline:** The nightly run warns at 05:15 if it has not reached the metrics step.
- **Row counts:** I plot rows read, inserted, repeated, quarantined and too late.
- **Lateness:** I track the share of events that arrive after 1 hour, 1 day and 7 days. This tells me whether 7 days is still right.
- **Skew ratio:** This is the maximum task time divided by the median, per stage. It warns above 10.
- **Run time and cost:** The alert fires at twice the median of the last 14 days.
- **Restatement size:** This is the change of a published number in the nightly run. A change above 1% on a day older than 2 days alerts.

A green job can still publish an empty or partial table. Freshness, volume and reconciliation are therefore the main alerts, and job status comes second.

**Follow-ups:**

1. **Three times the volume on launch night:** The run publishes, because high volume only alerts. The owner checks that the growth comes from the launched movie, that keys are unique and that ingest counts agree.
2. **Partition by movie:** An average partition would be 0.5 MB, and the hot movie would stay large. Sorting by movie gives the same file skipping without tiny files.
3. **An event for last Tuesday:** The next hourly run merges it into Tuesday's fact partition. The nightly run rebuilds Tuesday in `user_movie_day` and in the daily metrics, and it rebuilds the cohort table.
4. **A crash between two publishes:** An Iceberg commit is atomic for one table only. Readers may see new facts with older metrics for some minutes. The start point has not moved, so the retry reads the same rows. The merge inserts nothing new, but the touched dates come from the input rows, so the metrics are still rebuilt. If readers need all tables at once, a view can point to a release number that changes last.
5. **A formula that was wrong for 90 days:** I raise `metric_version`, rebuild into staging, compare by date, get approval and publish. The run needs about 23 minutes on 100 cores.
6. **Limits of salting:** It does nothing when the slow part is a small dimension join or a plain sum. It cannot split an exact median or a window. It also copies the other side, so too many salts can cost more than the skew.
7. **Numbers within one minute:** I add a Flink job that reads Kafka and keeps play starts and approximate viewers for launch titles only. It uses keys with a built-in salt and a second step that combines them. The batch path stays the source of final numbers, and the dashboard marks live values.
8. **dbt on a warehouse:** The fact model is incremental with a merge on `event_id` and a date filter. The metric models replace whole dates. Tests with severity `error` block, and tests with severity `warn` alert. Tests run after a model is built, so I build into an audit schema and swap after they pass.
9. **Before the first launch:** I replay an old launch at three times normal volume. I also stop a run in the middle, repeat a run, send late and duplicate events, and practice a rollback.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate names the usual checks and partitions by event date. The answer removes duplicates by key, schedules the job with retries, and knows salting and broadcast joins.
- **Senior:** The candidate explains why each check blocks or alerts. The answer separates arrival time from event time, makes every write repeatable, sizes partitions with numbers, and finds the skewed stage before choosing a fix.
- **Staff:** The candidate treats launch night as a special case for the checks. The answer covers cohort restatement, the race between a backfill and the hourly publish, ownership of overrides, and the cost of the correction window. It also says what to leave out, such as streaming.
