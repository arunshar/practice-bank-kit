# d040 answer: Data model and daily active users for a fitness app

**Short answer:** Keep one row per user action in an event fact table, and keep one row per workout in a workout fact table. Build a table with one row per active user per local date from the events. DAU is then a count of rows, and most follow-ups become short window queries on that table.

**Plan for 60 minutes:** Spend 5 minutes on questions, 15 on the tables, 5 on the DAU definition and 10 on the query. Leave 25 minutes for the SQL follow-ups. The source does not give this split, so adjust it to the interviewer.

**Clarify:**

- **What does the app do?** I assume that it records workouts, stores goals and imports step counts.
- **Who uses the metric?** I assume that product leaders track engagement with it. This is why a deliberate action is required.
- **Which action makes a user active?** I count a foreground open, a started workout, a saved workout and a goal edit. I exclude background sync, automatic imports and delivered notifications.
- **Which day does an event belong to?** I use the user's local date at the time of the event. A run at 9:30 pm in Chicago belongs to that evening, although UTC already shows the next day.
- **Who is excluded?** I exclude employee and test accounts. Signed-out visitors are a separate metric.
- **How fresh must it be?** I assume a daily table, with a provisional number first and a final number after 7 days.

The definition in one sentence is this: DAU for date D is the number of distinct, signed-in, non-internal users who took at least one deliberate action on their local date D.

I would report **workout DAU** beside it. It counts users who saved a workout on that date. Opening the app is easy to inflate with notifications, while a saved workout shows the value that the user came for.

**Scale:** All inputs here are assumptions that I would state aloud.

| Quantity | Arithmetic | Result |
|---|---|---|
| Events per day | 10,000,000 DAU x 30 events | 300 million |
| Average event rate | 300,000,000 / 86,400 s | about 3,500 per second |
| Peak event rate | 5 x 3,472 | about 17,400 per second |
| Raw event volume | 300,000,000 x 500 bytes | 150 GB per day |
| Stored events, 5x compression | 150 GB / 5 x 395 days | about 11.9 TB for 13 months |
| Workouts per day | 10,000,000 x 0.5 | 5 million |
| Rows in the user-day table | 1 per active user per day | 10 million per day |
| Rows read for one 28-day count from events | 28 x 300 million | 8.4 billion |
| Rows read for the same count from user-day | 28 x 10 million | 280 million |

The last two rows justify the user-day table, because it reads 30 times fewer rows.

GPS points need separate storage. If 2 million workouts per day each record 1,800 points, that is 3.6 billion points per day. I store each route as one compressed file in object storage, and the workout row keeps its path.

**API:**

```text
POST /v1/events:batch
  { sent_at, events: [ { event_id, event_name, occurred_at, tz_name, device_id, properties } ] }
  -> 202 { accepted, rejected: [ { event_id, reason } ] }

PUT /v1/workouts/{workout_id}
  { activity_type_id, source, started_at, tz_name, duration_s, distance_m, version }
  -> 200, or 409 when the stored version is newer
```

- The client creates `event_id` and `workout_id`, so a retry sends the same id and does not create a second record.
- The server takes the user from the login token and never from the request body.
- The client sends the time zone name with each event. The server cannot recover it later if the user travels.

**Data model:**

There are two layers. The app writes to normalized tables, and analysts read from a star schema, which is a set of fact tables joined to small dimension tables.

*Layer 1, the application tables:*

| Table | Grain (what one row means) | Main columns |
|---|---|---|
| app_user | one account | user_id, created_at, home_tz_name, country_code, is_internal, deleted_at |
| user_device | one device of one user | device_id, user_id, platform, paired_at |
| activity_type | one kind of activity | activity_type_id, name, is_distance_based |
| workout | one workout session | workout_id, user_id, activity_type_id, source, started_at, tz_name, duration_s, distance_m, route_uri, version |
| workout_set | one set in a strength workout | workout_id, set_no, exercise_id, reps, weight_kg |
| goal | one goal of one user | goal_id, user_id, goal_type, target_value, start_date, end_date |
| daily_steps | one user, local date and source | user_id, local_date, source, step_count |

One user has many devices, workouts and goals. One workout has many sets.

*Layer 2, the analytics tables:*

