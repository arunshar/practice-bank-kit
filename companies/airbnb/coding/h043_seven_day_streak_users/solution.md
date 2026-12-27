# h043: Solution

**Clarifying questions:**

1. Is `impression_date` a plain date, and in which time zone was it cut? I will assume a plain date in one agreed zone.
2. Can a user have several rows on one day? The question says yes, and the day counts once.
3. For a ten-day run, do you want one row with the full run, or each seven-day window? I will return the full run.
4. If a user qualifies twice, do you want both streaks or one row per user? I will return both.
5. Which database do you use? The date arithmetic differs among engines.

**Brute force:** Treat each distinct active day as a possible start. Count the user's distinct active days in the seven-day window that begins there, and keep the user when the count is 7.

```sql
WITH days AS (
    SELECT DISTINCT user_id, impression_date FROM impressions
)
SELECT DISTINCT a.user_id
FROM days AS a
WHERE (SELECT COUNT(*)
       FROM days AS b
       WHERE b.user_id = a.user_id
         AND julianday(b.impression_date) - julianday(a.impression_date) BETWEEN 0 AND 6) = 7;
```

This finds the users but not the full streaks. Let $m$ be the number of distinct (user, day) pairs. Without an index, each start can scan all pairs, so the cost is $O(m^2)$. I ran this query on 100 random tables, and it found the same users as the final solution.

**Optimal approach:** This is the "gaps and islands" pattern. An island is a run of consecutive days.

The key insight is that the date and the row number move together inside a run. Sort one user's distinct dates and number them 1, 2, 3 and so on. The next day in a run adds 1 to the date and 1 to the row number, so date minus row number does not change. After a gap, the date jumps by more than 1 while the row number still grows by 1, so the difference gets larger. It never comes back down, so two runs of one user cannot share a value.

| Date | Row number | Date minus row number |
|---|---|---|
| 2024-01-01 | 1 | 2023-12-31 |
| 2024-01-02 | 2 | 2023-12-31 |
| 2024-01-03 | 3 | 2023-12-31 |
| 2024-01-05 | 4 | 2024-01-01 |
| 2024-01-06 | 5 | 2024-01-01 |

The steps are:

1. Take the distinct pairs of user and date.
2. Number each user's dates in order with `ROW_NUMBER()`.
3. Subtract the row number from the date to get the run key.
4. Group by user and run key. Keep groups with `COUNT(*) >= 7`, and take the `MIN` and `MAX` date.

**PostgreSQL form:** I did not run this one, because no PostgreSQL server was available.

```sql
WITH distinct_days AS (
    SELECT DISTINCT user_id, impression_date
    FROM impressions
), keyed_days AS (
    SELECT user_id,
           impression_date,
           impression_date - CAST(ROW_NUMBER() OVER (
               PARTITION BY user_id ORDER BY impression_date
           ) AS integer) AS run_key
    FROM distinct_days
)
SELECT user_id,
       MIN(impression_date) AS streak_start_date,
       MAX(impression_date) AS streak_end_date
FROM keyed_days
GROUP BY user_id, run_key
HAVING COUNT(*) >= 7
ORDER BY user_id, streak_start_date;
```

**What differs from SQLite:**

- SQLite supports window functions from version 3.25. It stores the dates as text, so `solution.py` uses `julianday(impression_date)` to get a number. PostgreSQL has a real `DATE` type.
- PostgreSQL subtracts an integer from a date. `ROW_NUMBER()` returns `bigint`, so the cast is needed. `impression_date - rn * INTERVAL '1 day'` also works and gives a timestamp.
- MySQL 8 uses `DATE_SUB(impression_date, INTERVAL rn DAY)`.
- In PostgreSQL, one date minus another is an integer number of days. That replaces the `julianday` differences in the variants.

**Why it is optimal:** The query must read all of an unsorted table. Take $n \ge 7$ rows of one user in which $n - 1$ rows cover only six consecutive days. The last row is either a repeat or the seventh day, and the answer depends on it. A method that skips a row can therefore be wrong, so the lower bound is $\Omega(n)$ row reads.

The query reads the table once and adds a sort. The sort is not needed in theory. A program can keep a hash set of days per user and walk each run from its first day in $O(n)$ expected time. In SQL, the window query is the practical choice, because it has no self-join and an index can supply the order.

