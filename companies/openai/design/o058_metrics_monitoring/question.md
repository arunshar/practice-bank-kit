# o058: Metrics monitoring system

**Metadata:** kind: system-design | topic: ML system design | roles: SWE | level: untagged | round: tech screen, system design part | difficulty: untagged | reported: Oct 2026 | mentions: 1 | frequency: single report

**Source:** a reported OpenAI interview (Oct 2026). The report gives only a title and short experience notes. The task list below is our standard form of the problem, and the answer is adapted from the citadel bank (c051).

## Problem

**What was reported:** The candidate had to design a variation of a metrics monitoring system. The interviewer asked for depth in one or two areas and said that a full system design answer was not needed. The report does not describe the variation, and it does not name the areas.

**Practice form (our reconstruction):** A company runs a large fleet of machines, and many services run on them. Design the platform that shows engineers how the fleet is doing and warns them when something goes wrong.

1. **Collection:** Hosts and service instances report metrics. One data point has a metric name, a timestamp, a value and a set of labels. The platform supports counters, gauges and histograms.
2. **Transport:** You choose push or pull and defend the choice.
3. **Storage:** The platform keeps the points as time series and accepts a high write rate.
4. **Queries:** Dashboards select data by metric name, labels and time range. They ask for a sum, an average, a percentile, a rate, or a result grouped by a label.
5. **Alerts:** Users write rules that the platform checks on a schedule. The platform sends a message when a rule holds, removes duplicates, supports silences and reports recovery.
6. **Failed workers:** The platform notices when a host, or one worker on a host, has failed.

Draw one complete flow first. Then pick one or two areas with the interviewer and go deep on them.

## Examples

The source gives no examples. This sample rule is ours, and the answer uses it.

```text
error_rate > 1% for 5 minutes
```

**Round context:** The same tech screen also had a coding part on a fault-tolerant work queue (see o016). The candidate had no team match yet and was still waiting for a result.

## Constraints

- The interviewer wants depth in one or two areas, so a shallow tour of every component is the wrong use of time.
- The candidate still felt that the overall design might be graded. Give a short and complete outline before the deep dive.
- The source gives no fleet size, sampling interval, latency target or retention period. Ask for them, or state your own numbers.
- Our practice form also asks for horizontal scale, for safe handling of retries and late points, and for survival of one lost component.

## Variants

The report confirms no variant. Readers of the report asked whether the prompt was one of the first three below, and nobody confirmed any of them. The fourth is our own addition. Prepare a short adjustment for each one.

1. **Dashboard first:** The focus is fast queries, rollups and live charts.
2. **Alerting first:** The focus is rule evaluation, alert state and delivery.
3. **IoT or power grid devices:** The sources are devices that go offline and return with old data. See o046 (grid demand response) and o057 (IoT log platform), which are separate questions in this bank.
4. **Model-serving fleet (ours):** The metrics describe GPU hosts and inference requests.

## Follow-ups

**Reported:**

1. The interviewer asks you to focus on one or two areas. Which ones do you choose, and why?

**Likely, and written by us:**

2. How does the platform avoid an alert storm and duplicate pages?
3. How do you tell a dead host from a network partition?
4. What happens when one team adds a label with millions of values?
5. How do you compute a p99 across the whole fleet?
6. How do late and duplicate points affect charts and alerts?
7. Why use a time-series engine when a relational database is available?
8. Who monitors the monitoring system?
9. What changes when the fleet grows ten times?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Variation:** We design for a server fleet and then show what changes for each variant.
2. **Focus areas:** We go deepest on the alert path and on storage with label cardinality. The other deep dives are ready in case the interviewer picks them.
3. **Fleet size:** The fleet has 20,000 hosts in one region with three zones, and each host has 500 active series.
4. **Sampling:** 50 series per host are critical and are sampled every second. The other 450 are sampled every 10 seconds.
5. **Latency:** The p99 of a dashboard query is under 2 seconds. For a critical rule, the p99 from the moment the rule becomes true to the moment the message provider accepts the alert is also under 2 seconds.
6. **Alert clock:** For a rule with "for 5 minutes", the clock starts when the five minutes are complete. It stops when the provider accepts the message, because we do not control delivery after that point.
7. **Meaning of "for 5 minutes":** The condition must be true at every evaluation for five minutes. A single false evaluation resets the timer, and missing data freezes it.
8. **Retention:** Raw data stays for 15 days, one-minute rollups for 90 days and one-hour rollups for two years.
9. **Meaning of worker:** A worker can be a host or a process on a host. The design detects both.
10. **Tenants:** Tenants are teams inside one company. They need quotas and access control, but they do not need separate hardware.
11. **Delivery:** Ingestion is at-least-once with deduplication. A rare duplicate message is acceptable, and a lost page is not.
12. **Consistency:** A chart may lag by a few seconds. Alert state changes use a strongly consistent store.
13. **Out of scope:** Logs, traces and automatic repair of hosts are not part of this design.
14. **Round length:** We plan for 60 minutes.
