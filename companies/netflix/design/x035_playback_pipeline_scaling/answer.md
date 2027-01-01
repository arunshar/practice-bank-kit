# x035 answer: Scale a playback pipeline from 1 TB to 20 TB per day

**Short version:** I first split the problem in two, because the job and the analysts' queries slow down for different reasons. I compare each stage at 1 TB and at 20 TB and look for work that grew by more than 20 times. The usual causes are a fixed shuffle partition count, small files, hot titles and full rewrites. I then process only new data, fix the file layout, and serve dashboards from small summary tables. Every publish passes checks first, and every table can go back to an earlier snapshot.

**Suggested pacing for 45 minutes:** Spend 5 minutes on questions, 5 on arithmetic, 8 on diagnosis, 12 on the improvements, 7 on cost, and 8 on data quality and rollback.

**Clarify:**

I would ask these questions and then state a default for each one.

| Question | Why it matters | Default |
|---|---|---|
| Is the job late, are the queries slow, or both? | They have different fixes | Both |
| Is 20 TB raw or compressed? | It changes storage and shuffle by about 5 times | Raw JSON |
| Did the number of events grow, or the size of each event? | Wider events call for column pruning first | Number of events |
| How fresh must the data be? | Hourly batch is much simpler than streaming | 45 minutes after the hour |
| Which queries matter most? | The layout must match their filters | Watch time by title, country and day |
| Must distinct viewers be exact? | Exact counts cannot be added across days | An error of about 2% is fine for dashboards |
| How late can events arrive? | Offline viewing creates long delays | 7 days are corrected by the pipeline |
| How long must detail be kept? | Retention drives the storage bill | 90 days |

**Scale:**

| Quantity | At 1 TB per day | At 20 TB per day |
|---|---|---|
| Events per day (500 bytes each) | 2 billion | 40 billion |
| Average events per second | 23,000 | 463,000 |
| Peak events per second (3 times) | 69,000 | 1.39 million |
| Average raw rate | 11.6 MB/s | 231 MB/s |
| Peak raw rate | 34.7 MB/s | 694 MB/s |
| Parquet per day (one fifth) | 0.2 TB | 4 TB |
| Parquet per average hour | 8.3 GB | 167 GB |

**Why a job that was fine now fails:** Spark uses 200 shuffle partitions by default. Suppose the hourly job shuffles about as many bytes as its Parquet input.

- At 1 TB per day, each partition holds 8.3 GB / 200 = 42 MB, which is comfortable.
- At 20 TB per day, each partition holds 167 GB / 200 = 833 MB. In the peak hour it holds 2.5 GB, so tasks spill to disk or run out of memory.
- A target of 128 MB needs 167 GB / 128 MB = about 1,300 partitions, and about 3,900 in the peak hour.

**Compute:** 20 TB at 10 MB/s per core is 2 million core-seconds, or 556 core-hours per day. The old load needed 28. The peak hour holds 2.5 TB of raw data. Finishing it in 20 minutes takes 2.5 TB / 10 MB/s / 1,200 s = about 210 cores.

**Files:** A writer that commits every 5 minutes makes 288 commits per day.

- The old load had 50 writers, so it made 14,400 files per day of about 14 MB each.
- The new load has 400 writers, so it makes 115,200 files per day of about 35 MB each.
- Compacted to 512 MB, the same 4 TB needs about 7,800 files per day.

**API:**

There are three contracts. The first is the event that the player sends.

```text
PlaybackEvent {
  session_id, seq          # identity, set once by the player
  event_time               # set once, never changed on a retry
  event_type               # start, progress, pause, stop, error
  account_token, title_id, country, device_type
  watch_sec                # seconds watched since the previous event
  schema_version
}
```

The second is the job. A run is named by its input and can be repeated safely.

```text
run_hour(ingest_hour, code_version)
run_late(ingest_date, code_version)                 # daily, for older events
backfill(start_hour, end_hour, code_version, reason)
rollback(table, snapshot_id, reason)
```

