# w085: Predict the behavior of road users from sensor and camera data

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** ML engineer | **Level:** not fixed, with senior onsite loops named | **Round:** onsite system design, 60 minutes, and also seen in phone screens | **Reported month:** Apr 2026 (last asked), with three related reports dated Oct 2025, Nov 2025 and Apr 2026 | **Mentions:** 3 (the source lists three related reports and labels the frequency as low) | **Difficulty:** hard | **Source:** a reported Waymo interview (Apr 2026)

## Problem

A self-driving car must know what the road users around it are about to do. Design the machine learning system that predicts this. It must cover other vehicles, pedestrians and cyclists.

You may train one model or several. The system reads what the car senses, and it hands its predictions to the motion planner. Each prediction must say how uncertain it is, because the planner has to act on that uncertainty.

Your design must cover these points:

1. **Inputs:** The car supplies LiDAR or radar data and camera streams. All of them are aligned in time.
2. **Outputs:** For each road user, the system returns predicted trajectories over a future horizon, which is usually 3 to 8 seconds.
3. **Uncertainty:** The system attaches uncertainty to every prediction. Two forms are acceptable. One is a covariance at each future step, and the other is a set of probabilities over possible futures.
4. **Planner contract:** The planner needs the same output for the same input, at a fixed rate. It needs uncertainty that it can place inside a cost function. It also needs a bound on latency.

Expect deep questions on three areas: the design of the loss, the calibration of the uncertainty, and the collection of rare but dangerous training cases.

## Examples

The source gives no numeric example. It names one situation: a car at an intersection may turn left or go straight.

The bank wrote the scene below for practice. It only shows the shape of the output.

| Road user | State now | A useful prediction |
|---|---|---|
| Oncoming car | 40 m ahead, moving at 12 m/s, no turn signal | Goes straight with probability 0.7, turns across the ego path with probability 0.3, and has a path for each case |
| Pedestrian | Standing at the curb and facing the crosswalk | Waits with probability 0.6, crosses with probability 0.4, and has a path for each case |
| Cyclist | 15 m ahead in the same lane, moving at 5 m/s | Keeps going, with a spread that grows over time |

## Constraints

- The future horizon is usually 3 to 8 seconds.
- The planner usually runs at about 10 Hz.
- A fresh set of predictions must be ready in less than 100 ms, and the 99th percentile must be bounded.
- The round lasts 60 minutes.
- The source gives no fleet size, hardware, number of road users or accuracy target. Ask about them, or state your own values.

## Variants

Both variants come from the source, which calls them common ways to extend the question.

1. **Emerging danger:** Predict that a dangerous situation, or a need for an intervention, is about to arise.
2. **Predictions that depend on the ego plan:** Predict what others will do if the ego car takes a specific planned action.

## Follow-ups

The source names these topics. The wording here is ours.

1. Derive your trajectory loss. What goes wrong with a plain squared error?
2. Which uncertainty comes from the world and which comes from the model? How do you estimate each one, what does it cost, and who uses it?
3. How do you check and correct the calibration of the uncertainty?
4. Your model returns K possible futures. How do you measure whether they cover what really happened?
5. Why might a model that reads lane lines and agents directly beat a model that reads a rendered top-down image?
6. How do you find rare and dangerous cases for training? Which interaction labels can be produced automatically, and which need people?
7. A model trained only on logged driving is then used in a loop with the planner. What can go wrong, and how would you train for it?
8. Which offline and online metrics do you trust, and for which decision?
9. The 99th percentile latency is over budget. What do you change?
10. How do you detect drift online, and how does that differ from detecting it offline?
11. Your simulator supplies training data. What evidence shows that the trained model also works on real roads?

## Assumptions

Each open point is settled here by a choice made for practice. None of these values come from the source or from Waymo.

1. **Interface:** A perception system already detects and tracks road users from LiDAR, radar and cameras. The predictor reads tracks, a map, traffic-light states and optional perception embeddings. It does not start from raw pixels.
2. **Time:** History covers 1 second at 10 Hz, which gives 11 samples with the current one. The horizon is 8 seconds at 10 Hz, which gives 80 steps.
3. **Scene size:** The system accepts up to 128 road users and 512 map polylines per scene.
4. **Output size:** Each road user gets 6 possible futures.
5. **Latency:** The predictor itself has a 99th percentile target of 50 ms, so that perception and planning have room in the same 100 ms cycle.
6. **Fleet for data estimates:** 1,000 cars drive 10 hours per day.
7. **Determinism:** "Deterministic" means that the same input and model version give the same output. It does not mean a single predicted future.
