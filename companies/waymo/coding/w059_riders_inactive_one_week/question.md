# w059: Count users with no ride in one week

**Metadata:** kind: coding. Topic: nearest fit, because no topic covers SQL. Roles: Data Science and Analytics, full time. Level: not stated. Round: online assessment. Reported month: Jul 2026. Mentions: 1.

**Source:** a reported Waymo interview (Jul 2026). The source gives the two tables, the date range, the rule for users who never rode, and the output column. It shows no example, limit, variant or follow-up. I wrote those parts for this bank and marked them.

## Problem

This is a SQL task. There are two tables:

```text
users(user_id, city)
rides(ride_id, ride_date, ride_rating, user_id)
```

Count the users who took no ride in the seven days from 2024-07-01 through 2024-07-07. Both end dates are part of the range. A user who signed up and never took any ride counts too.

Return one row with one column named `inactive_user_count`.

In this bank the query runs through `sqlite3`. Put it inside this function and return the cursor that `conn.execute` gives back:

```python
def count_inactive_users(conn, end_date="2024-07-07", days=7) -> sqlite3.Cursor: ...
```

The range is the `days` calendar days that end on `end_date`. The defaults give the reported week. `solution.py` also gives the two tables as `SCHEMA`.

## Examples

The source shows no example. This one is mine.

| user_id | city | Ride dates |
|---|---|---|
| 1 | Phoenix | 2024-07-03 |
| 2 | Phoenix | 2024-07-01, 2024-07-07 |
| 3 | Austin | 2024-06-30, 2024-07-08 |
| 4 | Austin | none |
| 5 | Austin | 2024-07-07 18:30:00 |
| 6 | Phoenix | 2024-05-10 |

Result:

| inactive_user_count |
|---|
| 3 |

Users 3, 4 and 6 are counted. User 3 rode one day before the range and one day after it. User 5 rode in the evening of the last day, so user 5 is not counted.

## Constraints

The source gives no limits. This bank assumes the following:

- Both tables can hold millions of rows, in any order.
- `user_id` is unique in `users`, and `ride_id` is unique in `rides`.
- `ride_date` is text, written as `YYYY-MM-DD` or `YYYY-MM-DD HH:MM:SS`, and it is never NULL.
- `ride_rating`, `city` and `rides.user_id` can be NULL.

## Variants

The source lists no variants. I added these for practice. Each one also returns the executed cursor and takes the same `end_date` and `days`.

1. **Which users:** Return the inactive users as rows of `user_id`, smallest first.

   ```python
   def list_inactive_users(conn, end_date="2024-07-07", days=7) -> sqlite3.Cursor: ...
   ```

2. **By city:** Return `city` and `inactive_user_count` for every city that has a user. A city with no inactive user shows 0. Sort by city.

   ```python
   def inactive_users_by_city(conn, end_date="2024-07-07", days=7) -> sqlite3.Cursor: ...
   ```

3. **Two kinds of inactive:** Return one row with `never_rode_count` and `rode_other_days_count`. The first counts users with no ride at all. The second counts users who have rides, but none in the range.

   ```python
   def split_inactive_users(conn, end_date="2024-07-07", days=7) -> sqlite3.Cursor: ...
   ```

4. **Lost riders:** Return `lapsed_user_count`. It counts users who rode in the `days` days just before the range and did not ride in the range.

   ```python
   def count_lapsed_users(conn, end_date="2024-07-07", days=7) -> sqlite3.Cursor: ...
   ```

## Follow-ups

The source lists no follow-ups. These are likely ones, added for this bank.

1. What happens if the date condition moves from the join to the `WHERE` clause?
2. What happens if you use `NOT IN` and one ride has no `user_id`?
3. `ride_date` is a timestamp. What goes wrong with `BETWEEN '2024-07-01' AND '2024-07-07'`?
4. The `rides` table has billions of rows. How do you make the query fast?
5. Some users signed up after the week ended. Should they count?
6. How would you check that the number is right?

## Assumptions

1. **Range edges:** A ride at any time on the first day or the last day is inside the range. A ride on the day before or the day after is outside.
2. **Time of day:** The source does not say whether `ride_date` has a time. Both forms are accepted.
3. **Unknown riders:** A ride whose `user_id` is NULL or missing from `users` belongs to no user, so it changes nothing.
4. **Who is a user:** Every row of `users` counts. The table has no signup date, so the query cannot tell who had signed up by that week.
5. **Ratings:** A ride counts whether or not it has a rating.
6. **Empty result:** When no user is inactive, the count is 0. With no users at all, every count is 0, and variants 1 and 2 return no rows.
7. **NULL city:** Users with no city form one group, which sorts first in SQLite.
8. **Lost riders:** A ride before the earlier range or after `end_date` does not matter.
9. **Time zone:** The stored dates are already in the time zone that defines a day.
10. **Bad input:** `ValueError` is raised when `end_date` is not a real `YYYY-MM-DD` date, when `days` is not an integer of at least 1, or when a needed date falls outside years 1 to 9999.
