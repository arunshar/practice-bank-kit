# h057 answer: user activity by time and region

**Short version:** Keep two copies of the events and one summary table. The first copy is keyed by user and then time, and it answers lookups. The second copy is partitioned by day and sorted by geohash, and it answers region sweeps. A roll-up table holds the count and the sum for each region and hour, and it answers dashboards. One stream job writes all three from the same log, a minute at a time, so new data appears well inside the 5-minute limit. Treat access control and auditing as part of the core design, because the data is personal.

**Clarify:**

The prompt leaves out details on purpose, so ask these questions first, and state a default for each. The first three decide the layout.

| Question | Default used here |
|---|---|
| Do most queries name a user or a region? | Most lookups name a user. Aggregations name only a region, so both layouts are needed. |
| Are queries interactive or batch? | Lookups and dashboards are interactive. Wide sweeps may take several seconds. |
| Which groups and measures do the aggregates need? | Count and sum of amounts, by region and hour, day or month. |
| Does region mean the place searched for, or the place where the user was? | The place searched for, and the listing location for bookings. |
| Is a region a box, a circle or a place name? | All three. The server turns each one into a polygon. |
| Does time mean the event time or the stay dates? | The event time in UTC. |
| How stale can data be? | Up to 5 minutes, which is the reported limit. |
| Who uses this? | Support and trust staff, plus a few internal tools. |
| Does "large catalog" mean listings? | Yes, 10 million listings. |

**Functional scope:** The system lists searches and bookings by user, time and region, newest first, with pages. It returns the count and the sum of amounts for each region and time bucket. It also exports large results as a background job.

**Out of scope:** The system does not edit bookings, rank results or offer free-form SQL over personal data.

**Quality targets:** Lookups take 300 ms at p95 and 1 second at p99. Dashboards take up to 1 second, and wide sweeps take up to 5 seconds. New events are visible within 5 minutes. Availability is 99.9%. Every page states how fresh the data is, and every access leaves an audit record.

**Scale:**

The source gives tens of terabytes, a lookup time below 1 second and a delay of up to 5 minutes. The other numbers are assumptions to confirm with the interviewer.

| Quantity | Arithmetic | Result |
|---|---|---|
| Search rows | 200M per day x 400 days | 80B rows |
| Booking rows | 1.5M per day x 2,555 days | about 3.8B rows |
| Raw size | 80B x 300 B + 3.8B x 500 B = 24 TB + 1.9 TB | about 26 TB |
| User-first copy | 26 TB / 3 for compression x 3 replicas | about 26 TB |
| Region-first copy, fewer columns | 83.8B rows x 100 B / 4 for compression x 3 replicas | about 6.3 TB |
| Roll-up rows | 200,000 active cell and kind pairs per hour x 24 x 400 days | 1.9B rows, or 77 GB at 40 B |
| Searches per user | 80B / 150M users | about 533 on average |
| Average search ingest | 200M / 86,400 s | about 2,300 rows/s |
| One-minute batch at 3x peak | 2,315 x 3 x 60 s | about 417,000 rows |
| Lookups | 2M by people + 50M by tools = 52M per day | about 600/s, or 3,000/s at 5x peak |

These numbers lead to five conclusions.

1. **One user is small:** A typical one-week lookup reads about 533 x 7 / 400 = 9 searches. Even a 90-day window holds only about 120, or 36 KB. Reading and filtering them costs very little, so most users need no spatial index.
2. **A few users are huge:** An automated account can hold a million events, which is about 300 MB. That scan takes about 3 seconds at 100 MB/s, so these users need a different path.
3. **Throughput is modest:** At peak, 3,000 lookups per second scan two kinds each. Even if every scan were as large as a search scan, 6,000 scans x 36 KB = 216 MB/s. Storage and heavy users matter more than the request rate.
4. **One layout is not enough:** In the user-first copy, a region query has to read all 84 billion rows. In a layout that is partitioned by day, one user's week sits somewhere inside 1.4 billion rows.
5. **The roll-up pays for itself:** It has about 44 times fewer rows than the events. One week of the whole world is 200,000 x 168 = 33.6M rows, or 1.3 GB. A country with 5% of the activity needs 1.7M rows, or 67 MB.

New rows outnumber lookups, at about 2,300 against 600 per second. One stream job does the live writes in batches, and the nightly job corrects them. Every request from a person or a tool is a read, which fits the "read heavy" hint.

**API:**

