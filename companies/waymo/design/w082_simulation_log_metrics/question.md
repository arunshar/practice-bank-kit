# w082: Collect simulation logs and turn them into evaluation metrics

**Metadata:** kind system-design | topic ML system design | roles MLE, SWE, infrastructure engineer | level not stated | round onsite system design, 60 minutes | reported month Apr 2026 | mentions 1 | difficulty hard | frequency label: single report

**Source:** a reported Waymo interview (Apr 2026). The source gives the inputs, the outputs, a rough scale and one cross-cutting question. It gives no example data. Its topic tags are data engineering, ETL, evaluation, storage, scaling and calibration.

## Problem

A large fleet of workers runs driving simulations day and night. Each run tests one version of the driving software in one scenario. Design the system that collects the logs of these runs and turns them into metrics that people can trust.

- **Input:** Each run sends a stream of log data. It holds the vehicle state, the output of perception, the decisions of the planner and flags for collisions.
- **Output:** The system reports metrics for each pair of scenario cluster and model version. A scenario cluster is a group of similar situations, such as left turns across traffic. A user must be able to go from a number in a report down to the single runs behind it.
- **Scale:** There are thousands to millions of runs per day, and each run produces megabytes to gigabytes of structured data.
- **Two sources of truth:** Simulation produces far more data than the real vehicles on the road, by orders of magnitude. The few real cases must stay visible in the metrics.

The last point is the main follow-up. The source says that the deep part of the discussion ends up there.

## Examples

The source shows no examples. These were made for this bank.

**Example 1 (one report row):** One model version ran 4 scenarios of one cluster, with 2 random seeds each.

| Scenario | Seed 1 | Seed 2 |
|---|---|---|
| s1 | pass | pass |
| s2 | collision | collision |
| s3 | pass | worker crashed, no result |
| s4 | pass | pass |

The report row must show the collision rate, how sure we are about it, and the fact that one run is missing.

**Example 2 (two sources):** In one cluster, a model version has 350 hard-braking events in 35,000 simulated runs. The same version has 11 events in 280 real cases. Say what number your report shows, and why.

## Constraints

- Thousands to millions of runs per day, with megabytes to gigabytes per run. This range comes from the source.
- The source gives no limits for delay, retention, cost or number of users. Ask for them, or use the assumptions below.

## Variants

The source reports no other version. These practice versions were written for this bank:

1. **Small start:** One team runs 2,000 simulations per day.
2. **Live run view:** An engineer wants to watch the log of one run while it is still going.

**Related questions in this bank:** w036 covers how recorded data gets from real vehicles to the cloud. w083 covers how to evaluate a driving model as a whole.

## Follow-ups

The source names items 1 to 3. The others are ours.

1. Simulation gives plenty of data, and the road gives little. How do you bring the two together in one decision about a model?
2. A bug in the simulator affected three days of runs. What do you do with the metrics?
3. How do you notice that the simulator no longer matches the real world?
4. A worker dies after it wrote half of its log. What does the report show?
5. Somebody defines a new metric today. Can you compute it for last week's runs?
6. Two model versions differ by 0.3 points in one cluster. Is the difference real?
7. How do you cut the storage bill in half?
8. What changes at ten times the number of runs?

## Assumptions

Each number is a choice made for practice. None comes from the source or from Waymo.

- **Runs:** There are 1,000,000 runs per day. A run simulates one minute, takes 3 minutes on a worker and writes 500 MB of compressed logs. The peak rate is 5 times the average.
- **Library:** There are 20,000 scenarios in 200 clusters. About 50 model versions are tested per day, with 20,000 runs each.
- **Freshness:** A finished run appears on the live dashboard within 1 minute. The full report with intervals is ready within 15 minutes after the last run of a batch.
- **Retention:** Every full log stays 14 days. Failed runs and a random sample stay longer. Summary records stay for good.
- **Loss:** A run that was reported as complete must not lose its log. A run that crashed must be visible as crashed.
- **Users:** About 300 engineers read dashboards, and about 50 run their own queries.
- **Repeatability:** A run with the same inputs should give the same result. Small differences from parallel hardware can still happen, so this is measured.
- **Scope:** The simulator and the choice of scenarios already exist. The system starts when a worker begins to write.
