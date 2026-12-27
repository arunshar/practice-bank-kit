# x019: Tables, metrics and SQL for a new movie launch

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Engineer | **Level:** not stated | **Round:** onsite, first 30 minutes of a 60-minute round | **Reported month:** Mar 2026 | **Mentions:** 1 | **Difficulty:** easy SQL, in the candidate's view

**Source:** a reported Netflix interview (Mar 2026).

**What the source shows:** The report gives the scenario, the four parts below, and the suggested tables and metrics. It says that the interviewer asked three SQL questions, but it does not give their text. It shows no schema, no example rows and no solution. The exact schema, the three queries, the numbered variants and all the example data here are ours. The candidate called the SQL easy. Nothing was run in that round, so it worked like a whiteboard.

## Problem

Netflix is about to launch a new movie. You are the data engineer who must build the pipeline and the SQL that tell the team whether the launch succeeds. The interviewer gives you two tables, one for movies and one for users. Everything else is up to you.

**Part 1, tables:** Say which other tables you need, and name the key columns of each one. The source suggests a movie dimension, a user table, a fact table of watch events, a table of impressions and clicks, and a table for subscriptions or retention. It suggests the columns `movie_id`, `user_id`, `event_time`, `country`, `device` and `session_id`.

**Part 2, metrics:** List the success metrics and define each one exactly. The source suggests impressions, play starts, completion rate, the distribution of watch time, day 1 and day 7 retention, subscription conversion or upgrade, and the change in churn or cancellation.

**Part 3, SQL:** Write queries for at least three key metrics. Use at least one `GROUP BY` and at least one CTE. Each metric must split by time (day or week) and by at least one of country, device or cohort.

**Part 4, scale:** The watch event table can receive more than 100 million rows per day. Choose partition keys with that in mind.

Answer Parts 1, 2 and 4 aloud before you read on, because the schema below answers part of Part 1.

### The schema for Part 3

`SCHEMA` in the code file creates these tables.

| Table | Columns |
|---|---|
| `movies` | `movie_id` (key), `title`, `launch_date`, `runtime_seconds` |
| `users` | `user_id` (key), `country` (home country), `signup_date` |
| `impressions` | `impression_id` (key), `event_time`, `user_id`, `movie_id`, `country`, `device`, `clicked` (0 or 1) |
| `watch_events` | `event_id` (key), `event_time`, `user_id`, `movie_id`, `session_id`, `country`, `device`, `event_type` (`start` or `progress`), `seconds_watched` |
| `subscription_events` | `event_id` (key), `event_time`, `user_id`, `event_type` (`start`, `upgrade` or `cancel`) |
| `user_day_watch` | `watch_date`, `movie_id`, `user_id`, `country`, `device`, `play_starts`, `watch_seconds`, with the first five columns as the key (used by Variant 5 only) |

A `progress` row holds the seconds that were played since the previous row of the same session. A `start` row holds 0 seconds.

### The three queries

Each query lives in a Python function that takes an open `sqlite3` connection and returns a list of tuples. Rows come back in ascending order of their first column and then their second column.

1. **Funnel:** `launch_funnel(conn, movie_id, period="day", dimension="country")` returns `(period_start, slice, impressions, clicks, play_starts, viewers)`. The period is `day` or `week`. The dimension is `country`, `device` or `cohort`. `viewers` counts the different users who started the movie in that cell.
2. **Completion rate:** `weekly_completion(conn, movie_id, as_of, days=7, percent=90)` returns `(week_start, device, viewers, completers, completion_rate)`. A viewer belongs to the week and the device of the first start. A completer watched at least `percent` percent of the runtime within `days` days, and the day of the first start is the first of those days.
3. **Retention:** `viewer_retention(conn, movie_id, as_of)` returns `(first_day, home_country, viewers, day_1_rate, day_7_rate)`. The group is all users who first started the movie on `first_day`. A user is retained on day $n$ when the user starts any movie exactly $n$ days after `first_day`.

`as_of` is the last day whose data is complete.

## Examples

All example data is ours. The movie that launches is movie 1.

`movies`: `(1, Glass Harbor, 2026-03-06, 6000)` and `(2, Old Road, 2026-02-01, 3000)`

`users`: `(1, US, 2025-01-10)`, `(2, US, 2026-02-20)`, `(3, CA, 2025-01-25)`, `(4, US, 2026-02-28)`, `(5, CA, 2026-02-02)`

`impressions`, all for movie 1:

| id | event_time | user | country | device | clicked |
|---|---|---|---|---|---|
| 1 | 2026-03-05 20:00:00 | 1 | US | tv | 1 |
| 2 | 2026-03-06 09:00:00 | 1 | US | tv | 0 |
| 3 | 2026-03-06 18:00:00 | 1 | US | tv | 1 |
| 4 | 2026-03-06 19:00:00 | 2 | US | phone | 1 |
| 5 | 2026-03-06 20:00:00 | 3 | CA | tv | 1 |
| 6 | 2026-03-07 10:00:00 | 4 | US | phone | 0 |
| 7 | 2026-03-07 11:00:00 | 5 | CA | phone | 0 |

