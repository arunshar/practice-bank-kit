# g091: Anomaly detection for internal metrics (team-match design discussion)

**Metadata:** kind ml-system-design | topic ML system design | roles SWE on internal tools teams | level new grad | round team-match conversations | reported Jul to Sep 2026 | mentions 1

## Source

This question comes from a reported Google interview (Sep 2026). The report covers July to September 2026. The candidate was talking with several teams during team match. Many of those teams built internal tools. The technical part of the conversations asked two things: how the candidate would design a model, and how the candidate would design an anomaly-detection algorithm.

## Problem (restated)

An internal tooling team wants a system that watches metrics that arrive all the time. The metrics can be business numbers (signups, revenue per hour), service health numbers (latency, error rate, queries per second), or counts that come from aggregated logs. When a metric behaves abnormally, the system should notify the right people or trigger downstream automation.

You should design the full system and explain the following points.

1. What data you collect and store, and how you handle missing points, late arrivals, seasonality and long-term trends.
2. How you define an anomaly, and which methods you use for sudden spikes, sudden drops and slow drift.
3. How you build or pick models when almost no labeled anomalies exist, and how you use a small labeled set if one is available.
4. How you keep false positives and false negatives low with thresholds, alert grouping, deduplication and suppression.
5. How you evaluate the detector offline, monitor it in production, and update it when the data or the business changes.
6. How online scoring, alert delivery and a human feedback loop work for a large stream of metrics.

## Examples (as data)

The record gives no concrete numbers. These illustrative series show the three anomaly shapes the problem names.

```text
Spike: p99 latency (ms), one point per minute
  120, 118, 125, 122, 119, 640, 655, 130, 121
  The 640 and 655 points are a spike. The series returns to normal after two minutes.

Drop: checkout events per 5 minutes, Tuesday 14:00 to 14:30
  usual Tuesday values: 900, 910, 880, 905, 895, 900
  observed values:      890, 905, 310, 300, 295, 290
  The level falls by about two thirds and stays down. This is a level-shift drop.

Drift: daily storage bytes used (TB) over 6 weeks
  weekly means: 40.0, 40.4, 41.1, 42.0, 43.2, 44.6
  No single day looks odd, but the growth rate itself is rising each week.
```

## Variants

1. **Design a model:** The interviewer asks only "how would you design a model" with no domain. You must pick a domain, frame the task, and walk through data, features, model, evaluation and serving.
2. **Algorithm only:** The interviewer wants the detection algorithm without the serving system. Focus on decomposition, scoring and thresholding for one series.
3. **Staff-level form:** A related question (g080) asks the same prompt in a senior loop, where the candidate must first clarify which domain the metrics come from.
4. **Domain switch:** The metrics are service-monitoring signals that page an on-call engineer, so latency to alert matters most. Or they are business metrics viewed on a dashboard, so precision matters most.

## Follow-ups

1. How do you handle seasonality, holidays and trend so that a normal Monday-morning peak does not fire an alert?
2. What do you do with missing data and with points that arrive late?
3. How do you train with no labels, and how do you use a small labeled set?
4. How do you cut alert noise when one outage moves hundreds of related metrics at once?
5. How do you evaluate the detector offline when you have few true incidents?
6. How do you know the detector itself has degraded, and how do you retrain it?
7. How does the system scale to millions of time series?
8. How does human feedback flow back into the detector?
9. A side question from the report: is a purely internal-tooling team worth joining?

## Assumptions

**Assumptions:**

- The users are internal engineers and analysts, and the outputs are alerts to people, tickets, and webhooks to automation.
- The system monitors about 1 million time series. A series is one metric name plus one set of label values, such as a service and a region.
- Most series report one point per minute. Some business metrics report every 5 minutes or every hour.
- Alerts must reach a person within about 2 minutes of the anomalous point arriving for service metrics. Business metrics can tolerate 15 minutes.
- Labeled anomalies are rare. Past incident records and on-call acknowledgements give a few thousand weak labels in total.
- Metric owners can set per-metric sensitivity, mute windows and routing rules.
- The design detects anomalies. Root-cause analysis is a stretch goal, and auto-remediation belongs to the downstream automation.
- The "design a model" variant is answered inside this same domain, so the model is the per-series anomaly scorer.