```sql
-- name: ddl
CREATE TABLE dim_date (
  local_date   DATE PRIMARY KEY
);

CREATE TABLE dim_user (
  user_id      BIGINT PRIMARY KEY,
  signup_date  DATE NOT NULL,
  country_code TEXT,
  is_internal  BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE dim_event_type (
  event_name        TEXT PRIMARY KEY,
  is_active_signal  BOOLEAN NOT NULL       -- the DAU rule lives here
);

-- Grain: one row per distinct client event.
CREATE TABLE fact_app_event (
  event_id     TEXT PRIMARY KEY,
  user_id      BIGINT NOT NULL REFERENCES dim_user (user_id),
  event_name   TEXT NOT NULL REFERENCES dim_event_type (event_name),
  occurred_at  TIMESTAMPTZ NOT NULL,
  received_at  TIMESTAMPTZ NOT NULL,
  tz_name      TEXT NOT NULL,
  local_date   DATE NOT NULL
);

-- Grain: one row per workout, at its latest version.
CREATE TABLE fact_workout (
  workout_id       TEXT PRIMARY KEY,
  user_id          BIGINT NOT NULL REFERENCES dim_user (user_id),
  activity_type_id INTEGER NOT NULL,
  started_at       TIMESTAMPTZ NOT NULL,
  local_date       DATE NOT NULL,
  duration_s       INTEGER NOT NULL CHECK (duration_s >= 0),
  distance_m       NUMERIC                 -- NULL when distance has no meaning
);

-- Grain: one row per active user per local date.
CREATE TABLE fct_user_active_day (
  user_id         BIGINT NOT NULL REFERENCES dim_user (user_id),
  local_date      DATE NOT NULL,
  active_events   INTEGER NOT NULL,
  saved_workouts  INTEGER NOT NULL,
  PRIMARY KEY (user_id, local_date)
);
```

The staging job computes the date once with `(occurred_at AT TIME ZONE tz_name)::date`. Every later query then uses the same `local_date`. The large tables are partitioned by `local_date`. PostgreSQL requires the partition column in the primary key, so the key of a partitioned `fact_app_event` becomes `(event_id, local_date)`. That key no longer blocks one `event_id` on two dates, so the staging job must enforce it. In a warehouse, primary keys are often not enforced, so I add uniqueness tests to the pipeline.

*The DAU query from the event table:*

```sql
-- name: dau
WITH active AS (
  SELECT e.local_date, e.user_id
  FROM fact_app_event e
  JOIN dim_event_type t ON t.event_name = e.event_name
  JOIN dim_user u       ON u.user_id = e.user_id
  WHERE t.is_active_signal
    AND NOT u.is_internal
    AND e.local_date BETWEEN :start_date AND :end_date
)
SELECT d.local_date, COUNT(DISTINCT a.user_id) AS dau
FROM dim_date d
LEFT JOIN active a ON a.local_date = d.local_date
WHERE d.local_date BETWEEN :start_date AND :end_date
GROUP BY d.local_date
ORDER BY d.local_date;
```

The `LEFT JOIN` from the date table keeps days with zero users. `COUNT(DISTINCT ...)` counts a user once, even with many events or two devices.

*The build of the user-day table:*

```sql
-- name: build_user_day
INSERT INTO fct_user_active_day (user_id, local_date, active_events, saved_workouts)
SELECT e.user_id,
       e.local_date,
       COUNT(*),
       COUNT(*) FILTER (WHERE e.event_name = 'workout_saved')
FROM fact_app_event e
JOIN dim_event_type t ON t.event_name = e.event_name
JOIN dim_user u       ON u.user_id = e.user_id
WHERE t.is_active_signal
  AND NOT u.is_internal
  AND e.local_date BETWEEN :start_date AND :end_date
GROUP BY e.user_id, e.local_date;
```

The job deletes the same date range first and runs both steps in one transaction. A repeated run therefore gives the same result. DAU becomes `COUNT(*)` per date on this table.

*The result on the sample log in question.md:*

| Local date | Active users | DAU | DAU if the day were UTC |
|---|---|---|---|
| 1 March | u1 (e1) | 1 | 1, but the user is u2 |
| 2 March | u1 (e2), u2 (e3) | 2 | 1 |
| 3 March | u2 (e7), u3 (e5) | 2 | 2 |

- The second copy of e2 is a retry, so staging drops it.
- Event e4 is a background sync, so it does not make u3 active.
- Event e6 belongs to a test account.
- Event e5 arrived almost two days late (44 hours). The table showed 1 for 3 March until the first rebuild after that arrival raised it to 2.

**Architecture:**

