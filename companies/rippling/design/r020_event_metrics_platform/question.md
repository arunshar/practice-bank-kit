# r020: User behavior events and metrics aggregation platform

**Metadata:** kind system-design | topic ML system design | roles SWE and DS, with an ML engineer variant | level not tagged | round phone screen and onsite system design, 60 minutes | difficulty hard | frequency high | reported Jun to Nov 2026 (last asked 4 Nov 2026) | mentions 4 from 7 May to 3 Nov 2026

**Source:** a reported Rippling interview (Nov 2026). A separate report (Aug 2026) names only an events ingestion system in a distributed systems round. This bank treats it as the same question, and that match is an inference.

## Problem

A young company wants to know how people use its product. It has little money to spend and does not want to buy a product analytics service, so you will design one in house. The company has web apps and mobile apps, and both produce events such as ad impressions, clicks, installs and page loads.

Design a platform that does these six things:

1. **Collection:** Give the apps an SDK, and give the SDK an API that receives its events.
2. **Dashboards:** Serve fast charts that show only how many events happened in each minute.
3. **Enrichment:** Add to an event or change it before analysis. Examples are a place name found from coordinates or an IP address, a context tag, or a compliance tag.
4. **Raw storage:** Keep the original events for offline jobs.
5. **Warehouse:** Run heavier questions asynchronously, so the caller does not wait on an open request.
6. **Explanation:** Walk through the schemas, the ingestion path, the aggregation, the enrichment flow, the dashboard store and the tables that make queries cheap.

## Examples

The source gives two example queries:

| Path | Query |
|---|---|
| Dashboard | Installs per minute over the last 2 hours |
| Warehouse | Page loads for each US state over the last 3 months |

The source shows no sample events. The data below was made for this bank to test duplicates and late events. All events belong to one product, and D is the first day.

| Event | Name | Platform | Happened at | Received at |
|---|---|---|---|---|
| e1 | install | ios | D 10:00:10 | D 10:00:12 |
| e1 (retry) | install | ios | D 10:00:10 | D 10:00:20 |
| e2 | install | android | D 10:00:50 | D 10:00:52 |
| e3 | page_load | web | D 10:01:05 | D 10:01:06 |
| e4 | install | ios | D 10:00:40 | D 10:05:00 |
| e5 | page_load | web | D 10:01:30 | D+2 02:01:30 |

| Minute | Name | Count seen at D 10:03 | Final count |
|---|---|---|---|
| D 10:00 | install | 2 | 3 |
| D 10:01 | page_load | 1 | 2 |

- The retry of e1 never changes a count.
- The phone that sent e4 was offline for about 4 minutes, so the 10:00 count rises after 10:05.
- The event e5 arrives 40 hours late. It still belongs to minute 10:01 of day D.

## Constraints

- The system receives about 1 billion events per day.
- Sudden traffic bursts are out of scope.
- A dashboard query that reaches back up to 1 week finishes in under 500 ms at P99.
- The dashboard needs counts per minute and nothing more complex.
- Warehouse queries may cover 3 months and may run asynchronously.
- The round lasts 60 minutes. Interviewers press on table layout, partition keys and the behavior of the stream processor.

## Variants

1. **Metrics aggregation, four requirements:** The same round can carry the title of a metrics aggregation design. The figures are 1M events and 10K event types, and the source gives no time period for the first figure. The four requirements are listed here.
   - Collect the events.
   - Answer dashboard queries, such as the number of clicks within a day.
   - Add context, such as a location found from the client IP address.
   - Answer complex queries, such as clicks in the US over the last 3 months.
2. **Ad events with exact counts:** The system handles more than 100M ad events per day, which are impressions, clicks and app installs with added metadata. Dashboard queries return in under one second. Counts must be fully accurate, so no event may be dropped or counted twice. This version expects exactly-once ingestion and idempotent writes to the OLAP store. The data serves live dashboards and searches over history.
3. **ML engineer loop:** The event pipeline becomes the feature source for a recommendation model, such as one for a news feed. The interviewer may turn to the training and serving systems. Cover these parts:
   - offline features and labels built from the cold archive
   - the training pipeline and model versions
   - online serving, with a feature store lookup, retrieval, ranking and low-latency inference
   - batch features against streaming features
   - skew between training and serving
   - freshness against cost
   - how the aggregated event store feeds both training and serving

## Follow-ups

These three follow-ups were reported:

1. Events do not always arrive in the order they happened. What do you do?
2. How do you remove duplicates?
3. How do you keep the dashboard queries fast?

The source's preparation notes suggest these drills:

4. Write the event schema, name the partition key and defend it.
5. Defend exactly-once processing against at-least-once delivery with idempotent writes.
6. Size the per-minute table for 1 billion events per day and one week. Show why it meets 500 ms and why a scan of raw events does not.
7. Support buckets of 1 minute, 5 minutes and 1 hour, and a breakdown of events for one product.
8. Find the top K most active users in the last 24 hours.
9. Join enriched events with other tables in the warehouse.
10. Set the allowed lateness, say where later events go, and describe the reconciliation job.

These extra probes were written for this bank, and nobody reported them:

11. The location database was wrong for 10 days. How do you fix the history?
12. A user asks for deletion. What happens to the raw archive?
13. The company has three engineers. What would you build first?
14. A developer puts a user id inside an event name. What breaks?

**Reported pitfalls:** One candidate with the four-requirement version ran out of time before the warehouse queries, so sketch every requirement early. One candidate for a product role skipped this question as too close to infrastructure and then failed the round.

## Assumptions

The source leaves the points below open. Each choice is a planning figure made for this bank.

1. **Event size:** An event is 1 KB as JSON and about 200 bytes in compressed columnar files.
2. **Capacity:** Bursts are out of scope, but daily traffic is not flat. I plan for 3 times the average rate.
3. **Event types:** The base design supports up to 10,000 registered event types, which is the figure from variant 1.
4. **Dashboard filters:** A query names one product, one event type or the total, a time range and an optional platform. The platforms are web, ios and android.
5. **Freshness:** An event reaches the dashboard within 30 seconds of receipt at P95.
6. **Lateness:** The live path accepts events up to 24 hours late. A daily batch job corrects events up to 7 days late. Later events stay in the raw archive only.
7. **Accuracy:** Dashboard counts may change until a day is reconciled. In variant 2, a day has a closed count that no longer changes.
8. **Query latency:** The 500 ms is measured at the query service, from request to complete response.
9. **Retention:** Minute counts stay for 8 days, hour counts for 13 months, and raw and enriched events for 13 months. IP addresses and exact coordinates are removed after 30 days.
10. **Unstated period in variant 1:** I ask first. If the interviewer has no preference, I read the figure as 1M events per second, because that is the harder case.
11. **Time zone:** All buckets use UTC. The interface converts to local time.
12. **Region:** The design runs in one cloud region with three zones.
13. **Users:** The company has 10 million active users per day, which is 100 events per user per day.
14. **Scope:** Funnels, experiments and alerts are outside the first version.
