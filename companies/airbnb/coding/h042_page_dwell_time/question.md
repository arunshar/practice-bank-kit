# h042: Page dwell time from event logs in SQL

**Metadata:** kind: coding. Topic: arrays, hashing and prefix sums. Roles: Data Engineer. Level: senior (see assumption 12). Round: virtual onsite, SQL round. Reported month: Sep 2026. Mentions: 1. Difficulty: medium (an estimate, because the source shows no tag).

**Source:** a reported Airbnb interview (Sep 2026). The source gives the table, the definition, the output columns and the rules. It shows no example, no variant and no follow-up. I wrote those parts for this bank.

## Problem

A web site logs every page that a visitor opens. The log is one table:

| Column of `page_events` | Meaning |
|---|---|
| `session_id` | the browsing session |
| `user_id` | the visitor |
| `page_id` | the page that was opened |
| `event_time` | the moment when the page was opened |

One row is one page visit. The dwell time of a visit is the time from its event to the next event of the same session.

Write a query that returns these columns, in this order:

`session_id, user_id, page_id, event_time, dwell_seconds`

- The next event is the one that follows in `event_time` order inside the same `session_id`.
- The last event of a session has no next event, so it must not appear in the result.

In this bank, `page_dwell_sql()` takes no arguments and returns the text of the query. The tests run that text in SQLite. Sort the result by `session_id` and then by `event_time`.

## Examples

I wrote both examples. The source shows none.

**Example 1:** The rows can be stored in any order.

| session_id | user_id | page_id | event_time |
|---|---|---|---|
| s1 | u1 | search | 2026-09-01 10:00:30 |
| s2 | u2 | home | 2026-09-01 10:00:10 |
| s1 | u1 | home | 2026-09-01 10:00:00 |
| s3 | u1 | home | 2026-09-01 12:00:00 |
| s1 | u1 | listing | 2026-09-01 10:02:00 |
| s2 | u2 | listing | 2026-09-01 10:00:15 |

The result is:

| session_id | user_id | page_id | event_time | dwell_seconds |
|---|---|---|---|---|
| s1 | u1 | home | 2026-09-01 10:00:00 | 30 |
| s1 | u1 | search | 2026-09-01 10:00:30 | 90 |
| s2 | u2 | home | 2026-09-01 10:00:10 | 5 |

Both `listing` visits are the last of their session. Session s3 has only one event, so it is absent.

**Example 2:** Session s9 opens `home` at 2026-08-31 23:59:50, opens `home` again at 2026-09-01 00:00:05, and opens `help` at 2026-09-01 00:00:25. The result has two rows for `home`, with 15 and 20 seconds.

## Constraints

- No two events of one session have the same `event_time`. This comes from the source.
- The source gives no table size. Aim for a query that handles hundreds of millions of rows.
- In this bank, all four columns are text and never null. Times look like `2026-09-01 10:00:30`, in UTC.

## Variants

I wrote these variants. The source shows none.

1. **Keep the last event:** `page_dwell_with_last_sql()` returns every event. The last event of a session has a null `dwell_seconds`.
2. **Old engine:** `page_dwell_basic_sql()` returns the same rows as the base query, but the engine is old and supports only plain SQL-92 features: joins, grouping and subqueries. The date functions of SQLite are still allowed.
3. **Idle visitors:** `page_dwell_capped_sql()` has one named parameter, `:max_gap_seconds`. It is the base query without the rows whose dwell time is longer than the limit. A dwell time equal to the limit stays.
4. **Summary per page:** `page_summary_sql()` returns `page_id, measured_visits, average_dwell_seconds`. Only visits with a next event count. Sort by the average from high to low, and then by `page_id`. In example 1, the result is `search, 1, 90.0` and then `home, 2, 17.5`.
5. **Python:** `page_dwell_rows(events)` returns the base result as a list of tuples. The input is an iterable of `(session_id, user_id, page_id, event_time)` tuples in any order.

## Follow-ups

I wrote these follow-ups. The source shows none.

1. Two events of one session can now have the same time. What do you do?
2. An analyst wants only the dwell times of the `listing` page on 1 September. Where does the filter go?
3. The table has billions of rows and one report runs each day. What changes?
4. The log has no `session_id`. How do you build one?
5. How far can you trust this number as a measure of attention?
6. How would you check the query before a dashboard uses it?

## Assumptions

1. **Session key:** Only `session_id` decides which events belong together. If the user id changes inside a session, for example after a login, the chain continues and each row shows its own `user_id`.
2. **Repeated page:** Two visits in a row to the same page are two rows. They are not merged.
3. **Ties:** Equal times inside one session break the constraint. The SQL functions do not check it, and `page_dwell_rows` raises `ValueError`. Equal times in different sessions are fine.
4. **Zero:** With unique times in whole seconds, every dwell time is at least 1.
5. **Units:** `dwell_seconds` is a whole number. The times carry no fractions of a second.
6. **Time zone:** Times are in UTC, so a clock change cannot distort a gap.
7. **Midnight:** A session can cross midnight. The gap is still measured.
8. **Order:** The source does not demand a sort order in its rules. This bank fixes `session_id, event_time`, so that the tests can compare lists. Ids compare by character code.
9. **Limit in variant 3:** The caller passes a positive whole number. The row is dropped and not cut down to the limit.
10. **Page without measured visits:** A page that only ever ends sessions does not appear in variant 4.
11. **Checks in Python:** `page_dwell_rows` raises `ValueError` when a row does not have four fields, when a field is not text or is empty, or when a time does not have the exact form `YYYY-MM-DD HH:MM:SS`.
12. **Level:** A second report says senior. The page itself names only the role.
