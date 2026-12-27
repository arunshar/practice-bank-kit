# s119: Reconcile and aggregate ad impression records

**Metadata:** kind system-design | topic ML system design | roles Software Engineer | level PE, level 65, data team | round video interview that held one design question and one coding question | difficulty not tagged | reported Aug 2026 | mentions 1 (also counted once in the trend guide for May to Nov 2026)

**Source:** a reported Microsoft interview (Aug 2026).

## Problem

A company already has a database of ad impressions for its advertisers. An impression is one showing of one ad. The rows in this database cannot be fully trusted. Some were written late, some were delivered twice, some never arrived, some have bad fields, and some were corrected afterwards.

Design a group of microservices that checks these records and then summarizes them. The candidate reported only this short task. The source expands it into the list below:

1. The system reads impression records from the existing database, either all the time or on a schedule.
2. It reconciles the records against trusted sources. It must deal with duplicates, invalid rows, late rows and corrections.
3. It produces impression totals by advertiser, campaign, creative and time window, for example by hour and by day.
4. Reporting and query services can read the totals.
5. It supports reruns, backfills and audits. A person can follow any total back to the source rows or corrections behind it.
6. It scales out as data grows.

The answer should cover the services, the data flow, the storage, the data models and APIs, the reconciliation rules, the aggregation plan, observability and resilience.

## Examples

The source shows only the shape of one query:

```text
GET /impressions?advertiser_id=A&start=...&end=...&granularity=hour
```

The data below was made for this bank. All rows belong to advertiser A and campaign c1 on 10 Aug 2026.

| Impression | What the database holds | What the trusted sources say |
|---|---|---|
| i1 | Two copies of one row, 10:05, creative k1 | Confirmed at once |
| i2 | One row, 10:20, k1 | Confirmed at once, then marked as invalid traffic at 15:00 |
| i3 | One row, 10:40, k1, corrected to k2 at 16:00 | Confirmed at once, and the creative correction comes from them |
| i4 | One row, 11:30, with no campaign | No match |
| i5 | One row, 10:59, which arrives at 14:00 | Served at 10:59, but the proof of display arrives at 14:00 |
| i6 | No row | Confirmed at 11:10, k1 |

| Hour | Creative | Total at 13:00 | Final total | Impressions in the final total |
|---|---|---|---|---|
| 10:00 | k1 | 3 | 2 | i1, i5 |
| 10:00 | k2 | 0 | 1 | i3 |
| 11:00 | k1 | 1 | 1 | i6 |
| Day | all | 4 | 4 | i1, i3, i5, i6 |

- A plain count of database rows gives 6, and the correct answer is 4.
- The day total is 4 at 13:00 and 4 at the end, but the two totals count different impressions. Equal totals do not prove equal data.

## Constraints

- The design must address retries, idempotency, eventual consistency, the cost of fresher data and disaster recovery.
- The existing database is the starting point, so the design cannot assume a clean event stream.
- The source gives no traffic, latency, retention or accuracy numbers. The candidate must propose them.
- The source does not name the trusted sources. The candidate must ask about them.
- The design question shared its round with a coding question. The candidate reported that the interviewer talked for a long time and that about five minutes were left for the code.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-up questions. These probes were written for this bank, and nobody reported them:

1. If the trusted sources are right, why read the database at all?
2. The database has no change log that you may read. How do you ingest from it?
3. Two trusted sources disagree about the creative. Which one wins, and why not the newest?
4. How do you find an impression that is missing from the database?
5. A correction arrives ten days after the day was finalized. What happens?
6. A nightly job deletes old rows from the database to save space. What happens to the totals?
7. A bug in the reconciliation rules ran for three days. How do you repair the totals?
8. An advertiser says that yesterday's number is wrong. What do you show?
9. One campaign produces 10 percent of all impressions. What breaks?
10. The interviewer wants to cut the cost by half. What do you give up?

## Assumptions

- **Volume:** The system handles 1 billion impressions per day, and the peak is 4 times the average.
- **Trusted sources:** There are four. The ad server delivery log knows which ad was served. The display beacon knows that the ad appeared and when. The invalid-traffic service knows which impressions to reject. The campaign catalog knows which creative belongs to which campaign and advertiser.
- **Countable impression:** An impression counts when it was served, displayed and not marked invalid.
- **Identifier:** The ad server creates a global `impression_id` that holds the serve time. Every source carries it. A source without it needs a mapping table.
- **Event time:** This is the display time, in UTC. It must fall within one hour after the serve time.
- **Freshness:** A change reaches the live totals within 60 seconds at the 95th percentile.
- **Lateness:** A day stays open for 48 hours after it ends and then becomes final. The source uses 48 hours as an example.
- **Late corrections:** Changes are accepted for 45 days. They create a new version of a final day. Older changes need a person to approve them.
- **Write-back:** The system never edits the existing database. It publishes a list of differences, and the database owner decides what to repair.
- **Retention:** Raw records and totals stay for 13 months.
- **Scope:** Ad serving, fraud detection, prices and invoices are outside the design.
- **Time:** The round lasts 60 minutes, with 35 for design and 20 for code. The source does not give the length.
