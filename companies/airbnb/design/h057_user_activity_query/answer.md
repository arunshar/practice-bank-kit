# h057 answer: user activity by time and region

**Short version:** Every query names one user, so the user ID is the main key. Store each user's events together, sorted by time, in an ordered key-value store that hourly batches load. For almost all users, scan the time range and filter by region in memory. Build a geohash index only for the few very heavy users. Treat access control and auditing as part of the core design, because the data is personal.

**Clarify:**

Ask these questions first, and state a default for each.

| Question | Default used here |
|---|---|
| Is each query about one user? | Yes. This decides the partition key. |
| Does region mean the place searched for, or the place where the user was? | The place searched for, and the listing location for bookings. |
| Is a region a box, a circle or a place name? | All three. The server turns each one into a polygon. |
| Does time mean the event time or the stay dates? | The event time in UTC. |
| How stale can data be? | Up to two hours, with an hourly load. |
| Who uses this? | Support and trust staff, plus a few internal tools. |
| Does "large catalog" mean listings? | Yes, 10 million listings. |

**Functional scope:** The system lists searches and bookings by user, time and region, newest first, with pages. It also exports large results as a background job.

**Out of scope:** The system does not edit bookings, rank results or report on many users at once.

**Quality targets:** Reads take 300 ms at p95 and 1 second at p99. Availability is 99.9%. Every page states how fresh the data is, and every access leaves an audit record.

**Scale:**

The source gives no numbers, so these are assumptions to confirm with the interviewer.

| Quantity | Arithmetic | Result |
|---|---|---|
| Search rows | 200M per day x 400 days | 80B rows |
| Booking rows | 1.5M per day x 2,555 days | about 3.8B rows |
| Raw size | 80B x 300 B + 3.8B x 500 B = 24 TB + 1.9 TB | about 26 TB |
| Stored size, one region | 26 TB / 3 for compression x 3 replicas | about 26 TB |
| Searches per user | 80B / 150M users | about 533 on average |
| Average search ingest | 200M / 86,400 s | about 2,300 rows/s |
| Hourly load at 3x peak | 200M / 24 x 3 = 25M rows in 10 minutes | about 42,000 rows/s |
| Lookups | 2M by people + 50M by tools = 52M per day | about 600/s, or 3,000/s at 5x peak |

These numbers lead to three conclusions.

1. **One user is small:** An average 90-day window holds about 533 x 90 / 400 = 120 searches, or 36 KB. Reading and filtering them costs very little, so most users need no spatial index.
2. **A few users are huge:** An automated account can hold a million events, which is about 300 MB. That scan takes about 3 seconds at 100 MB/s, so these users need a different path.
3. **Throughput is modest:** At peak, 3,000 lookups per second scan two kinds each. Even if every scan were as large as a search scan, 6,000 scans x 36 KB = 216 MB/s. Storage and heavy users matter more than the request rate.

New rows outnumber lookups, but they arrive as bulk files. The online path is therefore almost all reads, which fits the "read heavy" hint.

**API:**

```text
POST /v1/activity:query
  user_id      : "u42"
  kinds        : ["search", "booking"]
  start, end   : UTC timestamps, start included and end excluded
  region       : {box} or {center, radius_m} or {place_id}, optional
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

POST /v1/activity:export   returns a job_id for large results
GET  /v1/jobs/{job_id}
```

- **Why POST:** A user ID and a region are personal data. They should not appear in URLs, because proxies log URLs.
- **Page token:** It is signed. It holds the last (event_time, event_id) pair, the data version, the region version and a hash of the filters. Offsets are avoided because they get slower with depth.
- **Short pages:** A page can hold fewer items than requested when the scan budget runs out. The client continues while a token is present, so an empty page does not mean that no result exists.
- **Errors:** The service returns 400 for a bad window or polygon, 403 for no valid case, and 429 above the employee's limit.

**Data model:**

Use an ordered key-value store in the style of HBase or Bigtable. It supports range scans on a key and bulk loading of sorted files.

```text
activity          (every user)
  key   : hash2(user_id) | user_id | kind | reverse(event_time) | event_id
  search: box, center, place_id, query text, dates, guests, filters
  booking: listing_id, lat, lng, city, status, stay dates, amount,
           source_version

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

- **The hash prefix** spreads user IDs over the servers. The full user ID follows it, so one user's rows stay next to each other.
- **The reversed time** makes the newest event come first in a scan.
- **The event ID** separates two events with the same timestamp and makes reloads safe, because the same event always writes the same key.
- **Copied location:** Each booking row stores the listing location. This avoids a join against 10 million listings while filtering. It also keeps the location as it was when the user booked.
- **Listing table:** It is used only for display. At 2 KB each, 10M listings take about 20 GB, which fits in a cache. One batch read fills in the titles for a page.

**Architecture:**

```text
 WRITE PATH (hourly)

 search logs ----+
                 +--> raw lake --> batch job --> sorted files --> bulk load
 booking changes-+   (by arrival   dedupe          |                  |
                      hour)        locate          v                  v
                                   build index   checks      activity, activity_geo,
                                                               user_summary
                                                                      |
                                              publish data version <--+

 READ PATH

 internal UI --> gateway --> query service --> policy check (role, case)
 or tool         (sign-in)        |
                                  +--> region service (place to polygon)
                                  +--> user_summary --> choose a plan
                                  +--> activity or activity_geo
                                  +--> exact region filter, merge, cut page
                                  +--> listing cache (titles)
                                  +--> audit log (written before the reply)
