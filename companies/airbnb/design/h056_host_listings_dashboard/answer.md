# h056: Speed up the host listings page with totals per listing, design answer

The source gives the three tables, the two numbers and a target of under one second. The sizes and the traffic here are assumptions made for practice, so say your own aloud and confirm them.

**Main idea:** Explain the bad plan first. The naive query joins reservations with prices for each listing, so it builds millions of pairs to answer a question about a few thousand nights. Fix the query and its indexes. Then add a daily summary table with one row per listing and date, and keep it current with booking events. Add a cache last, because hosts can pick any range and many ranges will miss it.

**A plan for 45 minutes:** Spend 5 minutes on questions, 8 on diagnosis, 5 on the query fix, 12 on the new schema and its updates, 10 on deep dives, and 5 on rollout and monitoring.

**Clarify:**

| Question | Choice here |
|---|---|
| What does slow mean, and for whom? | p99 is several seconds for hosts with more than 100 listings. Small hosts are fine. |
| What counts as a booked night? | A confirmed or completed stay on that date counts. Cancelled stays do not. |
| What is the average price? | It is the value of the booked nights divided by their number, without fees and taxes. I ask, because it could also mean the average asking price of all nights in the range. |
| Does `Pricing` keep the price of a booked night? | Yes, it stays fixed after the booking. If it did not, I would copy the price into the reservation. |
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

*The query to expect.* This is the naive version over the three tables. The source wants you to walk through its plan before you offer a fix.

```sql
-- BAD
SELECT l.listing_id,
       COUNT(*)            AS nights_booked,
       AVG(p.price_minor)  AS avg_price_minor
FROM listings l
JOIN reservations r ON r.listing_id = l.listing_id
JOIN pricing p      ON p.listing_id = l.listing_id
WHERE l.host_id = :host
  AND r.status IN ('confirmed', 'completed')
  AND p.stay_date >= r.check_in AND p.stay_date < r.check_out
  AND p.stay_date >= :start     AND p.stay_date < :end
GROUP BY l.listing_id;
```

- **Fan-out:** The two joins share only `listing_id`, and the date conditions are ranges. In the worst plan, the database pairs every reservation of a listing with every price row of that listing, and it throws nearly all pairs away.
- **The arithmetic:** Assume five years of history and 4 nights per stay. One listing then has 365 x 5 x 0.6 / 4 = 274 reservations. With one future year, it has 365 x 6 = 2,190 price rows. That makes about 600,000 pairs per listing and 60 million for 100 listings. The answer for one month needs only 1,860 booked nights.
- **No limit on reservations:** Nothing in the query says that the stay must touch the chosen range. Even a good plan reads all 27,400 old reservations of the host.
- **Wrong results:** A listing with no bookings disappears, and two currencies would be averaged together.

*How to confirm it.* Follow this order, and change nothing until the trace shows where the time goes.

1. **Split the latency by listing count:** Plot p50 and p99 against the number of listings. A straight line suggests work that repeats for each listing.
2. **Trace one slow request:** Separate the browser, network, service and database time. Count the queries in the request.
3. **Read the query plan:** Run `EXPLAIN (ANALYZE, BUFFERS)` with a large host's id. Compare the rows read with the rows returned.
4. **Check the shared causes:** Look at lock waits, connection pool waits, stale planner statistics and replica load.

| Likely cause | Evidence | Fix |
|---|---|---|
| The join multiplies reservations by prices | The plan shows millions of rows between the joins. | Limit both tables by date, or read a summary table. |
| Queries run once per listing (N+1) | The query count is about 2 x listings + 1. | Use one grouped query. |
| The date filter runs in the application | The database returns years of history. | Filter in SQL. |
| No index matches listing and date | The plan reads many rows and discards most. | Add a covering index. |
| Raw rows travel to the service | The response from the database is large. | Aggregate in SQL. |
| The page draws every listing at once | Browser time grows and server time does not. | Page the list and load photos lazily. |

*The other common shape.* Some pages run a loop. With two queries per listing, 100 listings need 201 queries. At 3 ms each, in sequence, that takes about 0.6 seconds. At 1,000 listings it is 2,001 queries and about 6 seconds.

Missing date filters make this worse. Five years of history for 100 listings is 100 x 365 x 5 x 0.6 = 109,500 nights. A one month range needs only 1,860 of them, so the page reads about 59 times too much. One query with `listing_id IN (...)` or a join on the host replaces the loop.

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

The existing tables stay the source of truth. The names are from the source, and the columns are assumptions:

