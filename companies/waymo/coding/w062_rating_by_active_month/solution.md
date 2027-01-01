# w062: Solution

**Clarifying questions:**

- Is a month a year and month pair? I assume yes.
- Do skipped months count toward the third month? The statement says they do not.
- Is the average taken over rides or over users? The statement says rides.
- What should a city show when nobody reaches a third active month? I return NULL.
- Can `ride_rating` be NULL, and does such a ride make the month active? I assume it does.
- Should the output be rounded or ordered? I do not round, and I order by city.

**Brute force:** For each ride, a correlated subquery counts the separate months of the same user up to the month of this ride. That count is the active month number. With no index, each subquery scans the whole table, so $n$ rides cost $O(n^2)$. An index on `user_id` lets each subquery read only the $n_u$ rides of that user, for $O(\sum_u n_u^2)$ row reads in total.

**Optimal approach:** Number the months with a window function, then aggregate once.

1. Join `rides` to `users` and drop rides without a date.
2. Apply `DENSE_RANK()` per user, ordered by year and month. Rides in the same month tie, so they share a number. The next month gets the next number, even after a gap.
3. Group by city. `AVG(CASE WHEN month_no = 1 THEN ride_rating END)` averages only the first month rides, because `AVG` skips NULL. The third month works the same way.

```sql
WITH ranked AS (
    SELECT u.city, r.ride_rating,
           DENSE_RANK() OVER (PARTITION BY r.user_id
                              ORDER BY strftime('%Y-%m', r.ride_date)) AS month_no
    FROM rides AS r
    JOIN users AS u ON u.user_id = r.user_id
    WHERE r.ride_date IS NOT NULL
)
SELECT city,
       AVG(CASE WHEN month_no = 1 THEN ride_rating END) AS first_active_month_avg_rating,
       AVG(CASE WHEN month_no = 3 THEN ride_rating END) AS third_active_month_avg_rating
FROM ranked
GROUP BY city
ORDER BY city;
```

The page tags name window functions, `DENSE_RANK` and conditional aggregation, and this query follows them. The solution panel was closed, so the query itself is mine.

**Why it is optimal:** Without an index, any correct method reads every ride, because one unread ride could change an average or a month number. That gives a lower bound of $\Omega(n)$ for $n$ rides. The window step is usually a sort, which costs $O(n \log n)$. I do not claim that the sort is necessary. The Python version groups with hash tables and sorts only the months of each user.

**Complexity:** The query costs about $O(n \log n)$ time and $O(n)$ working space, plus the join. The real plan depends on the database. The Python version costs $O(U + n + \sum_u k_u \log k_u + C \log C)$ expected time and $O(U + n)$ space. Here $U$ is the number of users, $C$ is the number of cities and $k_u$ is the number of active months of user $u$.

**Variants:**

1. **Equal weight per user:** Average each `(user, month_no)` group first, then average those values by city. A heavy rider then counts as much as a light rider.
2. **Calendar months:** Turn each date into `year * 12 + month`. Subtract the user's smallest value, and keep offsets 0 and 2. `DENSE_RANK` is wrong here because it closes gaps.
3. **Same users in both columns:** Take `MAX(month_no)` per user as a window value. Keep a rating only when that maximum is at least 3. A `WHERE` filter would drop cities with no such user, so the condition sits inside `CASE`.

**Follow-ups:**

1. **Support counts:** Use `COUNT(DISTINCT CASE ... THEN user_id END)` for users and `COUNT(CASE ... THEN ride_rating END)` for rated rides. A third month average over three rides should not drive a decision.
2. **Python without SQL:** Build `user -> month -> ratings`, sort each user's month keys, and add the ratings of positions 0 and 2 into per city sums and counts.
3. **Are riders happier over time:** The two columns alone cannot show that. The first column includes users who left after one month, and the third includes only users who stayed. Stayers may have rated higher from the start. Compare the same users with variant 3, look at the support counts, and check whether the calendar period or the city mix changed. Even then this is an observation, and it does not prove a cause.
4. **PostgreSQL and scale:** Replace `strftime('%Y-%m', r.ride_date)` with `date_trunc('month', r.ride_date)`. `AVG` of an integer column returns `numeric` there. PostgreSQL puts a NULL city last in ascending order, so write `ORDER BY city NULLS FIRST` to match. An index on `rides (user_id, ride_date)` orders the rows by user and date. The window orders by a computed month, so the planner may still sort the rows of each user. On a very large table, keep a summary table with one row per user and month holding the rating sum and count.

**Pitfalls:**

- `ROW_NUMBER` or `RANK` numbers the rides, so the value 3 no longer means the third active month.
- Ordering by the month number alone, without the year, merges Jan 2025 with Jan 2026.
- `CASE ... ELSE 0` adds zeros to the average. Leave out the `ELSE`.
- A `WHERE month_no = 3` filter drops the cities that have no third active month. Keep the condition inside `CASE`.
- A window result cannot be used in the `WHERE` of the same `SELECT`, so it needs a CTE or a subquery.
- Averaging per user first answers a different question, which the statement rules out.
- A NULL date becomes a NULL month, and SQLite sorts it first. Filter it before ranking.
- Integer division can truncate a hand written `SUM(...) / COUNT(...)`.

**How to say it in the interview:**

1. "I will restate the unit. Active months are numbered per user, and gaps are skipped."
2. "The average is over rides, so I aggregate ride rows once at the city level."
3. "I use `DENSE_RANK` over year and month, so rides in one month share a number."
4. "I use conditional `AVG` for month 1 and month 3, so both come from one pass over the ranked rows."
5. "I will check a user with a gap, a city with no third month, and a NULL rating."
6. "The third column has only retained users, so I would not read the difference as a rating trend without a same-users cut."