The third is for readers. Dashboards query the summary tables or a metrics layer. They do not scan the detail table.

**Data model:**

| Table | Grain | Partition | Layout inside the partition | Retention |
|---|---|---|---|---|
| `bronze_playback` | One received record | `ingest_hour` | None | 30 days, then archive to day 90 |
| `silver_playback` | One row per `(session_id, seq)` | hour of `event_time` | Clustered by `title_id` | 90 days |
| `silver_session` | One row per session | `session_date` | Clustered by `title_id` | 2 years |
| `gold_title_day` | Title, country, device type, day | `event_date` | Sorted by `title_id` | 3 years |
| `gold_viewers_day` | Title, country, day, with a distinct-count sketch | `event_date` | Sorted by `title_id` | 3 years |
| `quarantine_playback` | One rejected record, with a reason | `ingest_date` | None | 30 days |
| `run_log` | One run | `run_date` | None | 2 years |

- **Two clocks:** Bronze is partitioned by arrival time, so a run reads exactly the new data. Silver is partitioned by event time, because analysts filter on it.
- **Stable identity:** A retry repeats `event_time`, so both copies fall in the same silver partition. If the server adjusts clocks, I store the adjusted time in another column. An adjusted time could differ between copies and send them to different partitions.
- **Run log:** Each run records its input snapshot, code version, output snapshot, row counts and the event hours it changed. The gold job uses this list to rebuild only those days.

**Architecture:**

```text
players -> gateway -> Kafka (3 days) -> stream writer, commit every 5 min
                                              |
                                              v
                            bronze (by ingest_hour) ----> archive to day 90
                                              |
                         hourly run: only the new ingest hours
                          parse -> validate -> dedupe -> anti-join
                                   |                    |
                                   v                    v
                               quarantine      silver audit branch
                                                        |
                                        checks pass? no: keep old data, alert
                                                        | yes
                                                        v
                                             silver (by event hour)
                                              |         |          |
                                 compact and cluster    |          v
                                 closed hours           |    silver_session
                                                        v
                                        gold summaries for changed days
                                                        |
                                                        v
                                       dashboards      analysts (detail)

run_log, metrics and alerts watch every arrow
```

**Kafka sizing:** At 5 MB/s per partition, the 694 MB/s peak needs 139 partitions. I would create 400, which leaves headroom and gives each of the 400 stream writers its own partition to read. The key is `session_id`, which keeps a session in order and spreads the load. A key of `title_id` would overload one partition when a show launches.

**Deep dives:**

**Deep dive 1, finding the bottleneck:** I follow a fixed order, and I change nothing until I can name the slow stage.

1. I draw the timeline of one run. I split it into waiting for input, queueing for machines, planning, running stages and committing.
2. I compare a saved run at 1 TB with a run at 20 TB, stage by stage. Work that grew by about 20 times is normal and needs more capacity. Work that grew by much more has a design problem.
3. I open the slowest stage and compare the median task with the maximum task. If only a few tasks are slow, I suspect skew or a bad machine. If all are slow, I suspect partition size, input volume or the plan.
4. I read the physical plan for missed partition filters, extra exchanges and the join type.
5. I do the same for the ten most expensive analyst queries, using the engine's query log.

| Signal | Where I read it | Bad sign | Likely fix |
|---|---|---|---|
| Task time spread | Stage page | Maximum is over 5 times the median | Fix skew |
| Shuffle read per task | Stage page | Far above 200 MB, or far below 10 MB | Change the partition count |
| Spill to disk | Stage page | Every task spills | More partitions, then more memory |
| Shuffle bytes over input bytes | Stage page | Ratio near or above 1 | Drop columns, aggregate or broadcast earlier |
| Parallelism | Executors page | Cores are idle while tasks wait, or the reverse | Resize, or split large partitions |
| IO wait and throttling | Storage and host metrics | Low CPU with slow reads, or request limits | Larger files, fewer requests |
| File count and mean size | Table metadata | Mean size below 64 MB | Compact, and fix the writer |
| Partition sizes | Table metadata | The largest is many times the median | Change the partition column |
| Bytes scanned over bytes returned | Query log | Large scans for small results | Cluster, or use a summary |
| Planning time | Driver log or query log | Planning takes longer than reading | Fewer files, cleaner metadata |
| Consumer lag, state size, checkpoint time | Streaming metrics | They keep growing | Add partitions, shrink state |

