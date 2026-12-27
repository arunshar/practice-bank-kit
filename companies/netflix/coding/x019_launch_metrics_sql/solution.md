# x019: Solution

**Clarifying questions:**

- What decision will the team make with this? A renewal decision, a marketing change and a home page change need different metrics.
- Which events do we already log, and does the client send watch time as deltas or as a position in the movie? I assume deltas.
- What does "complete" mean, and over how many days? I propose 90 percent of the runtime within 7 days.
- Does retention mean a return to this movie or to the service? I propose the service, because few people watch one movie again the next day.
- Is the time zone UTC or local time? Is the week a calendar week or a launch week?
- How late can events arrive, and does the raw table contain duplicates?

**Part 1, tables:** I start with the grain of each table, because the grain decides which joins are safe.

| Table | Grain | Reason |
|---|---|---|
| `movies` (given) | one movie | launch date and runtime |
| `users` (given) | one user | home country and signup cohort |
| `impressions` | one time the movie was shown | top of the funnel, with a click flag |
| `watch_events` | one player event | starts and watch time |
| `subscription_events` | one plan change | conversion, upgrade and churn |
| `user_day_watch` | one user, movie, day, country and device | small daily table that most reports read |

The fact tables carry `country` and `device` as they were at the time of the event. The user's home country can differ from the place where the user watches. The copy also saves a join on the largest table.

**Part 2, metrics:**

| Metric | Definition |
|---|---|
| Impressions and clicks | Rows shown to users, and the rows with a click |
| Play starts and viewers | Start events, and different users with a start |
| Completion rate | Viewers with at least 90 percent of the runtime in 7 days, divided by viewers whose 7 days are over |
| Watch time | Median and 90th percentile of the seconds per viewer |
| Day 1 and day 7 retention | Share of first-day viewers who start any title exactly 1 or 7 days later |
| Conversion | Share of exposed users without a plan who start one within 7 days |
| Churn | Members who cancel in the week, divided by members when the week opens |

**Brute force:** Load all events into memory and loop over them for each period, slice and user. With $N$ events, $U$ users and $C$ cells of period and slice, this costs $O(N \cdot U \cdot C)$ in the simplest form. The test file does a version of this for its small random tables. A more common first attempt in SQL joins impressions to watch events on user and movie. That join is slow, and its counts are also wrong, as the next section explains.

**Optimal approach:** The key insight is to bring every table to one row per thing that you count before you join or divide. Each query follows from it.

- **Funnel:** An impression and a start are different events with different grains. A join pairs 3 impressions with 2 starts and makes 6 rows, so both counts grow. I stack the two tables with `UNION ALL` and use 0 or 1 flags. Then one `GROUP BY` with `SUM` gives every count.
- **Completion:** A CTE finds one row per viewer, the first start. The join to later events then adds up seconds per viewer. The final `GROUP BY` works on one row per viewer with a 0 or 1 flag.
- **Retention:** The activity CTE uses `DISTINCT` to keep one row per user and day. Two `LEFT JOIN`s to it cannot multiply the viewers, so `COUNT(*)` stays the size of the group.

The second idea is maturity. A viewer who started yesterday did not have 7 days to finish. If that viewer stays in the denominator, the newest weeks look worse than they are. I leave such viewers out of completion, and I return `NULL` for retention.

The function `launch_funnel` takes the dimension as a word. A column name cannot be a bound parameter, so the word selects one of three fixed SQL fragments. The user's text never enters the SQL.

**Why it is optimal:** Any correct funnel query must read every impression and start of the movie since launch, because removing any one of those rows changes a count. This gives a lower bound of $\Omega(N)$ for $N$ such events. The funnel reads each of them once. The grouping costs $O(N)$ expected with hashing, or $O(N \log N)$ with sorting. I do not claim that the sort in the completion query is needed. `MIN(event_time)` with hashing finds the first time without a sort, but it needs one more step to get the device of that row.

**Complexity:** $N$ is the number of impressions and watch events that the query reads. $S$ is the number of subscription events, $U$ is the number of users, and $W$ is the number of weeks in the churn report.

