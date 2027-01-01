# i036 answer: Design ads event aggregation and reporting

**Main idea:** Impressions and clicks are huge in number and mostly on time, so a stream job counts them in event-time windows. Conversions are few and almost always late, so I keep them as records and add them up at query time. A batch job rebuilds all counts from a raw archive and fixes whatever the live path missed. All traffic, size and price figures below are my assumptions, because the prompt gives only "billions per day".

**Time plan for 60 minutes:** Spend 8 minutes on questions, 6 on scale and cost, 5 on the API and data model, 12 on the diagram, 22 on deep dives and 7 on failures. For a 45 minute round, cut the deep dives to 12 minutes and scale to 4, and drop the API details.

**Clarify:**

The reports say that candidates failed by drawing a memorized design. I would write the answers to these questions on the board before I draw a box.

| Question | Default if the choice is mine |
|---|---|
| Do we own the event stream, or do we read another team's API? | We own the collectors and the log |
| Which events count? | Impressions, clicks and conversions |
| How far back can one query go? | 13 months |
| How fresh must the numbers be? | 60 seconds at p95 for impressions and clicks |
| Do invoices read these numbers? | No, but a billing system can read rebuilt counts |
| Who decides which click gets a conversion? | An attribution service, whose output we take in |
| Which date does a conversion belong to? | The date of the ad event, with conversion date as an option |
| Can a user be in many segments? | Yes, so segment rows do not add up to the campaign total |
| Must unique users be exact? | No, an error near 2 percent is fine |

**Scale:**

Traffic and streaming state:

- **Average rate:** 10,000,000,000 / 86,400 = about 116,000 events per second.
- **Peak rate:** 4 x 115,741 = about 463,000 per second. I size the stream job for 1,000,000 per second, so that it can catch up after an outage.
- **Bandwidth:** 463,000 x 400 bytes = about 185 MB per second at peak.
- **Raw volume:** 10 billion x 400 bytes = 4 TB per day. With 5 to 1 column compression this is 800 GB per day, or 316 TB for 395 days.
- **Log volume:** 4 TB x 3 days x 3 copies = 36 TB.
- **Dedupe state:** I keep keys for 7 hours. That is 10 billion x 7 / 24 = 2.9 billion keys. At 48 bytes each this is 140 GB, or 1.1 GB on each of 128 tasks at average load. A few busy hours can need up to 4 times as much, which still fits in an on-disk state store such as RocksDB.

Stored counts, at 60 bytes per row:

| Table | Rows per day | GB per day | Kept for | Total |
|---|---|---|---|---|
| Minute by ad group | 300,000 active x 1,440 = 432 million | 25.9 | 7 days | 181 GB |
| Hour by ad group | 800,000 active x 24 = 19.2 million | 1.15 | 90 days | 104 GB |
| Day by ad group | 1 million | 0.06 | 395 days | 24 GB |
| Day by campaign and segment | 300,000 x 20 = 6 million | 0.36 | 395 days | 142 GB |
| Unique user sketch, campaign and day, 3 KB each | 300,000 | 0.9 | 395 days | 356 GB |
| Unique user sketch, campaign, segment and day | 6 million | 18 at most | 90 days | 1,620 GB at most |
| Conversion ledger, 100 bytes each | 20 million | 2 | 395 days | 790 GB |

The total is about 3.2 TB, or 6.4 TB with two copies. The raw data is about 100 times larger than one copy of the hot store, so dashboards must read counts.

**Cost per day:** The storage formula is events per second x 86,400 x bytes x copies x days kept x price per GB per day. I assume 0.08 dollars per GB-month for disk, 0.023 for object storage, 0.05 per vCPU hour and 0.02 per GB of traffic between zones.