```text
 phone / watch
   |  batched events, stable ids, retries        workout writes
   v                                                  |
 event API --> durable log --> raw events             v
                              (append only)      app database
                                   |                  |
                                   v                  v  change capture
                          staging: drop repeats, fix clocks,
                          set local_date, check values
                                   |
                 +-----------------+------------------+
                 v                                    v
          fact_app_event                        fact_workout
                 |
                 v   rebuild the last 7 local dates each day
        fct_user_active_day --> agg_dau_day --> dashboard
                 |
                 +--> streaks, retention, lifecycle
```

The pipeline never edits the raw events. It removes them only for a privacy deletion request or when their retention period ends. If the DAU rule changes, I can rebuild every later table from them, for as long as raw events are kept.

**Deep dives:**

1. **The definition as data:** The `is_active_signal` flag sits in one table, so all queries share one rule. A rule change needs an owner, a date and a period in which both versions are reported.
2. **Time zones:** One local date starts first at UTC+14 and ends last at UTC-12. It therefore lasts 50 hours around the world, and it closes at 12:00 UTC on the next day. A dashboard must mark a date as provisional before that time. A traveler can be active on two local dates within a few hours, and I accept that.
3. **Wrong clocks:** The client sends `sent_at`, and the server records `received_at`. The staging job shifts `occurred_at` by `received_at - sent_at` when that gap is above a limit, such as 5 minutes. This works for offline events as well, because `sent_at` is read at the time of upload.
4. **Repeated and late events:** Staging keeps the first copy of each `event_id`. The daily job rebuilds 7 dates because offline phones report late. Events that arrive after 7 days stay in the event table, and a counter tracks how many the published number missed.
5. **One workout table or many:** I keep shared columns in `workout` and put strength sets in a child table. One table per activity type would need a union in every query. A single JSON column would hide types and make checks hard.
6. **Changing user attributes:** `dim_user` holds current values. If analysts need the plan or country at that time, I add a history table with `valid_from` and `valid_to`, or I copy the value to the user-day row.
7. **DAU does not add up over days:** The sum of seven DAU values counts a daily user seven times. Weekly users need a new distinct count. DAU does add up across countries when each user-day row has exactly one country.
8. **Exact or approximate counts:** At 280 million rows, an exact count over 28 days is reasonable for a daily job. For free slicing on a dashboard, I store a HyperLogLog sketch per day and segment. It is a small summary that estimates distinct counts and can be merged. With 16,384 registers its standard error is about 0.8%, so I keep the headline number exact.
9. **Privacy:** Workout and location data are sensitive. Analysts get no raw routes, and access to user-level tables is limited. A deletion request removes the user's rows from every layer, and the published daily totals stay as they were.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Local date | It matches the user's real day | The date closes late, and it differs from UTC logs | A system or billing report should use UTC |
| Deliberate actions only | Background sync cannot inflate the metric | Watch-only users can be missed if the watch does not label actions | A passive product, such as sleep tracking, needs a wider rule |
| User-day table | Follow-ups are fast and simple | One more table must be rebuilt and checked | A small app can query the events directly |
| Daily batch | It is simple and easy to repeat | The number is hours old | A live launch needs a separate streaming estimate |
| Rebuild of 7 dates | Late data is included | Recent numbers move | Measure real lateness, and then change the window |

**Failure modes and monitoring:**

| Failure | Sign | Response |
|---|---|---|
| A client release stops sending `app_opened` | DAU drops on one platform and version, while saved workouts stay level | Alert by version, fix the client, and mark the affected dates |
| A client sends an event with a new name | Rows fail the join to `dim_event_type`, so the inner join would hide them | Send them to a quarantine table and alert on its size |
| The pipeline is late | The newest partition is missing or small | Alert on freshness, and show the last complete date |
| A join multiplies rows | The user-day key is no longer unique | Block publication until the uniqueness test passes |
| A bot or test script runs | One user has an extreme event count | Set `is_internal` or a bot flag, and rebuild |
| Devices have wrong clocks | Many events lie in the future | Correct with `sent_at`, and quarantine the rest |

I also compare DAU from the events with DAU from the user-day table every day. The two must match exactly.

**Follow-ups:**

The source does not list its SQL questions, so these are practice answers. The queries read the user-day table when they can.

*1. Moving average and weekly change:*

```sql
-- name: moving_average
WITH daily AS (
  SELECT d.local_date, COUNT(a.user_id) AS dau
  FROM dim_date d
  LEFT JOIN fct_user_active_day a ON a.local_date = d.local_date
  WHERE d.local_date BETWEEN :start_date AND :end_date
  GROUP BY d.local_date
)
SELECT local_date,
       dau,
       CASE WHEN COUNT(*) OVER w = 7 THEN AVG(dau) OVER w END AS dau_7d_avg,
       1.0 * dau / NULLIF(LAG(dau, 7) OVER (ORDER BY local_date), 0) - 1 AS change_wow
FROM daily
WINDOW w AS (ORDER BY local_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY local_date;
```