`watch_events`:

| id | event_time | user | movie | session | country | device | type | seconds |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-02-01 20:00:00 | 1 | 2 | s1 | US | tv | start | 0 |
| 2 | 2026-02-01 20:50:00 | 1 | 2 | s1 | US | tv | progress | 3000 |
| 3 | 2026-03-06 18:01:00 | 1 | 1 | s2 | US | tv | start | 0 |
| 4 | 2026-03-06 19:01:00 | 1 | 1 | s2 | US | tv | progress | 3600 |
| 5 | 2026-03-07 08:00:00 | 1 | 1 | s3 | US | phone | start | 0 |
| 6 | 2026-03-07 08:30:00 | 1 | 1 | s3 | US | phone | progress | 1800 |
| 7 | 2026-03-06 19:05:00 | 2 | 1 | s4 | US | phone | start | 0 |
| 8 | 2026-03-06 19:25:00 | 2 | 1 | s4 | US | phone | progress | 1200 |
| 9 | 2026-03-13 21:00:00 | 2 | 2 | s5 | US | phone | start | 0 |
| 10 | 2026-03-06 20:05:00 | 3 | 1 | s6 | CA | tv | start | 0 |
| 11 | 2026-03-06 21:45:00 | 3 | 1 | s6 | CA | tv | progress | 6000 |
| 12 | 2026-03-14 12:00:00 | 4 | 1 | s7 | US | phone | start | 0 |
| 13 | 2026-03-14 12:10:00 | 4 | 1 | s7 | US | phone | progress | 600 |

`subscription_events`, used by the variants only:

| id | event_time | user | type |
|---|---|---|---|
| 1 | 2025-01-10 00:00:00 | 1 | start |
| 2 | 2025-01-25 00:00:00 | 3 | start |
| 3 | 2026-02-20 00:00:00 | 2 | start |
| 4 | 2026-03-02 00:00:00 | 2 | cancel |
| 5 | 2026-03-06 19:04:00 | 2 | start |
| 6 | 2026-03-08 00:00:00 | 3 | upgrade |
| 7 | 2026-03-15 00:00:00 | 3 | cancel |

**Example 1:** `launch_funnel(conn, 1)` returns these rows. Impression 1 came before launch day, so it does not count.

```
("2026-03-06", "CA", 1, 1, 1, 1)
("2026-03-06", "US", 3, 2, 2, 2)
("2026-03-07", "CA", 1, 0, 0, 0)
("2026-03-07", "US", 1, 0, 1, 1)
("2026-03-14", "US", 0, 0, 1, 1)
```

**Example 2:** `weekly_completion(conn, 1, "2026-03-20")` returns these rows. User 1 watched 3600 seconds on a TV and 1800 on a phone. The sum of 5400 is exactly 90 percent of 6000, so user 1 is a completer in the `tv` row.

```
("2026-03-06", "phone", 1, 0, 0.0)
("2026-03-06", "tv", 2, 2, 1.0)
("2026-03-13", "phone", 1, 0, 0.0)
```

**Example 3:** `viewer_retention(conn, 1, "2026-03-14")` returns these rows. User 1 came back on day 1, and user 2 came back on day 7 with another movie. The last row has `None` because its day 1 and day 7 are not over yet.

```
("2026-03-06", "CA", 1, 0.0, 0.0)
("2026-03-06", "US", 2, 0.5, 0.5)
("2026-03-14", "US", 1, None, None)
```

## Constraints

- The watch event table can receive more than 100 million rows per day (from the source).
- The SQL needs at least one `GROUP BY` and at least one CTE (from the source).
- Each metric splits by day or week and by at least one of country, device or cohort (from the source).
- The tests run the SQL through the standard `sqlite3` module. They use small tables.
- An invalid argument raises `ValueError`. The Assumptions list says which arguments are invalid.

## Variants

The source names all of these metrics or asks for a pipeline, but the functions are ours.

1. **Watch time distribution:** `watch_time_percentiles(conn, movie_id)` returns `(week_start, device, viewers, median_seconds, p90_seconds)`. It uses the total seconds of each user on that device in that week.
2. **Subscription conversion:** `subscription_conversion(conn, movie_id, as_of, days=7)` returns `(first_seen_day, country, exposed, converted, conversion_rate)`. The group is the users without an active plan when they first saw the movie on or after launch day. A user converts by starting a plan within `days` days.
3. **Churn and upgrade:** `weekly_churn(conn, movie_id, as_of)` returns `(week_start, country, members, upgraded, cancelled, churn_rate)`. The first week is the seven days before launch, so the team can compare the later weeks with it. The country is the home country.
4. **Comparison with other movies:** `launch_ranking(conn, as_of, days=7)` returns `(country, place, movie_id, viewers, watch_seconds)`. It compares every movie over its own first `days` days.
5. **One pipeline step:** `rebuild_user_day(conn, day)` fills `user_day_watch` for one day from `watch_events` and returns the number of rows for that day. A second run must leave the same rows. A run after a late event must include that event.