| Part | Arithmetic | Dollars per day |
|---|---|---|
| Log disk | 115,741 x 86,400 x 400 bytes x 3 copies x 3 days = 36,000 GB, x 0.08 / 30 | 96 |
| Raw archive | 316,000 GB x 0.023 / 30 | 242 |
| Clean table with fewer columns | 158,000 GB x 0.023 / 30 | 121 |
| Hot store disk | 6,434 GB x 0.08 / 30 | 17 |
| Stream job | 200 vCPU at 5,000 events per second each, x 24 x 0.05 | 240 |
| Collectors | 100 vCPU x 24 x 0.05 | 120 |
| Log brokers | 144 vCPU x 24 x 0.05 | 173 |
| Hot store servers | 192 vCPU x 24 x 0.05 | 230 |
| Batch | 10 full passes x 55.6 vCPU hours x 0.05 | 28 |
| Traffic between zones | 4,000 GB x 4 crossings x 0.02 | 320 |
| **Total** | | **about 1,590** |

A batch pass reads 10 billion events at an assumed 50,000 per second on each vCPU, which is 55.6 vCPU hours. I assume 10 passes per day, because the hourly runs touch the same days again.

The total is about 0.16 dollars per million events, or roughly 580,000 dollars per year. At an assumed revenue of 1 dollar per thousand impressions, the ads earn 9.8 million dollars per day, so reporting costs about 0.02 percent of revenue. Traffic between zones is the largest single line. I would cut it first with compressed batches and with consumers that read from a copy in their own zone.

**API:**

```text
POST /v1/events                    (ad SDKs and servers, up to 500 events per call)
  { "sent_at": "...", "events": [
      { "event_id": "i1", "type": "impression", "advertiser_id": "a1",
        "ad_token": "signed", "happened_at": "...", "schema_version": 7 } ] }
  202 after the log has stored the events. Clients retry with the same event_id.

GET /v1/reports?advertiser_id=a1&campaign_id=c1
      &from=2026-09-01&to=2026-09-30&grain=day&group_by=ad_group
      &metrics=impressions,clicks,conversions&conversion_time=ad_event
  200 { "rows": [ ... ], "time_zone": "America/Los_Angeles",
        "complete_through": "2026-09-30T17:41:00Z",
        "conversions_may_change_until": "2026-10-30" }

GET /v1/reports/reach?campaign_id=c1&from=...&to=...&group_by=segment
  200 { "rows": [ { "segment": "s1", "users": 48200, "error": "about 2%" } ],
        "complete_through": "..." }

POST /v1/report-jobs               (free-form question, runs on the lake)
  202 { "job_id": "...", "estimated_bytes": 41000000000 }
```

The signed `ad_token` holds the campaign, the ad group and the segments, so a client cannot change who gets the event. Every read checks that the caller may see the advertiser. Each response says how complete its data is, because a silent partial number looks like a real drop.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| Log topics `impressions`, `clicks`, `conversions` | hash of event_id | full event with schema version |
| `raw_events` in object storage, by receive hour | log partition and offset | exact bytes as received |
| `clean_events` lake table with snapshots, by event day, clustered by advertiser | advertiser_id, event_id | type, campaign, ad group, segments, user key, event time, received time, validity |
| `live_minute` in the hot store | advertiser, campaign, ad group, minute | impressions, clicks, job_epoch, revision |
| `batch_hour`, `batch_day` | advertiser, campaign, ad group, bucket | impressions, clicks, batch_version, plus settled conversions and value on day rows |
| `segment_day` | advertiser, campaign, segment, day | counts, batch_version |
| `reach_day` | advertiser, campaign, optional segment, day | HyperLogLog sketch |
| `conversion_ledger` | advertiser, ad event hour, conversion_id | campaign, ad group, segments, count, value, conversion time, version |

- **Dedupe key:** I use `(event_id, advertiser_id)`. Our servers issue the ids of impressions and clicks. Advertisers send their own conversion ids, and two advertisers can use the same id, so the advertiser must be part of the key.
- **Store choice:** I pick ClickHouse for the hot store. Druid and Pinot also fit. The need is fast sums over sorted columns, partition swaps and merges of sketches.
- **Sort order:** Rows sort by advertiser, campaign and time, because every dashboard query names one advertiser. I also shard by advertiser, so one report reads one shard.