**Deep dive 2, eight improvements:** The order below is also my rollout order. Early items are cheap and easy to undo.

| Change | When it applies | What it costs |
|---|---|---|
| 1. Right-size the shuffle and turn on adaptive execution | All tasks are slow and they spill | Almost nothing. A very high count adds scheduling work |
| 2. Process only new data | Each run rewrites old days | More complex logic for late data, and a separate backfill path |
| 3. Compact files and fix the writer | The mean file is small and planning is slow | Extra compute, a second write of the data, and commit conflicts |
| 4. Change the partition column | Queries scan partitions they do not need | A migration, and slower queries for other filters |
| 5. Cluster or Z-order inside partitions | Queries filter on a column with many values | A sort of the data, repeated as data arrives |
| 6. Treat skew | A few tasks are far slower than the rest | An extra shuffle, or copied rows in a join |
| 7. Summary tables and approximate results | The same totals are computed many times | More tables to keep correct, and a known error |
| 8. Better encoding and compression | Storage or IO dominates | More CPU on write, and a rewrite of old files |

**Improvement 1, shuffle size:** I raise the starting count to about 4,000, which covers the peak hour. Adaptive execution then merges small partitions in quiet hours. It cannot generally repair a starting count that is too low.

**Improvement 2, incremental processing:** Suppose the old job rebuilt the last 7 days each night to catch late events. It then reads 7 x 4 TB = 28 TB of Parquet per night at the new volume. The new job reads one hour of bronze, about 167 GB, and adds only unseen rows to silver.

```sql
-- One hourly run. :h is the ingest hour. Older rows go to run_late.
WITH batch AS (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY session_id, seq
                            ORDER BY ingest_time) AS rn
  FROM bronze_playback
  WHERE ingest_hour = :h
    AND event_time >= :h - INTERVAL '3' HOUR   -- the normal window
    AND is_valid
)
INSERT INTO silver_playback_audit
SELECT b.*                                     -- list columns in real code
FROM batch b
LEFT ANTI JOIN silver_playback s
  ON  s.session_id = b.session_id
  AND s.seq        = b.seq
  AND s.event_time = b.event_time              -- equal on every retry
  AND s.event_time >= :h - INTERVAL '3' HOUR   -- prunes silver partitions
WHERE b.rn = 1
```

A second run of the same hour finds its rows already in silver and adds nothing. The write is therefore idempotent, which means that a repeat does not change the result. Two conditions apply. Only one writer may commit at a time, and each attempt must start a fresh audit branch from the current silver table. Without the fresh branch, rows from a failed attempt would be inserted twice.

The daily late run does the same for events up to 7 days old. About 400 million late events arrive per day. The run must read the key columns of 7 days. At about 16 bytes per row, that is 640 GB per day of data, or 4.5 TB per late run. This would be wasteful every hour, but once a day it costs about 25 core-hours at 50 MB/s per core.

**Improvement 3, file size:** The stream writer must commit often, so it will always make small files. A separate job compacts each hour after it closes. The daily late run can cause the same problem, because its rows cover 7 days. If 1,300 tasks each hold rows for 168 event hours, that run can write up to 218,000 files. I repartition by event hour before the write, and I let a large hour use several files.

**Improvement 4, partition choice:** One hour of silver holds 167 GB.

| Partition by | Result | Verdict |
|---|---|---|
| Day | 4 TB per partition | It is simple, and it was right at 1 TB. Late merges now touch too much data |
| Hour | 167 GB, about 326 files of 512 MB | This is my choice at 20 TB |
| Hour and country (190) | 877 MB on average, but very uneven | Small countries make tiny files |
| Hour and title (10,000) | 17 MB on average | It creates 240,000 partitions per day, so I reject it |
| User | Millions of tiny partitions | I never do this. A hash bucket on account is the option if joins by account dominate |

