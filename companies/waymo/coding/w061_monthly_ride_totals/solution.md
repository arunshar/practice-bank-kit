# w061: Solution

**Clarifying questions:**

- Should `month` include the year? I assume yes, so it looks like `2024-03`.
- Can `ride_rating` be NULL? If so, does that ride still count in `total_rides`?
- Are ratings whole numbers, and how should an exact half round?
- Is `ride_date` a date or a timestamp, and in which time zone?
- Should a month with no rides appear as a row?
- Which SQL engine runs the query? Date functions differ between engines.

**Brute force:** List the distinct months. For each month, run one subquery for the count and one for the average. With $n$ rides and $m$ months, and no index, this reads $O(n \cdot m)$ rows.

**Optimal approach:** Turn each date into a year and month label, and group by that label once. `COUNT(*)` counts every ride. `COUNT(ride_rating)` and `SUM(ride_rating)` skip NULL ratings. The key insight is that each month needs only three running numbers, so one pass over the table is enough.

SQLite, as run by the tests:

```sql
SELECT strftime('%Y-%m', ride_date) AS month,
       COUNT(*) AS total_rides,
       ((200 * SUM(ride_rating) + COUNT(ride_rating))
           / NULLIF(2 * COUNT(ride_rating), 0)) / 100.0 AS avg_ride_rating
FROM rides
GROUP BY month
ORDER BY month DESC;
```

The long average expression handles exact halves. For a sum $s$ of $r$ ratings, the number of hundredths with halves going up is $\lfloor (200s + r) / (2r) \rfloor$. In an interview, write `ROUND(AVG(ride_rating), 2)` first and then name this edge case. SQLite averages in binary floating point. It returns 1.02 for $41/40 = 1.025$, which was checked with SQLite 3.53.2.

PostgreSQL differs in the date functions and in the rounding. `AVG` of an integer column is `numeric` there, and `ROUND` on `numeric` sends halves away from zero. The plain form is therefore enough. This query was not run for this bank.

```sql
SELECT to_char(date_trunc('month', ride_date), 'YYYY-MM') AS month,
       COUNT(*) AS total_rides,
       ROUND(AVG(ride_rating), 2) AS avg_ride_rating
FROM rides
GROUP BY 1
ORDER BY 1 DESC;
```

**Why it is optimal:** With no index or summary table, a correct query must read every row. Changing the date or rating of a row that was never read would change the right answer. So $n$ row reads are needed, and the grouped query does a constant number of them per row.

**Complexity:** A hash aggregate takes expected $O(n + m \log m)$ time and $O(m)$ memory. A plan that sorts the rows first takes $O(n \log n)$ time. The engine chooses the plan.

**Variants:**

- **Without a database:** Keep a dictionary from month to ride count, rated count and rating sum. Compute the average at the end with the same integer formula. This takes $O(n + m \log m)$ expected time.

**Follow-ups:**

1. **Months with no rides:** Build a calendar from the first month to the last with a recursive query. Left join the monthly totals to it, and use `COALESCE` for the count. The average stays NULL, because 0 would read as a very bad rating. PostgreSQL can build the calendar with `generate_series` and an interval of one month. The bank's query is in `solution.py`.
2. **Rated rides:** Add `COUNT(ride_rating)`. A reader can then see that an average of 5.00 rests on one ride.
3. **Billions of rows, every hour:** Store a summary table keyed by month with the ride count, rated count and rating sum. Refresh only the months that changed, including late ratings for old rides. Do not store the average alone, because averages of parts cannot be merged without their counts. Partition `rides` by month so a refresh reads only the needed partitions. Filter with a date range such as `ride_date >= '2024-03-01' AND ride_date < '2024-04-01'`, because a function around the column can stop the engine from using an index.

**Pitfalls:**

- Grouping by the month number alone merges March 2023 with March 2024.
- `COUNT(ride_rating)` as `total_rides` drops the unrated rides.
- `COALESCE(ride_rating, 0)` inside `AVG` pulls the average down.
- `SUM(ride_rating) / COUNT(ride_rating)` uses integer division in SQLite and PostgreSQL when the column is an integer.
- Ordering by a month name puts April before January. The `YYYY-MM` label sorts correctly as text.
- SQLite accepts `2024-02-30` in `strftime` and reports it as March. Validate dates when they are loaded.
- A recursive calendar on an empty table must return no rows.

**How to say it in the interview:**

1. "I will confirm that month includes the year, and ask how NULL ratings count."
2. "I group once by the year and month, with `COUNT(*)` and `AVG(ride_rating)`."
3. "I round to 2 decimals and order by the month label, newest first."
4. "`COUNT(*)` counts unrated rides, while `AVG` skips them. I will say if you want something else."
5. "Edge cases are an empty table, a month with no ratings, gaps between months and exact halves."
6. "At large scale I would keep monthly counts and sums and refresh only changed months."
