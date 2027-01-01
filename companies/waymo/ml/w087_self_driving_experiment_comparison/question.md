# w087: Data fluency: compare two self-driving simulation experiments and design the next test

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** software engineer, ML engineer | **Level:** not stated | **Round:** onsite research round, 45 minutes | **Reported month:** Apr 2026 (last asked), with three related reports dated Apr 2026 | **Mentions:** 3 (the source lists three related reports and labels the frequency as low) | **Difficulty:** hard

**Source:** a reported Waymo interview (Apr 2026)

## Problem

The interviewer shows you two sets of results from a driving simulator. Each run of the self-driving system used a different change, such as a new planner or a new prediction model. You receive a report of metrics for each run.

The metrics are of three kinds:

1. **Safety:** collision rate, near-miss rate and intervention rate.
2. **Trajectory:** jerk and time-to-collision.
3. **Operation:** planner latency and throughput.

You have two tasks:

1. Say which run is better, and defend the choice.
2. Design the next experiment that would confirm the result.

No coding is required. The round tests how you reason with data, and the discussion is open-ended.

## Examples

The source gives no table of results. It suggests one practice case: a new planner cuts the 95th percentile (P95) of latency by 20%, and the collision rate rises by 0.1%. The source does not say whether the 0.1% is a relative change or a change in percentage points.

The bank made the two tables below for practice. The event counts were chosen by hand, and the latency values come from a seeded synthetic data set. Run A is the current planner and run B is the new one. Both runs used the same 200,000 scenarios.

| Metric | Run A | Run B |
|---|---|---|
| Collisions | 130 (0.065%) | 136 (0.068%) |
| Near misses | 2,400 (1.20%) | 2,160 (1.08%) |
| Simulated interventions | 1,800 (0.90%) | 1,760 (0.88%) |
| Mean planner latency | 46.3 ms | 37.3 ms |
| Latency P50 | 46.3 ms | 35.6 ms |
| Latency P95 | 65.5 ms | 54.1 ms |
| Latency P99 | 73.4 ms | 126.7 ms |
| Planner cycles over 100 ms | 0 of 100,000 | 2,242 of 100,000 |

The latency rows come from a sample of 1,000 scenarios with 100 cycles each.

| Scenario class | Scenarios | Collisions in A | Collisions in B | Only A collided | Only B collided | Both collided |
|---|---|---|---|---|---|---|
| Highway | 120,000 | 24 | 12 | 18 | 6 | 6 |
| Dense urban | 60,000 | 90 | 108 | 40 | 58 | 50 |
| Low speed | 20,000 | 16 | 16 | 12 | 12 | 4 |
| All | 200,000 | 130 | 136 | 70 | 76 | 60 |

Start with the first table only. Ask for the second one, because a real interviewer may wait for you to ask.

## Constraints

- The round lasts 45 minutes.
- The source gives no formal limits, no target effect size and no significance level. State your own.

## Variants

Both variants come from the source.

1. **Two latency profiles:** You see only two latency profiles of the planning module. Say which one is better and how you would confirm it.
2. **Progress metrics:** The round often adds an open question about which metrics show progress in self-driving.

## Follow-ups

The source names these topics. The wording here is ours.

1. Why is a comparison of two averages not enough?
2. What would you ask about the scenario library and the simulator before you trust the difference?
3. Would you combine all metrics into one score?
4. How many scenarios do you need to detect a change in collision rate?
5. How can you learn about rare events with fewer runs?
6. The totals favor one run, but each scenario class favors the other. How is that possible?
7. The new planner wins in simulation. What must happen before it is promoted?
8. What do the terms "novelty effect" and "CUPED" from online A/B testing mean for self-driving?

## Assumptions

Each open point is settled here by a choice made for practice. None of these values come from the source or from Waymo.

1. **Deadline:** The planner runs at 10 Hz and must finish within 100 ms. A later result counts as a missed deadline.
2. **Pairing:** Run A and run B used the same scenarios, the same simulator version and the same sensor noise model. In the interview you must ask about this.
3. **Collision:** A scenario counts once, whether it holds one collision or more.
4. **Significance and power:** The answer uses a two-sided level of 5% and a power of 80%.
5. **Safety margin:** The practice value is 10% of the old collision rate, in relative terms. You decide how to use it. A real team must set its margin before the test.
6. **Exposure:** The shares of the scenario classes match real driving unless the text says otherwise.
