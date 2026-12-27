# x020: Streaming data model, SQL and event deduplication

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: Data Engineer | level: not stated | round: basic technical round of a 10-round loop | reported month: Mar 2026 | mentions: 1 | difficulty: not hard (the candidate's words)

**Source:** a reported Netflix interview (Mar 2026). The report dates the interviews to October to December 2025. The candidate said only that this round covered data modeling, SQL and data structures, and that time was a bit tight. The three parts below come from a reconstruction on the page, so their details are not confirmed. The page shows no examples. All examples, table names, function names and exact rules here were written for this bank.

## Problem

A streaming service wants to analyze its subscribers and what they watch. The task has three parts.

**Part A, data model:** Design the core tables as a star or a snowflake schema. Cover at least the user, the subscription, the title (or video) and the playback event.

- For each table, name the columns, the primary key, the main dimensions and the main measures.
- Show the foreign keys between the tables.
- Choose the time fields, and separate the time when an event happened from the time when it was ingested.
- Explain at least one of these topics: the history of plan changes (for example SCD Type 2, a slowly changing dimension that keeps old rows), deduplication and idempotent loading, or the choice of partition and clustering keys.

Do Part A on paper first. After that, use the fixed tables in `SCHEMA` for the code, so that the tests can run. The code for Part A is:

- `merge_raw_events(conn)` moves events from `raw_playback_event` to `playback_event`. Each `event_id` must land once, even when copies arrive in different batches or the load runs again. It returns the number of rows added.
- `start_subscription`, `change_plan` and `cancel_subscription` record the life of a subscription without losing old plans.
- `plan_at(conn, subscription_id, moment)` returns the plan that was active at that moment, or `None`.

**Part B, SQL:** Write standard SQL on this model. Window functions are allowed.

- `daily_new_subscribers(conn)` counts the new subscribers of each day, by the start date of the subscription.
- `top_titles(conn, as_of)` returns the 10 titles with the most watch time over the last 7 days.
- `first_play_times(conn)` returns the time of each user's first playback, called `first_play_ts`.

**Part C, event deduplication:** The same event can arrive more than once. Write or describe one of these two methods, and state its time and space cost.

- A hash set remembers each `event_id` that was processed in the last N hours. Here it is `WindowDeduper(window_seconds)`.
- An LRU or TTL cache limits the memory. Here it is `BoundedDeduper(capacity, ttl_seconds)`.

Both classes have `accept(event_id, now)`, which returns `True` for a new event and `False` for a repeat.

## Examples

All of these examples were written for this bank.

**Example 1 (new subscribers):** These calls happen in time order.

| Time | Action |
|---|---|
| 2026-03-01 09:00:00 | user 1 starts subscription 1 |
| 2026-03-01 23:59:59 | user 2 starts subscription 2 |
| 2026-03-02 00:00:00 | user 3 starts subscription 3 |
| 2026-03-03 08:00:00 | subscription 2 moves from basic to premium |
| 2026-03-03 10:00:00 | subscription 1 is cancelled |
| 2026-03-04 10:00:00 | user 1 starts subscription 4 |

`daily_new_subscribers(conn)` returns `[("2026-03-01", 2), ("2026-03-02", 1), ("2026-03-04", 1)]`. The plan change on March 3 is not a new subscriber.

**Example 2 (raw events):**

| event_id | user | title | event_ts | ingested_ts | watched_seconds |
|---|---|---|---|---|---|
| e1 | 1 | 1 | 2026-03-03 00:00:00 | 2026-03-03 00:00:05 | 600 |
| e2 | 1 | 2 | 2026-03-02 23:59:59 | 2026-03-03 00:00:04 | 5000 |
| e3 | 2 | 2 | 2026-03-05 20:00:00 | 2026-03-05 20:00:02 | 900 |
| e3 | 2 | 2 | 2026-03-05 20:00:00 | 2026-03-05 20:07:00 | 900 |
| e4 | 2 | 1 | 2026-03-09 21:00:00 | 2026-03-09 21:00:01 | 500 |
| e5 | 3 | 3 | 2026-03-10 00:00:00 | 2026-03-10 00:00:03 | 7000 |

- `merge_raw_events(conn)` returns `5`, and a second call returns `0`.
- `top_titles(conn, "2026-03-10 00:00:00")` returns `[(1, "Title 1", 1100), (2, "Title 2", 900)]`. Event e1 is exactly 7 days old and counts. Events e2 and e5 are outside the window.
- `first_play_times(conn)` returns `[(1, "2026-03-02 23:59:59"), (2, "2026-03-05 20:00:00"), (3, "2026-03-10 00:00:00")]`.

**Example 3 (plan history):** A subscription starts on basic at `2026-03-01 00:00:00` and moves to premium at `2026-03-05 12:00:00`. The plan at `2026-03-05 11:59:59` is basic, and the plan at `2026-03-05 12:00:00` is premium.

**Example 4 (`WindowDeduper(3600)`):** The calls `("a", 0)`, `("b", 10)`, `("a", 1800)`, `("a", 3599)`, `("a", 3600)`, `("b", 3601)` return `True, True, False, False, True, False`.

**Example 5 (`BoundedDeduper(2, 3600)`):** The calls `("a", 0)`, `("b", 1)`, `("a", 2)`, `("c", 3)`, `("b", 4)` return `True, True, False, True, True`. The last answer is wrong for a perfect deduper, because the small capacity made the cache forget `b`.

## Constraints

The source states no limits. This bank uses the following rules.

- Every time in the database is UTC text in the form `YYYY-MM-DD HH:MM:SS`.
- `watched_seconds` is an integer of at least 0. It holds the time since the previous event of the same session, so the values can be added.
- `days`, `limit` and `capacity` are positive integers. `window_seconds` and `ttl_seconds` are positive finite numbers.
- The times passed to `accept` are finite numbers, and they never decrease.
- Ids of users and subscriptions are 64-bit integers, and a plan name is a non-empty string.
- Bad arguments raise `ValueError`.

## Variants

The two forms of Part C come from the source. The other variants were added for this bank.

1. **First-time subscribers:** `daily_new_subscribers(conn, first_time_only=True)` counts a user only on the day of their first subscription. In Example 1 the row for March 4 disappears.
2. **Days with zero:** `daily_new_subscribers_between(conn, first_day, last_day)` returns every day in the range, and a day without a start gets 0.
3. **Ties at the last place:** `top_titles(conn, as_of, days, limit, keep_ties=True)` also returns every title that ties with the last place.
4. **First title:** `first_played_titles(conn)` also returns which title each user played first.
5. **Limited memory:** `BoundedDeduper` is the second form of Part C. Its attribute `early_evictions` counts the ids that it dropped before their lifetime ended.

The set of SQL questions from another data engineering report is in x019 (launch_metrics_sql).

## Follow-ups

The first one comes from the source, where later technical rounds asked it. The others were added for this bank.

1. How do you handle a much larger data volume? The full design is in x035 (playback_pipeline_scaling).
2. An event arrives three days late. What happens to the reports and to the deduper?
3. The deduper process restarts. How do you avoid counting events twice?
4. Can a Bloom filter replace the set of ids?
5. How do you find the watch time per plan, when users change plans?
6. Which data quality checks would you run on these tables?

## Assumptions

1. **New subscriber:** A user counts on each day on which any of their subscriptions starts, and at most once per day. A returning user counts again. Variant 1 gives the other reading.
2. **Plan change:** A plan change is not a new subscription. A change to the current plan writes nothing and returns `False`.
3. **Time zone:** All days are UTC days.
4. **Last 7 days:** The window is the 168 hours before `as_of`. An event exactly at the start counts, and an event exactly at `as_of` does not. The window uses the event time, never the ingestion time.
5. **Ties in the top 10:** The smaller `title_id` comes first, and at most 10 rows return. A title with a total of 0 seconds is left out.
6. **First playback:** It is the earliest event time over all event types, because each type shows that a video was playing. Users without playback do not appear. In Variant 4, the smaller `event_id` wins when two events share the time.
7. **Copies of an event:** The copy that was ingested first wins inside one load. The order of insertion breaks a tie. A row that is already in `playback_event` is never replaced.
8. **Unknown user or title:** The event stays in the raw table. A later load adds it once the user or title exists.
9. **Plan periods:** A period includes its start and excludes its end. A change or cancellation must come strictly after the start of the current plan, so no period has zero length. Plan changes must arrive in time order.
10. **Window rule in Part C:** An id is a repeat when less than the window has passed. At exactly the window length, it counts as new. In `WindowDeduper` a repeat does not extend the window. In `BoundedDeduper` each repeat restarts the lifetime.
11. **Clock in Part C:** `now` is the arrival time at the deduper. A time that goes backward raises `ValueError` and changes nothing.
12. **Identity:** Two events are the same exactly when their `event_id` is the same. The client creates the id once and sends it again with every retry.
