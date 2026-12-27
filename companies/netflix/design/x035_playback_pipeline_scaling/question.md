# x035: Scale a playback pipeline from 1 TB to 20 TB per day

**Kind:** system-design | **Topic:** ML system design | **Roles:** Data Engineer | **Level:** not stated | **Round:** technical rounds 2 and 3 | **Reported month:** Mar 2026 | **Mentions:** 1

**Source:** a reported Netflix interview (Mar 2026).

## Problem

You own the job that turns playback events into tables for analysts. It may run in batch or as a stream. The input used to be 1 TB per day, and it is now 20 TB per day. Analysts also complain that their queries on the output have become much slower.

Cover four areas.

1. **Diagnosis:** Explain how you find what is slow. Name the numbers you would look at, such as shuffle volume, key skew, read and write rates, parallelism, the spread of task times, partition sizes and the number of files.
2. **Improvements:** Propose five or more changes. For each change, say in which situation it helps and what you give up.
3. **Cost:** Suppose the bill must also come down. Explain how you balance compute, storage, how long data is kept and how detailed it is. Use concrete cases.
4. **Trust in the data:** Design the monitoring, the retry path and the rollback path. Cover events that are late, repeated or missing, and cover changes to the event schema.

## Examples

The report shows no examples. The small data set below was constructed for this bank, so you can test a design by hand.

**Playback events for title T1, event hour 20:00 to 21:00:** The metric is the sum of `watch_sec`.

| Arrival | `session_id` | `seq` | `event_time` | `watch_sec` | Note |
|---|---|---|---|---|---|
| 20:05 | s1 | 0 | 20:04 | 0 | Playback starts |
| 20:06 | s1 | 1 | 20:05 | 60 | Normal |
| 20:06 | s1 | 1 | 20:05 | 60 | Repeated by a client retry |
| 20:08 | s1 | 3 | 20:07 | 60 | Number 2 never arrives |
| 09:00 next day | s2 | 0 | 20:30 | 300 | Watched offline and sent late |

- The first published value for the hour is 120 seconds.
- The corrected value on the next day is 420 seconds.
- Session s1 has 3 of 4 expected events, so its completeness is 75%. The monitoring should show this gap.

## Constraints

- The input grows by 20 times, from 1 TB per day to 20 TB per day.
- The answer needs at least five improvements, each with its use case and its cost.
- The report gives no event size, cluster size, deadline, query target or budget. State your own and confirm them with the interviewer.
- The rounds were run by two data engineers. The candidate wrote code or pseudocode for data problems and then explained how to handle more volume.
- The questions leaned on practical experience, but the candidate got no opening to present past platform, performance or cost work. Put your experience inside the technical answer.

## Variants

The report shows no variants. The prompt itself allows either a batch job or a streaming job, so prepare both forms.

## Follow-ups

The first two come from the report. The others were constructed for this bank.

1. The budget is now a constraint too. How do you trade compute, storage, retention and granularity against each other? Give real cases.
2. How do you watch, retry and roll back the pipeline when events are late, repeated or missing, or when the schema changes?
3. Would you simply add 20 times more machines?
4. A new show launches and one title takes 5% of all events. What breaks, and what do you change?
5. Analysts need exact distinct viewers for any date range. What do you tell them?
6. A bug has inflated watch time for the last 90 days. How do you repair it while hourly runs continue?
7. What changes if the business wants results within one minute?
8. How do you prove that the faster pipeline gives the same answers?

## Assumptions

The source's prompt is a reconstruction, and it is not confirmed in detail. Every number below except the two volumes is a planning choice made for this bank.

1. **Meaning of the volume:** 1 TB and 20 TB are raw JSON bytes received per day, in decimal units.
2. **Event size:** One event is 500 bytes. Growth comes from more events, and the size per event stays the same.
3. **Peak:** The peak hour has 3 times the average rate.
4. **File format:** Data lands as Parquet with zstd at one fifth of the raw size. A test on real data must confirm this ratio.
5. **Form:** The base design is an hourly batch job on Spark, reading files that a stream writer lands every 5 minutes. The streaming form is a follow-up.
6. **Freshness:** Hourly tables are ready 45 minutes after the hour. Dashboards need p95 under 5 seconds.
7. **Event identity:** The player sets `session_id`, `seq` and `event_time` once, before the first send. Every retry repeats all three values.
8. **Late data:** About 1% of events arrive more than 3 hours late, mostly from offline viewing. The pipeline corrects the last 7 days by itself. Older events need an approved backfill.
9. **Processing rate:** One core handles 10 MB per second of raw input through the whole job. A load test must confirm this.
10. **Prices:** Standard storage costs $23 per TB per month, archive storage costs $4 per TB per month, one core-hour costs $0.05, and the query engine charges $5 per TB scanned. These are round numbers for comparison, not quotes.
11. **Tools:** Spark, Kafka and Iceberg are examples. Any engine and table format with the same features will do.
12. **Privacy:** Account IDs are replaced by keyed tokens at ingest.
