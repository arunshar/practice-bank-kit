# b102: Low-latency metrics dashboard with alerts

Kind: system design | Topic: ML system design | Roles: SWE, likely on AI agent infrastructure | Level: not stated | Round: round 2, AI-enabled | Reported: Aug to Sep 2026 | Mentions: 2 (the Q4 2026 trend table counts 1)

Source: a reported ByteDance interview (Aug to Sep 2026). One candidate reported the question, and a second candidate said they had the same set of questions.

## Problem

Your company runs many services on a large fleet of machines. Design the monitoring system that collects their metrics, draws them on dashboards and warns people when something goes wrong. The interviewer cares most about low latency, from the moment a source produces a point to the moment a person sees it.

The system must do the following:

1. **Collect:** Sources send time series all the time. The metrics include CPU, memory, request count, error rate, and latency at p50, p95 and p99.
2. **Explore:** A user narrows a chart by service, instance, region or tag, and the chart shows aggregated values. The time range is the last hour, the last 24 hours or the last 30 days.
3. **Update live:** An open dashboard shows new points soon after they are produced, without a page reload.
4. **Alert:** Users write their own rules. A rule can require that a condition holds for a continuous period before it fires.
5. **Stay safe under many tags:** Tags can have a large number of distinct values. A careless combination of tags must not exhaust the system.

Your design should cover ingestion, storage, aggregation, queries, live updates, alerts, and how you keep the end-to-end delay under control.

## Examples

The sources show no worked example. The one concrete case in the record is this alert rule:

| Field | Value |
|---|---|
| Metric | p99 latency |
| Condition | above 500 ms |
| Duration | five minutes in a row |
| Expected result | the alert fires |

The bank adds the following data to make the inputs concrete. It is illustrative and was not reported.

```text
point:      metric=cpu_used_ratio  value=0.71  time=12:00:10
            tags: service=feed-api, instance=i-0042, region=us-east, version=v83
chart:      p99 latency of service=feed-api, region=us-east, last 24 hours, one line per endpoint
rule:       p99 latency of service=feed-api, by region, > 500 ms for 5 min, notify feed-oncall
```

## Constraints

| Item | Target |
|---|---|
| Peak ingestion | 5 million points per second |
| Freshness | a new point is on a live dashboard within 10 seconds |
| Query speed | P95 response time below 2 seconds for p99 latency over the last 24 hours |
| Raw data | kept for 7 days |
| Downsampled data | kept for 13 months |
| Tags | many distinct values are allowed, within enforced limits |

The report itself confirms only the dashboard topic and the focus on latency. These numbers come from an expanded version of the question, so confirm them with the interviewer.

## Variants

The sources describe no change to the problem itself. They do show two framings of it:

1. **Design round framing:** The full prompt above, with the stress on low latency.
2. **AI-enabled framing:** The trend table lists the same topic as a monitoring dashboard built with an AI tool. In this form the candidate explains the approach first and then prompts the tool over a shared screen. The table gives no rules, and it is not confirmed whether running code is expected.

## Follow-ups

The sources report no follow-up. The bank wrote the following practice follow-ups, so treat them as likely probes and not as reported questions:

1. Why is the average of the p99 values from 200 instances wrong, and what do you store to fix it?
2. A developer adds a user ID as a tag. What happens in the next five minutes?
3. The alert processor crashes in the fourth minute of a five-minute breach. Does the alert still fire on time?
4. One region loses its network link for ten minutes and then sends all its buffered points. What do charts and alerts do?
5. How do you know that the monitoring system itself has failed?
6. The freshness target drops from 10 seconds to 1 second. What changes?
7. You have 30 minutes and an AI coding tool. Which slice do you build, and how do you check it?

## Assumptions

1. **Numbers:** The targets in the Constraints table are accepted as given.
2. **Point:** One point is one sample of one series. A latency histogram for one interval also counts as one point.
3. **Mix:** 95% of points are plain numbers and 5% are latency histograms.
4. **Load shape:** The average load is half the peak, so it is 2.5 million points per second.
5. **Report interval:** Each series reports every 10 seconds.
6. **Freshness clock:** The clock starts at the timestamp of the point and stops when the browser draws it. The target applies to the 95th percentile of points on a healthy network.
7. **Percentiles:** Sources can send histograms. Sources that send only finished p50, p95 and p99 values are supported per instance, but those values are never combined into a service-wide percentile.
8. **Alert meaning:** "Five minutes in a row" means that five consecutive one-minute windows all break the threshold. The rule author can pick another window size.
9. **Alert delivery:** Notices are delivered at least once and are marked so that receivers can drop duplicates.
10. **Data loss:** Losing a small amount of metric data in a disaster is acceptable, as long as the loss is visible. Metrics are not billing records.
11. **Users:** The system is internal and serves many teams. A team is a tenant, with its own quota and access rules. About 10,000 dashboards are open at peak, with 20 charts each.
12. **Regions:** Each region ingests and alerts on its own data. A global view combines the regions at query time.
13. **Scope:** Logs, traces and automatic anomaly detection are out of scope. Charts may link to a trace.
14. **AI-enabled round:** The design answer comes first. A small running slice is prepared in case the interviewer asks for one.