```text
POST /v1/activity:query
  user_id      : "u42"
  kinds        : ["search", "booking"]
  start_ts, end_ts : UTC timestamps, start included and end excluded
  region       : {box}, which is the reported geo_bbox, or {center, radius_m} or {place_id}, optional
  match        : "overlaps" (default) or "contained"
  case_id      : "case_981"
  purpose      : "fraud_review"
  page_size    : 50, maximum 200
  page_token   : opaque, optional

200 OK
  items[]                : event_id, kind, event_time, match, summary fields
  next_page_token        : absent only when the scan has finished
  scanned_through        : oldest event time examined so far
  data_complete_through  : time up to which received data is loaded

POST /v1/activity:aggregate
  region       : {box} or {place_id}
  start_ts, end_ts, bucket : "hour" | "day" | "month"
  kinds        : ["booking"]
  exact        : true (default) or false to snap a box to whole cells
  -> rows[] {bucket_start, kind, count, sum_amount_usd}, data_complete_through

POST /v1/activity:export   returns a job_id for large results
GET  /v1/jobs/{job_id}
```

- **Why POST:** A user ID and a region are personal data. They should not appear in URLs, because proxies log URLs.
- **Page token:** It is signed. It holds the last (event_time, event_id) pair, the published batch number, the region version and a hash of the filters. Offsets are avoided because they get slower with depth.
- **Short pages:** A page can hold fewer items than requested when the scan budget runs out. The client continues while a token is present, so an empty page does not mean that no result exists.
- **Errors:** The service returns 400 for a bad window or polygon, 403 for no valid case, and 429 above the employee's limit.
- **Aggregates:** They need the analyst role and no case, because they name no user. In production the reply hides any bucket that holds fewer than 10 distinct users, so nobody can use a tiny box to follow one person. The example in the question leaves this rule out. The roll-up rows keep a small sketch of user IDs for this check.

**Data model:**

Use two stores. An ordered key-value store in the style of HBase or Bigtable holds the user-first copy, because it supports range scans on a key. A columnar store such as ClickHouse holds the region-first copy and the roll-up. The source names Elasticsearch or ClickHouse for the interactive path and a warehouse such as BigQuery or Snowflake for analytics. Here the raw lake and the warehouse tables on it play the analytics part.

```text
activity          (every user, user-first copy)
  key   : hash2(user_id) | user_id | kind | reverse(event_time) | event_id
  search: box, center, place_id, query text, dates, guests, filters
  booking: listing_id, lat, lng, geohash7, city, status, stay dates,
           amount_usd, source_version

activity_by_region   (every event, region-first copy, columnar)
  partition : event day
  sort      : kind, geohash7, event_time, user_id, event_id
  columns   : lat, lng, country_id, market_id, amount_usd, status

region_hour       (roll-up, columnar)
  partition : month
  sort      : kind, area_type, area_id, hour, batch_no
  area      : a geohash of length 5, a market or a country
  values    : event_count, canceled_count, sum_amount_usd, user sketch

activity_geo      (heavy users only)
  key   : hash2(user_id) | user_id | kind | level | geohash
          | reverse(event_time) | event_id
  value : a copy of the filter and summary fields

user_summary
  key   : user_id
  value : count per kind and month, is_heavy, and for heavy users
          the count per non-empty level-3 cell

listing           (cache of the catalog)
  key   : listing_id        value : title, photo, current state

audit_log         (append only, separate owner)
  who, when, case_id, purpose, user_id, filters, result count
```

- **Geohash and raw point:** Every event stores a geohash of length 7 and also the raw latitude and longitude. The geohash finds candidates, and the raw point decides. For a search, both belong to the center of the map box.
- **The hash prefix** spreads user IDs over the servers. The full user ID follows it, so one user's rows stay next to each other.
- **The reversed time** makes the newest event come first in a scan.
- **The event ID** separates two events with the same timestamp and makes reloads safe, because the same event always writes the same key.
- **Copied location:** Each booking row stores the listing location. This avoids a join against 10 million listings while filtering. It also keeps the location as it was when the user booked.
- **Listing table:** It is used only for display. At 2 KB each, 10M listings take about 20 GB, which fits in a cache. One batch read fills in the titles for a page.

**Architecture:**