```sql
listings(listing_id PK, host_id, title, ...)            -- index (host_id)
reservations(reservation_id PK, listing_id, host_id,
             check_in, check_out, status, version, ...)
pricing(listing_id, stay_date, price_minor, currency,
        PRIMARY KEY (listing_id, stay_date))
```

*Step 1 is the query fix.* It uses one query and one new index, and it needs no new system.

```sql
-- GOOD
CREATE INDEX reservations_by_host
  ON reservations (host_id, check_out) INCLUDE (listing_id, check_in, status);

SELECT l.listing_id, l.title, b.currency,
       COALESCE(b.nights, 0)   AS nights_booked,
       COALESCE(b.revenue, 0)  AS gross_revenue_minor
FROM listings l
LEFT JOIN (
    SELECT r.listing_id, p.currency,
           COUNT(*) AS nights, SUM(p.price_minor) AS revenue
    FROM reservations r
    JOIN pricing p ON p.listing_id = r.listing_id
                  AND p.stay_date >= GREATEST(r.check_in, :start)
                  AND p.stay_date <  LEAST(r.check_out, :end)
    WHERE r.host_id = :host
      AND r.status IN ('confirmed', 'completed')
      AND r.check_in < :end AND r.check_out > :start
    GROUP BY r.listing_id, p.currency
) b ON b.listing_id = l.listing_id
WHERE l.host_id = :host;
```

| | Bad plan | Good plan |
|---|---|---|
| Reservations read | All, about 27,400 | Those that end after the start date. For the current month these are the stays of this month and the future |
| Price rows read | Up to 2,190 for each reservation | Only the nights of the stay inside the range, by primary key |
| Rows after the join | Up to 60 million before the filter | About 1,860 |
| Listings with no bookings | Missing | Shown with 0 |

The status and host conditions sit inside the inner query. If they moved to the outer `WHERE`, listings with no bookings would vanish again. The host condition on the reservation leaves out nights that were booked under an earlier owner of the listing. For a range far in the past, the index on `check_out` reads many newer stays, which is one reason for step 2.

*Step 2 is a daily summary.* The source expects this table, and the interviewer asks for it within 3 minutes.

```sql
listing_stats_daily(host_id, listing_id, stay_date, currency,
                    nights_booked, gross_revenue_minor, price_count,
                    PRIMARY KEY (host_id, listing_id, stay_date, currency))
    -- partitioned by month of stay_date

listing_stats_monthly(host_id, listing_id, month, currency,
                      nights_booked, gross_revenue_minor, price_count,
                      PRIMARY KEY (host_id, listing_id, month, currency))

reservation_applied(reservation_id PK, version, host_id, listing_id, nights)
host_stats_state(host_id PK, stats_version, updated_at)
```

The page query becomes one range sum without a join to reservations or prices:

```sql
SELECT listing_id, currency,
       SUM(nights_booked), SUM(gross_revenue_minor), SUM(price_count)
FROM listing_stats_daily
WHERE host_id = :host AND stay_date >= :start AND stay_date < :end
GROUP BY listing_id, currency;
```

- **The three numbers:** `nights_booked` counts sold nights, and `gross_revenue_minor` adds their prices. `price_count` counts the sold nights that had a price, so the average stays right when a price row is missing. The average is revenue divided by price count.
- **Key order:** The source suggests an index on host, listing and date. Host comes first, so one page reads only its own rows. The rows then arrive grouped by listing, which the `GROUP BY` can use.
- **Monthly partitions:** A range of one month touches one or two partitions. Inside a partition, the database can read all rows of the host and drop a few days, which costs little. Old partitions can also move to cheaper storage.
- **How much smaller is it?** The source says about 100 times. That is true against the joined rows. It is not true against the nights, because a home has about one stay per night. The gain comes from the missing join, the missing cancelled stays and the key that starts with the host.
- **My additions:** The monthly table helps only very large hosts. `reservation_applied` keeps what each reservation last added, so an update can subtract exactly that.
- **Sum and count:** The tables store both, and the service divides at the end. A stored average cannot be combined across months.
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
 READ PATH                    Stats DB: listing_stats_daily,
 Browser -> API gateway           listing_stats_monthly, host_stats_state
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

Ship these parts in order, and stop when the target is met. Step 1 alone may reach the one second target for 100 listings. Step 2 is worth its cost when hosts have thousands of listings, or when this page puts too much load on the booking database.

**Deep dives:**

*1. Reading a range from months and edge days.* A range has whole months in the middle and partial months at the ends. The service reads months from the small table and edge days from the daily table.

