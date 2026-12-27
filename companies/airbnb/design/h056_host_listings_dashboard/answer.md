# h056: Speed up the host listings page with totals per listing, design answer

The source gives no scale, schema or targets. The numbers here are assumptions made for practice, so say your own aloud and confirm them.

**Main idea:** Measure first, because 100 listings is a small amount of data and a page that is slow at that size probably has a bad query pattern. Replace the queries per listing with one grouped query. Then add a table of booked nights keyed by host and date, with monthly totals on top. Add a cache last, because hosts can pick any range and many ranges will miss it.

**A plan for 45 minutes:** Spend 5 minutes on questions, 8 on diagnosis, 5 on the query fix, 12 on the new schema and its updates, 10 on deep dives, and 5 on rollout and monitoring.

**Clarify:**

| Question | Choice here |
|---|---|
| What does slow mean, and for whom? | p99 is several seconds for hosts with more than 100 listings. Small hosts are fine. |
| What counts as a booked night? | A confirmed or completed stay on that date counts. Cancelled stays do not. |
| What is the average price? | It is booked value divided by booked nights, without fees and taxes. |
| Do stays that cross the range count? | Only their nights inside the range count. |
| How fresh must the numbers be? | One minute is enough, and the page shows the time of its data. |
| Which ranges can the host pick? | Any range up to 366 days is allowed, in the past or the future. |
| Does the host sort by the totals? | Yes. This matters because sorting needs the totals of every listing. |
| Is this page used for payouts or tax? | No. Those come from the ledger, so a one minute delay is safe here. |

**Scale:**

*Traffic.* Assume 5 million hosts and 1 million page views per day.

- Reads are 1,000,000 / 86,400, which is about 12 per second. A peak of ten times that is about 120 per second.
- Assume 500 million booked nights per year and 4 nights per stay. That gives 125 million reservations per year, or about 4 per second.
- With changes and cancellations at half of that again, writes are about 6 events per second, or 60 at peak.
- Each event touches about 4 nights, so the peak is about 240 night rows per second. This is a small write load.

*One request for a host with 100 listings.* Assume 60% occupancy.

| Range | Night rows read | Size at 60 bytes per row |
|---|---|---|
| 31 days | 100 x 31 x 0.6 = 1,860 | about 112 KB |
| 365 days | 100 x 365 x 0.6 = 21,900 | about 1.3 MB |

*Storage.* 500 million rows x 60 bytes is 30 GB per year. Allow three times that for indexes and overhead, so plan for about 90 GB per year.

The conclusion is that the data for one request is tiny. The current page must be doing far more work than the answer needs.

**Diagnosis:**

Follow this order, and change nothing until the trace shows where the time goes.

1. **Split the latency by listing count:** Plot p50 and p99 against the number of listings. A straight line suggests work that repeats for each listing.
2. **Trace one slow request:** Separate the browser, network, service and database time. Count the queries in the request.
3. **Read the query plan:** Run `EXPLAIN (ANALYZE, BUFFERS)` with a large host's id. Compare the rows read with the rows returned.
4. **Check the shared causes:** Look at lock waits, connection pool waits, stale planner statistics and replica load.

| Likely cause | Evidence | Fix |
|---|---|---|
| Queries run once per listing (N+1) | The query count is about 2 x listings + 1. | Use one grouped query. |
| The date filter runs in the application | The database returns years of history. | Filter in SQL. |
| No index matches listing and date | The plan reads many rows and discards most. | Add a covering index. |
| Raw rows travel to the service | The response from the database is large. | Aggregate in SQL. |
| The page draws every listing at once | Browser time grows and server time does not. | Page the list and load photos lazily. |

The arithmetic supports the first two causes. With two queries per listing, 100 listings need 201 queries. At 3 ms each, in sequence, that takes about 0.6 seconds. At 1,000 listings it is 2,001 queries and about 6 seconds.

Missing date filters make this worse. Five years of history for 100 listings is 100 x 365 x 5 x 0.6 = 109,500 nights. A one month range needs only 1,860 of them, so the page reads about 59 times too much.

**API:**