**Improvement 5, clustering:** Sorting by `title_id` gives each file a narrow range of titles, so the engine can skip files by their minimum and maximum values. Take a title with 0.01% of events. Without clustering, a one-day query opens about 7,800 files. With clustering, it opens 1 or 2 files per hour, or 24 to 48 files.

Z-order interleaves several columns, so each one gets part of the benefit. With `title_id` and `account_token`, a filter on either column opens roughly the square root of 326, or 18 files per hour. That is about 430 files per day. I use Z-order only when both filters are common. Sorting 4 TB at 50 MB/s per core costs about 22 core-hours per day.

**Improvement 6, skew:** Suppose one new show takes 5% of an average hour. That is 8.3 GB for one key, while a normal partition holds 128 MB. The task is 65 times larger than its neighbors.

- **Sums and counts:** Spark already adds up rows on each map task before the shuffle. A hot title then sends only a few rows per map task, so a plain `SUM` by title is rarely the real problem.
- **Join to the title table:** The title table is small, so I broadcast it. No shuffle happens, and the skew disappears.
- **Join to a large table:** I let adaptive execution split the skewed partition. If that rule does not apply, I salt only the hot keys and copy the matching rows on the other side.
- **Window functions and collected lists:** These suffer most, because all rows of a title must meet in one task. I add a finer key when the logic allows it, or I process the hot title apart.
- **Exact distinct counts:** Spark already plans `COUNT(DISTINCT)` in phases. It first shuffles by title and account together, so a hot title is spread out. Some engines send all rows of a title to one task, and there I write the two phases by hand.

```sql
-- Exact distinct viewers per title in two phases, for an engine that
-- does not split the work itself.
-- The salt is a hash of the counted value, so one viewer has one salt.
WITH part AS (
  SELECT title_id,
         pmod(xxhash64(account_token), 64) AS salt,
         COUNT(DISTINCT account_token)     AS viewers
  FROM silver_playback
  WHERE event_time >= :d AND event_time < :d + INTERVAL '1' DAY
  GROUP BY title_id, pmod(xxhash64(account_token), 64)
)
SELECT title_id, SUM(viewers) AS viewers
FROM part
GROUP BY title_id
```

With 64 salts, the hot 8.3 GB becomes pieces of about 130 MB. A random salt would be wrong here, because the same viewer could be counted under several salts.

**Improvement 7, summaries and approximation:** Take a dashboard that shows watch time by title for 28 days.

- On the detail table it covers 28 x 4 TB = 112 TB. If the needed columns hold 10% of the bytes, it scans 11.2 TB.
- Assume the day summary has 10,000 titles x 190 countries x 5 device types, and 30% of the combinations occur. That is 2.85 million rows per day, or 86 MB at 30 bytes per row. The 28-day query reads about 2.4 GB, which is over 4,000 times less.

Distinct viewers cannot be added across days, because one person may watch on two days. I store a mergeable sketch, which is a small summary that estimates a distinct count. A HyperLogLog sketch with 4,096 registers has a standard error of about 1.04 / 64 = 1.6%. At 3 KB each, 570,000 title and country pairs need 1.7 GB per day.

A sample is the tool for free exploration. I hash the account token and keep 1% of accounts, so all events of a chosen account stay together. A sample is a poor tool for rare titles, for billing and for finding rare errors.

**Improvement 8, encoding:** Parquet and ORC both store columns together, so queries read only the columns they need. IDs that repeat within a sorted file compress well with dictionary and run-length encoding, so clustering also shrinks storage. I use zstd at a low level for fresh data. A higher level fits old data that is written once and rarely read. I measure the ratio on one real day, because random IDs barely compress.

**Trade-offs:**

