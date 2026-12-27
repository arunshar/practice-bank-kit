# x036: Take the movie launch pipeline to production

**Kind:** system-design | **Topic:** ML system design | **Roles:** Data Engineer | **Level:** not stated | **Round:** onsite, the middle 10 to 15 minutes of a 60-minute round | **Reported month:** Mar 2026 | **Mentions:** 1

**Source:** a reported Netflix interview (Mar 2026).

## Problem

This question continues x019 (launch_metrics_sql). You have built a pipeline that measures whether a new movie launch succeeds. It reads watch events and writes launch metrics, and it already works in a development environment. Now you must run it in production.

Choose a stack, such as Spark, Flink, dbt, Airflow, Kafka or a data warehouse. Then answer four groups of questions with enough detail that an engineer could build your answer.

1. **Data quality:** Say which checks you add. Consider row counts and duplicates, unique primary keys, nulls and value ranges, shifts in distributions, freshness and delay, and agreement with the upstream source. For each check, say whether a failure stops the run or only sends an alert.
2. **Partitioning and storage:** Choose the partition key of the fact table and of the metrics table. The event date is one candidate. Say whether you add a second partition level, clustering or a sort order, and give the reason.
3. **Backfills and late data:** Explain what happens to events that arrive late. Say which time windows you compute again, and how incremental loads and merges work.
4. **Skew and performance:** One very popular movie holds a huge share of the rows, so work that is split by `movie_id` becomes unbalanced. Explain your fixes. Candidates are salting, broadcasting dimension tables, aggregating early, splitting the job and giving the heavy part its own resources.

## Examples

The source shows no examples. The small data set below was constructed for this bank, so that a design can be checked by hand. All times are UTC, and movie M7 launched on 6 March.

| Arrival | `event_id` | `user_id` | `event_time` | `watch_seconds` | Note |
|---|---|---|---|---|---|
| 03-06 20:01 | e1 | u1 | 03-06 20:00 | 3000 | Normal |
| 03-06 21:01 | e2 | u2 | 03-06 21:00 | 6000 | Normal |
| 03-06 21:05 | e2 | u2 | 03-06 21:00 | 6000 | Repeated by a client retry |
| 03-06 21:11 | null | u3 | 03-06 21:10 | 600 | The key is missing |
| 03-07 10:01 | e5 | u5 | 03-07 10:00 | -5 | The value is impossible |
| 03-08 09:00 | e4 | u4 | 03-06 22:00 | 1200 | Watched offline and sent later |

| Moment | Viewers of M7 on 03-06 | Watch seconds on 03-06 |
|---|---|---|
| After the run for 03-06 | 2 | 9000 |
| After e4 is processed | 3 | 10200 |
| After any run is repeated | 3 | 10200 |

Six records arrive in total. Three are inserted, one is a duplicate and two go to quarantine.

## Constraints

- **Volume:** The first part of the same interview says that the watch event table can pass 100 million rows per day.
- **Skew:** One movie can dominate the data on `movie_id`. The source gives no share.
- **Detail:** The answer must be at the level of implementation, on the stack that you choose.
- **Time:** The part lasts 10 to 15 minutes, and the questions come fast, one after another.
- **Format:** Nothing was executed in this interview. It worked like a whiteboard session.

The source gives no freshness target, lateness limit, cluster size or budget. The Assumptions list fixes them.

## Variants

1. **Spoken version:** The candidate remembered short, rapid questions about data validation, partition keys and data skew. The four groups above are the longer written version.

## Follow-ups

The source lists no follow-ups. The questions below were constructed for this bank from the four areas.

1. It is launch night, and the volume check fires because traffic is three times normal. What happens?
2. Why not partition the fact table by `movie_id`?
3. An event for last Tuesday arrives today. Which partitions change?
4. A run crashes between two publish steps. What do readers see, and what does the retry do?
5. The completion rate formula was wrong for 90 days. How do you repair it?
6. When does salting not help, or make things worse?
7. The launch team wants numbers within one minute. What changes?
8. How would the same design look in dbt on a warehouse?
9. What do you test before the first real launch?

## Assumptions

All numbers here are planning choices for this bank, except the volume of 100 million rows.

1. **Stack:** Kafka carries events, Spark transforms them, Iceberg tables hold them, and Airflow runs the jobs.
2. **Volume:** A normal day has 100 million watch events. A big launch day has 300 million, and one movie has 40% of them.
3. **Row size:** A row is 500 bytes raw and about 100 bytes in compressed Parquet.
4. **Catalog:** There are 20,000 titles, about 190 countries and 5 device classes.
5. **Event:** The client creates `event_id` and `event_time` once, so a retry repeats both. An event never changes after it is sent.
6. **Watch time:** `watch_seconds` counts the time played since the previous event of the session.
7. **Day:** `event_date` is the UTC date of `event_time`.
8. **Freshness:** Hourly numbers are ready 30 minutes after the hour. The full numbers for the previous day are ready at 06:00 UTC, and they stay open to correction for 7 days.
9. **Late data:** Devices can play downloaded movies offline, so late events are normal. The pipeline corrects the last 7 days on its own. Older events are stored and counted, and they need a reviewed backfill.
10. **Errors:** It is worse to publish a wrong number than to show the last correct number for some hours.
11. **Retention:** Raw data stays 90 days, and the fact table stays 400 days.
12. **Metrics:** The definitions come from x019. This entry uses viewers, play starts, watch time, 7-day completion, and day 1 and day 7 return.
13. **Tools:** Named products are examples. If the interviewer names another stack, the same rules carry over.
