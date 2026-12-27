# c051: Metrics collection and alerting for a machine fleet

**Metadata:** kind: system-design | topic: ML system design | roles: SWE C++ (Citadel Securities) | level: Bachelor's tag, full-time | round: onsite design round | difficulty: hard | reported: Jul 2026 | mentions: 1 | source: a reported Citadel interview (Jul 2026)

## Problem

A firm runs a large fleet of machines, and many service processes run on them. Design the platform that tells engineers how the fleet is doing and warns them when something goes wrong.

Your design must cover the whole path, from the line of code that records a number to the message that reaches an engineer.

1. **Collection:** Machines and service instances report metrics. One data point has a metric name, a timestamp, a value and a set of labels. The platform supports counters, gauges and histograms.
2. **Transport:** An agent on the host or a library in the process does the instrumentation. You choose push or pull and defend the choice.
3. **Storage:** The platform keeps the points as time series and accepts a high write rate.
4. **Queries:** Users and dashboards select data by metric name, labels and time range. They can ask for a sum, an average, a percentile, a rate, or a result grouped by a label. Recent data must come back quickly.
5. **Alerts:** Users write rules that the platform checks on a schedule. A rule that holds sends a message by email, Slack or PagerDuty. The platform removes duplicate alerts, supports suppression, reports recovery and tracks the state of each alert.
6. **Failed workers:** The platform notices when one machine, or one worker on a machine, has failed.

Present the API, the data model, the ingestion path, the storage engine, query serving, alert evaluation, failure detection and the main trade-offs.

## Examples

The source gives one sample alert rule and no numeric inputs or outputs.

```text
error_rate > 1% for 5 minutes
```

## Constraints

- The platform must scale horizontally.
- Collection must survive failed reports, network partitions, duplicate points and points that arrive out of order.
- The platform must keep working when it loses a collector, a storage shard or an alert evaluator.
- The design should address high availability, retention, downsampling and isolation between tenants.
- The source gives no fleet size, series count, sampling interval or retention period. Ask for them, or state your own numbers.
- The interviewer may add a constraint after you start. Confirm the list of requirements again after each part of the design.

## Variants

1. **Late latency limit:** The interviewer adds a limit of about 2 seconds halfway through, although the candidate had asked at the start whether there were more requirements. The three accounts of the limit differ.
   - The first-hand report says only that latency must be under 2 seconds.
   - The question page applies the limit to queries.
   - The restated problem applies it to the time from the moment a condition holds to the notification.
2. **Companion coding rounds:** The same onsite had two hours of coding on the same topic, but that code did not build on the design. The first hour was an object-oriented design for defining metrics. The second hour had four simple tasks that raise an alert when a condition holds, and the hardest part was about the level of a sliding window. The candidate finished three tasks in about 40 minutes. The exact conditions were not reported.

## Follow-ups

1. How do you detect that a worker on one machine has failed? The interviewer asked this several times, so prepare a one-sentence answer and a detailed one.
2. How do you avoid a false alarm when the network is cut but the host is alive?
3. Do you use a relational or a non-relational database, and why? The question can come after you have already named a storage engine.
4. How do the write path, compaction and range scans compare across a time-series engine, a relational database and a general key-value store?
5. How do you make instrumentation fast? A later comment from the candidate says that this interviewer asked only how to make instrumentation faster and did not discuss its overhead. The comment also says that the interviewer did not know the term SSTable, so be ready to define it.
6. What changes in your design when the 2 second limit arrives?
7. What happens when a collector, a storage shard or an alert evaluator fails?

**Round context:** The interviewer started about 15 minutes late and interrupted often, and the candidate did not finish the design. The onsite had five parts, and the candidate believed that failing this round decided the result. Keep each trade-off to two or three sentences, so that it is complete before the next interruption.

## Assumptions

The source leaves these points open. Each choice below is ours, and `answer.md` uses it.

1. **Meaning of 2 seconds:** We meet both readings. The p99 of a dashboard query is under 2 seconds. The p99 from the moment a critical rule becomes true to the moment the message provider accepts the alert is also under 2 seconds.
2. **Start of the alert clock:** For a rule with "for 5 minutes", the clock starts when the five minutes are complete. The 2 seconds do not include the five minutes.
3. **End of the alert clock:** The clock stops when PagerDuty, Slack or the mail relay accepts the message. We do not control delivery after that point.
4. **Fleet size:** The fleet has 20,000 hosts in one region with three zones, and each host has 500 active series.
5. **Sampling:** 50 series per host are critical and are sampled every second. The other 450 are sampled every 10 seconds. Only rules on critical series get the 2 second promise.
6. **Retention:** Raw data stays for 15 days, one-minute rollups for 90 days and one-hour rollups for two years.
7. **Meaning of "for 5 minutes":** The condition must be true at every evaluation for five minutes. A single false evaluation resets the timer, and missing data freezes it.
8. **Meaning of worker:** A worker can be a host or a process on a host. The design detects both.
9. **Tenants:** Tenants are teams inside one firm. They need quotas and access control, but they do not need separate hardware.
10. **Delivery:** Ingestion is at-least-once with deduplication. A rare duplicate message is acceptable, and a lost page is not.
11. **Consistency:** A chart may lag by a few seconds. Alert state changes use a strongly consistent store.
12. **Out of scope:** Logs, traces and automatic repair of hosts are not part of this design.