| Choice | What I pick | What I give up | When I would change |
|---|---|---|---|
| Batch or streaming | Hourly batch | Minute-level freshness | A real decision depends on fresher data |
| Append or rewrite for late rows | Append new files, compact later | Some small files for a day | Readers suffer before compaction runs |
| One layout or several | One layout plus summaries | Queries by account stay slower | Queries by account become a main workload |
| Exact or approximate viewers | Approximate on dashboards | About 1.6% standard error | Contracts or finance use the number |
| More machines or better design | Design first, then machines | Engineering time | A deadline is at risk today |

**Failure modes and monitoring:**

| Failure | How I detect it | What happens |
|---|---|---|
| Late events | The delay between event time and ingest time, at p50, p95 and p99 | The late run corrects 7 days. Older rows are kept and counted |
| Repeated events | Duplicate rate per app version | Dedupe drops them. A jump in the rate alerts the client team |
| Missing events inside a session | Gaps in `seq`: received rows over the highest `seq` plus 1 | The hour is flagged as incomplete, by app version and region |
| Missing whole sessions, or a missing end | Playback starts counted by a server-side service | I reconcile the two counts. Gaps in `seq` cannot show these losses |
| Compatible schema change | The schema registry accepts a new optional field | Old readers continue, and the field is null for old rows |
| Breaking schema change | The registry check fails in the producer's build | The release is blocked. A real change uses a new version and a period with both |
| Bad records | Quarantine rate with a reason code | Bad rows leave the main path, and they can be replayed after a fix |
| Task or machine failure | Failed attempts | Three retries with growing waits, then a page |
| Code bug that reaches production | Checks against the past, or a user report | Rollback, then a rerun |
| Compaction conflicts with a publish | Commit conflict count | One queue per table orders the commits. The loser retries |

**Checks before publish:** Each run writes to an audit branch of the table, which readers cannot see. I then check these rules.

1. Every input row is in silver, counted as a duplicate, sent to the late run or placed in quarantine. The counts must add up exactly.
2. The key `(session_id, seq, event_time)` is unique in the changed partitions.
3. Null and range checks pass. For example, `watch_sec` is never negative.
4. Row count and watch time stay within a band based on the same hour in earlier weeks.
5. Average `seq` completeness is at least 98%.

Rules 1 to 3 block the publish. Rules 4 and 5 publish with a visible warning, because a new show can change traffic for a good reason. The thresholds are starting points that I would tune on real data.

**Retry or rollback:** I retry a failure that can pass without a code change, such as a lost machine. I stop on a failure that will repeat, such as a schema error. If bad data was published, I follow four steps.

1. I pause the downstream runs and mark the affected hours.
2. I roll silver back to the last good snapshot. The run log then lists the gold days that were built from the bad snapshot.
3. I fix the code and rerun from bronze.
4. I rebuild those gold days and tell the users which numbers changed.

A rollback also removes good commits that came after the bad one, so I rerun those hours too. Snapshots must live longer than the time it takes to notice a problem. I keep them for 7 days. After that, a backfill is the only repair.

**Service targets:** Hourly silver is ready within 45 minutes on 99% of hours. I page on a missed deadline, a failed blocking check or Kafka lag over 30 minutes. A trend in file size, skew ratio, cost per TB or scan per query opens a ticket.

**The sample data:** The hourly run keeps s1 rows 0, 1 and 3, drops the repeat of row 1, and publishes 120 seconds. The next daily late run adds s2 and changes the hour to 420 seconds. Session s1 shows 3 of 4 events, which is 75% complete. I report the gap and do not invent the missing row.

**Follow-ups:**

**1. How do you balance cost?** I first ask which part of the bill is large. The prices are the assumptions in `question.md`.

| Item | Keep everything 400 days | Tiered plan |
|---|---|---|
| Bronze | 1,600 TB, $36,800 per month | 30 days standard at $2,760, plus 60 days archive at $960 |
| Silver detail | 1,600 TB, $36,800 per month | 90 days, $8,280 |
| Session table for 2 years | none | 58 TB, $1,343 |
| 1% sample for 2 years | none | 29 TB, $672 |
| Gold for 3 years | none | 2 TB, about $46 |
| **Storage total** | **$73,600 per month** | **about $14,100 per month** |