```text
 WRITE PATH (every minute)

 search events --+                        +--> activity (user-first)      --+
                 +--> event log --> stream job                              |
 booking changes-+  (Kafka)   |   dedupe  +--> activity_by_region (day,   --+
                              |   locate  |    then geohash)                |
                              |   geohash +--> region_hour (roll-up)      --+
                              v                                             |
                      raw lake + warehouse         publish batch number <---+
                              |
                              +--> nightly job: rebuild roll-ups, heavy-user
                                   index, summaries, and compare counts

 READ PATH

 internal UI --> gateway --> query service --> policy check (role, case)
 or tool         (sign-in)        |
                                  +--> region service (place to polygon)
                                  |
                                  |  aggregation
                                  +--> region_hour, plus border cells
                                  |    from activity_by_region
                                  |  lookup
                                  +--> user_summary --> choose a plan
                                  +--> activity or activity_geo
                                  +--> exact region filter, merge, cut page
                                  +--> listing cache (titles)
                                  +--> audit log (written before the reply)
```

**Write path, step by step:**

1. Search events and booking changes enter an event log such as Kafka. A copy goes to the raw lake, partitioned by arrival hour. The lake is the long-term record, so the serving tables can be rebuilt from it.
2. The stream job takes one minute of events at a time. It removes duplicates by event ID and maps merged accounts to the current user ID. When two accounts merge, a separate job rewrites the older rows under the current ID and deletes the old keys. Without this step, a lookup would miss the history from before the merge.
3. It checks the coordinates, copies the listing location into each new booking, and computes the geohash, the market and the country.
4. It writes the batch to both copies and to the roll-up, with the batch number on every row.
5. It publishes the batch number only after all three writes succeed. Readers ignore rows above the published number, so they never see half a batch, and both copies show the same data.
6. Each night a batch job recomputes the roll-ups and `user_summary` from the lake and compares them with the live tables.

**Freshness budget:** An event waits up to 60 seconds for its batch. Processing takes about 30 seconds and the writes about 30 more. A new event is therefore visible after about 2 minutes, and one failed batch can be retried inside the 5-minute limit. The team gets an alert when the delay passes 5 minutes.

**Read path, step by step:**

These steps describe a lookup. Deep dive 2 describes an aggregation.

1. The gateway signs the employee in. The policy service checks the role, the case and the purpose.
2. The region service turns the region into a polygon with a version number.
3. The planner reads `user_summary` and picks the time scan or the geo index.
4. The service scans a bounded number of rows and applies the exact region test.
5. It merges searches and bookings by time, cuts the page and adds listing titles.
6. It writes the audit record, and then it returns the page.

**Deep dives:**

### 1. User first, region first, or both

This is the trade-off that the source asks for, so be able to sketch it in under 4 minutes.

| Layout | One user, one week | One country, one week, all users |
|---|---|---|
| Key: user, then time | About 9 searches in one short scan | A scan of all 84 billion rows |
| Partition: day. Sort: geohash, then time and user | A search through the region's rows of 7 days, up to 1.4 billion searches | About 70M searches, when the country has 5% of them |
| Both copies | Fast, from the first copy | Fast, from the second copy |

- **If most queries name a user,** keep only the user-first copy and run sweeps in the warehouse.
- **If most queries name a region,** keep only the region-first copy.
- **If both matter, as here,** pay for the second copy. It adds about 6.3 TB to 26 TB.

**Keeping both copies equal:** The source suggests writing both at the same time in one request. That makes each write wait for the slower store, and it fails when either store is down. I let one stream job write both from the same log batch and publish the batch number at the end. The copies lag by a minute or two, and the 5-minute limit allows that.

**Order of pruning in the region-first copy:** The source expects the date first, then the geohash, then the user.

1. **Date:** One week is 7 of 400 daily partitions, so 80 billion searches become 1.4 billion. The store skips the other partitions without opening them.
2. **Geohash:** The rows inside each partition are sorted by geohash. A country with 5% of the activity leaves 70 million rows.
3. **User and the exact test:** The last filter runs on the rows that are left. Reading 30 bytes from each of 70 million rows is 2.1 GB. Ten servers that each read 1 GB per second need about 0.2 seconds.

The date comes first because every query has a time window and because whole partitions are easy to skip and to delete when they get old. The daily size also fits, since one day holds about 200 million searches.

### 2. Aggregates by region and time

A dashboard must not read raw events. The roll-up `region_hour` holds one row for each area, hour and kind, with the count and the sum.

