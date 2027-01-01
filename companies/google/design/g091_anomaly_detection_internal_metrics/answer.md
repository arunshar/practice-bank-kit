# g091 answer: Anomaly detection for internal metrics

This is a 45-minute design answer. The time plan is about 5 minutes to clarify, 5 for scale, 10 for API, data and architecture, 15 for deep dives, and 10 for trade-offs, monitoring and follow-ups.

## Clarify

**Clarify:** I would ask these questions first and state my defaults out loud.

- **Users:** Internal engineers, on-call staff and analysts read the alerts. Downstream automation (ticketing, rollback hooks) consumes them as events.
- **Metric types:** The stream mixes service metrics (latency, error rate, QPS), business metrics (signups, revenue) and log-derived counts. Each type has different noise and different costs of a miss.
- **Anomaly shapes:** The system must catch spikes, drops, level shifts and slow drift.
- **Latency goal:** A service-metric anomaly should produce an alert within 2 minutes. A business-metric alert can take 15 minutes.
- **Quality goal:** Alert precision matters a lot, because noisy alerts get muted and then real incidents are missed. I would target at least 70% of pages being actionable, while still catching nearly all known past incidents.
- **Functional requirements:** The system ingests points, scores each point, decides whether to alert, groups related alerts, routes them, and records feedback.
- **Non-goals:** The first version does not do full root-cause analysis. It does not fix problems itself. It does not replace hand-written threshold rules, which stay available for metrics with hard limits such as a disk at 95% full.

## Problem framing

**Problem framing:** I frame this as unsupervised, per-series forecasting with residual scoring. For each series, a model predicts the expected value and an uncertainty band for the next point. The anomaly score is how far the actual value falls outside that band. A second, small supervised layer ranks scored events by how likely a human will call them real, using the feedback labels we collect.

This framing works without labels on day one. It also gives an explanation an engineer can read: "expected 900, saw 310, band was 860 to 940."

## Scale

**Scale:** These are back-of-envelope numbers with the arithmetic shown.

- **Series count:** 1,000,000 series, most at 1 point per minute.
- **Ingest rate:** 1,000,000 points per minute divided by 60 seconds is about 16,700 points per second. I plan for a 3x peak, so about 50,000 points per second.
- **Point size:** A point is a series id (8 bytes), a timestamp (8 bytes) and a value (8 bytes), so 24 bytes raw. With labels and overhead I use 50 bytes.
- **Raw storage per day:** 1,000,000 series times 1,440 minutes is 1.44 billion points per day. At 50 bytes that is 72 GB per day before compression. Time-series compression usually gives about 10x, so about 7 GB per day on disk.
- **Retention:** Seasonality needs history. I keep 1-minute data for 35 days (about 250 GB compressed) and hourly rollups for 2 years. Hourly rollups are 1,000,000 times 24 times 730, which is about 17.5 billion points, or roughly 90 GB compressed.
- **Model state:** Each series keeps a small state, such as seasonal profiles and smoothed level and trend. A weekly profile at hourly resolution is 168 floats, which is about 1.3 KB. With other fields I budget 4 KB per series, so 1,000,000 times 4 KB is 4 GB. That fits in memory across a handful of scoring workers.
- **Scoring compute:** A seasonal forecast plus a residual score costs well under 10 microseconds per point. At 50,000 points per second that is 0.5 CPU-seconds per second, so even with a 20x safety margin this needs only about 10 cores. Heavier models run only on the series that need them.
- **Alert volume:** If the raw per-point false-alarm rate were 0.1%, we would see 1,000 false alerts per minute. That number is far too high, so the design must need persistence, grouping and a much lower threshold rate. A target of under 1 page per team per day drives most of the deep dives.

## API

**API:** The external surface is small.

```text
POST /v1/points
  body: [{series_key, labels{}, timestamp, value}]
  Ingest endpoint for producers. Most data arrives through the existing metrics pipeline instead.

PUT /v1/detectors/{series_selector}
  body: {sensitivity: low|medium|high, direction: up|down|both,
         min_duration_min, seasonality: auto|daily|weekly|none,
         mute_windows[], routing_policy_id}
  Owners configure detection per metric or per label selector.

GET /v1/anomalies?selector=...&from=...&to=...
  returns: [{anomaly_id, series_key, start, end, score, expected, band, actual, group_id}]

POST /v1/anomalies/{anomaly_id}/feedback
  body: {label: true_positive|false_positive|expected_change, note}

Outbound event (to pager, ticketing, webhooks):
  {group_id, severity, series_count, top_series[], first_seen, summary_link}
```

## Data model

**Data model:** These are the main stores.