`ROWS` counts rows and not days. It is correct here only because the date table fills every gap. The first six days return NULL for the average, and the first seven return NULL for the weekly change. For a report, I start the range 7 days early and filter the extra days in an outer query.

*2. Weekly users, monthly users and stickiness:*

```sql
-- name: rolling_users
WITH rolling AS (
  SELECT d.local_date,
         COUNT(DISTINCT CASE WHEN a.local_date = d.local_date
                             THEN a.user_id END) AS dau,
         COUNT(DISTINCT CASE WHEN a.local_date > d.local_date - 7
                             THEN a.user_id END) AS wau,
         COUNT(DISTINCT a.user_id) AS mau_28d
  FROM dim_date d
  LEFT JOIN fct_user_active_day a
         ON a.local_date BETWEEN d.local_date - 27 AND d.local_date
  WHERE d.local_date BETWEEN :start_date AND :end_date
  GROUP BY d.local_date
)
SELECT local_date, dau, wau, mau_28d,
       1.0 * dau / NULLIF(mau_28d, 0) AS stickiness
FROM rolling
ORDER BY local_date;
```

PostgreSQL does not allow `COUNT(DISTINCT ...)` as a window function, so this query uses a range join. The join repeats each row up to 28 times, so I run it for a few dates at a time. Stickiness is the share of the month's users who came on that day.

*3. Streaks:*

```sql
-- name: streaks
WITH numbered AS (
  SELECT user_id,
         local_date,
         local_date - CAST(ROW_NUMBER() OVER (
           PARTITION BY user_id ORDER BY local_date) AS INTEGER) AS island
  FROM fct_user_active_day
  WHERE local_date <= :as_of
),
streak AS (
  SELECT user_id, MAX(local_date) AS end_date, COUNT(*) AS days
  FROM numbered
  GROUP BY user_id, island
)
SELECT user_id,
       MAX(days) AS longest_streak,
       COALESCE(MAX(days) FILTER (WHERE end_date + 1 >= :as_of), 0) AS current_streak
FROM streak
GROUP BY user_id
ORDER BY user_id;
```

In a run of consecutive dates, the date and the row number both grow by one. Their difference stays constant, so it names the run. A streak that ended yesterday is still current, because the user can act later today. The table has one row per user and date, and duplicate dates would break this method.

*4. New, retained and resurrected users:*

```sql
-- name: lifecycle
WITH history AS (
  SELECT user_id,
         local_date,
         LAG(local_date) OVER (PARTITION BY user_id ORDER BY local_date) AS prev_date
  FROM fct_user_active_day
)
SELECT local_date,
       COUNT(*) FILTER (WHERE prev_date IS NULL)           AS new_users,
       COUNT(*) FILTER (WHERE prev_date = local_date - 1)  AS retained_users,
       COUNT(*) FILTER (WHERE prev_date < local_date - 1)  AS resurrected_users
FROM history
WHERE local_date BETWEEN :start_date AND :end_date
GROUP BY local_date
ORDER BY local_date;
```

The three groups add up to DAU. The date filter sits outside the `LAG`. Inside, it would cut the history and label old users as new.

*5. Day 1 and day 7 retention:*

```sql
-- name: retention
WITH cohort AS (
  SELECT user_id, MIN(local_date) AS cohort_date
  FROM fct_user_active_day
  GROUP BY user_id
)
SELECT c.cohort_date,
       COUNT(*) AS cohort_size,
       CASE WHEN c.cohort_date + 1 <= :as_of
            THEN 1.0 * COUNT(d1.user_id) / COUNT(*) END AS day_1,
       CASE WHEN c.cohort_date + 7 <= :as_of
            THEN 1.0 * COUNT(d7.user_id) / COUNT(*) END AS day_7
FROM cohort c
LEFT JOIN fct_user_active_day d1
       ON d1.user_id = c.user_id AND d1.local_date = c.cohort_date + 1
LEFT JOIN fct_user_active_day d7
       ON d7.user_id = c.user_id AND d7.local_date = c.cohort_date + 7
WHERE c.cohort_date <= :as_of
GROUP BY c.cohort_date
ORDER BY c.cohort_date;
```

