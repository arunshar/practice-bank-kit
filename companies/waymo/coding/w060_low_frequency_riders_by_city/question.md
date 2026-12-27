# w060: Low-frequency users in each city

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Science and Analytics, full time | **Level:** not stated | **Round:** online assessment | **Difficulty:** not stated | **Reported month:** Jul 2026 | **Mentions:** 1 | **Source:** a reported Waymo interview (Jul 2026)

The source gave the two table layouts, the task and the two output column names. It gave no example, no limits, no variant and no follow-up. The topic arrays, hashing and prefix sums is the nearest fit, because no topic covers SQL.

## Problem

This is an SQL task. You have two tables.

```text
users(user_id, city)
rides(ride_id, ride_date, ride_rating, user_id)
```

A user is a low-frequency user when the total number of rides by that user is 0 or 1. Write a query that counts the distinct low-frequency users in each city. A registered user who has never taken a ride counts too.

Return the columns `city` and `low_frequency_user_count`.

For practice in Python, write this function. It loads the rows into an in-memory `sqlite3` database, runs your query and returns the result rows.

```python
low_frequency_users_by_city(users, rides, max_rides=1) -> list of (city, low_frequency_user_count)
```

- `users` holds tuples `(user_id, city)`.
- `rides` holds tuples `(ride_id, ride_date, ride_rating, user_id)`.
- `max_rides` is the largest ride total that still counts as low frequency. The base problem uses 1.

## Examples

The source shows no example. Both examples below are mine.

**Example 1 (mine):**

```text
users                     rides
user_id | city            ride_id | ride_date  | ride_rating | user_id
1       | Austin          101     | 2026-07-01 | 5           | 2
2       | Austin          102     | 2026-07-02 | 4           | 3
3       | Austin          103     | 2026-07-03 | 3           | 3
4       | Phoenix         104     | 2026-07-04 | NULL        | 5
5       | Phoenix         105     | 2026-07-05 | 5           | 5

result
city    | low_frequency_user_count
Austin  | 2
Phoenix | 1
```

In Austin, user 1 has no ride, user 2 has one ride and user 3 has two rides, so the count is 2. In Phoenix, user 4 has no ride and user 5 has two rides, so the count is 1.

**Example 2 (mine):** In one city, every user rides often.

```text
users = [(1, "Austin"), (2, "Miami")]
rides = [(1, "2026-07-01", 5, 2), (2, "2026-07-02", 5, 2)]

result = [("Austin", 1), ("Miami", 0)]
```

## Constraints

- The source gives no limits.
- `user_id` is unique in `users`, and `ride_id` is unique in `rides`.
- Ids are integers, `city` is a string and `ride_date` is a `YYYY-MM-DD` string. `ride_rating` may be NULL.
- Ids fit in a signed 64-bit integer.
- `max_rides` is an integer that is 0 or larger.
- Bad input raises `ValueError`.

## Variants

The source shows no variant. These are my own practice extensions.

- **Hide empty cities:** `cities_with_low_frequency_users(users, rides, max_rides=1)` returns only the cities whose count is at least 1.
- **Date window:** `low_frequency_users_in_window(users, rides, start_date, end_date, max_rides=1)` counts only the rides dated inside the window. Both end dates are inside.
- **Share per city:** `low_frequency_share_by_city(users, rides, max_rides=1)` returns `(city, low_frequency_user_count, user_count, share)`, where `share` is the first count divided by the second.

## Follow-ups

The source shows no follow-up. These are my own.

1. A city has users but none of them is low frequency. What does your query return for it?
2. What changes if `users` can hold the same user in two identical rows?
3. A ride row has a `user_id` that is not in `users`, or is NULL. What happens to it?
4. The `rides` table is very large. How would you make the query faster?
5. How would you count rides in July only, without losing users who did not ride in July?

## Assumptions

- **Cities with no match:** Every city in `users` appears in the result, with 0 when none of its users is low frequency. The source says "for each city" and does not settle this.
- **Row order:** Rows are sorted by `city` ascending, by character code. The source states no order.
- **City names:** Two names are the same city only when the strings are identical. An empty string is a valid name. A NULL city is rejected.
- **Total rides:** The count covers every ride row of the user, over all dates and ratings.
- **Unknown riders:** A ride whose `user_id` is NULL or not in `users` is ignored.
- **Exact boundary:** A user with exactly `max_rides` rides counts. A user with `max_rides + 1` rides does not.
- **Empty input:** No users gives an empty result, even when there are rides.