- **Time-series store:** It holds (series_id, timestamp, value) with 1-minute and hourly resolutions. It is keyed by series_id and time, so range reads for one series are cheap.
- **Series catalog:** It maps series_id to metric name, labels, owner team and metric type. It also holds dependency hints such as "this service calls that service."
- **Model state store:** It holds per-series state: level, trend, seasonal profiles, residual scale, model version and last update time. It is a key-value store keyed by series_id.
- **Anomaly events table:** It holds anomaly_id, series_id, start, end, peak score, expected value, band, state (open or closed) and group_id.
- **Alert groups table:** It holds group_id, member anomalies, severity, routing target, notification log and dedup key.
- **Feedback table:** It holds anomaly_id, label, user, time and note. This table becomes the training and evaluation set.
- **Config table:** It holds detector settings, mute windows, maintenance calendars and holiday calendars.

## Architecture

**Architecture:** The request path runs from metric producers through scoring to a human, and feedback flows back.

```text
 producers (services, log aggregators, business jobs)
          |
          v
 [ingest queue, partitioned by series_id]
          |
          v
 [stream preprocessor] -- align to minute buckets, watermark for late data,
          |                fill short gaps, apply unit checks
          |------------------------------> [time-series store]
          v
 [online scorer workers] <---- reads/writes ---- [model state store]
          |   forecast + band, residual score, persistence check
          v
 [anomaly event builder] -- opens/extends/closes anomaly windows
          |
          v
 [correlator and deduplicator] -- groups by time + labels + dependency graph,
          |                         applies mute windows and suppression
          v
 [ranker] -- small supervised model scores "will a human act on this?"
          |
          v
 [router] --> pager / chat / ticket / webhook to automation
          |
          v
 [alert UI] -- shows expected vs actual, band, related series
          |
          v
 [feedback table] --> [offline trainer + evaluator] --> new model state and thresholds
                         ^
                         |
            [batch backfill over history in the time-series store]
```

The online scorer is partitioned by series_id, so each worker owns a fixed set of series and keeps their state in memory. A worker checkpoints state to the model state store every few minutes, so a restarted worker can resume quickly. The offline trainer refits seasonal profiles and thresholds nightly, using the stored history and the feedback table.

## Deep dives

**Deep dives:** I would spend most of the time on three hard parts.

### Deep dive 1: The per-series detector and seasonality

**Options:** I would compare four model families.

1. **Static thresholds:** These are simple and explainable, but they break on any series with a daily or weekly cycle.
2. **Rolling statistics:** A rolling median with a MAD (median absolute deviation) band handles noise and outliers well, but it lags behind trends and ignores weekly cycles.
3. **Seasonal decomposition plus a robust residual:** STL (seasonal-trend decomposition using Loess) or Holt-Winters exponential smoothing splits the series into trend, seasonal and residual parts. The score is the residual divided by a robust scale estimate.
4. **Learned forecasters:** A shared neural model, such as a small Transformer or an LSTM trained across many series, can catch complex patterns. It costs more to train, serve and explain.

**Choice:** I would use option 3 as the default for every series and treat option 2 as the baseline it must beat. Holt-Winters runs online with tiny state, and the daily and weekly seasonal profiles handle the Monday-morning peak. The anomaly score is z = (actual minus forecast) divided by the robust residual scale. I would add a holiday calendar as an extra input, so known holidays use a separate profile.

For the three anomaly shapes I would use three checks.

- **Spikes:** A single-point check on |z|, with a high threshold such as |z| > 6, catches sudden spikes.
- **Drops and level shifts:** A CUSUM (cumulative sum) detector on the residuals catches a level that moves and stays moved, even when no single point is extreme.
- **Slow drift:** A daily batch job compares the trend slope over the last 2 weeks with the slope over the prior 8 weeks. It flags a significant change, so drift becomes a ticket and does not page anyone.

I would reserve a learned forecaster for the top few thousand high-value series where the simple model has poor precision. This keeps the cost low and gives the team an upgrade path.

### Deep dive 2: Turning scores into few, good alerts

**Options:** I would compare a global z threshold, per-series thresholds tuned on history, and a learned ranker on top of the scores.

**Choice:** I would combine four layers.