```text
GET /v1/hosts/{host_id}/listing-stats
    ?start=2026-10-01&end=2026-11-01     end is excluded
    &sort=-nights_booked&limit=50&cursor=...

200 OK
{
  "as_of": "2026-11-03T10:15:04Z",
  "totals": [{"currency": "USD", "nights_booked": 8,
              "booked_value_minor": 106000, "average_price_minor": 13250}],
  "listings": [
    {"listing_id": "A", "title": "...", "currency": "USD",
     "nights_booked": 6, "booked_value_minor": 90000,
     "average_price_minor": 15000},
    {"listing_id": "B", "title": "...", "currency": "USD",
     "nights_booked": 2, "booked_value_minor": 16000,
     "average_price_minor": 8000}
  ],
  "next_cursor": null
}
```

The sample is shortened and leaves out listing C. A real response includes it with 0 nights and a null average.

- The service checks that the caller is the host or an approved co-host. It never trusts the id in the path alone.
- It rejects a range where start is not before end, or one longer than 366 days.
- Money is an integer in minor units with a currency code.
- `as_of` is the time up to which the projector has processed the log. It is not the time of the host's last change, because a quiet host would then look out of date.
- The totals cover every listing of the host, and not only the current page.

**Data model:**

The existing tables stay the source of truth:

```sql
listings(listing_id PK, host_id, title, ...)            -- index (host_id)
reservations(reservation_id PK, listing_id, host_id,
             check_in, check_out, status, version, ...)
reservation_nights(reservation_id, listing_id, stay_date, price_minor, currency,
                   PRIMARY KEY (reservation_id, stay_date))
```

*Step 1 is the query fix.* It uses one query and one new index, and it needs no new system.

```sql
CREATE INDEX nights_by_listing_date
  ON reservation_nights (listing_id, stay_date)
  INCLUDE (reservation_id, price_minor, currency);

SELECT l.listing_id, l.title, n.currency,
       COUNT(r.reservation_id)                              AS nights,
       COALESCE(SUM(n.price_minor), 0)                      AS value_minor
FROM listings l
LEFT JOIN (reservation_nights n
           JOIN reservations r
             ON r.reservation_id = n.reservation_id
            AND r.status IN ('confirmed', 'completed'))
       ON n.listing_id = l.listing_id
      AND r.host_id = l.host_id
      AND n.stay_date >= :start AND n.stay_date < :end
WHERE l.host_id = :host
GROUP BY l.listing_id, l.title, n.currency;
```

The date, status and host conditions belong in the join. If they sit in `WHERE`, listings with no bookings vanish from the page. The host condition leaves out nights that were booked under an earlier owner of the listing.

*Step 2 is a read model.* It holds only active nights, and it is ordered for this page.

```sql
booked_nights(host_id, stay_date, listing_id, reservation_id,
              currency, price_minor,
              PRIMARY KEY (host_id, stay_date, listing_id, reservation_id))
              -- second index on (reservation_id) for updates

listing_month_stats(host_id, month, listing_id, currency,
                    nights, value_minor,
                    PRIMARY KEY (host_id, month, listing_id, currency))

reservation_applied(reservation_id PK, version)     -- the last event applied
host_stats_state(host_id PK, stats_version, updated_at)
```

- **Key order:** Host comes first and date second, so one host and one range form one continuous index scan. With listing second, the database would do 100 small scans.
- **Clustering:** This works best when the store keeps rows in key order. In PostgreSQL, add the price columns to the index with `INCLUDE`.
- **Sum and count:** The tables store both, and the service divides at the end. A stored average cannot be combined across months.
- **Reservation in the key:** Some listings may have several rooms, so two stays can share a date.
- **Sharding:** If one database is not enough, shard the read model by `host_id`. Each page then reads one shard.

**Architecture:**

```text
 WRITE PATH
 Booking service --one transaction--> Reservations DB + outbox row
                                             |
                                    change data capture
                                             v
                               Event log, keyed by listing_id
                                             |
                                             v
                                         Projector
                                             | one transaction per event
                                             v
 READ PATH                    Stats DB: booked_nights,
 Browser -> API gateway           listing_month_stats, host_stats_state
              |                              ^
              v                              | up to 3 range scans
        Listing stats service ---------------+
              |          \
              v           +--> Listings store (titles, photos for the page)
        Cache (key includes stats_version)

 Nightly reconciler: Reservations DB  <-- compare -->  Stats DB
```

A read takes these steps:

