# m099: Data pipeline from ingestion to consumption

**Metadata:** kind system-design | topic ML system design | roles Data Engineer | level IC6 (the candidate learned this target only after the result) | round 60-minute full-stack round at the phone-screen stage | reported Sep 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (Sep 2026).

## Problem

Walk the interviewer through a data pipeline, from the moment data is collected to the moment someone uses it. The users may be people who read dashboards, analysts who write their own queries, or other services that read the results.

Your answer should cover six areas:

1. **Entry:** Name the sources, say how data gets in, and decide what runs as a stream and what runs in batches.
2. **Storage:** Show how you keep and model the data as it arrived, the data after cleaning, and the data that is ready for analysis.
3. **Correctness:** Deal with bad records, repeated records, records that arrive late, changing schemas, and retries that fail.
4. **Use:** Explain the transformations and aggregations, and explain how each kind of consumer reads the result.
5. **Growth:** Tune the queries and the tables as data size and query traffic rise.
6. **Operations:** Track whether the data is fresh and right, what it costs, and whether the system is dependable.

## Examples

The source gives no example input or output.

The small case below was made for this bank, and it only fixes the expected behavior. All times are UTC.

| Step | What arrives | Expected result |
|---|---|---|
| 1 | Purchase event E1 for 5.00 USD happens at 23:58 on 1 Sep and arrives at 23:59. | Revenue for 1 Sep is 5.00 USD. |
| 2 | The client sends E1 again after a timeout. | Revenue for 1 Sep is still 5.00 USD. |
| 3 | Purchase event E2 for 3.00 USD happened at 23:50 on 1 Sep and arrives at 09:00 on 2 Sep. | Revenue for 1 Sep becomes 8.00 USD, and 2 Sep does not change. |
| 4 | Event E3 arrives with text in its amount field. | E3 goes to quarantine with a reason, and the other events still load. |
| 5 | The job for 1 Sep runs a second time. | Every table holds the same values as before. |

## Constraints

The source states no traffic, storage, latency or budget numbers. Ask for them, or state your own and show the arithmetic. The values chosen for this bank are in the Assumptions section.

This topic shared a 60-minute round with a Python task, a SQL task and a product metrics discussion. Prepare a five-minute version and a longer version.

## Variants

The source shows no variants.

## Follow-ups

1. How would you optimize the queries and the tables? The candidate's own account names this question directly.

The other follow-ups in `answer.md` are practice questions written for this bank. They were not reported.

## Assumptions

1. **Scope of the prompt:** The candidate's account mentions only the path of the data and the tuning of queries and tables. The source also shows a longer statement with the other areas. This entry covers the longer statement, because it includes the short one.
2. **Time for this part:** The source gives no split of the hour. I plan for about 15 minutes, because the round held four topics.
3. **Example domain:** The prompt names no product. I use mobile game activity and purchases, because the metrics part of the same round was about making money from games.
4. **Traffic:** I assume 100 million daily active users, 100 events per user per day and 500 bytes per event.
5. **Purchases:** I assume 1 million purchases per day, and the payments database is the source of truth for money.
6. **Freshness:** I assume 2 minutes for live operations charts, 30 minutes for analyst tables, and 06:00 UTC for the daily numbers of the previous day.
7. **Late data:** I assume that daily numbers accept late events automatically for 48 hours. Older events need a reviewed backfill.
8. **Accuracy:** I assume revenue must match the payments database exactly. Activity counts may differ from the final value by up to 0.5% while a day is still open.
9. **Retention:** I assume 90 days for raw data and 400 days for clean events. Daily summaries stay longer because they are small.
10. **Consumers:** I assume 5,000 dashboard and analyst users who run 40 queries each per day, plus a few services.
11. **Tools:** The source names no required product. I describe each part by its role and give one common tool as an example.