| Query | Time | Extra space |
|---|---|---|
| `launch_funnel` | $O(N \log N)$ with sorting | $O(N)$ for the exact distinct count |
| `weekly_completion` | $O(N \log N)$ with a sorted or hashed join | $O(N)$ |
| `viewer_retention` | $O(N \log N)$ | $O(N)$ |
| `watch_time_percentiles`, `launch_ranking` | $O(N \log N)$ | $O(N)$ |
| `subscription_conversion` | $O((N + S) \log (N + S))$ | $O(N)$ |
| `weekly_churn` | $O((W U + S) \log (W U + S))$ | $O(W U)$ |
| `rebuild_user_day` | $O(N_d \log N_d)$ for the $N_d$ events of the day | $O(N_d)$ |

These bounds assume that an index lets the engine read only the rows that a query needs. The test schema has no secondary index, so SQLite reads whole tables. In a row store I would add `watch_events (movie_id, event_time)`, `watch_events (user_id, event_time)` and `subscription_events (user_id, event_time)`. The bounds of the conversion and churn queries depend on the last one, because they look up the plan state of one user at a time.

**Part 4, scale:** At 100 million rows per day and a rough 100 bytes per row, one day is about 10 GB before compression. The 100 bytes are my estimate.

- I partition `watch_events` by event date. Every query has a date range, and late data and backfills also work by date.
- I sort by `movie_id` inside each date, so a query for one movie skips most files.
- I do not partition by `movie_id` or `user_id`. That makes many tiny partitions, and a hit movie still makes one huge one.
- The partition column must appear in the filter without a function around it. The code writes `event_time < date(...)` for this reason.

With Spark and Apache Iceberg, the table could look like this. I did not run these statements.

```sql
CREATE TABLE watch_events (
    event_id BIGINT, event_time TIMESTAMP, user_id BIGINT, movie_id BIGINT,
    session_id STRING, country STRING, device STRING,
    event_type STRING, seconds_watched INT
)
USING iceberg
PARTITIONED BY (days(event_time));

ALTER TABLE watch_events WRITE ORDERED BY movie_id, user_id;
```

I sort by `movie_id` and do not hash it into buckets. A hash would send every row of a hit movie to one bucket.

**The pipeline:** The steps are these.

1. Player and home page events land in raw tables that keep the arrival time.
2. A daily or hourly job removes repeated `event_id` values and checks the rows, and then it writes `watch_events` by event date.
3. `rebuild_user_day` turns each changed date into `user_day_watch`.
4. The metric queries fill a small table with one row per movie, date, metric and slice.
5. The dashboard reads only that small table.

**Variants:**

1. **Watch time distribution:** I sum seconds per user first, and then I number the users by seconds inside each cell. The median is the row at place $\lceil n/2 \rceil$. The integer form `(50 * n + 99) / 100` gives the ceiling without floats. PostgreSQL has `percentile_disc(0.5) WITHIN GROUP (ORDER BY seconds)` for the same value.
2. **Subscription conversion:** The latest event before the first impression tells whether the user had a plan. Without that filter, existing members fill the denominator and the rate looks tiny. `EXISTS` avoids double counting when a user starts twice.
3. **Churn and upgrade:** A recursive CTE makes the weeks, beginning with the week before launch. Members are fixed when each week opens, so the numerator is a subset of the denominator. At real size I would replace the cross join of weeks and users with a plan history table that has `valid_from` and `valid_to`.
4. **Comparison with other movies:** Each movie is measured over its own first 7 days. A comparison of total views would favor old titles. `RANK` gives equal movies the same place.
5. **One pipeline step:** The function deletes the day and inserts it again inside one transaction. A second run gives the same table. A plain `INSERT` would double the numbers or fail on the key.

**What differs in PostgreSQL:** The query structure stays the same, but these details change.

- Use real `date` and `timestamp` columns. Write `launch_date + 7` for `date(launch_date, '+7 days')`, and `event_time::date` for `date(event_time)`.
- Subtract two dates to get days, because `julianday` does not exist there.
- Write the week as `launch_date + (event_time::date - launch_date) / 7 * 7`.
- Write the signup month as `to_char(signup_date, 'YYYY-MM')`, because `substr` needs text.
- `IS` between two values becomes `IS NOT DISTINCT FROM`. The type check in the schema is not needed with real date types.
- Parameter style depends on the driver. For example, psycopg uses `%(movie_id)s`.