```text
first = min(end, start rounded up to the first of a month)
last  = max(first, end rounded down to the first of a month)

[start, first)  from listing_stats_daily
[first, last)   from listing_stats_monthly
[last, end)     from listing_stats_daily
```

The `min` and `max` handle a range that sits inside one month. In that case the middle is empty and only daily rows are read. The bad query, the good query, the daily table and this split were checked against each other in SQLite on 600 random ranges, with `MAX` and `MIN` in the place of `GREATEST` and `LEAST`. The nights and the values agreed for every listing that had bookings. The bad query left out the listings without bookings. The daily and monthly rows in this check were built with the rule of deep dive 3, from events that arrived twice and out of order.

Now take 5,000 listings and one year. Assume that the database aggregates 2 million rows per second:

| Method | Rows read | Time |
|---|---|---|
| Daily rows only | 5,000 x 365 x 0.6 = 1,095,000 | about 550 ms |
| Months and edges, worst case | 5,000 x 10 + 5,000 x 60 x 0.6 = 230,000 | about 115 ms |
| Months only, whole year | 5,000 x 12 = 60,000 | about 30 ms |

The worst range starts on the 2nd of one month and stops before the last night of another, such as 2 January to 31 December. It has 10 whole months and 60 edge days.

For 100 listings the daily table is already fast, so the monthly table is an extra step for very large hosts.

*2. Stream or nightly batch.* The source names both, says that both can be defended, and asks you to pick one.

| | Stream of reservation events | Nightly batch plus a live view |
|---|---|---|
| How it works | Each booking event updates the daily rows within seconds | A job rebuilds yesterday and earlier. A small live query covers today |
| Freshness | Seconds | Exact for today, and one day old for changes to past days |
| Cost | An event log, a projector and a check for drift | One scheduled job and one extra query |
| Correction of errors | Replay the events | Run the job again |
| Weak point | Repeated and late events need care | Future dates change all day, so the live part must cover today and every later date |

I choose the stream. Hosts look at future months, where bookings and cancellations change all day. With a batch, the live query would have to cover all of those dates, and that is the slow query again. I would choose the batch for a report that shows only past days, or for a small team without an event log. I keep a nightly job in both cases, because it compares the summary with the source and repairs differences.

*3. Keeping the summary correct, and a cancellation after the roll-up.* The reported deep dive asks about a reservation that is canceled after its nights were added. The short answer is a delta event: the consumer subtracts those nights and their revenue from the summary rows.

The event log can deliver an event twice, so a blind subtraction could run twice. Each event therefore carries the full reservation state with all its nights, their prices and a version number. The projector computes the difference itself, in one transaction:

```text
lock the host_stats_state row for this host
old = reservation_applied row of this reservation
if event.version <= old.version: stop, it is old or repeated
for each night in old.nights:  subtract 1 night, its price and 1 price count
                               from the daily row and the monthly row
new nights = the nights of the event if it is active, else none
for each new night:            add the same three values
save the version and the new nights in reservation_applied
add 1 to stats_version
commit, and only then move the log offset forward
```

- **A cancellation** has no new nights, so the transaction only subtracts. Changed dates subtract the old nights and add the new ones.
- **A repeated event** changes nothing, because its version is not newer.
- **A crash before the commit** rolls everything back, and the event is read again.
- **The applied version:** The row in `reservation_applied` stays after a cancellation. Without it, a late old event could bring the stay back.
- **Empty days:** A daily row whose counts fall to 0 is deleted. The service returns a null average when the price count is 0.
- **The host lock** stops two projectors from changing the same totals during a rebalance.
- **Drift:** Adding and subtracting never repairs an earlier error. The nightly check recomputes sampled hosts and all recently changed hosts from the source, and it replaces rows that differ.

*4. Caching.* The source caches the page per host and date range for 60 seconds, and it clears the entry when one of the host's own bookings changes. I build the clearing into the key. The key is `host_id : stats_version : start : end`, and the value is the full list of totals for that range.

- Any booking change raises the version, so old entries are never read again. Every entry expires after 60 seconds.
- The service must read the version and the stats in one database snapshot. Otherwise it could store old numbers under a new version.
- The hit rate depends on the presets, such as this month or the last 30 days. Free ranges mostly miss, so the database path must meet the target without help.
- Sorting and paging reuse the same entry, because it holds every listing with booked nights.

*5. Sorting and paging.* The service cannot sort by a total until it has computed that total for every listing. It therefore computes all totals first and pages the result. A page saves work on titles, photos and drawing. It does not save work on the aggregation. The cursor holds the last sort value and the last listing id, so ties have a fixed order.

