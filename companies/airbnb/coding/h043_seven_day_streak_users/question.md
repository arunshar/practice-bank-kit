# h043: Users with impressions on seven consecutive days in SQL

**Metadata:** kind: coding. Topic: arrays, hashing and prefix sums. Roles: Data Engineer. Level: senior (from a second report, because the question page names no level). Round: virtual onsite, SQL round. Reported month: Sep 2026. Mentions: 1. Difficulty: untagged in the source.

**Source:** a reported Airbnb interview (Sep 2026). The source gives the table, the seven-day rule, the output columns and one example of consecutive dates. It gives no full example, limit, variant or follow-up. I wrote those parts for this bank and marked them.

## Problem

A table logs every time a user saw something on the site:

```text
impressions(user_id, impression_date)
```

`impression_date` is a calendar date with no time of day. A user can have many rows on one date, and that date still counts as one day.

The report uses the name "super user" for a user who had impressions on at least seven calendar days in a row. Write a SQL query that finds these users. Return one row per qualifying streak with these columns:

```text
user_id, streak_start_date, streak_end_date
```

The two dates are the first and last day of the streak. A user with several qualifying streaks may appear once for each of them.

In this bank the query runs through `sqlite3`. Put it inside this function:

```python
def super_user_streaks(conn, min_days=7) -> list[tuple[int, str, str]]: ...
```

`solution.py` also gives the table as `SCHEMA`. Dates are `YYYY-MM-DD` text there, because SQLite has no date type.

## Examples

**Example 1 (from the source):** The dates 2024-01-01, 2024-01-02 and 2024-01-03 are consecutive. The source gives no output. Three days are too few for the seven-day rule.

**Example 2 (written for this bank):**

| user_id | Impression dates |
|---|---|
| 1 | every day from 2024-01-01 to 2024-01-07, with three rows on 2024-01-03 |
| 2 | every day from 2024-01-01 to 2024-01-06, with two rows on 2024-01-06 |
| 3 | every day from 2024-02-25 to 2024-03-03, and every day from 2024-03-10 to 2024-03-16 |
| 4 | every day from 2024-01-01 to 2024-01-08 except 2024-01-04 |

Result:

| user_id | streak_start_date | streak_end_date |
|---|---|---|
| 1 | 2024-01-01 | 2024-01-07 |
| 3 | 2024-02-25 | 2024-03-03 |
| 3 | 2024-03-10 | 2024-03-16 |

User 2 has seven rows but only six days. The first streak of user 3 crosses 29 February and has eight days. User 4 has seven days, but the missed day splits them into runs of three and four.

## Constraints

The source gives no limits. This bank assumes the following:

- The table can hold many millions of rows, in any order.
- `user_id` and `impression_date` are never NULL, and every date is real.
- You may use any query syntax that your SQLite version supports.

## Variants

The source lists no variants. I added these for practice.

1. **When the user qualified:** Return each super user once, with the earliest date on which the user completed seven days in a row.

   ```python
   def super_user_since(conn, min_days=7) -> list[tuple[int, str]]: ...
   ```

2. **Longest streak:** Return every user's longest streak and its number of days.

   ```python
   def longest_streak_per_user(conn) -> list[tuple[int, str, str, int]]: ...
   ```

3. **Exact windows:** Return every window of exactly seven days in which the user was active on each day. Windows may overlap, so an eight-day run gives two windows.

   ```python
   def fixed_length_windows(conn, days=7) -> list[tuple[int, str, str]]: ...
   ```

4. **Super users today:** Return the users who were active on each of the seven days that end on a given date.

   ```python
   def active_streak_users(conn, as_of, min_days=7) -> list[int]: ...
   ```

5. **Forgive missed days:** A streak survives when at most `allowed_missed_days` days were missed between two neighboring active days. Return the streaks with enough active days, plus the number of active days.

   ```python
   def streaks_with_missed_days(conn, min_days=7, allowed_missed_days=1) -> list[tuple[int, str, str, int]]: ...
   ```

## Follow-ups

The source lists no follow-ups. These are likely ones, added for this bank.

1. What goes wrong if you do not handle repeated rows on one day?
2. The table has a timestamp in UTC instead of a date. What changes?
3. The table has billions of rows. How do you make the query fast?
4. A dashboard needs the super users every day. How do you avoid reading the full history each time?
5. How would you check that the query is right?

## Assumptions

1. **Meaning of an interval:** One row is one full run of consecutive days, so an eight-day run gives one row with its real first and last day. Variant 3 gives the other reading.
2. **Several streaks:** The source accepts all qualifying streaks of a user, so the base function returns all of them.
3. **Exact edge:** A run of exactly seven days qualifies, and a run of six does not.
4. **Gap rule:** Two dates are consecutive when they differ by exactly one calendar day. One missed day ends the run. Months, leap days and year ends do not matter.
5. **One-day runs:** With `min_days = 1`, a single day is a streak whose first and last dates are equal.
6. **Order of the output:** The source names no order. Rows are sorted by `user_id` and then by start date.
7. **Ties in Variant 2:** The streak that starts first wins.
8. **Variant 4:** The day `as_of` is included, so a user with no impression on that day is left out. Later rows are ignored.
9. **Variant 5:** The allowance applies to each gap on its own. It is not a total for the streak. Missed days do not count toward `min_days`. A gap equal to the allowance is forgiven.
10. **Bad input:** A `min_days` or `days` that is not an integer of at least 1, an `allowed_missed_days` that is not an integer of at least 0, and a malformed or unreal `as_of` each raise `ValueError`. The table itself rejects NULLs and unreal dates.
11. **Time zone:** The dates are already in one agreed time zone.
