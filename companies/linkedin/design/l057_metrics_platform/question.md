# l057: Metrics and monitoring platform

**Metadata:** kind system-design | topic ML system design | roles SWE and Infra Eng | level Senior in one report, otherwise untagged | round onsite system design, 60 minutes | reported month Oct 2026 | mentions 6 | difficulty medium

**Source:** a reported LinkedIn interview (Oct 2026). One of the merged reports was posted in October 2026 and describes a loop held between April and June 2026.

## Problem

Many production services emit metrics all the time. Design the platform that collects those metrics, stores them and answers questions about them.

The platform must do these things:

1. **Ingest:** It accepts metric records from service instances at a high write rate. Each record has a tenant, a metric name, a set of labels (also called tags), a timestamp, a value and a type. The types are counter, gauge and histogram.
2. **Query:** It answers range queries. A query names a metric, a label filter, a time range and an aggregation, and it returns one result per time step.
3. **Granularity:** The caller may ask for any step size. Recent data must be available at the level of seconds. Old data may be available only by hour or by day.
4. **Retention:** It keeps raw data and downsampled data under separate retention rules.
5. **Feed a viewer:** It streams results to an external charting service, similar to Grafana. The viewer draws the charts and does not own the storage.
6. **Survive trouble:** It handles traffic bursts, failed instances and client retries, and one tenant must not use up the resources of another.

**Out of scope:** Alerting, on-call paging and anomaly detection with machine learning are excluded. Interviewers say this openly because they want to see a tight scope that does not drift into the design of a pager.

Your answer should cover the APIs, the architecture, partitioning, the storage choice, aggregation and downsampling. It should also cover backpressure, duplicates, late data, recovery, and how label cardinality affects query speed.

## Examples

**Reference systems that interviewers recognize:**

| Topic | Names to compare |
|---|---|
| Collection by pull (the platform scrapes each service) | Prometheus style. The source also lists Datadog here. |
| Collection by push (each service sends its data) | OpenTelemetry style. The source says that most internal LinkedIn systems prefer this model when events carry tags. |
| Databases built for time series | VictoriaMetrics, InfluxDB, Prometheus |

The sources give no sample input or output. The two examples below were written for this bank.

**Example 1, a write and a query:**

```text
record: tenant=feed  name=http_requests_total  type=counter
        labels={service=feed-api, region=us-west, host=h17, status=500}
        timestamp=12:00:10  value=130

query:  metric=http_requests_total  filter={service=feed-api, status=500}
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

## Constraints

**Stated in the reports:**

- The load is write-heavy, with millions of events per second across all services.
- A query on the most recent 5 minutes returns in under one second.
- A historical query may take a few seconds.
- Recent data keeps full detail, and long-term data is downsampled.

**Practice numbers that the source page added:** The original report gave no capacity or latency figures, so treat these as assumptions.

| Quantity | Value |
|---|---|
| Average ingestion | 1 million records per second |
| Peak ingestion | 5 times the average |
| Record size | 200 bytes, before replication and indexes |
| Raw retention | 30 days |
| Hourly rollup retention | 1 year |
| Time until data can be queried | 10 seconds in normal operation |
| Interactive query latency | P95 under 2 seconds, with limits on scan range and series count |

## Variants

1. **Top-K exceptions:** Return the K most frequent exceptions in a rolling window, keyed by error class. One source passage suggests a count-min sketch with exponential decay for each error class. Another passage prefers Space-Saving or Misra-Gries for each window.
2. **Severity histogram over time:** Show how many events of each severity occurred in each time step.
3. **Metrics logger for a large cloud system:** This is the same design with many tenants. The focus moves to write throughput, ingestion pipelines, time-series storage choices, aggregation windows, downsampling and query speed.
4. **No alerting:** The interviewer states that alerting is out of scope, and then checks whether you stay out of it.

The related question l065 (error_message_counter) is a smaller form of variant 1.

## Follow-ups

**Named in the sources:**

1. How does the storage engine handle label values with very high cardinality, such as user IDs or request IDs?
2. How do you cap cardinality, how do you detect a label that is growing without limit, and what does the storage failure look like?
3. Why would tagged event streams use push instead of pull?

**Topics the sources ask you to cover, restated here as questions:**

4. What happens to a retried batch, and how do you avoid counting it twice?
5. What happens to a record that arrives late?
6. How do you compute a percentile across many hosts and a long time range?
7. What does the platform do when ingestion exceeds its capacity?
8. How does a storage node recover after it fails?
9. How do you stop one tenant from slowing down the others?

## Assumptions

1. **Load:** The two sources differ, so I use an average of 1 million records per second and a peak of 5 million. The peak also satisfies "millions of events per second".
2. **Reporting interval:** The default is one sample every 10 seconds for each series. A metric can opt in to 1-second samples. The finest step equals the interval at which the metric was reported.
3. **Active series:** 1 million records per second at a 10-second interval gives about 10 million active series.
4. **Type mix:** 90 percent of the records are counters or gauges, and 10 percent are histograms.
5. **Any granularity:** The caller may request any step. The platform honors it when a stored resolution divides it. Otherwise it rounds the step up and reports the step that it used.
6. **Retention:** Raw data stays for 30 days and hourly rollups stay for 1 year, as in the practice numbers. I add a 5-minute rollup that stays for 90 days.
7. **Latency:** The recent 5-minute window has a P95 under 1 second. Other bounded queries have a P95 under 2 seconds. Larger queries are rejected or run as background jobs.
8. **Accuracy:** Counts, sums, minimums and maximums are exact for accepted data. Percentiles and top-K results are approximate, with a stated error bound.
9. **Loss:** A record is safe after the platform acknowledges it. A record may be lost before that point if an instance dies.
10. **Late data:** Records up to 24 hours late are accepted. Older records are rejected and counted.
11. **Cardinality:** Each label key may have at most 10,000 distinct values per metric. A metric may have at most 100,000 active series, unless its owner gets a higher limit.
12. **Tenant:** A tenant is an internal team or product. All tenants are trusted employees, but their code can still misbehave.
13. **Meaning of top-K:** The default reading is the K most frequent error classes. The design also supports the top exceptions inside each class.
14. **Regions:** Each region stores its own data, and a global query merges results from the regions.