1. The service checks access and reads the host's `stats_version`.
2. It looks in the cache for that host, version and range.
3. On a miss, it reads the stats tables and computes the totals for every listing that has booked nights.
4. It reads the ids of the host's current listings with one indexed query. Listings without nights get 0 and a null average, and listings that the host no longer owns are dropped.
5. It sorts, takes one page, and fetches titles and photos for those 50 listings in one batch.

Step 4 is needed because the stats tables hold only booked nights. The id list stays outside the cache, because adding a listing does not change `stats_version`.

Ship these parts in order, and stop when the target is met. Step 1 alone may be enough for 100 listings. Step 2 is worth its cost when hosts have thousands of listings, or when this page puts too much load on the booking database.

**Deep dives:**

*1. Reading a range from months and edge days.* A range has whole months in the middle and partial months at the ends. The service reads months from the small table and edge days from the night table.

```text
first = min(end, start rounded up to the first of a month)
last  = max(first, end rounded down to the first of a month)

[start, first)  from booked_nights
[first, last)   from listing_month_stats
[last, end)     from booked_nights
```

The `min` and `max` handle a range that sits inside one month. In that case the middle is empty and only nights are read. This split was checked in SQLite against a direct count on 300 random ranges, and the results agreed.

Now take 5,000 listings and one year. Assume that the database aggregates 2 million rows per second:

| Method | Rows read | Time |
|---|---|---|
| Nights only | 5,000 x 365 x 0.6 = 1,095,000 | about 550 ms |
| Months and edges, worst case | 5,000 x 10 + 5,000 x 60 x 0.6 = 230,000 | about 115 ms |
| Months only, whole year | 5,000 x 12 = 60,000 | about 30 ms |

The worst range starts on the 2nd of one month and stops before the last night of another, such as 2 January to 31 December. It has 10 whole months and 60 edge days.

For 100 listings the night table is already fast, so the monthly table is an extra step for very large hosts.

*2. Keeping the read model correct.* The event log can deliver an event twice, so the projector must not add and subtract from counters blindly. Each event carries the full reservation state with all its nights and a version number. The projector runs one transaction:

```text
lock the host_stats_state row for this host
if event.version <= reservation_applied.version: stop, it is old or repeated
months = months touched by the stored nights of this reservation
delete the stored nights of this reservation
if the reservation is active: insert its nights and add their months
recompute the listing_month_stats rows for that listing and those months
save the version, and add 1 to stats_version
commit, and only then move the log offset forward
```

- A repeated event changes nothing, because its version is not newer.
- A crash before the commit rolls everything back, and the event is read again.
- The version row stays after a cancellation. Without it, a late old event could bring the stay back.
- Recomputing one listing and one month makes at most 31 index lookups, one for each date with the full `(host_id, stay_date, listing_id)` prefix. List the dates in the query. A plain date range would scan every night of the host in that month, which is about 93,000 rows for 5,000 listings. The recompute also repairs earlier drift.
- The host lock stops two projectors from changing the same totals during a rebalance.

*3. Caching.* The key is `host_id : stats_version : start : end`, and the value is the full list of totals for that range.

- Any booking change raises the version, so old entries are never read again. They expire after 10 minutes.
- The service must read the version and the stats in one database snapshot. Otherwise it could store old numbers under a new version.
- The hit rate depends on the presets, such as this month or the last 30 days. Free ranges mostly miss, so the database path must meet the target without help.
- Sorting and paging reuse the same entry, because it holds every listing with booked nights.

*4. Sorting and paging.* The service cannot sort by a total until it has computed that total for every listing. It therefore computes all totals first and pages the result. A page saves work on titles, photos and drawing. It does not save work on the aggregation. The cursor holds the last sort value and the last listing id, so ties have a fixed order.

*5. If only check-in and check-out exist.* Some schemas have no row per night. The query then finds overlapping stays and clips them:

```sql
nights = LEAST(check_out, :end) - GREATEST(check_in, :start)
WHERE check_in < :end AND check_out > :start
```