Here `:as_of` is the last complete date. A cohort that is too young returns NULL. A zero would look like real churn.

*6. Three longest workouts per user and activity type:*

```sql
-- name: top_three
WITH ranked AS (
  SELECT user_id, activity_type_id, workout_id, distance_m,
         ROW_NUMBER() OVER (
           PARTITION BY user_id, activity_type_id
           ORDER BY distance_m DESC, started_at, workout_id) AS rn
  FROM fact_workout
  WHERE distance_m IS NOT NULL
)
SELECT user_id, activity_type_id, workout_id, distance_m, rn
FROM ranked
WHERE rn <= 3
ORDER BY user_id, activity_type_id, rn;
```

I read "longest" as distance. For duration, I would order by `duration_s` and drop the distance filter. `ROW_NUMBER` returns at most three rows. `RANK` can return more when distances tie, and `DENSE_RANK` returns every row with one of the top three distances. I ask which of these the interviewer wants. The `IS NOT NULL` filter matters because PostgreSQL sorts NULL first in descending order.

*7. Personal records and running total:*

```sql
-- name: records
WITH history AS (
  SELECT user_id, activity_type_id, workout_id, started_at, distance_m,
         MAX(distance_m) OVER (
           PARTITION BY user_id, activity_type_id
           ORDER BY started_at, workout_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS best_before,
         SUM(distance_m) OVER (
           PARTITION BY user_id, activity_type_id
           ORDER BY started_at, workout_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS total_distance_m
  FROM fact_workout
  WHERE distance_m IS NOT NULL
)
SELECT user_id, activity_type_id, workout_id, distance_m, total_distance_m,
       (best_before IS NULL OR distance_m > best_before) AS is_record
FROM history
ORDER BY user_id, activity_type_id, started_at, workout_id;
```

The frame for `best_before` stops one row earlier, so a workout is not compared with itself. The first workout counts as a record, and a tie does not.

*8. Sessions with a 30-minute gap:*

```sql
-- name: sessions
WITH gaps AS (
  SELECT e.user_id, e.event_id, e.occurred_at,
         LAG(e.occurred_at) OVER (
           PARTITION BY e.user_id ORDER BY e.occurred_at, e.event_id) AS prev_at
  FROM fact_app_event e
  JOIN dim_event_type t ON t.event_name = e.event_name
  WHERE t.is_active_signal
),
marked AS (
  SELECT user_id, event_id, occurred_at,
         SUM(CASE WHEN prev_at IS NULL
                    OR occurred_at - prev_at > INTERVAL '30 minutes'
                  THEN 1 ELSE 0 END) OVER (
           PARTITION BY user_id ORDER BY occurred_at, event_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_no
  FROM gaps
)
SELECT user_id, session_no,
       MIN(occurred_at) AS started_at,
       MAX(occurred_at) AS ended_at,
       COUNT(*) AS events
FROM marked
GROUP BY user_id, session_no
ORDER BY user_id, session_no;
```

`LAG` finds each gap, and the running sum gives every session a number. The filter keeps deliberate actions only, because a background sync every few minutes would otherwise join separate visits into one session. A gap of exactly 30 minutes stays in the same session. A long workout without taps would split into two sessions. I would handle it by using the workout's own start and end times.

*9. Late, repeated and wrongly dated events:* Deep dives 3 and 4 cover this. In short, keep raw data unchanged, drop repeats by `event_id`, correct the clock with `sent_at`, and rebuild a fixed window of dates.

**How these queries were checked:** The analytics table definitions and every query above were run on SQLite with generated data, and each result matched a separate Python calculation. The sample log result was checked in the same way. The test stored dates as day numbers and times as seconds. The queries have not been run on a PostgreSQL server, and the time zone expression in the staging job was not run as SQL.

**What a strong answer shows at each level:**

The source gives no level. This table is the bank's own judgment.

| Level | What the interviewer should see |
|---|---|
| Entry | The tables have clear keys, and the DAU query uses a distinct count on the right date. The candidate names the active event when asked. |
| Mid | The candidate states the grain of each table before listing columns. The candidate settles the active rule, the time zone and test accounts without being asked, and writes the window queries with correct frames. |
| Senior | The candidate adds the user-day table and explains it with row counts. Late data, repeated runs, zero days and young cohorts are handled. The candidate offers a second metric that is harder to inflate. |
| Staff | The candidate treats the definition as a shared contract with an owner and a version. The answer covers rule changes, privacy, data checks that block publication, and when a cheaper design is enough. |
