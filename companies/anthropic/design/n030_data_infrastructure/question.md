# n030: Design a data platform for many stakeholders

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, DS, Infra Eng | **Level:** untagged | **Round:** phone screen and onsite system design, 55 minutes | **Reported month:** Sep 2026 | **Mentions:** 2

**Source:** a reported Anthropic interview (Sep 2026). The source rates the question medium in difficulty and low in frequency. The listing shows 2 related discussions, and the trend guide counts 1 mention. The two counts overlap, so they are not added.

## Problem

A company collects a very large amount of data. Design the platform that takes this data in, transforms it and makes it available to many groups of people and systems.

The groups do not want the same thing. One group may need exact numbers once a day, and another may need rough numbers within minutes. The data also differs in sensitivity, so each group may see only the part that it is allowed to see.

You do not need special machine learning knowledge. The round tests data infrastructure. Your answer should cover five areas.

1. **Ingestion:** Choose between batch and streaming for each source. Make replay safe, handle schema changes and give broken records a place to go.
2. **Processing:** Choose between a Lambda design (separate batch and stream paths) and a Kappa design (one stream path that replays). Cover materialized views, late data and transforms that can run twice safely.
3. **Storage:** Choose between a columnar warehouse and a lakehouse. Cover partitioning, compaction and cheaper tiers for old data.
4. **Access control:** Define sensitivity classes, rules for rows and columns, and a record of who read what.
5. **Failure and growth:** Explain backfills, estimate the capacity of each part, and limit how far bad data can spread.

Explain your trade-offs, and say what changes when a part fails or the volume grows.

## Examples

The report shows no examples. Both small data sets below were constructed for this bank, so you can test a design by hand.

**Late, repeated and broken events:** The metric is the sum of `tokens` for the event hour 10:00 to 11:00.

| Arrival | `event_id` | `event_time` | `tokens` | Note |
|---|---|---|---|---|
| 10:05 | e1 | 10:04 | 100 | Normal |
| 10:20 | e2 | 10:19 | 50 | Normal |
| 10:21 | e2 | 10:19 | 50 | Repeated by a client retry |
| 10:30 | e3 | 10:29 | "abc" | Broken value |
| 14:05 | e4 | 10:50 | 30 | More than 3 hours late |

The certified value is 180. A live view may show 150 until e4 is included. The record e3 must stay in quarantine with a reason.

**One table and three readers:**

| `org_id` | `region` | `person_token` | `email` | `tokens` |
|---|---|---|---|---|
| A | US | p1 | p1@example.com | 100 |
| A | EU | p2 | p2@example.com | 50 |
| B | EU | p3 | p3@example.com | 30 |

| Reader | Allowed scope | Expected result |
|---|---|---|
| Customer admin of organization A, through the usage API | Own organization, totals only | 150 |
| Product analyst with an EU grant | EU rows, no direct identifiers | Rows p2 and p3, with `email` masked |
| Finance job | All regions, totals by organization | A is 150, and B is 30 |

## Constraints

The report gives no data sources, volumes, latency targets or list of stakeholders. No detailed candidate account was available either, so the recruiter's description is the best guide to the scope. State your own scale and confirm it with the interviewer. The round uses a Google Doc, so write your trade-offs down as you speak. The figures that `answer.md` uses are in the Assumptions list.

## Variants

**Telemetry system (Sep 2026):** Design a telemetry system. Clients that are already deployed send different names for the same metric, and you cannot change those clients at once. The interviewer asks how you make the names consistent.

One candidate suggested a name mapping in two places. The mapping at ingestion covers new data, and the mapping at storage covers old records. The candidate also warned that fuzzy matching or clustering with a model can merge two metrics that are really different. The interviewer kept asking questions after that, so this is not a confirmed correct answer. The report does not give the full scope or any scale numbers. The bank covers this variant as its own question, n031.

**Late track change:** The trend guide says that a recruiter sometimes moves a candidate from the product design track to this data infrastructure question shortly before the interview. Prepare both.

## Follow-ups

The only reported follow-up is the probe about inconsistent metric names in the telemetry variant. The questions below were constructed for this bank from the five areas.

1. Would you choose Lambda or Kappa, and why?
2. How do you enforce row and column rules when some users read the files with Spark and others use SQL?
3. When do you use role-based rules, and when do you use attribute-based rules?
4. A column was labeled as harmless, and it holds email addresses. What do you do?
5. Follow one personal field from its source to a dashboard. Where is it tagged, protected and deleted?
6. A bug corrupted 90 days of a core table. How do you repair it while the platform keeps running?
7. How do you delete one person's data from raw files, old snapshots and the message log?
8. The policy service is down. Who can still read data?
9. The volume grows by 10 times. Which part breaks first?
10. The monthly bill doubled. Where do you look first?
11. Deployed clients send three names for one metric. How do you fix new and old data?

## Assumptions

All numbers here are planning choices made for this bank. None of them comes from the report, and none describes the real systems of Anthropic.

1. **Setting:** The company sells an AI product to people and to organizations through an app and an API.
2. **Events:** Services send 10 billion usage and product events per day at 1 KB each. The peak is 5 times the average.
3. **Sensitive content:** The platform receives 200 million content records per day at 10 KB each, only where policy and the user's settings allow it. The peak is 5 times the average.
4. **Database changes:** Operational databases send 500 million changes per day at 1 KB each. The peak is 10 times the average.
5. **Files:** Outside vendors deliver 500 GB of files per day.
6. **Stakeholders:** Finance, product analysts, researchers, safety reviewers, customers and on-call engineers use the data. `answer.md` lists what each group needs.
7. **Freshness:** Live metrics are at most 2 minutes old. Customer usage pages are at most 5 minutes old. Hourly tables are ready 45 minutes after the hour, and certified daily tables are ready at 06:00 UTC.
8. **Late data:** The live path accepts events up to 2 hours late. The hourly batch path corrects events up to 7 days late. Older data needs an approved backfill.
9. **Retention:** Raw and curated data stay 400 days, aggregates stay 3 years, and sensitive content stays 30 days. The message log keeps 7 days, or 3 days for content.
10. **Internal use:** About 2,000 employees run 20,000 queries per working day.
11. **Customer use:** The usage API serves 1,000 requests per second with p95 under 200 ms.
12. **Deletion:** A deletion request finishes in every copy within 30 days.
13. **Access change:** A revoked grant stops working within 15 minutes.
14. **Region:** The main design covers one region with three availability zones. Data that must stay in another region gets its own copy of the platform there.
15. **Tools:** Named products are examples. A managed service that plays the same role is fine.
