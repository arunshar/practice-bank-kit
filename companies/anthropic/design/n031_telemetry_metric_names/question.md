# n031: Design a telemetry system whose clients name the same metric differently

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, DS, Infra Eng | **Level:** not stated | **Round:** system design, 55 minutes, listed for the phone screen and the onsite | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium (the tag of the shared page)

**Source:** a reported Anthropic interview (Sep 2026). The report is short. Parts marked "ours" below were written for this bank.

## Problem

Design a telemetry system. Client software that is already deployed sends measurements to it, and people use those measurements to understand how the product behaves.

The clients do not agree on names. Two clients can measure the same thing and send it under two different names. Those clients are already in use, so your design cannot depend on updating them.

The interviewer returns to this naming problem again and again. Your design has to say what happens to data that arrives from now on, and to records that were stored before the fix.

**Practice form (ours):** Cover these parts, and spend most of your time on parts 2 and 3.

1. Collect measurements from the clients, store them, and serve them to dashboards, alerts and analysts.
2. Let a user ask for one metric and get one correct answer, whatever name each client used.
3. Apply the same answer to old records, and make a wrong decision about names reversible.
4. Say who decides that two names mean the same thing, and on what evidence.
5. Stop new clients from adding to the problem.

## Examples

The report shows no examples. We built this small data set so that you can test a design by hand. The wanted metric is the total upload time that a user sees, in milliseconds.

| Row | Client | Version | Name sent | Value | What it really is |
|---|---|---|---|---|---|
| r1 | ios | 3.1 | `uploadLatency` | 2.0 | Total time in seconds |
| r2 | ios | 4.0 | `upload_latency_ms` | 1800 | Total time in milliseconds |
| r3 | android | 2.5 | `upload.time` | 2200 | Total time in milliseconds |
| r4 | android | 2.6 | `upload.time` | 2.4 | Total time in seconds, under the same name as r3 |
| r5 | ios | 4.1 | `uploadLatency` | 1.5 | Total time in seconds |
| r6 | ios | 4.1 | `upload_latency_ms` | 1500 | The same upload as r5, sent a second time under the new name |
| r7 | web | 1.0 | `upload_latency_server_ms` | 300 | Server time only, which is a different metric |

- **Correct answer:** There are 5 uploads, and they took 2000, 1800, 2200, 2400 and 1500 ms. The sum is 9900 ms and the mean is 1980 ms.
- **Wrong answer from merging similar names:** All 7 raw values add up to 5805.9, and their mean is 829.4. This number has no meaning.

**One old record:** Row h1 was stored before the fix. It says android, `upload.time`, 2100, and it has no client version. Decide what your system does with it.

## Constraints

- Deployed clients keep sending the names that they send today. You cannot assume an update.
- The report gives no functional scope and no scale numbers. State your own and confirm them.
- The round is typed in a shared Google Doc, so write your trade-offs down.
- The data infrastructure round that contains this task expects you to cover ingestion, processing, storage, access control, failure and growth. It does not need specialized ML knowledge.

## Variants

- **Parent question:** The source presents this task as one concrete form of the data infrastructure question, n030 (data_infrastructure). The parent asks for a system that takes in large-scale data and serves it to many groups with different needs and access rights.
- **Name in the trend guide:** The guide lists the task separately, as a system design question about consistent telemetry naming.

No other variant is reported.

## Follow-ups

**Reported:**

1. What do you do about deployed clients that already send inconsistent names?
2. What do you do about the records that were stored before the fix?

**What one candidate answered:** The candidate proposed a name mapping at both ingestion and storage, so that new and old records are covered. The candidate also warned that fuzzy matching or ML clustering can merge metrics that are really different. The interviewer kept asking questions after that, so the report does not confirm this answer as accepted.

**Likely, and written by us:**

3. Two client versions use the same name with different units. What happens?
4. One client version sends both the old name and the new name. How do you avoid counting twice?
5. A wrong mapping was live for two weeks. How do you undo it?
6. Could a language model do the mapping?
7. Can you merge percentiles that clients already computed?
8. What happens to a name that nobody has mapped?
9. Does a change of mapping set off alerts?
10. How do you stop the next client from inventing another name?
11. What changes at ten times the traffic?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Clients:** They are installed apps and SDKs. 5 million of them are active at a time, and old versions stay in use for years.
2. **Traffic:** Each active client sends one batch per minute with 20 points. The peak is 3 times the average.
3. **Names:** There are about 2,000 real metrics and 10,000 names for them.
4. **Client identity:** Current requests carry a client family, a version and a pseudonymous install id. Some old stored records have no version.
5. **Metric types:** Clients send counter increments, gauges and histogram observations. Some clients send a type and a unit, and some send neither.
6. **Users:** Engineers use dashboards and alerts. Data scientists query history. Both ask for canonical metrics by default.
7. **Freshness:** A point is visible within 1 minute of its receipt at p95. A dashboard query for one day takes under 2 seconds at p95.
8. **Late data:** Clients can be offline, so points up to 7 days late still count.
9. **Retention:** Raw points stay 90 days, one-minute rollups 30 days and one-hour rollups 400 days.
10. **Owner of the canonical names:** The team that owns a metric approves its mappings. A small platform team runs the registry and settles disputes.
11. **Cost of errors:** A wrong merge is worse than a missing merge, because a wrong merge gives a believable number and no warning.
12. **Row h1:** It is kept and can be queried by its own name. It stays out of the certified metric, because its unit cannot be proved.
13. **Out of scope:** Logs, traces and crash dumps are not part of this design.
