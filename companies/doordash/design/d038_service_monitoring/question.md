# d038: Real-time monitoring system

**Metadata:** kind system-design | topic ML system design | role SWE | level not stated | round system design, 75 minutes | reported month not stated | mentions 1 | reported frequency single report | source: a reported DoorDash interview (month not stated)

**How complete this record is:** The source shows only a short summary, and the end of that summary is cut off. The Problem section restates everything that is visible. The Examples, Constraints, Variants and Follow-ups sections say which parts were written for this bank.

## Problem

A company runs many backend services, and each service reports numbers about itself. Design the platform that watches those services in real time. The source compares the task to a commercial product such as Datadog.

1. **Ingest:** Accept a very large, steady flow of metrics from the services.
2. **Store:** Keep the metrics so that people can look at recent and older data.
3. **Query and dashboards:** Let engineers query the metrics and view them as live charts.
4. **Alert:** Notify someone when a metric shows a problem.

The design should cover the whole path from ingest to storage, query and alerting. The visible tags are distributed systems, Kafka, sharding and storage, and two more tags are hidden.

## Examples

The source gives no examples. The cases below were written for this bank to make the rules concrete.

| Case | Input | Expected result |
|---|---|---|
| Counter with a restart | One request counter reads 100, 160, 20, 50 at 10 second steps | The increase is 60 + 20 + 30 = 110 over 30 seconds, or about 3.67 per second |
| Latency across hosts | Host A serves 9,950 requests at 10 ms, and host B serves 50 requests at 1,000 ms | The fleet p99 is 10 ms. The mean of the two host p99 values is 505 ms, which is wrong |
| Repeated delivery | The same sample arrives twice with the same series and timestamp | The store keeps one sample |
| Alert with a hold time | The error ratio must stay above 2% for 2 minutes, and it first crosses at 12:00:00 | The alert is pending at 12:00:00 and fires at 12:02:00 |
| Short spike | The same rule sees the ratio fall below 2% at 12:01:30 | The alert returns to inactive, and nobody is paged |
| Silent service | A service stops sending all metrics | The alert state becomes "no data". It does not become "healthy" |

## Constraints

- The ingest volume is high, but the source gives no number.
- The system must feel live, but the source gives no delay target for charts or alerts.
- The source does not give the retention period, the number of services or the query load.
- The candidate should ask for these values. The Assumptions section lists the values that this bank uses.

## Variants

The source shows no variants. It says that the DoorDash version follows the standard metrics monitoring problem, and then the text is cut off. The variants below are practice material for this bank and were not reported.

1. **Business metrics:** The platform also watches orders per minute in each market, where normal traffic rises at lunch and dinner.
2. **Logs and traces:** The platform must also store logs and traces and link them to a metric.
3. **Several regions:** Services run in several regions, and engineers want one global view.

## Follow-ups

The source shows no follow-ups. These are likely questions, written for this bank.

1. How do you choose the shard key, and what happens to a hot shard?
2. A team adds a user ID as a label. What happens, and how do you stop it?
3. Why is Kafka in the path, and what happens when it is down?
4. How does a chart over one year load quickly?
5. How do you compute p99 latency across many hosts?
6. How do you stop one outage from sending 500 pages?
7. How do you treat late, repeated and missing data?
8. Who watches the monitoring system?
9. Would you build this or buy it?

## Assumptions

Each number below is a stated choice for this bank. None of them is a DoorDash figure.

1. **Scope:** The design covers numeric metrics. Logs and traces are out of scope, except for a link from a chart.
2. **Fleet:** There are 500 services with 50,000 running instances on 5,000 hosts. Each instance exposes 400 series, and each series reports every 10 seconds.
3. **Peak:** Ingest reaches twice the average during large rollouts.
4. **Churn:** Each instance is replaced about twice a day, so the platform sees about 60 million distinct series a day.
5. **Metric types:** The types are counter, gauge and histogram.
6. **Freshness:** A new sample is visible in a query within 15 seconds at p99.
7. **Alert delay:** A page leaves within 60 seconds of the event, plus any hold time that the rule sets.
8. **Retention:** Raw data stays for 14 days, 1 minute rollups for 90 days and 1 hour rollups for 395 days.
9. **Query load:** At a busy time, 2,000 dashboards are open with 20 panels each and refresh every 30 seconds. Alerting has 20,000 rules, and each runs every 15 seconds.
10. **Loss:** A small loss of raw samples is acceptable. The platform must report the loss and must never treat missing data as healthy.
11. **Tenants:** A tenant is one engineering team inside the company. Quotas apply to each team.
12. **Priority:** Alerting stays up before dashboards when capacity is short.