*6. If the price is not stored per night.* Some schemas keep only a price per reservation. The query can then count the nights without the `pricing` table, by clipping each stay to the range:

```sql
nights = LEAST(check_out, :end) - GREATEST(check_in, :start)
WHERE check_in < :end AND check_out > :start
```

A plain index on one of the two dates uses only one of the two conditions, so it still reads many stays outside the range. If no stay is longer than L days, add `check_in > :start - L` to bound the scan. A range index is another option. The average price is exact only when every night costs the same, and this is a good reason to store a price per night.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| First fix | One grouped query and an index | A cache in front of the slow query | A cache hides the cause, and the first view stays slow. |
| Stats storage | A relational table keyed by host, listing and date | A column store | Each query reads one host, so a small range scan is enough. |
| Updates | Events after the booking commits | Same transaction as the booking | A failure in stats must not block a booking. The cost is a short delay. |
| Precomputed unit | Day and month | Every date range | A year has 366 x 367 / 2 = 67,161 ranges per listing. |
| Refresh | A stream of booking events | A nightly batch with a live view for today | Hosts look at future dates, which change all day. |
| Totals update | Subtract the old nights and add the new ones, behind a version check | Recompute each touched day from the source | The change touches only a few rows, and the nightly check repairs drift. |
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

1. **Bad and good SQL:** Show the two queries above. The bad plan pairs about 27,400 reservations with all price rows of their listings. The good plan limits both tables by date first, so it touches about 1,860 nights.
2. **The daily summary in 3 minutes:** Write the seven columns of `listing_stats_daily`, the key (host, listing, date) and the monthly partitions. Say that the average is revenue divided by price count.
3. **Stream or batch:** I pick the stream, because hosts look at future dates. Deep dive 2 gives the case for the batch.
4. **Canceled after the roll-up:** The cancellation event makes the consumer subtract the nights and the revenue that this reservation added. The version check makes the subtraction safe when the event arrives twice.
5. **Sorting and paging:** Compute all totals, sort them, and return one page with a cursor of sort value and listing id. If the data changes between pages, a listing can shift. The cursor can carry the stats version and use the cached list while it exists.
6. **5,000 listings for a year:** Use the monthly table, which cuts the rows from about 1.1 million to at most about 230,000. The totals list is then about 5,000 small rows, which is easy to sort in memory.
7. **A cancellation during viewing:** The open page does not change. After the projector commits, the next request sees a new version and the new numbers. The usual delay is a few seconds, and the promise is 1 minute.
8. **Moving without downtime:**
   - Create the tables and start the projector first, so new changes are captured.
   - Backfill old reservations through the same versioned code, so the order of old and new events does not matter.
   - Three years is about 1.5 billion nights. At 50,000 rows per second that takes about 8.3 hours.
   - Compute both answers for sampled requests, log differences, and fix them.
   - Release to 1%, 10% and then all hosts behind a flag, and keep the old path until the numbers have matched for a week.
9. **New metrics:** Occupancy fits, because it is booked nights divided by available nights. It needs a count of open nights from the calendar. A median does not fit, because two monthly medians cannot be combined. Compute it from the prices of the booked nights in the range, or store a mergeable sketch and accept a small error.
10. **Several currencies:** Show one total per currency. If the product wants a single number, convert with a stated daily rate and label it as an estimate. Never add amounts in different currencies.
11. **One day to ship:** Ship step 1 only. Replace the naive join or the loop with the grouped query, add the index without blocking writes, and limit the page to 50 listings. Add the test on query count, and measure again before building more.

**What a strong answer shows at each level:**

The source does not tag a level. The descriptions below are coaching advice and not a published rubric.

- **Mid level:** The candidate explains why the naive join multiplies rows, writes one correct grouped query, and picks an index that matches it. They keep listings with no bookings and count nights at the range edges correctly.
- **Senior (about G7):** The candidate starts from a trace and shows the arithmetic. They design the daily summary with a reason for its key order, pick a stream or a batch and defend it, make updates safe to repeat, and explain why the cache comes last.
- **Staff (about G9 and above):** The candidate questions whether the new system is needed and gives the point where it pays off. They agree on the meaning of each metric with other teams, plan the backfill and the comparison, and leave a test that stops the problem from returning.

These mistakes lower the score:

- The candidate adds a cache before finding the cause. The source names this as the weak answer.
- The candidate averages the averages.
- The candidate pages the listings and claims that the totals became cheaper, although the page sorts by them.