- **Named regions:** The stream job gives each event its market and country, and it adds the event to those roll-up rows too. A query for France and a month of 31 days reads 744 hourly rows for each kind once the partial rows are merged, and the result is exact.
- **Free boxes:** Cover the box with geohash cells of length 5. Add up the cells that lie fully inside from the roll-up. For the cells on the border, read the raw events from `activity_by_region` and test each point. With `exact=false` the border cells count as a whole, which is faster and slightly wrong.
- **Larger buckets:** Days and months are sums of hours. This works for counts and sums. It does not work for a number of distinct users, so that value uses a mergeable sketch and is approximate.
- **Safe retries:** An increment is not safe to repeat. Each batch therefore writes its own partial row, and the batch number is part of the key. A retry overwrites the same partial row. Reads add the partial rows, and a background merge combines the ones that are already published.
- **Cancellations:** The job reads the old booking row and writes a change to the booking's first hour and area. The change is minus the old amount in `sum_amount_usd` and plus one in `canceled_count`.
- **Searches:** A search covers an area, but it is counted once, at the center of its box. Otherwise one wide search would add to hundreds of cells.

### 3. Which index for a lookup, and when

The natural first idea is to use a geohash index for every lookup. The numbers argue against it, because the user ID already narrows 84 billion rows to a few hundred.

| Plan | Used when | Work |
|---|---|---|
| Time scan | At most 20,000 of the user's events fall in the window's months | At most 20,000 x 300 B = 6 MB, or about 60 ms at 100 MB/s |
| Time scan, stopped early | The query has no region, for a user of any size | Every row matches, so the scan stops after one page |
| Geo index | The window holds more, and a given region needs at most 64 key ranges | One short scan per range, merged by time |
| Export job | A region is given, and neither limit holds | A background job over the lake |

A user is marked heavy after passing 20,000 events in total. The nightly job builds the index from the lake and sets `is_heavy` in the same published batch. From then on the stream job also writes that user's new rows to the index. The planner therefore never picks an index that is only partly built.

The planner skips cells that `user_summary` shows as empty. This matters for a large region, where a user may have activity in only a few cells.

### 4. Geohash, borders and exact filtering

A geohash cuts the world into cells and names each one with a short string. A longer string means a smaller cell.

| Length | Cell size in degrees (lng x lat) | Size at the equator |
|---|---|---|
| 2 | 11.25 x 5.625 | about 1,250 x 625 km |
| 3 | 1.406 x 1.406 | about 157 x 156 km |
| 4 | 0.352 x 0.176 | about 39 x 19.5 km |
| 5 | 0.0439 x 0.0439 | about 4.9 x 4.9 km |
| 6 | 0.0110 x 0.0055 | about 1.2 x 0.6 km |
| 7 | 0.00137 x 0.00137 | about 150 x 150 m |

A prefix of length 4 or 5 suits a city or a metro area. A length of 6 or 7 suits a neighborhood or a block. I store length 7, and a shorter prefix of the same string gives every larger cell.

- **Cells are only a coarse filter:** Find every cell that touches the region, scan those cells, and then test each row against the real polygon. The second test removes false matches.
- **A single prefix is not safe:** At latitude 48.8566, the points at longitude -0.001 and 0.001 are about 150 m apart. Their geohashes are `gbxvzy` and `u08jbn`, which share no prefix. A covering set of cells handles this case, and one shared prefix does not.
- **Special regions:** Split a box that crosses longitude 180 into two boxes. Near the poles, cells get narrow, so the 64-range limit protects the service.

**Geohash, quadtree or R-tree:**

| Index | Strength | Weakness | Where it fits |
|---|---|---|---|
| Geohash prefix | It is only a string, so any sorted or partitioned store can use it. Nothing has to be rebalanced. | Cells have a fixed size, so a dense city cell is heavy and a sea cell is empty. A region needs several ranges. | A huge append-only history that is spread over many servers |
| Quadtree | It splits only where there is data, so each leaf holds a similar number of points. | The tree is a separate structure that someone must store, split and keep in step with the data. | An in-memory service with uneven density |
| R-tree | It stores rectangles, so it handles the map box of a search directly. | Inserts are more expensive, rectangles can overlap, and it is hard to spread over servers. | One database with fewer rows, such as PostgreSQL with PostGIS |

I choose the geohash here, because it needs no new storage engine. H3 or S2 cells would also work, and S2 cells vary less in size. The exact test decides the result in every case.

### 5. A search is an area

This part concerns the heavy-user index `activity_geo`. A booking is one point, so it goes in one level-4 cell. A search has a map box, and indexing only its center would miss overlaps.

