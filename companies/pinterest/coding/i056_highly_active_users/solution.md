# i056: Share of highly active users per country (SQL)

**Clarifying questions:**

- Is today a parameter or the database clock, and which time zone defines a calendar date?
- Does a user who appears in two countries count once in each country? (The problem says yes.)
- Do the 4 days and the day with 3 surfaces have to come from the same country? (Yes.)
- Can `surface`, `user_id` or `country_code` be NULL?
- Should a country with no highly active user still appear with 0?

**Brute force:** List the distinct (country, user) pairs in the window. For each pair, run one correlated subquery that counts its dates and another that checks for a day with 3 surfaces. Without an index, each subquery scans all $n$ rows. With $p$ pairs, the cost is $O(pn)$, which is $O(n^2)$ when most rows belong to different users.

**Optimal approach:** The two tests live at two different levels, so aggregate one level at a time.

1. `windowed` keeps the rows of the 7 days and turns each timestamp into a date.
2. `per_day` makes one row per (country, user, date) with `COUNT(DISTINCT surface)`.
3. `per_user` makes one row per (country, user). `COUNT(*)` is the number of active days, and `MAX(surfaces)` is the best single day.
4. The final step groups by country. It counts all users and, with `CASE`, the users who pass both tests.

The key insight is that `MAX(surfaces) >= 3` says "some day had 3 surfaces". A distinct count of surfaces per user would mix different days and would be wrong.

```sql
WITH windowed AS (
    SELECT country_code, user_id, surface, date(impression_ts) AS day
    FROM impressions
    WHERE impression_ts >= date(:today, '-6 days')
      AND impression_ts <  date(:today, '+1 day')
      AND country_code IS NOT NULL
      AND user_id IS NOT NULL
),
per_day AS (
    SELECT country_code, user_id, day, COUNT(DISTINCT surface) AS surfaces
    FROM windowed
    GROUP BY country_code, user_id, day
),
per_user AS (
    SELECT country_code, COUNT(*) AS active_days, MAX(surfaces) AS best_day_surfaces
    FROM per_day
    GROUP BY country_code, user_id
)
SELECT country_code,
       COUNT(*) AS active_users,
       SUM(CASE WHEN active_days >= 4 AND best_day_surfaces >= 3
                THEN 1 ELSE 0 END) AS highly_active_users,
       (20000 * SUM(CASE WHEN active_days >= 4 AND best_day_surfaces >= 3
                         THEN 1 ELSE 0 END) + COUNT(*)) / (2 * COUNT(*)) / 100.0
           AS highly_active_pct
FROM per_user
GROUP BY country_code
ORDER BY highly_active_pct DESC, country_code ASC;
```

**Rounding:** The percentage is computed in integers. `(20000 * high + users) / (2 * users)` is the number of hundredths of a percent, with halves rounded up, and the division by `100.0` comes last. The shorter `ROUND(100.0 * high / users, 2)` is fine to say first. It works on a float, so it can round a halfway value down. In a run with SQLite 3.53, 3 of 4000 users gave 0.07, while exact half-up rounding gives 0.08.

**PostgreSQL differences (not run):**

- Write the bounds as `impression_ts >= CAST(:today AS date) - 6` and `impression_ts < CAST(:today AS date) + 1`.
- Write the date as `impression_ts::date`. For a `timestamptz` column, use `(impression_ts AT TIME ZONE 'UTC')::date` and compare against UTC instants. Otherwise the session time zone decides the date.
- `100.0 * SUM(...) / COUNT(*)` is `numeric`, so `ROUND(x, 2)` is exact and replaces the integer formula. There is no two-argument `ROUND` for `double precision`.
- The conditional count can be written `COUNT(*) FILTER (WHERE active_days >= 4 AND best_day_surfaces >= 3)`. Recent SQLite versions accept this form too.

**Why it is optimal:** Any window row can change the answer, for example by naming a country that no other row names. A correct query therefore has to read every window row, unless an index or summary already holds its content. The query reads each window row once and then only groups smaller and smaller sets. Grouping by sorting adds a logarithmic factor, and hash grouping avoids it in expectation. The last `ORDER BY` also sorts the countries.

**Complexity:** Let $n$ be the number of rows in the window. Time is $O(n \log n)$ with sort-based grouping, or expected $O(n + C \log C)$ with hash grouping for $C$ countries. Extra space is $O(n)$ in the worst case. With no index on `impression_ts` or date partitions, the database also scans the older rows.

**Variants:** The source lists none. These changes of mine are small.

- **Other thresholds:** Replace 4, 3 and the 6-day offset with bound parameters.
- **Three surfaces over the whole week:** Compute `COUNT(DISTINCT surface)` per (country, user) from `windowed`, not from `per_day`.
- **Three highly active days needed:** Use `SUM(CASE WHEN surfaces >= 3 THEN 1 ELSE 0 END)` in `per_user`.

**Follow-ups:**

- **PostgreSQL and time zones:** See the list above. I would first agree on the reporting time zone, because it moves impressions between dates and can change who qualifies. A local-day definition needs a time zone per user or country.
- **Billions of rows:** Partition by date, so the query reads only 7 partitions. Keep a daily table keyed by (date, country, user, surface), built once per day. The weekly query then reads that much smaller table. Late events need a rebuild of the recent days. A table with only a surface count per day is also enough here, because the rule never unions surfaces across days.
- **Each of the last 30 days:** Build `per_day` once for 36 days. Join it to a list of 30 end dates with `day BETWEEN end_date - 6 AND end_date`, and add `end_date` to each grouping key. A 7-day window function is another choice. It must use a date range and not a row count, because users skip days. It also needs a row for every user and date, including empty dates. Without those rows, it misses a user who was active in the window but not on its end date.
- **One home country per user:** Pick it with `ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY active_days DESC, impressions DESC, country_code)`. Then agree whether activity in other countries counts toward the two tests, because that changes the metric.
- **Testing:** Use tiny fixtures for each boundary: day 7 and day 8, 3 and 4 active days, 2 and 3 surfaces, two countries and NULL surfaces. Compare the query with a plain Python count on random data. On real data, check that `active_users` matches an independent `COUNT(DISTINCT user_id)` per country.

**Pitfalls:**

- Counting distinct surfaces over the whole week passes users who never used 3 on one day.
- Counting rows instead of distinct dates inflates the number of active days.
- `BETWEEN :today - 6 AND :today` on a timestamp drops almost all of today.
- Subtracting 7 days gives a window of 8 dates.
- `SUM(...) / COUNT(*) * 100` is integer division and returns 0 for every share below 1.
- Grouping by user alone merges activity from different countries.
- An inner join from all users to the highly active users drops countries whose share is 0.

**How to say it in the interview:**

1. "I will confirm the window, the time zone and that each country is judged alone."
2. "The rules live at three levels: user-day, user and country. I will write one CTE per level."
3. "At the user-day level I count distinct surfaces. At the user level I count days and take the maximum of that number."
4. "At the country level I count users and use conditional aggregation, so countries with zero stay in the result."
5. "I will check the edges: day 7 against day 8, today late at night, integer division and NULLs."
6. "For scale I would partition by date and keep a daily summary per user and surface."