**Architecture:**

```text
   web and mobile SDKs      ad servers       attribution service
            \                   |                   |
             v                  v                   |
        +----------------------------+              |
        | 1. Collectors              |              |
        |    check token and schema  |              |
        +----------------------------+              |
                      |                             |
                      v                             v
        +-----------------------------------------------+
        | 2. Kafka: impressions, clicks, conversions    |
        +-----------------------------------------------+
             |                |                    |
             v                |                    v
   +-------------------+      |          +--------------------+
   | 3. Stream job     |      |          | 4. Raw archive     |
   |  dedupe, window,  |      |          |  object storage    |
   |  count by minute  |      |          +--------------------+
   +-------------------+      |                    |
             |                |                    v
             |                |          +--------------------+
             |                |          | 5. Hourly batch    |
             |                |          |  clean, recount,   |
             |                |          |  segments, sketches|
             |                |          +--------------------+
             v                v                    |
   +------------------------------------------+    |
   | 6. Hot store                             |<---+
   |  live_minute  conversion_ledger          |    |
   |  batch_hour   batch_day  segments  reach |    v
   +------------------------------------------+  +------------------+
                      |                          | clean_events     |
                      v                          | (cold, 13 months)|
   +------------------------------------------+  +------------------+
   | 7. Query service: pick table, add, cache |---->  ad hoc jobs
   +------------------------------------------+
                      |
                      v
            advertiser dashboard
```

1. The collector checks the token and the schema, stamps the receive time and answers after the log has stored the event.
2. The log is keyed by event id. This spreads a large advertiser over all partitions and sends copies of one event to the same partition.
3. The stream job removes duplicates, counts by event minute and writes full totals every 10 seconds.
4. Every event also goes to the raw archive without changes, and nothing ever edits it.
5. Each hour a batch job merges new raw events into `clean_events` and rebuilds the hours and days that they touch.
6. A small writer puts conversion decisions straight into the ledger.
7. The query service chooses the coarsest table that can answer, adds the parts and caches the result.

**How one report avoids double counting:** The batch job records a cut time for each account. Hours before the cut come only from batch tables, and minutes after the cut come only from `live_minute`. The two ranges never overlap, so the service can add them safely. The cut usually sits about 2 hours behind now. A minute-level chart for the last 7 days always reads `live_minute` and is labeled as live.

**Deep dives:**

**1. Late events, the main trade-off:** There are two standard answers. The first keeps a time window open for late events. The second stores records and counts again at query time. I use each one where its numbers work.

| Point | Open window | Count again at query |
|---|---|---|
| Read cost | Very low | Grows with the number of events |
| Correct after a long delay | No, only inside the window | Yes, for any delay |
| State | Grows with the length of the window | None in the stream job |
| Impressions, for an advertiser with 5 percent of traffic over 30 days | One row per ad group and bucket | 489 million x 30 = 14.7 billion records, which is too slow |
| Conversions, for the same advertiser and range | A 30 day window is needed | 1 million x 30 = 30 million records, which a column store can scan |

- **Impressions and clicks:** The job shows results every 10 seconds and keeps each window open for 6 hours. The watermark trails the newest event time by 2 minutes, and it sets the `complete_through` label. I do not hold back results until the watermark passes, because that would only make the dashboard slower.
- **Events later than 6 hours:** The stream job sends them to a side output and does not count them. The hourly batch finds them by receive time and rebuilds the affected hours.
- **Conversions:** They go to the ledger, and the query adds the newest version of each one. After 40 days the ad day is settled, and queries read the total from `batch_day`. If a correction arrives after that, the batch job rebuilds that day.

**2. One conversion, step by step:** The click k1 happens at 09:00:50, and the purchase happens at 10:00:50.