A plain index on `(listing_id, check_in)` uses only the first condition, so it still reads all older stays. If no stay is longer than L days, add `check_in > :start - L` to bound the scan. A range index is another option. The average price is exact only when every night costs the same, and this is a good reason to store nights.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| First fix | One grouped query and an index | A cache in front of the slow query | A cache hides the cause, and the first view stays slow. |
| Stats storage | A relational table keyed by host and date | A column store | Each query reads one host, so a small range scan is enough. |
| Updates | Events after the booking commits | Same transaction as the booking | A failure in stats must not block a booking. The cost is a short delay. |
| Precomputed unit | Day and month | Every date range | A year has 366 x 367 / 2 = 67,161 ranges per listing. |
| Totals update | Recompute a small group | Add and subtract | Recomputing is safe to repeat and costs little here. |
| Freshness | Within 1 minute, with the time shown | Always exact | Payout pages use the ledger, so this page can lag. |

There is a simpler choice worth naming. If the stats table lives in the booking database, a synchronous update gives exact numbers and needs no event log. It is a good design for a small company, and it adds work to every booking transaction.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The projector stops | Numbers get old | Show the data time, alert on lag above 1 minute, and replay from the log. |
| An event cannot be parsed | One listing is wrong | Move it to a dead letter queue, alert, and rebuild that reservation from the source. |
| The cache is down | Database load rises | Read the stats tables directly. They are sized for the full 120 requests per second. |
| The stats database is down | The page has no totals | Show the listings without totals and a clear message. Do not fall back to the old slow query. |
| A code bug gives wrong totals | Hosts lose trust | The nightly check compares source and stats for sampled hosts and every recently changed host. |
| One huge host sends many requests | Other hosts slow down | Limit requests per host and set a query timeout. |

Track these signals:

- Track latency at p50, p95 and p99, split by listing count. A single global p99 would hide large hosts again.
- Track the number of queries and rows read per request. A test should fail if the query count grows with the listing count.
- Track projector lag, dead letter count, cache hit rate and the mismatch rate from the nightly check.

**Follow-ups:**

1. **Sorting and paging:** Compute all totals, sort them, and return one page with a cursor of sort value and listing id. If the data changes between pages, a listing can shift. The cursor can carry the stats version and use the cached list while it exists.
2. **5,000 listings for a year:** Use the monthly table, which cuts the rows from about 1.1 million to at most about 230,000. The totals list is then about 5,000 small rows, which is easy to sort in memory.
3. **A cancellation during viewing:** The open page does not change. After the projector commits, the next request sees a new version and the new numbers. The usual delay is a few seconds, and the promise is 1 minute.
4. **Moving without downtime:**
   - Create the tables and start the projector first, so new changes are captured.
   - Backfill old reservations through the same versioned code, so the order of old and new events does not matter.
   - Three years is about 1.5 billion nights. At 50,000 rows per second that takes about 8.3 hours.
   - Compute both answers for sampled requests, log differences, and fix them.
   - Release to 1%, 10% and then all hosts behind a flag, and keep the old path until the numbers have matched for a week.
5. **New metrics:** Occupancy fits, because it is booked nights divided by available nights. It needs a count of open nights from the calendar. A median does not fit, because two monthly medians cannot be combined. Compute it from `booked_nights` for the range, or store a mergeable sketch and accept a small error.
6. **Several currencies:** Show one total per currency. If the product wants a single number, convert with a stated daily rate and label it as an estimate. Never add amounts in different currencies.
7. **One day to ship:** Ship step 1 only. Replace the loop with the grouped query, add the index without blocking writes, and limit the page to 50 listings. Add the test on query count, and measure again before building more.

**What a strong answer shows at each level:**

The source does not tag a level. Reports about the process say that G7 and above get one design round, and G9 and above get two. The descriptions below are coaching advice and not a published rubric.

- **Mid level:** The candidate finds the query per listing, writes one correct grouped query, and picks an index that matches it. They keep listings with no bookings and count nights at the range edges correctly.
- **Senior (about G7):** The candidate starts from a trace and shows the arithmetic. They design the night table with a reason for its key order, make updates safe to repeat, and explain why the cache comes last.
- **Staff (about G9 and above):** The candidate questions whether the new system is needed and gives the point where it pays off. They agree on the meaning of each metric with other teams, plan the backfill and the comparison, and leave a test that stops the problem from returning.

These mistakes lower the score:

- The candidate adds a cache before finding the cause.
- The candidate averages the averages.
- The candidate pages the listings and claims that the totals became cheaper, although the page sorts by them.