**Complexity:** Let $n$ be the number of rows and $m \le n$ the number of distinct (user, day) pairs. The time is $O(n \log n)$ for removing repeats and sorting. The extra space is $O(m)$. An index on `(user_id, impression_date)` supplies the rows in order, so an engine that uses it for each step can avoid the large sorts.

**Variants:**

1. **When the user qualified:** A user first completes seven days on day 7 of the earliest qualifying run. `super_user_since` takes the smallest start date and adds `min_days - 1` days.
2. **Longest streak:** `longest_streak_per_user` ranks each user's runs by length, then by start date, and keeps rank 1. `ROW_NUMBER` gives one row per user. `RANK` on length alone would return all tied runs.
3. **Exact windows:** `fixed_length_windows` looks six rows back with `LAG(impression_date, 6)`. The dates are distinct, so that row is exactly six days earlier only when no day is missing. This is a second short solution to the original task when only the users are needed.
4. **Super users today:** `active_streak_users` filters to the seven days that end on `as_of` and requires seven distinct dates. It needs no window function. On a table partitioned by date, write the filter as a plain range on `impression_date`, so that the engine reads only seven partitions.
5. **Forgive missed days:** The date minus row number trick does not work here, because a forgiven gap changes the difference. `streaks_with_missed_days` uses `LAG` to find the previous day and sets a flag of 1 when too many days were missed. A running sum of the flags numbers the streaks. An allowance of 0 gives the base problem, so this form is the more general one to remember.

**Follow-ups:**

1. **What goes wrong with repeated rows?** Suppose that a user has two rows on 3 January. They get row numbers 3 and 4, so the key changes in the middle of the run and a true streak is split. `COUNT(*)` would also count rows instead of days. `DENSE_RANK` keeps the key stable, but the count then has to be `COUNT(DISTINCT impression_date)`. Removing repeats first is simpler.
2. **What changes with a UTC timestamp?** Convert it to a local date first, and then take distinct dates. In PostgreSQL, with a `timestamptz` column, that is `(impression_ts AT TIME ZONE 'America/Los_Angeles')::date`. I would ask whether the business wants one global zone or each user's home zone, because the choice changes who qualifies.
3. **How do you handle billions of rows?** Build a daily table with one row per user and active date, and run the streak query on that. Partition it by date and cluster or sort it by user. All the work is per user, so the engine can spread users over workers by a hash of `user_id`. Removing repeats before the shuffle also limits the damage from a bot with millions of rows, because one user has at most one row per day. If only recent streaks matter, add a date filter, and remember that it cuts off streaks that began earlier.
4. **How do you serve this every day?** Keep a state table with `user_id`, `last_active_date` and `current_streak_start`. Each day, join it with that day's distinct users. If the last active date is yesterday, keep the start date. Otherwise set the start date to today. The user has a live qualifying streak when the last active date is today and today minus the start date is at least 6 days. Make the job safe to run twice by writing one snapshot per date and replacing it. When late data arrives, rebuild the snapshots from the affected date onward.
5. **How would you check the query?** Test runs of six, seven and eight days, a repeated row, a one-day gap, and runs across a leap day and a year end. Then compare it with a slow calendar walk on random small tables, as `test_solution.py` does. In production, I would also check that each returned row satisfies end minus start plus 1 equals the day count.

**Pitfalls:**

- A missing `DISTINCT` splits real streaks and inflates counts.
- A missing `PARTITION BY user_id` mixes the users' row numbers.
- Grouping by the run key alone merges different users that share a key.
- `COUNT(*) = 7` drops every streak longer than seven days.
- `LAG(impression_date)` equal to yesterday proves only two days in a row, not seven.
- Subtracting day-of-month numbers fails at a month end. Subtract real dates.
- Counting seven active days in a week of data is wrong when the rows are not distinct dates.

**How to say it in the interview:**

1. "A day counts once per user, and I will return each full run of at least seven days. Is that the output you want?"
2. "First I take distinct user and date pairs, because repeated impressions would break the numbering."
3. "Then I number each user's dates. Inside a run, the date and the row number both go up by one, so their difference is constant."
4. "I group by user and that difference, keep groups with at least seven rows, and take the first and last date."
5. "Let me trace 1, 2, 3, 5 and 6 January. The first three rows share one key, and the last two share another, so the gap splits them."
6. "The cost is one sort by user and date. For a daily dashboard, I would keep each user's current streak start and update it once a day."