- The attribution service matches the purchase to k1 and sends version 1 with the campaign, ad group, segments and click time.
- The writer puts a ledger row under ad hour 09:00 with count 1 and value 40.
- The next dashboard read adds that row to the click count for 09:00. No closed window is opened again, and no stream state was held for the hour.
- If the attribution service later credits another click, it sends version 2. The writer sets the old row to count 0 with version 2 and adds a row under the new hour. Both rows go in one batch to one shard. A reader could still see one row before the other for a moment, and the next refresh corrects it.
- The dashboard shows a note that recent conversion numbers can still rise. Without it, the last few days always look worse than they are.

If the interviewer puts attribution in scope, I would store each click under the user key for 30 days. That is 200 million x 30 = 6 billion rows, or 600 GB at 100 bytes. This belongs in a key-value store. When a conversion arrives, the service looks up the user's clicks for that advertiser and picks the last one. If the click itself is late, the hourly batch runs the match again and sends a new version.

**3. Counting each event once:** Delivery is at least once, so I make repeats harmless at each step.

- **Stream state:** The job keeps seen keys for 7 hours. An event is accepted only if it is at most 6 hours behind the watermark, so a copy that comes after its key has gone is also too late to be counted. The extra hour covers small differences in corrected device time.
- **Restart:** One checkpoint holds the log offsets, the seen keys and the open counts. A restart restores all three together.
- **Write:** The job writes the full total for a minute and never an increment. Each row carries `(job_epoch, revision)`, and the higher pair wins, so a repeat or an old job does no harm.
- **Batch:** The merge into `clean_events` checks the same key over the event day and the days beside it. The earliest received valid copy wins, so a rerun gives the same result.

**4. Which counts to build in advance:** A cube over every dimension would explode in size. I build only what the dashboard asks for most.

- The first rollup is ad group by minute, hour and day. Campaign and advertiser totals are sums over ad groups, so they need no table of their own.
- The second rollup is campaign by segment and day. It comes from the hourly batch, because live segment counts would triple the updates for a panel that few people watch minute by minute.
- Other questions run as jobs on `clean_events`. If a question becomes common, I add a rollup and fill it from the lake.
- Each free-form job has a scan limit and its own compute pool, so it cannot slow the dashboard.

**5. Segments and unique users:** Two facts here surprise many candidates.

- **Overlap:** One user can be in several segments, so segment rows must never be added to get a campaign total. The API refuses that sum and reads the campaign total from the ad group table.
- **Unique users:** Daily uniques cannot be added either, because the same person returns on many days. I store a HyperLogLog sketch per day. With 4,096 registers the standard error is 1.04 / 64 = 1.6 percent. Sketches merge by taking the maximum of each register, so a year is 365 merges of 3 KB, or about 1.1 MB.
- **Range of segment reach:** Segment sketches are kept for 90 days, and the user key also becomes unreadable after 90 days. Reach by segment is therefore limited to the last 90 days, and the API rejects a longer range. Campaign sketches cover the full 13 months.
- **Limits:** Sketches support unions well. Intersections, such as users in s1 and also in s2, have large errors, so those go to a lake job.
- **Per-user rows:** A table by advertiser, user and day would hold billions of rows per day. I do not serve it. Questions such as "how many users saw the ad 5 times" run in batch and return a histogram.
- **Privacy:** Every service that writes to the log first turns the user id into a keyed hash and encrypts that hash with a new secret for each day. The result is the user key, so the log and the raw archive hold no plain user id. The batch job decrypts the hash before it adds it to a sketch, so the same person has the same value on every day. Deleting a day's secret after 90 days makes that day's user keys unreadable, so the raw files need no edit. I also hide rows with fewer than 100 users. Someone could still compare two reports to isolate a small group, so I fix the list of allowed segment filters too.

