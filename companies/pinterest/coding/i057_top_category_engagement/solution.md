# i057 solution: Top two categories by engagement rate in each country

**Clarifying questions:**

1. Do tied rates leave a gap in the ranks? (We use no gaps.)
2. Are the last 30 days calendar days that include today, and in which time zone?
3. Does the 2-impression minimum apply before ranking?
4. What happens to a Pin with no row in `pin_info`, and is `pin_id` unique there?
5. Do repeated events from one user all count?
6. Should the rate be rounded for display?

**Brute force:** For each pair of country and category, scan all events to count its impressions and clicks. This costs $O(G \cdot E)$ for $E$ events and $G$ pairs, after each event has its category. Ranking by a correlated subquery then compares pairs inside a country, which is $O(G^2)$ when one country holds all pairs.

**Optimal approach:** Read the events of the window once and reduce them step by step.

```sql
WITH recent AS (
    SELECT user_id, pin_id, event_type, country_code
    FROM events
    WHERE event_ts >= :first_day AND event_ts < :day_after
),
totals AS (
    SELECT r.country_code, p.category,
           SUM(CASE WHEN r.event_type = 'impression' THEN 1 ELSE 0 END) AS impressions,
           SUM(CASE WHEN r.event_type = 'click' THEN 1 ELSE 0 END) AS clicks
    FROM recent AS r
    JOIN pin_info AS p ON p.pin_id = r.pin_id
    GROUP BY r.country_code, p.category
    HAVING SUM(CASE WHEN r.event_type = 'impression' THEN 1 ELSE 0 END) >= 2
),
ranked AS (
    SELECT country_code, category, impressions, clicks,
           CAST(clicks AS REAL) / impressions AS engagement_rate,
           DENSE_RANK() OVER (
               PARTITION BY country_code
               ORDER BY CAST(clicks AS REAL) / impressions DESC
           ) AS "rank"
    FROM totals
)
SELECT country_code, category, impressions, clicks, engagement_rate, "rank"
FROM ranked
WHERE "rank" <= 2
ORDER BY country_code, "rank", category;
```

The key insight is the order of the steps. Filter the dates first, then count with conditional sums, then drop small pairs with `HAVING`, and only then rank. The rank filter sits in an outer query because window functions run after `WHERE`.

`:first_day` is `today - 29 days` and `:day_after` is `today + 1 day`, both as `YYYY-MM-DD` text. The text comparison works because `event_ts` starts with the date in the same form.

The rates are floating-point numbers, and ties still come out right for realistic counts. Each rate is one division of two exact integers, rounded once, so 1/2 and 2/4 give the same number. Two different fractions stay different while impression counts are below about 67 million ($2^{26}$) and the rate is at most 1. For larger counts, use an exact decimal type or compare by cross multiplication, and state the rule.

**PostgreSQL differences:** This version has not been run here.

- You can use `COUNT(*) FILTER (WHERE r.event_type = 'click')` for the conditional counts.
- Write `clicks::numeric / impressions`, because integer division truncates there too.
- Write the window as `event_ts >= CURRENT_DATE - 29 AND event_ts < CURRENT_DATE + 1` for a `timestamp` column. `CURRENT_DATE` follows the session time zone, while `date('now')` in SQLite is the UTC date.
- Quote the column name `"rank"` to be safe. MySQL 8 reserves the word, so quote it with backticks there.

**Why it is optimal:** Without a stored summary, a correct query must examine every event in the 30 days. Changing one unread event from impression to click can change a rate and therefore the result. The query above reads those events once, given an index or partition on `event_ts`. Without one, the engine scans the whole table.

**Complexity:** Let $W$ be the events in the window, $P$ the rows of `pin_info` and $G$ the pairs. With hash joins and hash grouping, the expected time is $O(W + P + G \log G)$. An engine that groups or joins by sorting pays $O(W \log W)$ or more, and SQLite often sorts for `GROUP BY`. The grouped state holds $O(G)$ rows, and a hash join can need $O(P)$ extra memory.

**Variants:**

- **Older database:** The rank of a row is one plus the number of different higher rates in its country. A correlated `COUNT(DISTINCT ...)` computes it. It costs up to $O(G^2)$, which is acceptable because $G$ is at most countries times categories.
- **Count people:** First make one row per country, category and user with two flags, `saw` and `tapped`. Then count the users with `saw = 1` and sum `tapped` over them. This keeps the rate at most 1 and limits the effect of one very active user.
- **Missing categories:** `LEFT JOIN pin_info` and keep the rows where `p.pin_id IS NULL`. This shows how much traffic the inner join drops.

**Follow-ups:**

1. **Which ranking function:** `DENSE_RANK` gives 1, 1, 2, so rank 2 is the second best rate. `RANK` gives 1, 1, 3, so a tie at the top leaves no rank 2. `ROW_NUMBER` gives 1, 2, 3 and cuts a tie arbitrarily, which breaks the rule to keep ties.
2. **Filtering on the rank:** `WHERE` runs before grouping and before window functions, so the rank does not exist yet. Compute it in a CTE and filter outside. Some warehouses offer `QUALIFY` for this.
3. **Small samples:** Raise the minimum impressions to a number the team agrees on. Another choice is to rank by a smoothed rate, $(c + \alpha) / (n + \alpha + \beta)$, or by the lower bound of the Wilson interval. Here $c$ is clicks and $n$ is impressions. Say that this changes the metric, so the owner of the metric must agree.
4. **Billions of rows:** Partition `events` by date so the query reads only 30 partitions. Build a daily table of impressions and clicks per country and category, and sum 30 of its rows per pair. Add counts and divide at the end, because an average of daily rates gives the wrong number. Distinct users cannot be added across days, so that variant needs per-user rows or an approximate sketch.
5. **Local dates:** Join a table that gives the time zone of each country and convert `event_ts` before taking the date. Countries with several zones need one agreed zone or a zone per event. Filter on a slightly wider UTC range first, so the partition pruning still works.
6. **Rate above 1:** A user can click more than once per impression, a click can fall inside the window while its impression falls before it, or impression logging can lose rows. Check which one applies. Then count at most one click per impression, which needs an impression id on each click, or use the per-user rate.

**Pitfalls:**

- `clicks / impressions` with two integers truncates, so every rate below 1 becomes 0.
- Using `ROW_NUMBER` or a row limit drops tied rows.
- `LIMIT` also applies to the whole result and not to each country.
- Ranking before the impression filter lets a dropped category occupy rank 1.
- `event_ts <= today` misses all of today's timestamps, because `'2026-03-30 09:00:00'` sorts after `'2026-03-30'`.
- `event_ts >= today - 30 days` with today included covers 31 calendar days.
- `COUNT(CASE WHEN ... THEN 1 ELSE 0 END)` counts every row, because 0 is not `NULL`.
- A duplicate `pin_id` in `pin_info` multiplies the counts in the join.

**How to say it in the interview:**

1. "I will restate the grain: one output row per country and category, for 30 calendar days including today."
2. "I want to confirm the tie rule. I will use `DENSE_RANK`, so tied rates share a rank and no rank is skipped."
3. "First I filter the dates with a half-open range. Then I join to `pin_info` and count with conditional sums."
4. "I apply the 2-impression minimum in `HAVING`, so small pairs never take a rank. I also cast before dividing."
5. "Then I rank inside each country and filter on the rank in an outer query."
6. "I would test a tie, a boundary timestamp and a Pin without a category, and I would report how many events the inner join drops."