```

**Write path, step by step:**

1. Search logs and booking changes land in the raw lake, partitioned by arrival hour. The lake is the long-term record, so the serving tables can be rebuilt from it.
2. The hourly job removes duplicates by event ID and maps merged accounts to the current user ID. When two accounts merge, the job also rewrites the older rows under the current ID and deletes the old keys. Without this step, a lookup would miss the history from before the merge.
3. It checks the coordinates and copies the listing location into each new booking.
4. It writes sorted files for all three serving tables and runs row-count and null checks.
5. It bulk loads the files with a new data version number.
6. It publishes that version only after every table is loaded. Readers ignore rows above the published version, so they never see half a batch.

**Read path, step by step:**

1. The gateway signs the employee in. The policy service checks the role, the case and the purpose.
2. The region service turns the region into a polygon with a version number.
3. The planner reads `user_summary` and picks the time scan or the geo index.
4. The service scans a bounded number of rows and applies the exact region test.
5. It merges searches and bookings by time, cuts the page and adds listing titles.
6. It writes the audit record, and then it returns the page.

**Deep dives:**

### 1. Which index, and when

The natural first idea is a geohash index for everyone. The numbers argue against it, because the user ID already narrows 84 billion rows to a few hundred.

| Plan | Used when | Work |
|---|---|---|
| Time scan | At most 20,000 of the user's events fall in the window's months | At most 20,000 x 300 B = 6 MB, or about 60 ms at 100 MB/s |
| Time scan, stopped early | The query has no region, for a user of any size | Every row matches, so the scan stops after one page |
| Geo index | The window holds more, and a given region needs at most 64 key ranges | One short scan per range, merged by time |
| Export job | A region is given, and neither limit holds | A background job over the lake |

A user is marked heavy after passing 20,000 events in total. The next batch builds the index from the lake and sets `is_heavy` in the same published version. The planner therefore never picks an index that is only partly built.

The planner skips cells that `user_summary` shows as empty. This matters for a large region, where a user may have activity in only a few cells.

### 2. Geohash, borders and exact filtering

A geohash cuts the world into cells and names each one with a short string. A longer string means a smaller cell.

| Length | Cell size in degrees (lng x lat) | Size at the equator |
|---|---|---|
| 2 | 11.25 x 5.625 | about 1,250 x 625 km |
| 3 | 1.406 x 1.406 | about 157 x 156 km |
| 4 | 0.352 x 0.176 | about 39 x 19.5 km |

- **Cells are only a coarse filter:** Find every cell that touches the region, scan those cells, and then test each row against the real polygon. The second test removes false matches.
- **A single prefix is not safe:** At latitude 48.8566, the points at longitude -0.001 and 0.001 are about 150 m apart. Their geohashes are `gbxvzy` and `u08jbn`, which share no prefix. A covering set of cells handles this case, and one shared prefix does not.
- **Special regions:** Split a box that crosses longitude 180 into two boxes. Near the poles, cells get narrow, so the 64-range limit protects the service.

H3 or S2 cells would also work, and S2 cells vary less in size. Geohash is enough here, because the exact test decides the result.

### 3. A search is an area

A booking is one point, so it goes in one level-4 cell. A search has a map box, and indexing only its center would miss overlaps.

Store each search at the finest level (4, 3 or 2) whose cell is at least as wide and as tall as the box. A box of that size touches at most 4 cells, so one search creates at most 4 index rows. A larger box goes in a single `world` cell.

The query must then look at every level. For a city box of 0.3 x 0.3 degrees:

- Level 4 needs at most 2 x 3 = 6 cells.
- Level 3 needs at most 4 cells, and level 2 needs at most 4 cells.
- The `world` cell adds 1 more.

The total is at most 15 short scans for searches, and at most 6 for bookings. A search can appear in several cells, so the merge step drops repeated event IDs.

The label `contained` means that the whole search box lies inside the region. The default also returns overlaps, because an investigator would rather see a broad search than miss it.

### 4. Pages that stay correct

- **Order:** Sort by event time, newest first, and then by event ID, ascending. This matches the key order inside each kind, and it has no ties.
- **Stable view:** The token pins the data version. A batch that lands between page 1 and page 2 cannot shift the results. The store keeps recent cell versions, and a token expires after 24 hours.
- **Bounded work:** Each request scans at most 20,000 rows. `scanned_through` tells the employee how far back the search has gone.

### 5. Late events and changing bookings

- **Late events:** The lake is partitioned by arrival, so a late event joins the next batch and takes its true place by event time. `data_complete_through` covers received data only, and the UI should say so.
- **Status changes:** The key uses the booking creation time, which never changes. A cancellation therefore overwrites the same row. The job compares `source_version` and drops an older update that arrives late.
- **Reruns:** Keys are fixed by the event, so running a batch again gives the same rows.

### 6. Privacy and access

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
| Key by user, then time | One range scan answers most queries | It cannot answer questions across users | Add a second store for those questions |
| Geo index for heavy users only | It saves up to 4 extra rows per search for most users | There are two read plans to test | Index everyone if most queries hit large users |
| Hourly batch | It is cheap, simple and easy to rerun | Data is up to two hours old | Add a stream when fraud work needs fresh data |
| Copy the location into the booking | No join while filtering | The copy can differ from today's listing | Keep it, because history should not change |
| Refuse when audit is down | No access goes unrecorded | The tool stops during an audit outage | Keep it, and make the audit log highly available |

**Other stores that could work:**

- **PostgreSQL with PostGIS:** This is a good choice for a first version or a much smaller history. At 84 billion rows, the team would have to run many shards by hand.
- **Cassandra:** It works with a partition per user and quarter. The buckets limit partition size, but a long window must then read several partitions.
- **Elasticsearch:** It combines time, shape and text filters well. It costs more memory and disk for data that is nearly always read by user.
- **A warehouse or ClickHouse:** It fits reports across users. It is a weaker fit for thousands of small lookups per second.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The batch is late or fails | Data gets older, but reads still work | Keep serving the last version, show its time, and alert when it is over two hours old |
| Bad input data | Wrong or missing rows | Stop before publishing when counts move too far from the usual level |
| A bad version is published | Employees see wrong data | Return to the previous version number, then rebuild from the lake |
| A storage server dies | Some key ranges pause briefly | Another server takes over the range, and clients retry once with jitter |
| Bulk load slows reads | p99 rises every hour | Limit load speed and schedule compaction away from peak hours |
| One heavy user is read repeatedly | One server gets hot | Apply the row budget, limit calls per user ID, and read from replicas |
| The listing cache is down | Titles are missing | Return the stored booking fields without titles |
| The policy or audit service is down | No access can be approved or recorded | Refuse the request and page the owner |

**Watch these signals:**

- Data age, batch run time, and rows in compared with rows out.
- Latency at p50, p95 and p99, split by plan.
- Rows scanned for each row returned. A rising value means that the plan or the threshold is wrong.
- Export rate and the number of heavy users.
- Refused requests and unusual access patterns.

**Correctness check:** Each day, sample queries and compare the service with a full scan of the lake at the same data version. The heavy path must return the same rows as the time scan. This finds border mistakes that normal metrics do not show.

**Follow-ups:**

These are practice items, because the source reports none.

1. **What if one account has a million events?** The planner uses the geo index and the non-empty cell list. If the region still needs too many ranges, the request becomes an export job.
2. **What about points near a cell border?** Scan every cell that touches the region, and then run the exact test. Never rely on one shared prefix.
3. **What if data must be one minute old?** Add a stream that writes recent events to a small store with a two-day lifetime. Reads merge both stores and drop repeated event IDs. The batch remains the source of truth.
4. **Which users were active in a region last week?** Build a separate table keyed by day, cell and shard, with user IDs as values. The user-first table would need a full scan. This query is more sensitive, so it needs stricter approval.
5. **How do you delete a user?** Block reads at once, delete the serving rows, rewrite the lake files, and keep the ID on the list that rebuilds apply.
6. **How do you stop curious employees?** Combine an open case, a purpose, masked fields, rate limits and reviewed audit logs.
7. **What if a booking changes?** The same key is overwritten when the source version is newer. Add a separate history table if staff need every past status.
8. **How do you serve several countries?** Keep each user's data in the home region that the law requires. Route the query there and avoid copying rows elsewhere.

**How to spend the 60 minutes:** Use about 8 minutes for questions, 5 for numbers, 7 for the API and data model, 10 for the diagram, 20 for deep dives and 10 for failures and questions. Reports about the process say that the interviewer steers the talk, so change this plan when they do.

**What a strong answer shows at each level:**

The source shows no level for this question, so this is a coaching estimate.

- **Mid level:** The candidate picks a user-first key, explains a geohash, adds an exact filter and draws a batch pipeline. They may need a hint about cell borders.
- **Senior level:** The candidate asks what region means for a search. They use numbers to show that most users need no spatial index. They cover heavy users, stable pages, changing bookings and access control without a hint.
- **Staff level:** The candidate also covers deletion across every copy, rollback of a data version, daily correctness checks and rules for who may use the tool. They say which parts to build first and which to delay.

**Common mistakes:**

- Making geohash the main key, which spreads one user's rows across the whole store.
- Treating a search as a point without saying so.
- Adding a streaming system although batch freshness is acceptable.
- Leaving out privacy until the interviewer asks.
