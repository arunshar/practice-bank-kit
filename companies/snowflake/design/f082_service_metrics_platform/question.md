# f082: Distributed metrics system

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round untagged (the guides place system design mostly in the onsite, and `answer.md` assumes 60 minutes) | reported month untagged on the listing, counted in the May 2026 guide | mentions 1 | difficulty medium | frequency single report

**Source:** a reported Snowflake interview (May 2026). The month is the date of the guide. The answer is adapted from the linkedin bank (l057), and its alerting extension is adapted from the citadel bank (c051).

**Record status:** The source shows a title, a short summary, four tags and a few keywords. Text that was written for this bank is marked as such below.

## Problem

A cloud service runs on many machines, and its operators need numbers that show how it behaves. Design the distributed system behind those numbers. It has four jobs:

1. **Collect:** It takes in operational metrics from the machines and processes that run the service.
2. **Aggregate:** It combines many points into useful totals, across machines and over time.
3. **Store:** It keeps the metrics for later use.
4. **Serve:** It answers queries about the metrics.

The interviewer gives no scope and no scale. You must ask for both, or propose them yourself, before you design anything.

The visible tags are distributed systems, metrics, scaling and medium. The guide describes the same topic as metric collection and query for a cloud service.

## Examples

The source gives no examples. The three cases below were written for this bank.

**Example 1, a write and a query:**

```text
record: tenant=query-engine  name=requests_total  type=counter
        labels={service=api, region=us-west, host=h17, status=500}
        timestamp=12:00:10  value=130

query:  metric=requests_total  filter={service=api, status=500}
        range=[12:00:00, 12:05:00)  step=60s
        aggregation=sum of per-second rates, grouped by region
result: one series for each region, with 5 points in each series
```

**Example 2, a counter that restarts:**

```text
time (s):         0    10   20   30   40
counter reading:  100  130  170  20   50
expected increase from 0 s to 40 s: 30 + 40 + 20 + 30 = 120
last reading minus first reading:   50 - 100 = -50, which is wrong
```

**Example 3, a percentile across two hosts:**

```text
host A: 1,000 requests at 10 ms       host B: 10 requests at 1,000 ms
true P99 over all 1,010 requests:     10 ms
average of the two host P99 values:   505 ms, which is wrong
```

## Constraints

- The source states no number of series, resolution, retention, latency target or query load.
- The source does not say whether alerting is in scope.
- The system must be distributed, and scaling is one of the listing tags.
- The guide says that design interviewers here go deep on lock contention, on batching with backpressure, and on replica and sharding policy. A template answer does not pass.
- The guide also says that interviewers want pseudocode that takes and releases locks. It says this about design rounds in general, and not about this question alone.

## Variants

The source shows no variants. These were written for this bank.

1. **Alerting in scope:** The system also checks rules on the metrics and notifies an engineer.
2. **Customer-facing metrics:** Customers of the cloud service see their own usage, so isolation between tenants becomes a security rule.
3. **Many regions or clouds:** Each region collects its own metrics, and operators want one global view.
4. **Small scale:** The service has only 100 machines, and the interviewer asks what you would remove.

## Follow-ups

The source shows no follow-ups. The first three follow the areas that the guide names, and the others are common for this problem. All were written for this bank.

1. Many threads write to the same storage shard while queries read it. Where is the lock contention, and how do you take and release the locks?
2. How does the agent batch samples, and what happens when the backend slows down?
3. How do you choose the shard key and the replicas, and how do you add shards without losing data?
4. A team adds a request ID as a label. What fails first, and how do you stop it?
5. How do you treat a retried batch and a late sample?
6. How do you compute P99 across all hosts for 30 days?
7. How does a query over one year return quickly?
8. What happens when a storage node dies at peak load?
9. How do you add alerting?
10. What monitors the metrics system itself?

## Assumptions

The source leaves these points open. Each choice is ours, and `answer.md` uses it. None is a Snowflake figure.

1. **Metric types:** The system supports counters, gauges and histograms. Logs and traces are out of scope.
2. **Alerting:** Alerting is outside the core design, because the summary names only four jobs. `answer.md` keeps a ready extension for it.
3. **Fleet:** There are 10,000 hosts with 1,000 active series each, which gives 10 million active series.
4. **Resolution:** Each series reports every 10 seconds. A metric can opt in to 1-second samples.
5. **Load:** The average is 1 million samples per second. The design peak is 5 million, which covers opt-in metrics and replay after an outage.
6. **Sample size:** A sample with its labels takes 200 bytes before compression.
7. **Type mix:** 90 percent of the samples are counters or gauges, and 10 percent are histograms.
8. **Retention:** Raw data stays for 30 days, 5-minute rollups for 90 days and 1-hour rollups for 1 year.
9. **Freshness:** A sample can be queried within 10 seconds after the agent reads it.
10. **Query latency:** A query on the last 5 minutes has a P95 under 1 second. Other bounded queries have a P95 under 2 seconds. Larger queries are refused with a suggested step.
11. **Accuracy:** Counts and sums are exact for accepted data. Percentiles have a stated relative error of about 5 percent.
12. **Loss:** A batch is durable after the gateway acknowledges it. The agent may drop old data before that point, and it counts each drop.
13. **Late data:** Samples up to 24 hours late are accepted. Older ones are rejected and counted.
14. **Cardinality:** A label key may have 20,000 distinct values per metric, which leaves room for the host label. A metric may have 100,000 active series, unless its owner gets a higher limit.
15. **Tenants:** A tenant is an internal team. Variant 2 covers external customers.
16. **Consistency:** Charts may lag by a few seconds. The shard map and the block manifest use a strongly consistent store.
17. **Regions:** Each region stores its own data, and a global query merges partial results.
