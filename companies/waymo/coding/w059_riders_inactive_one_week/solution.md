# w059: Solution

**Clarifying questions:**

- Does `ride_date` hold a date or a timestamp, and in which time zone?
- Are both 2024-07-01 and 2024-07-07 inside the range?
- Is `user_id` unique in `users`? Can `rides.user_id` be NULL or unknown?
- Is there a signup date? Should a user who signed up after the week count?
- Does a cancelled ride appear in `rides`? The listed columns have no status.

**Brute force:** For each user, scan the whole `rides` table and look for a ride in the week. Count the users for whom the scan finds nothing. With $U$ users and $R$ rides this costs $O(U \cdot R)$.

**Optimal approach:** Start from `users`, because only that table knows about users who never rode. Left join each user to that user's rides inside the week. A left join keeps a user with no match and fills the ride columns with NULL. Keep those rows and count them. This pattern is called an anti-join.

```sql
SELECT COUNT(*) AS inactive_user_count
FROM users AS u
LEFT JOIN rides AS r
       ON r.user_id = u.user_id
      AND r.ride_date >= '2024-07-01'
      AND r.ride_date <  '2024-07-08'
WHERE r.ride_id IS NULL;
```

The date test belongs in `ON`. It decides which rides can match. The `WHERE` clause then keeps the users with no match.

The upper bound is `< '2024-07-08'`, so a ride at 18:30 on 7 July is inside the week.

**Why it is optimal:** Take the case with no index and no stored summary. A correct query must then look at every ride, because one unread ride could belong to an otherwise inactive user inside the week. It must also account for every user. So $U + R$ work cannot be avoided in that case, and a hash anti-join reaches it. An index changes the case, because the query can then skip rides outside the week.

**Complexity:**

- A hash anti-join takes expected $O(U + R)$ time. Its memory grows with the smaller input or the set of matched keys, depending on the engine's plan.
- With an index on `rides(user_id, ride_date)`, one lookup per user takes $O(U \log R)$ time to find whether a ride exists. A left join also reads each matching ride before the filter, unless the engine plans it as an anti-join.
- The engine chooses the plan. Read it with `EXPLAIN QUERY PLAN` in SQLite or `EXPLAIN ANALYZE` in PostgreSQL.

`NOT EXISTS` is an equal way to write the query, and it states the intent directly:

```sql
SELECT COUNT(*) AS inactive_user_count
FROM users AS u
WHERE NOT EXISTS (SELECT 1 FROM rides AS r
                  WHERE r.user_id = u.user_id
                    AND r.ride_date >= '2024-07-01'
                    AND r.ride_date <  '2024-07-08');
```

**PostgreSQL:** Both queries above run unchanged when `ride_date` is a `date` or `timestamp` column. With `timestamptz`, state the time zone of the day boundaries. The Python code differs in the placeholders: `sqlite3` uses `:first`, and `psycopg` uses `%(first)s`. PostgreSQL sorts a NULL city last by default, so add `NULLS FIRST` to match variant 2.

**Variants:**

1. **Which users:** Select `u.user_id` with the same `NOT EXISTS` test and sort it.
2. **By city:** Group all users by city and add 1 for each inactive one. Filtering to inactive users first would drop a city that should show 0.
3. **Two kinds of inactive:** First keep the inactive users. Then test whether each one has any ride at all. Use `COALESCE`, because `SUM` over no rows is NULL.
4. **Lost riders:** Require a ride in the earlier range with `EXISTS`, and no ride in the current range with `NOT EXISTS`. The two ranges share a boundary and do not overlap.

**Follow-ups:**

1. **Date test in `WHERE`:** `WHERE r.ride_date >= ...` is never true for a NULL date, so users with no match vanish. Combined with `r.ride_id IS NULL`, the query then returns 0.
2. **`NOT IN` with a NULL:** `u.user_id NOT IN (SELECT user_id FROM rides WHERE ...)` is never true if the subquery returns a NULL. The count silently becomes 0. Use `NOT EXISTS`, or filter out the NULLs.
3. **`BETWEEN` on timestamps:** The upper value `'2024-07-07'` means midnight at the start of that day. Almost all rides on 7 July fall outside. A half-open range fixes this.
4. **Billions of rows:** Partition `rides` by date so the query reads only the week. Then count the distinct riders of the week and join them to `users`. An index on `(ride_date, user_id)` also serves this. For a daily dashboard, keep one row per user and day in a summary table.
5. **Late signups:** They should probably not count, but the tables have no signup date. Say so, and ask for the column. With it, add `u.signup_date < '2024-07-08'` to the `WHERE` clause.
6. **Checking the number:** Active users plus inactive users must equal all users. Count the active users with a separate query. Also look at a few users from each side.

**Pitfalls:**

- Starting from `rides` loses the users who never rode.
- `COUNT(r.ride_id)` on the unmatched rows gives 0. Use `COUNT(*)`.
- Testing `r.ride_rating IS NULL` is wrong, because a real ride can have no rating. Test a column that is never NULL in a real row, such as `ride_id`.
- `DATE_SUB` and date functions differ between engines. Literal bounds avoid the issue here.
- Wrapping `ride_date` in a function can stop the engine from using a plain index on it.

**How to say it in the interview:**

1. "I start from `users`, because users who never rode must be counted."
2. "I match each user only to rides in the week, using a half-open date range in the `ON` clause."
3. "A user with no match has a NULL `ride_id`, so I filter on that and count the rows."
4. "I avoid `NOT IN`, because one NULL `user_id` in `rides` would turn the answer into 0."
5. "I would test a ride on each edge of the week, a user with no rides and a ride with no user."
6. "On a large table I would check the plan and partition or index by date."