On the example data, the variants return these rows:

```
watch_time_percentiles(conn, 1)
    ("2026-03-06", "phone", 2, 1200, 1800)
    ("2026-03-06", "tv", 2, 3600, 6000)
    ("2026-03-13", "phone", 1, 600, 600)
subscription_conversion(conn, 1, "2026-03-20")
    ("2026-03-06", "US", 1, 1, 1.0)
    ("2026-03-07", "CA", 1, 0, 0.0)
    ("2026-03-07", "US", 1, 0, 0.0)
weekly_churn(conn, 1, "2026-03-19")
    ("2026-02-27", "CA", 1, 0, 0, 0.0)
    ("2026-02-27", "US", 2, 0, 1, 0.5)
    ("2026-03-06", "CA", 1, 1, 0, 0.0)
    ("2026-03-06", "US", 1, 0, 0, 0.0)
    ("2026-03-13", "CA", 1, 0, 1, 1.0)
    ("2026-03-13", "US", 2, 0, 0, 0.0)
launch_ranking(conn, "2026-03-12")
    ("CA", 1, 1, 1, 6000)
    ("US", 1, 1, 2, 6600)
    ("US", 2, 2, 1, 3000)
rebuild_user_day(conn, "2026-03-06")
    3
```

A second data engineering report has another SQL set, which is x020 (streaming_analytics_sql).

## Follow-ups

The first three come from the report, where they were rapid spoken questions. The full production question is x036 (launch_pipeline_production). The last four are ours.

1. Which data validation do you add before this runs in production?
2. Which partition keys do you choose, and why?
3. One very popular movie causes data skew. What do you do?
4. How do you decide that the launch succeeded?
5. Did the movie cause the change in churn?
6. How do you keep these queries fast at 100 million events per day?
7. What happens to a published number when events arrive late?

## Assumptions

The source leaves all of these points open. These are our choices.

- **Launch day:** Events before `launch_date` do not count for any metric of that movie. An event at 00:00:00 on launch day counts. The baseline week of `weekly_churn` is the one exception.
- **Time:** Every time is UTC text in the form `YYYY-MM-DD HH:MM:SS`. A day is a UTC calendar day.
- **Week:** A week is a launch week. The first one covers launch day and the six days after it. `week_start` is the first day of the week.
- **Country and device:** These come from the event in the funnel, the conversion query and the ranking. Retention and churn use the home country. A cohort is the signup month in the form `YYYY-MM`.
- **First start tie:** When two starts of one user share a second, the lower `event_id` is the first one. The same rule applies to `impression_id`.
- **Completion:** Seconds add up over all sessions and devices from the first start. Exactly `percent` percent counts as complete. Seconds that were watched twice count twice.
- **Days that are not over:** `weekly_completion`, `subscription_conversion` and `launch_ranking` leave out a viewer, user or movie whose `days` days end after `as_of`. `viewer_retention` keeps the row, but the rate is `None` until that day is complete. `weekly_churn` returns only complete weeks.
- **Periods in days:** A period of 7 days ends at midnight after its seventh calendar day. An event at 00:00:00 on the eighth day is outside.
- **Retention:** Only `start` rows count as activity, and any movie counts.
- **Percentiles:** We use the nearest rank. The value sits at place $\lceil p \cdot n / 100 \rceil$ of the $n$ sorted values. A user with 0 seconds counts.
- **Active plan:** The latest subscription event before the moment decides. `start` and `upgrade` mean active, and `cancel` or no event means not active. The higher `event_id` wins a tie. A plan that starts in the same second as the first impression counts as a conversion.
- **Churn:** Members are the users with an active plan when the week opens. A member who cancels during the week counts once as cancelled, even after a new start in that week.
- **Ranking:** Movies are placed by viewers, from most to fewest. Equal movies share a place, and the next place is skipped. A movie without a viewer in a country has no row there. Rows with the same place come in `movie_id` order.
- **Empty cells:** A period and slice without any event has no row.
- **Duplicates:** `event_id` is unique in `watch_events`, so an earlier step has removed repeated deliveries.
- **Invalid arguments:** `movie_id` must be an integer that exists in `movies`. A day must be a real date in the exact form `YYYY-MM-DD`. `days` is an integer from 1 to 3650, and `percent` is an integer from 1 to 100. `period` and `dimension` accept only the listed words. `True` and `False` are not integers here.