Store each search at the finest level (4, 3 or 2) whose cell is at least as wide and as tall as the box. A box of that size touches at most 4 cells, so one search creates at most 4 index rows. A larger box goes in a single `world` cell.

The query must then look at every level. For a city box of 0.3 x 0.3 degrees:

- Level 4 needs at most 2 x 3 = 6 cells.
- Level 3 needs at most 4 cells, and level 2 needs at most 4 cells.
- The `world` cell adds 1 more.

The total is at most 15 short scans for searches, and at most 6 for bookings. A search can appear in several cells, so the merge step drops repeated event IDs.

The label `contained` means that the whole search box lies inside the region. The default also returns overlaps, because an investigator would rather see a broad search than miss it.

### 6. Pages that stay correct

- **Order:** Sort by event time, newest first, and then by event ID, ascending. This matches the key order inside each kind, and it has no ties.
- **Stable view:** The token pins the published batch number. A batch that lands between page 1 and page 2 cannot shift the results. The store keeps recent cell versions, and a token expires after 24 hours.
- **Bounded work:** Each request scans at most 20,000 rows. `scanned_through` tells the employee how far back the search has gone.

### 7. Late events and changing bookings

- **Late events:** A late event joins the next batch and takes its true place by event time. It may therefore change an old day in the region-first copy and in the roll-up. `data_complete_through` covers received data only, and the UI should say so.
- **Status changes:** The key uses the booking creation time, which never changes. A cancellation therefore overwrites the same row. The job compares `source_version` and drops an older update that arrives late.
- **Reruns:** Keys are fixed by the event, so running a batch again gives the same rows.
- **Duplicates:** The stream job remembers the event IDs of the last 24 hours. At 16 bytes each, 200M IDs take 3.2 GB. An older duplicate overwrites the same row in the user-first copy, and the nightly rebuild corrects the roll-up.

### 8. Privacy and access

This system shows where a person planned to travel. Misuse by an employee is a main risk.

- **Access:** Require a role, an open case that names this user, and a purpose. Tools get their own identities and narrow scopes.
- **Least detail:** Show the city by default and hide the exact address and the amount. A stronger role can reveal them, and that action is also recorded.
- **Audit:** Write the audit record before returning data. If the audit log is down, refuse the request.
- **Abuse checks:** Limit lookups per employee, and alert on unusual patterns such as many users with no case activity.
- **Deletion:** Add the user to a block list that every read checks, so the data disappears at once. Then delete the serving rows and rewrite the lake files on a schedule. Rebuilds must apply the same list, or the data would come back.
- **Legal hold:** A hold can pause deletion. Legal owners decide that rule.

**Trade-offs:**

| Choice | Benefit | Cost | When to change it |
|---|---|---|---|
| Two copies of the events | Each kind of query reads few rows | About 6.3 TB more storage and a second store to run | Drop one copy if nearly all queries are of one kind |
| Roll-up by area and hour | Dashboards read millions of rows and not billions | New measures need a backfill, and cancellations need corrections | Add another roll-up when a measure is asked for often |
| Geo index for heavy users only | It saves up to 4 extra rows per search for most users | There are two read plans to test | Index everyone if most queries hit large users |
| One-minute batches from a log | Data is about 2 minutes old, and a failed batch can be repeated | A stream job has to run all day | Use an hourly batch if the business accepts data that is two hours old |
| Copy the location into the booking | No join while filtering | The copy can differ from today's listing | Keep it, because history should not change |
| Refuse when audit is down | No access goes unrecorded | The tool stops during an audit outage | Keep it, and make the audit log highly available |

**Other stores that could work:**

- **PostgreSQL with PostGIS:** This is a good choice for a first version or a much smaller history. At 84 billion rows, the team would have to run many shards by hand.
- **Cassandra:** It works with a partition per user and quarter. The buckets limit partition size, but a long window must then read several partitions.
- **Elasticsearch:** The source names it for the interactive path. It combines time, shape and text filters well. It costs more memory and disk for lookups that are nearly always by user.
- **ClickHouse for everything:** One store could hold all three tables, and the lookups would use a table sorted by user and time. This is simpler to run. Check first that it can serve 3,000 small lookups per second.
- **A warehouse alone:** BigQuery or Snowflake fits the sweeps. It is a weaker fit for thousands of small lookups per second.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The stream job is late or stops | Data gets older, but reads still work | Keep serving the last published batch, show its time, and alert when it is over 5 minutes old. The log keeps the events until the job resumes |
| One copy accepts a batch and the other fails | The copies would differ | Do not publish the batch number. Repeat the batch, since every write has a fixed key |
| The roll-up drifts from the raw events | Dashboards show wrong totals | The nightly rebuild compares both, replaces wrong hours and alerts the team |
| Bad input data | Wrong or missing rows | Stop before publishing when counts move too far from the usual level |
| A bad batch is published | Employees see wrong data | Return to the previous batch number, then rebuild from the lake |
| A storage server dies | Some key ranges pause briefly | Another server takes over the range, and clients retry once with jitter |
| Writes or merges slow the reads | p99 rises | Limit the write speed and schedule compaction away from peak hours |
| One heavy user is read repeatedly | One server gets hot | Apply the row budget, limit calls per user ID, and read from replicas |
| The listing cache is down | Titles are missing | Return the stored booking fields without titles |
| The policy or audit service is down | No access can be approved or recorded | Refuse the request and page the owner |