**Follow-ups:**

1. **Which data validation do you add?** Some checks stop the run: a repeated `event_id`, a missing `user_id` or `movie_id`, negative seconds, a movie that is not in `movies`, and a row count far below the same weekday last week. Other checks only send an alert: a shift in the device mix, a higher share of late events, and more watch time than hours in the day for one user. I also compare the day's starts with the count from the player service. A blocked run leaves yesterday's correct table in place.
2. **Which partition keys do you choose?** I use event date for the fact table and for the metrics table, sorted by `movie_id` inside each date. I also keep the arrival time, so that the job can find which old dates received new rows. If retention becomes the main workload, I add a second table that is sorted by `user_id`.
3. **What do you do about skew?** First I aggregate per user, movie and day. The key then contains `user_id`, so the hit movie spreads over many workers. Next I broadcast the small `movies` table, so that the join does not shuffle the facts. If one key is still too large, I add a random salt to it, aggregate per salted key, and aggregate again without the salt. That second step works for sums. A distinct count needs a salt that comes from a hash of `user_id`, so that one user stays in one part. x036 covers this in full.
4. **How do you decide that the launch succeeded?** I agree on one main metric and its target before launch. My proposal is completers in the first 7 days, compared with similar titles over their own first 7 days. Completion rate and day 7 retention support it. Churn is a guardrail. A raw play count alone is weak, because strong promotion can raise starts while few people finish.
5. **Did the movie cause the change in churn?** These queries cannot show that. People who watch a new movie are often active members who would stay anyway. The baseline week shows a change over time, but holidays, prices and other releases also change churn. The best evidence is an experiment that holds back the promotion for a random group. Without one, I would compare matched groups or countries with different launch dates, and I would state the limits.
6. **How do you keep the queries fast?** Most reports read `user_day_watch`, which has at most one row per user, movie, day, country and device. Sums and exact viewer counts come from it. It lacks the exact time and the device of the first start, so I store one first-start row per user and movie in another small table. Viewer counts per day do not add up to a week, because one user can appear on several days. For flexible date ranges I store a HyperLogLog sketch per cell, which can be merged and has a small known error.
7. **What happens when events arrive late?** The job finds the event dates that got new rows and rebuilds those dates. It also rebuilds the metrics that depend on them, which reach back 7 days for completion and retention. I mark recent numbers as preliminary and close a date after an agreed delay, such as 3 days. Later corrections go through a recorded backfill.

**Pitfalls:**

- A join between impressions and starts multiplies the rows.
- `COUNT(*)` after a `LEFT JOIN` counts the users who did not return. Count a column of the joined table.
- A condition on the right table in `WHERE` turns the `LEFT JOIN` into an inner join.
- `SUM(flag) / COUNT(*)` is integer division in SQLite and PostgreSQL. Multiply by `1.0` first.
- Viewers who did not have the full 7 days make new weeks look bad.
- Viewers per country do not add up to total viewers, because one user can watch in two countries.
- `BETWEEN` with dates and times includes the midnight of the next day. Use `>=` and `<`.
- Completion as a sum of seconds counts a repeated scene twice. The largest position has the opposite problem, because a jump to the end looks like completion. Covered intervals of the movie solve both, at a higher cost.

**How to say it in the interview:**

1. "First I want to know the decision and agree on the main metric. I propose viewers who complete the movie in the first 7 days."
2. "I have movies and users. I need impressions, watch events and subscription events. Let me state the grain of each one."
3. "I will define each metric with its numerator, denominator and time period before I write SQL."
4. "For the funnel I stack the events and group once. For completion and retention I first reduce the data to one row per viewer."
5. "Let me check with a tiny case: one user, three impressions, two starts. I expect 3, 2 and one viewer."
6. "At 100 million rows per day I partition by event date, sort by movie, and serve reports from a daily table per user."

The report says that this interviewer interrupted at small mistakes. State the plan in one sentence before each query. When you are interrupted, answer the point, fix the line, and return to the plan aloud.
