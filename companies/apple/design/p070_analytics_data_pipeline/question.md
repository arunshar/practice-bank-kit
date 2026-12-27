# p070: Multi-source analytics data pipeline

**Kind:** system-design | **Topic:** ML system design | **Roles:** Data Engineer | **Level:** untagged | **Round:** technical round and onsite | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026).

## Problem

A company wants one place for its analytics data. Three kinds of source feed it.

- **Database changes:** Change logs record every insert, update and delete in the operational databases.
- **Application events:** Apps and services send a continuous stream of events.
- **Third-party files:** Outside partners deliver files.

Design the pipeline that brings this data in, checks it, cleans it, reshapes it and computes aggregates. The results go to a data warehouse, to dashboards and to other downstream users of the data.

Your answer should cover seven areas.

1. Describe the batch path and the streaming path. Show how a metric keeps one meaning on both.
2. Show how data is delivered reliably. Include retries, replay and backfills of old periods.
3. Say what happens when a schema changes, a record is broken, a record repeats, data arrives late, or a few keys hold most of the data.
4. Define the data layers, the partitioning, the file formats and the metadata.
5. Cover quality checks, lineage, access control and control of cost.
6. Describe monitoring for SLAs, latency, failed jobs and unusual data volumes.
7. Name the components you chose, and explain the most important trade-offs.

## Examples

The report shows no examples. The small data set below was constructed for this bank, so you can test a design by hand.

**Events for one revenue metric:** The metric is the sum of `amount` for the event hour 10:00 to 11:00.

| Arrival | `event_id` | `event_time` | `amount` | Note |
|---|---|---|---|---|
| 10:05 | e1 | 10:04 | 100 | Normal |
| 10:20 | e2 | 10:19 | 50 | Normal |
| 10:21 | e2 | 10:19 | 50 | Repeated by a client retry |
| 10:30 | e3 | 10:29 | "abc" | Broken amount |
| 14:05 | e4 | 10:50 | 30 | More than 3 hours late |

The correct final value is 180. A live dashboard may show 150 until the late event is included. The record e3 must be kept in quarantine with a reason.

**Database changes for one row:** They arrive out of order after a replay.

| Arrival order | `order_id` | Operation | Log position | `status` |
|---|---|---|---|---|
| 1 | 7 | insert | 100 | new |
| 2 | 7 | delete | 130 | |
| 3 | 7 | update | 120 | paid |

The correct final state is that order 7 is deleted. The update at position 120 must not bring it back.

## Constraints

The report gives no numbers. It says only that a data pipeline design was asked and that the questions were fairly basic. State your own scale and confirm it with the interviewer. The figures that `answer.md` uses are in the Assumptions list.

## Variants

No variant is reported. The same data engineer loop also asked for a mobile data collection API (p069) and Spark tuning (p083). Questions about event ingestion or skewed joins may therefore come up in a neighboring round.

## Follow-ups

The report shows no follow-ups. The questions below were constructed for this bank from the areas in the prompt.

1. Can you promise exactly-once results from end to end?
2. A metric definition was wrong for the last 90 days. How do you fix the history while the pipeline keeps running?
3. The live dashboard and the daily report show different revenue. How do you find the reason?
4. A source team renames a column without telling you. What happens?
5. One customer produces 20% of all events. Which jobs suffer, and what do you change?
6. A user asks you to delete their data. How does that work with an immutable raw layer?
7. The bill doubled this month. Where do you look first?
8. Which parts would you drop if the largest freshness need were one day?
9. How do two tables from the same database stay consistent with each other?

## Assumptions

All numbers here are planning choices made for this bank. None of them comes from the report.

1. **Events:** The apps send 2 billion events per day at 1 KB each. The peak is 5 times the average.
2. **Database changes:** About 200 tables produce 200 million changes per day at 1 KB each. The peak is 10 times the average.
3. **Files:** Partners deliver 200 files per day at 500 MB each.
4. **Freshness:** About 10 live metrics are at most 2 minutes old at p95, measured from arrival at the ingest gateway. Hourly tables are ready 30 minutes after the hour. Certified daily tables are ready at 06:00 UTC.
5. **Correctness:** Live values may be slightly wrong for a while. Certified values must agree with the sources.
6. **Late data:** The live path accepts events up to 2 hours late. The hourly batch path corrects events up to 7 days late. Older data needs an approved backfill.
7. **Retention:** The message log keeps 7 days. Raw and curated data stay 400 days, and aggregates stay 3 years.
8. **Dashboards:** The dashboards send 500 queries per second and expect p95 under 1 second.
9. **Identity:** The client creates `event_id` before the first send, so every retry carries the same ID.
10. **Privacy:** User IDs are replaced by keyed tokens at ingest. A deletion request finishes within 30 days.
11. **Region:** The design covers one region with three availability zones.
12. **Tools:** Named products are examples. The interviewer may prefer the cloud service that plays the same role.