**6. A year-long query:** A year has 525,600 minutes but only 365 days. A campaign with 10 ad groups reads 3,650 day rows. For recent dates, an edge that falls inside a day uses hour or minute rows. Hour rows are kept for 90 days and minute rows for 7 days, so the API rounds older edges to whole account days and says so. An exact older edge needs a job on `clean_events`. Storage is not the main reason for rollups. Minute rows for a year would take about 9.5 TB, which costs little, but each query would read about 1,440 times more rows. Old minute and hour partitions are dropped only after the job has checked that the coarser rows match them.

**7. Time zones:** Advertisers read reports by their own local day. A UTC day row cannot be turned into a day in India, which is 5 hours and 30 minutes ahead. The batch job therefore builds hour and day rows on the account's own clock. Minute rows stay in UTC, and they can fill any local boundary. On the two clock-change days, a local day has 23 or 25 hours, and the job must use a time zone library.

**8. Schema changes:** Old app versions keep sending old events for months.

- Events use Protobuf with a schema registry. New fields must be optional, and a field number is never used again.
- The build fails if a change breaks readers of the last 13 months of data.
- A field with a new meaning gets a new name. For example, a new rule for what counts as a viewed ad becomes a new field.
- An event that cannot be read goes to a dead-letter topic with its raw bytes, and it can be replayed after a fix.

**9. A large advertiser:** An advertiser with 5 percent of traffic sends about 23,000 events per second at peak. If one task counted them all, it would fall behind. The dedupe tasks are keyed by event id, so that load is already spread over 128 tasks. Each task keeps partial counts and sends them every 10 seconds. One ad group and minute then gets at most 128 small messages per 10 seconds, or about 13 per second. Reads are cached for 10 seconds and spread over two copies of the shard.

**10. The click version with a logging API:** I would first write down two confirmed facts, which are the query range of one year and the exact shape of the API. "Logging API" can mean an interface that I read from or one that pushes events to me.

```text
 logging API --> adapter --> own Kafka topic --> dedupe, count --> minute, hour, day
                   |  ^
                   v  |
              cursor table (one row per API shard, with a lease)
```

- **Order of steps:** The adapter reads a page, publishes it, waits until the log has stored it and then saves the cursor. A crash between the last two steps repeats a page, and dedupe by event id removes the copies. The opposite order could lose a page.
- **Missed records:** If the API pages by time, slow records can appear behind the cursor. Each read therefore goes back 10 minutes, and a nightly pass reads the full previous day again. Those repeats, and any backfill, are older than the 7 hours of keys in the stream job. They therefore go through the batch merge, which checks the event id in `clean_events`.
- **Rate:** 200 million clicks per day is about 2,300 per second, with a peak near 9,300. At 1,000 records per page, this needs 2.3 calls per second on average and 9.3 at peak.
- **Backfill:** A year is 73 billion clicks. At 50 calls per second the API would need 17 days, so I would ask the owner for a bulk export. Backfill uses its own cursor and its own rate limit.
- **No event id:** I would ask the owner to add one. A hash of user, ad and exact time is a weak fallback, because it can merge two real clicks.
- **Push instead of pull:** If the API can call us, a small receiver stores each batch in our topic before it answers. The rest stays the same.
- **What I remove:** This version needs no conversion ledger and no segment tables. The day rollup carries the year-long queries.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Lambda or kappa | Stream for fresh numbers and batch for correct ones | Two paths can disagree, so they share one library for rules | Stream only, if the log keeps enough history to replay and segment panels move to the stream |
| Late events | Windows for impressions and clicks, records for conversions | Two ways to read | Windows only, if conversions come within an hour |
| Hot store | ClickHouse with rollups | We run it ourselves | A managed warehouse, if a delay of some minutes is fine |
| Segment freshness | Hourly | Panels lag by up to 2 hours | Live, if advertisers change targeting within the hour |
| Unique users | HyperLogLog | 1.6 percent standard error | Exact counts in batch for one audited report |
| Conversion date | Date of the ad event | Past days keep changing | Conversion date, when finance matches reports to its sales records |
| Raw retention | 13 months | 242 dollars per day | Shorter, if privacy rules or the query range allow it |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The stream job stops for 1 hour | Live numbers freeze, and `complete_through` shows the old time | The log holds 417 million events at average load. Spare capacity is 884,000 per second, so recovery takes about 8 minutes. At peak load it takes about 52 minutes |
| The log is down | Collectors cannot confirm events | Servers and apps keep events on disk and retry. Collectors return 503 with a delay |
| The hot store is down | Dashboards fail | A second copy serves reads. A full rebuild comes from the lake |
| A batch run is wrong | Old days change for the worse | Each run writes a new version. A check compares totals first, and one switch returns to the old version |
| The attribution service is late | Conversions look low | The report shows its own completeness time for conversions |
| An app release sends broken events | One platform drops without a clear error | Alerts watch volume by event type, platform and app version |
| A client clock is wrong | Events land in the wrong hour | Event time is receive time minus the difference between send time and event time, and it cannot be in the future |