**Watch these signals:**

- Data age, batch run time, and rows in compared with rows out for each table.
- Latency at p50, p95 and p99, split by lookup, dashboard and sweep.
- Rows scanned for each row returned. A rising value means that the plan or the threshold is wrong.
- Export rate and the number of heavy users.
- Refused requests and unusual access patterns.

**Correctness check:** Each day, sample queries and compare the service with a full scan of the lake at the same batch number. The heavy path must return the same rows as the time scan. This finds border mistakes that normal metrics do not show.

**Follow-ups:**

The source expects the first two. The others are practice items.

1. **How do you index the location?** Store a geohash of length 7 and the raw point. Use prefixes to find candidate cells, and test the raw point for the exact answer. I compare it with a quadtree and an R-tree, and I choose the geohash because it works in any sorted store.
2. **Which filter comes first?** In the region-first copy, the date partition comes first, then the geohash, then the user. In the user-first copy, the user comes first and the time second.
3. **What if one account has a million events?** The planner uses the geo index and the non-empty cell list. If the region still needs too many ranges, the request becomes an export job.
4. **What about points near a cell border?** Scan every cell that touches the region, and then run the exact test. Never rely on one shared prefix.
5. **What if data must be a few seconds old?** Write each event to a small recent store as soon as it arrives, and keep it there for one day. Lookups merge both stores and drop repeated event IDs. The one-minute batches remain the source for everything older.
6. **Which users were active in a region last week?** Read the distinct user IDs from `activity_by_region`, with 7 daily partitions and the cells of the region. The user-first copy would need a full scan. This query returns people and not totals, so it needs stricter approval than an aggregate.
7. **How do you delete a user?** Block reads at once, delete the rows in both copies, rewrite the lake files, and keep the ID on the list that rebuilds apply. The roll-up holds no user IDs in plain form, and legal owners decide whether the old totals may stay.
8. **How do you stop curious employees?** Combine an open case, a purpose, masked fields, rate limits and reviewed audit logs.
9. **What if a booking is canceled?** In the user-first copy, the same key is overwritten when the source version is newer. In the roll-up, the job subtracts the old amount from the original hour and area. Add a separate history table if staff need every past status.
10. **What if data must stay in its region?** Keep each user's data in the home region that the law requires. Route the query there and avoid copying rows elsewhere.

**How to spend the 60 minutes:** Use about 8 minutes for questions, 5 for numbers, 7 for the API and data model, 10 for the diagram, 20 for deep dives and 10 for failures and questions. Reports say that the interviewer steers the talk, so change this plan when they do.

**What a strong answer shows at each level:**

The source shows no level for this question, so this is a coaching estimate.

- **Mid level:** The candidate asks who queries and how, picks a user-first key, explains a geohash, adds an exact filter and draws an ingest pipeline. They may need a hint about cell borders or about the roll-up.
- **Senior level:** The candidate sketches the two copies and the roll-up quickly, and explains the pruning order with numbers. They ask what region means for a search. They cover heavy users, stable pages, canceled bookings in the totals and access control without a hint.
- **Staff level:** The candidate also covers deletion across every copy, rollback of a bad batch, daily correctness checks and rules for who may use the tool. They say which parts to build first and which to delay.

**Common mistakes:**

- Making geohash the only key, which spreads one user's rows across the whole store.
- Starting to draw before asking whether queries name a user or a region.
- Serving dashboards from raw events.
- Treating a search as a point without saying so.
- Choosing an hourly or daily load, which misses the 5-minute target.
- Leaving out privacy until the interviewer asks.
