# w060 solution: Low-frequency users in each city

**Clarifying questions:**

- Should a city with no low-frequency user appear with 0? I assume that it should.
- Is `user_id` unique in `users`? I assume that it is.
- Does "total rides" cover all time? I assume that it does.
- Does the result need an order? I sort by `city`.

**Brute force:** Loop over the users. For each user, scan all rides and count the matches. Add 1 to the city when the count is at most 1. This costs $O(U R)$ for $U$ users and $R$ rides. In SQL, a correlated subquery on a table with no index follows the same plan.

**Optimal approach:** The key insight is that the question has two levels of counting. The first level counts rides per user. The second level counts users per city. Start from `users`, so that a user with no ride still has a row.

```sql
WITH per_user AS (
    SELECT u.user_id, u.city, COUNT(r.ride_id) AS ride_count
    FROM users AS u
    LEFT JOIN rides AS r ON r.user_id = u.user_id
    GROUP BY u.user_id, u.city
)
SELECT city,
       SUM(CASE WHEN ride_count <= 1 THEN 1 ELSE 0 END)
           AS low_frequency_user_count
FROM per_user
GROUP BY city
ORDER BY city;
```

- `LEFT JOIN` keeps a user with no ride. That user gets one joined row whose ride columns are NULL.
- `COUNT(r.ride_id)` skips NULL, so the total is 0. `COUNT(*)` would give 1. The base answer would hide that bug, because 0 and 1 both count.
- The `CASE` inside `SUM` keeps a city whose count is 0.
- Each user has one row in `per_user`, so the outer query needs no `DISTINCT`.

**PostgreSQL:** The query above runs unchanged. You may write `COUNT(*) FILTER (WHERE ride_count <= 1)` in place of the `SUM`, and SQLite 3.30 or later accepts it too. `ride_date` would be a `DATE` column. PostgreSQL sorts text by the column collation, so mixed-case city names can come out in another order than in SQLite. The parameter syntax depends on the driver. These notes on PostgreSQL were not run.

**Why it is optimal:** Assume that `rides` has no index. A method that skips one ride row can be wrong, because that row could be the second ride of a user who otherwise has one. So it must read every ride in the worst case. It must also read every user. With hash aggregation, the query does this work in expected linear time.

**Complexity:** With hash join and hash aggregation, the expected time is $O(U + R + C \log C)$ for $C$ cities. The extra space is $O(U + R)$ or less. SQLite may group by sorting or through a temporary index, which gives about $O((U + R) \log (U + R))$. The real plan depends on the database, so check it with `EXPLAIN`.

**Variants:**

- **Another threshold:** Bind `max_rides` as a parameter in place of the literal 1.
- **Hide empty cities:** Move the test to `WHERE ride_count <= 1` and use `COUNT(*)`. Say that this drops cities with no match.
- **Date window:** Add `AND r.ride_date BETWEEN :start_date AND :end_date` to the `ON` clause. A `WHERE` clause would remove the NULL rows of users with no ride. With a timestamp column, use `>= start` and `< day after end`.
- **Share per city:** Take `AVG` of a 1.0 or 0.0 flag beside the two counts.

**Follow-ups:**

1. **City with no match:** It appears with 0, because the filter sits inside `SUM`. If the interviewer wants it gone, filter in `WHERE` or add `HAVING SUM(...) > 0`.
2. **Repeated user rows:** The join would multiply that user's rides, so a user with one ride would show a total of 2. Clean the table first with `WITH clean AS (SELECT DISTINCT user_id, city FROM users)` and join from `clean`. If one user has two different cities, ask which row is current.
3. **Unknown or NULL rider:** The join starts from `users`, so the row matches nothing and is ignored. I would also report such rows as a data quality problem.
4. **Very large `rides`:** An index on `rides(user_id)` can help the join. You can also aggregate `rides` by `user_id` first and then join the smaller result. Only the 0 or 1 test matters here, so an indexed lookup can stop at the second ride of each user. A daily summary table helps when the query runs often.
5. **July only:** Put the date test in the `ON` clause. Every registered user stays, and a user with no July ride gets 0. Ask whether users who registered after July should be left out. The tables have no registration date, so that needs a new column.

**Pitfalls:**

- Starting from `rides`, or using an inner join, loses the users with no ride.
- `COUNT(*)` after a left join counts 1 for a user with no ride.
- A `WHERE` condition on a `rides` column usually turns the left join into an inner join, unless the condition allows NULL.
- Writing `ride_count = 1` misses the users with 0 rides.
- Grouping by `city` alone in the first step counts rides per city, which is the wrong level.

**How to say it in the interview:**

1. "I need a ride total per user first, and then a user count per city."
2. "I start from `users` with a left join, because users with no ride must count."
3. "I count `r.ride_id`, so a user with no ride gets 0."
4. "I put the 0 or 1 test inside a `SUM`, so every city keeps a row."
5. "I check three users by hand, with 0, 1 and 2 rides."
6. "For a large table I would look at the plan and consider an index on `rides(user_id)`."