- **Main alerts:** These are log lag, freshness at p95, duplicate rate, late rate, dead-letter rate, checkpoint age, query time at p95 and cost per million events.
- **Accuracy check:** For each hour, I compare live and batch counts at the same receive-time cutoff. A gap above 0.1 percent opens a ticket, and a gap above 1 percent pages the owner.
- **Balance check:** Events accepted by collectors must equal events in the raw archive. Archive events must equal clean events plus duplicates plus rejected events.
- **Test events:** A test advertiser sends a known number of events through every step, all day.
- **Tests before release:** One test shuffles, repeats and delays a set of events and expects the same final counts. Another stops the job between a write and a checkpoint.

**Follow-ups:**

1. **Reports by user group:** Segments get their own daily rollup, and unique users come from sketches. Per-user tables are never served. Deep dive 5 has the details.
2. **A full year:** The query reads 365 day rows per ad group. It uses finer rows only at recent edges, because old hour and minute rows are gone.
3. **External logging API:** An adapter with a saved cursor copies events into our own topic, and dedupe removes repeated pages. Deep dive 10 covers it.
4. **A conversion one hour late:** It becomes a ledger row under the hour of the click, and the next read includes it.
5. **Cost:** The total is about 1,590 dollars per day, or 0.16 dollars per million events. Traffic between zones, the archive, the stream job and the store servers are the largest parts.
6. **An advertiser with 5 percent of events:** The counting task for its keys breaks first in a simple design. Partial counts in the dedupe tasks remove that limit.
7. **Stream job down for an hour:** Users see old numbers with an honest time label. The job reads the backlog in 8 to 52 minutes, depending on the load.
8. **Segments add up to more than the total:** This is expected, because one person can be in several segments. In the example, 3 + 2 is 5 impressions for a campaign that had 4. The page should say so next to the table.
9. **A new dimension:** I add an optional field, let old readers ignore it and add it to a new rollup. The rollup is filled back to the first day that has the field, and earlier days show "unknown".
10. **Proof that numbers are right:** I show the live and batch comparison, the balance check and the test advertiser. For one disputed number, I list the clean events behind it.
11. **India and UTC days:** A UTC day covers parts of two local days there. Day rows are therefore built on the account's own clock.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are coaching judgment.

- **Mid-level:** The candidate confirms the source and the query range first. The candidate draws the log, the stream job, the hot store and the lake, dedupes by event id and uses minute, hour and day rollups.
- **Senior:** The candidate also compares the two answers for late events with numbers and picks one for each event type. The candidate shows a cost per million events, handles the switch between live and batch data and notices that segments overlap.
- **Staff:** The candidate starts from what a number promises to the advertiser, including when it may still change. The candidate covers attribution changes, time zones, privacy limits, schema rules across teams and a safe way to undo a bad batch run. The candidate also says what to leave out of the first version.
- **Weak at any level:** The candidate draws the memorized click design and never asks about the source or the range. Another weak sign is a claim of exact unique counts at this scale without a cost.