- **Retention:** The tiered plan cuts storage by about 81%. We lose old detail, so I first check the query log for reads of data past 90 days. I also check legal needs.
- **Granularity:** A session with 100 events becomes one 200-byte row. With 400 million sessions per day, that is 80 GB per day in place of 4 TB. We keep watch time per session for 2 years, but we lose the exact position of each pause.
- **Compute for storage:** The main job costs 556 core-hours per day, or about $830 per month. Making it 20% faster saves only about $170 per month, so it is a poor first target for saving money.
- **Storage for compute:** Suppose the 28-day dashboard runs 200 times per day on detail. It scans 200 x 11.2 TB, which costs $11,200 per day at the assumed price. Building the summary for one full day scans about 0.4 TB, which costs $2. Rebuilding 7 days after each late run costs $14, and rebuilding the current day every hour costs about $25. The total is about $39 per day, so the summary is still the largest saving here.

**2. How do you watch, retry and roll back?** The failure table and the checks above are my answer. In one sentence, I keep raw data unchanged, make every run repeatable, check before publishing, and keep snapshots to return to.

**3. Would you just add 20 times more machines?** I would add some machines if a deadline is at risk today. Machines help work that splits evenly. They do not fix one hot key, 200 fixed partitions, slow planning or a query that scans 11 TB.

**4. What happens when one title takes 5% of events?** Kafka is safe, because its key is the session. The title join is safe, because it is a broadcast. Exact distinct counts are safe if they run in two phases, so I check the plan. A window function over all rows of a title is the real danger. The hot title fills many files in silver, so its own queries read more data, and the summary table serves them.

**5. Can analysts have exact distinct viewers for any range?** They can, but it needs a scan of detail or of a smaller table with one row per account, title and day. I offer sketches for dashboards, and the smaller table for the few reports that need exact numbers.

**6. How do you repair 90 days?** I keep the hourly job running and fix its code first. A separate job with its own capacity rebuilds old hours into a new table. The full range is 1,800 TB of raw volume, or about 50,000 core-hours. That is 25 hours on 2,000 cores and about $2,500. Bronze past day 30 must first be restored from the archive, which adds time and a fee. If the bug is only in the silver logic and the needed columns are there, I repair from silver. I compare a few days, then swap the partitions in batches, newest first.

**7. What changes for one-minute freshness?** I add a small streaming path for the few metrics that need it, and I keep the hourly tables as the final answer. The hard part is dedupe state. One hour of keys is 1.67 billion x 40 bytes = 67 GB, which is workable. Two days would be 3.2 TB. The stream therefore removes duplicates within one hour, and the batch path removes the rest. I watch lag, state size and checkpoint time.

**8. How do you prove the answers match?** I freeze one input day and run both versions on it. I compare row counts, key sets and sums per title, and I require an exact match for integer measures. I also test one launch day and one day with many late events. Then both versions run side by side for a week before I switch readers.

**What a strong answer shows at each level:**

- **Mid level:** The candidate reads the stage page correctly, tells skew from undersized parallelism, and explains partitioning, compaction and broadcast joins. The arithmetic for partition count is right.
- **Senior:** The candidate separates the job problem from the query problem and measures before changing anything. Each improvement comes with a cost and a case where it is wrong. Reruns are idempotent, and late data has a clear path.
- **Staff and above:** The candidate asks which decisions need the data and lets that set freshness, retention and exactness. The answer shows which lever moves the bill. It also covers safe rollout, contracts with the client teams, and limits that keep the problem from coming back.

**Common mistakes:**

- The candidate lists tools without naming a signal that points to each one.
- The candidate salts a plain sum, where map-side aggregation already solves the problem.
- The candidate partitions by user or title and creates millions of tiny files.
- The candidate adds daily distinct counts to get a weekly number.
- The candidate claims exactly-once delivery without a stable event identity.
