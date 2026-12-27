# x031: Aggregate ad click events

**Metadata:** kind system-design | topic ML system design | roles Software Engineer (Data Platform and Ads) | level not stated | round onsite system design | difficulty untagged | reported Mar 2026 (the report is tagged Oct to Dec 2025) and Apr 2026 (trend guide) | mentions 1 full report, plus a guide row with 3 mentions that is shared with x037 and x038

**Source:** a reported Netflix interview (Mar 2026) and a trend guide (Apr 2026). The candidate says that a common design from public prep courses was enough to follow. The guide says that an Ads design round is almost always this question or x029 (ads_frequency_cap). The answer is adapted from the apple bank (p059).

## Problem

Users click on ads, and each click produces an event. Design the system that receives this very large stream, cleans it, turns it into metrics and lets other people read the metrics.

The system must do these things:

1. It takes in click events. Each event has fields such as `adId`, `campaignId`, `userId` and `timestamp`.
2. It counts clicks in windows of one minute, one hour and one day. The design should leave room for two more metrics, which are unique visitors (UV) and click-through rate (CTR).
3. It handles duplicate events and later corrections. Events are delivered at least once, and the results may be eventually consistent.
4. It serves the results through a real-time API, through an OLAP warehouse for reports, or through both.
5. It scales out for high throughput, survives failures and can replay old events.

The interviewer expects three things in the answer:

- The first is the full pipeline, with Kafka, stream processing, a state store, an OLAP store or cache, and the API.
- The second is the choice of partition keys, a plan for hot keys and the method for exactly-once counting or deduplication.
- The third is a position on latency against cost.

## Examples

The source shows no examples. The data below was made for this bank to pin down duplicates, late events, corrections and UV. The impression id is an extra field that the answer asks for.

| Event | Impression | adId | campaignId | userId | Clicked at | Received at |
|---|---|---|---|---|---|---|
| click | i1 | a1 | c7 | u1 | 10:00:05 | 10:00:06 |
| click (retry) | i1 | a1 | c7 | u1 | 10:00:05 | 10:00:09 |
| click | i2 | a1 | c7 | u2 | 10:00:58 | 10:01:01 |
| click | i3 | a2 | c7 | u1 | 10:01:02 | 10:01:03 |
| click | i4 | a5 | c9 | u3 | 10:01:10 | 10:01:11 |
| click (late) | i5 | a1 | c7 | u1 | 10:00:40 | 10:04:10 |
| correction, i2 is invalid | i2 | a1 | c7 | u2 | 10:00:58 | 10:20:00 |

Final counts by minute of the click:

| Minute | Campaign | Ad | Clicks |
|---|---|---|---|
| 10:00 | c7 | a1 | 2 |
| 10:01 | c7 | a2 | 1 |
| 10:01 | c9 | a5 | 1 |

- **Clicks over time:** A query for c7 from 10:00 to 10:02 returns 3 at 10:03, 4 at 10:05 and 3 at 10:21. The late click raises the count, and the correction lowers it.
- **UV:** The final UV of c7 is 1, because only u1 remains. Adding the UV of the two minutes gives 2, which is wrong.
- **CTR:** If c7 had 150 valid impressions in the same period, its final CTR is 3 / 150 = 2 percent.

## Constraints

- The stream is described only as massive. The source gives no figure for traffic, latency, retention or accuracy, so the candidate must propose them.
- The requirements are meant to be clarified during the interview.
- Delivery is at least once, so duplicates are certain.
- Eventual consistency is acceptable.
- The system must scale horizontally, fail over and replay.

## Variants

The source describes one version and lists no variants. Its own wording leaves these choices open:

- The output can be a real-time API only, a warehouse only, or both.
- The metrics can be click counts only, or they can grow to UV and CTR.

## Follow-ups

The report lists no follow-up questions. The trend guide says that Ads design rounds drill into four topics, and it covers this question and x029 (ads_frequency_cap) together:

1. How would you implement the state in Redis?
2. Which key do you use in Kafka, and why?
3. Which updates must be atomic?
4. How strict is the limit of one? That topic belongs mostly to x029. Here it becomes "one impression gives at most one counted click".

These extra probes were written for this bank, and nobody reported them:

5. One ad runs during a live event and takes half of all traffic. What breaks first?
6. The stream job is down for an hour. What do users see, and how does the system recover?
7. Fraud review marks 50,000 of last week's clicks invalid. How do the counts change?
8. How do you get the UV of a day from the UV of its hours?
9. The interviewer asks for a one-second delay. What does it cost?
10. Could you remove the stream processor?
11. A counting bug ran for three days. How do you repair the data while the system stays up?
12. How do you know that the numbers are right?

## Assumptions

- **Traffic:** The system takes 1 billion clicks per day, and the peak is 5 times the average.
- **Impressions:** CTR needs a second stream of 50 billion impressions per day. This implies a CTR of 2 percent. The first version leaves this stream out.
- **Dedupe key:** The given fields cannot identify a click safely. The ad server therefore adds a signed `impression_id` to each ad, and the click carries it.
- **Counted click:** One impression gives at most one counted click. A second tap on the same impression stays in the raw log and is not counted.
- **Correction:** A correction names an impression, says valid or invalid, and carries a version. The highest version wins.
- **Freshness:** A click reaches the API within 30 seconds at the 95th percentile. Query latency is under 500 ms at the 95th percentile.
- **Time:** Windows use the time of the click, in UTC. The timestamp is corrected for device clock error.
- **Lateness:** The live path accepts events up to 24 hours late. A day closes after 72 hours, and later changes become separate adjustments.
- **Token life:** An impression token expires after 7 days, and later clicks are never counted.
- **UV:** UV is an estimate with an error of about 1 percent. No bill uses it.
- **User:** `userId` is the id that the event carries. It is replaced by a keyed hash before storage.
- **Output:** The design serves both a real-time API and a warehouse, from one aggregate store and one table of clean clicks.
- **Retention:** Raw clicks, hour counts and day counts stay for 13 months. Minute counts stay for 30 days.
- **Scope:** Ad serving, frequency caps, bidding, attribution, fraud models and invoices are outside the design. Fraud decisions arrive as corrections.