1. **Persistence:** A point alone does not alert. The rule needs k of the last n points above threshold. Service metrics use 2 of 3 to stay inside the 2-minute goal, and business metrics use 3 of 5. This one rule removes most single-point noise.
2. **Per-series thresholds:** The nightly job sets each threshold so the expected false-alarm rate on that series's own history is under about one candidate anomaly per month. Across 1,000,000 series that still means about 33,000 candidate anomalies per day (1,000,000 divided by 30). So thresholds alone cannot meet the page budget, and the grouping, suppression and ranker layers below must turn those candidates into a few pages per team. Most candidates end up as log entries or tickets. Owners can shift the threshold with the sensitivity setting.
3. **Grouping and deduplication:** The correlator groups anomalies that start within a few minutes of each other and share labels (same service, same region) or are linked in the dependency graph. One outage becomes one alert group that lists the 300 affected series, and it does not send 300 pages. An open group absorbs new members and does not re-notify unless the severity rises.
4. **Suppression:** The system mutes anomalies during declared maintenance windows and deploy windows. It also suppresses alerts on downstream series when an upstream root alert is already open.

On top of these, a small ranker such as gradient-boosted trees decides page versus ticket versus log. Its features are peak z, duration, number of series in the group, metric type, owner, time of day and the series's past false-positive rate. It trains on the feedback table.

### Deep dive 3: Labels, evaluation and the feedback loop

**Labels:** Day one has no clean labels, so I would build three sources.

- **Weak labels from incidents:** Past incident records give time windows and affected services. Any anomaly in those windows on those services counts as a likely true positive.
- **On-call actions:** An alert that was acknowledged and led to a ticket or a rollback is a positive. An alert marked "expected" or muted within minutes is a negative.
- **Injected anomalies:** I would inject synthetic spikes, drops and ramps of known size into real historical series. This gives exact labels for recall, which is the hardest metric to measure.

**Offline evaluation:** I would replay 90 days of history through the detector and measure four numbers.

- Precision per alert group, scored against weak labels and feedback.
- Recall on past incidents and on injected anomalies, broken down by anomaly shape and size.
- Time to detect, measured from anomaly start to alert.
- Alert volume per team per day.

**Online metrics:** In production I track the actionable-alert rate, the false-positive rate from feedback, the time to detect, the share of incidents that the detector caught before a human did, and the mute rate per metric.

**Feedback loop risk:** Feedback is biased, because people only label what the system showed them. Missed anomalies never get a label. I would correct this with injected anomalies, with incident post-mortems that record "the detector missed this," and with a small random sample of below-threshold events for occasional human review.

## Trade-offs

**Trade-offs:** These are the main choices and their costs.

- **Simple model versus learned model:** Holt-Winters is cheap, fast and easy to explain, but it misses complex patterns. A learned forecaster catches more, but it is harder to debug and costs more. I start simple and upgrade only series with measured need.
- **Latency versus precision:** A persistence rule needs extra points after the first anomalous one, so it adds delay. A 3-of-5 rule on 1-minute data waits at least 2 more minutes, and a 2-of-3 rule waits at least 1 more minute. Service metrics get the shorter rule, and business metrics get the longer one.
- **Per-series models versus a global model:** Per-series state adapts to each metric and isolates failures, but it is harder to manage at 1 million series. A global model shares strength across series but can be poor on unusual ones. I use per-series state with global defaults.
- **Waiting for late data versus scoring now:** A longer watermark gives cleaner data but slower alerts. I wait about 30 seconds for service metrics and several minutes for batch-fed business metrics.
- **Adapting fast versus resisting contamination:** A model that adapts quickly follows real changes but can learn an ongoing incident as normal. I freeze state updates while a series is in an open anomaly.

## Failure modes and monitoring

**Failure modes and monitoring:** I would watch the detector as carefully as the metrics it watches.

- **Missing data looks like a drop:** A dead exporter can send zeros or nothing. I treat "no data" as its own alert type with its own owner, separate from a real drop to zero.
- **Late data:** Points that arrive after the watermark are written to storage and used for model updates, but they do not reopen a closed decision unless the change is large.
- **Model contamination:** An outage that lasts hours can pull the seasonal profile. I freeze updates during open anomalies and refit nightly with incident windows masked out.
- **Concept drift after a launch:** A product launch can permanently change a metric. Owners can mark a "new normal" in the UI, which resets the level and shortens the learning window.
- **Alert storms:** A global outage can create thousands of anomalies. Grouping, an upstream-first rule and a global rate limit on pages keep the output readable.
- **Detector health:** I monitor ingest lag, scoring lag, the fraction of series scored per minute, the alert rate per team, and the distribution of z scores. A sudden shift in the z distribution across many series usually means a pipeline bug, not a real anomaly.
- **Canary for model updates:** Each new model version runs in shadow mode on a slice of series. It goes live only if its alert volume and precision on recent feedback do not regress.
- **Meta-alerting:** The detector pages its own on-call when scoring lag passes 5 minutes or when ingest falls well below the expected rate.

## Serving and latency

