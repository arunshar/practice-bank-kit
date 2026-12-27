# h060: Data model for cumulative booking metrics

**Metadata:** kind system-design | topic ML system design | roles Data Engineer | level senior | round virtual onsite, data modeling round | reported Sep 2026 | mentions 1 | difficulty and frequency not tagged | source: a reported Airbnb interview (Sep 2026)

**Record status:** The candidate remembered only a short prompt: cumulative booking metrics, the first and last booking dates, Slowly Changing Dimensions (SCD), and then optimization questions. The source page adds a more detailed wording, which is not confirmed by the candidate. Text that was added for practice is marked as such below.

## Problem

Design the warehouse tables behind a report on cumulative bookings. The report must return these values for each user:

- the time of the user's first booking,
- the time of the user's latest booking,
- running totals, such as the number of bookings and the total booking value, as they stood at the end of any date the reader picks.

Your design must cover five points:

1. State the grain, the primary key and the main columns of every fact table and dimension table.
2. Show what happens in the tables when a booking is created, changed, cancelled or moved to a new status.
3. Return the running totals for any past day, and also the totals as of now.
4. Decide whether SCDs belong in the design, and explain how they work if they do.
5. Explain the partitions, the incremental load, the main queries and the table tuning for a large data set.

## Examples

The source shows no example. This one was written for practice, and it follows the rules in the Assumptions list. All times are UTC, and all amounts are in USD.

Events for guest 7:

| Booking | Version | Event | Event time | Amount after the event |
|---|---|---|---|---|
| B1 | 1 | created | 2026-03-01 10:00 | 300 |
| B2 | 1 | created | 2026-03-03 09:00 | 500 |
| B1 | 2 | modified | 2026-03-03 12:00 | 360 |
| B2 | 2 | cancelled, full refund | 2026-03-05 08:00 | 0 |
| B1 | 3 | completed | 2026-03-10 11:00 | 360 |
| B4 | 1 | created | 2026-03-12 18:00 | 200 |

Expected totals for guest 7:

| As of the end of | Created | Cancelled | Completed | Net value | First booking | Last booking |
|---|---|---|---|---|---|---|
| 2026-02-28 | no row | no row | no row | no row | no row | no row |
| 2026-03-01 | 1 | 0 | 0 | 300 | 03-01 10:00 | 03-01 10:00 |
| 2026-03-03 | 2 | 0 | 0 | 860 | 03-01 10:00 | 03-03 09:00 |
| 2026-03-04 | 2 | 0 | 0 | 860 | 03-01 10:00 | 03-03 09:00 |
| 2026-03-05 | 2 | 1 | 0 | 360 | 03-01 10:00 | 03-03 09:00 |
| 2026-03-10 | 2 | 1 | 1 | 360 | 03-01 10:00 | 03-03 09:00 |
| 2026-03-12 | 3 | 1 | 1 | 560 | 03-01 10:00 | 03-12 18:00 |

The guest has no event on 4 March, but the report must still return a row for that date.

**Late event:** On 13 March the pipeline receives booking B5, which guest 7 created on 2026-03-02 at 20:00 for 80. The totals for 3 March become 3 created and 940 net value. The totals for 12 March become 4 created and 640 net value.

## Constraints

- The model must work at scale, but the source gives no row counts, latency target or freshness target. Ask for them.
- Past dates and current totals must both be supported.
- The source names no database or query engine.

## Variants

The source shows no variants. These are practice variants written for this bank:

1. The user is the host, or the report needs both the guest side and the host side.
2. "First booking" means the first booking that was not cancelled.
3. The report must show what it showed on a past day, before later corrections arrived.
4. Totals must be fresh within minutes.

## Follow-ups

The candidate reported two follow-up topics:

1. How do you optimize the queries?
2. How do you optimize the tables?

These are practice follow-ups written for this bank:

3. Why not keep the running totals in `dim_guest` as an SCD Type 2 dimension?
4. Why not calculate the totals from the raw events on every query?
5. What happens when an event arrives ten days late, twice, or out of order?
6. Which guest segment should a report show: the one at booking time, the one on the report date, or today's?
7. How do you backfill two years after a metric definition changes?
8. How do you prove that the totals are right?
9. How do you handle several currencies?

## Assumptions

1. **User:** The user is the guest. The word is open in the source, and the suggested solution there also takes the guest. The host report uses the same events with a different grouping key.
2. **Booking time:** A booking counts from its creation time. First and last booking times include bookings that were cancelled later.
3. **Created count:** It counts creation events and never falls when a booking is cancelled.
4. **Net value:** It is the sum of the latest amount of each booking. A change adds the difference, and a cancellation leaves only the amount that is kept, which is 0 for a full refund.
5. **Completed count:** It rises when the stay ends, and it falls only if the completion is reversed.
6. **Reporting day:** Days are cut in UTC. "As of" a date means the end of that day.
7. **Corrections:** Past dates are restated by default when a late event arrives. The ingestion time is kept, so the older view can be rebuilt.
8. **Currency:** Each booking is converted to USD at the rate of its creation day, and that rate stays fixed for the life of the booking.
9. **Source feed:** The booking service sends the full state of a booking after each change, with a version number that rises by booking.
10. **Freshness:** The tables load once a day. Totals for the current day come from a small extra query.
11. **Scale:** The practice numbers are 200 million guests with at least one booking, 1.5 million new bookings a day and 3 events for each booking. They are invented and are not Airbnb figures.