**Serving:** Scoring runs in-stream on stateful workers, with no network call per point. For a service metric, the budget is about 30 seconds of watermark, a few seconds of scoring, one more 1-minute point for the 2-of-3 persistence rule, and a few seconds to group and route. The total is about 1.5 to 2 minutes after the first anomalous point, which meets the 2-minute goal. A very high score (such as |z| > 10) can skip the persistence rule and page after the first point. Business metrics use a longer watermark. Those that report every minute use the 3-of-5 rule and still finish inside 15 minutes. Three points take at least 10 minutes on a 5-minute metric, before the watermark, and at least 2 hours on an hourly metric. Those slower metrics alert on a single point with a higher threshold.

## Fairness and safety checks

**Fairness and safety checks:** This system does not score people, but it still has equity and safety concerns.

- **Coverage across teams:** Small teams with low-traffic metrics get worse models, because sparse series are noisy. I would report precision and recall by team and by traffic tier, so no team is silently under-served.
- **Business metrics by segment:** A metric split by country or customer tier can hide a drop in a small segment inside a healthy total. I would monitor key segments directly, so small user groups are not ignored.
- **Privacy:** Log-derived metrics must be aggregated counts with no user identifiers. The alert UI shows only aggregates.
- **Automation safety:** Webhooks that trigger rollbacks need a higher confidence bar and a rate limit. A false positive must not trigger repeated automated rollbacks.

## Follow-ups

**Follow-ups:** These are my answers to each follow-up in the record.

1. **Seasonality, holidays and trend:** Holt-Winters keeps daily and weekly seasonal profiles and a smoothed trend, so the Monday peak is part of the forecast. A holiday calendar switches to a holiday profile on those days. For metrics with a strong yearly cycle, I compare against the same day last year as an extra feature.
2. **Missing and late data:** Short gaps of one or two points are filled by the forecast and marked as filled, so they never cause an alert. Long gaps raise a separate "no data" alert. A watermark sets how long a minute bucket waits for late points. Late points still update the store and the model state.
3. **No labels and a small labeled set:** The forecasting-plus-residual approach needs no labels. A small labeled set is used to tune per-series thresholds and to train the ranker, and it serves as the offline evaluation set. Injected anomalies provide extra exact labels for recall.
4. **Noise when one outage moves many metrics:** The correlator groups anomalies by start time, shared labels and the dependency graph. It sends one alert for the group and suppresses downstream members while the upstream alert is open.
5. **Offline evaluation with few incidents:** I would replay history, score against weak labels from incident records, and add injected anomalies of known size and shape. I report recall per anomaly shape, precision per alert group, time to detect and alert volume.
6. **Knowing the detector has degraded:** I track the actionable-alert rate, the mute rate and incidents the detector missed. A drop in precision or a rise in misses triggers a retrain. New versions go through shadow mode before they go live.
7. **Scaling to millions of series:** The ingest queue and scorer workers are partitioned by series_id, so capacity grows by adding workers. Model state is small (about 4 KB per series), and the cheap default model handles most series. Heavy models run only where they earn their cost.
8. **Human feedback in the loop:** Every alert has one-click buttons for true positive, false positive and expected change. Feedback adjusts per-series thresholds nightly, retrains the ranker weekly, and can mark a "new normal" right away.
9. **Is an internal-tooling team worth joining:** This is a fair question for a team-match call. Internal tools teams often have real users close by, fast feedback and clear impact metrics such as hours saved. The candidate should ask about the size of the user base, how impact is measured in performance reviews, and whether the work has ML depth.

## Variant: "design a model" with no domain

If the interviewer only says "design a model," I would pick this same domain and say so. Then I would walk through the standard order: framing (forecast plus residual), data (time-series history and feedback), features (lags, seasonal profile, calendar flags, metric type), baseline (rolling median with a MAD band), main model (Holt-Winters or a shared forecaster), metrics (precision, recall on incidents, time to detect), and serving (stateful stream workers).

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:** The interviewer looks for these signals.

- The candidate clarifies the metric types and the cost of a miss versus a false alarm before choosing methods.
- The candidate names a simple baseline (rolling median and MAD) and explains why a seasonal model beats it.
- The candidate treats alert fatigue as the main product risk and designs persistence, grouping and suppression to fight it.
- The candidate has a concrete plan for labels and evaluation without ground truth, including injected anomalies and weak labels from incidents.
- The candidate shows scale arithmetic and keeps per-series state small enough to fit in memory.
- The candidate monitors the detector itself, handles missing and late data as separate cases, and protects the model from learning an outage as normal.
- At L5, the candidate also covers dependency-aware grouping, shadow rollout of model versions, and the bias in feedback labels.
