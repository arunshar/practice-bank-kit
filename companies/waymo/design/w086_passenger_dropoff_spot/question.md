# w086: Choose where the car stops to drop off a passenger

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** ML engineer | **Level:** L6 | **Round:** onsite system design, 60 minutes | **Reported month:** Apr 2026 (last asked) | **Mentions:** 1 (the source labels the frequency as a single report) | **Difficulty:** hard | **Source:** a reported Waymo interview (Apr 2026)

## Problem

A driverless car reaches the end of a trip with a passenger on board. Design the system that decides the exact place at the curb where the car stops and lets the passenger out.

The system receives these inputs:

1. **The car:** It knows its own state, and its sensors see the area around it.
2. **The map:** It holds lane markings, parking rules and building entrances.
3. **The passenger:** The passenger may have preferences, such as which door of the building to use, and may have accessibility needs.
4. **History:** Records exist of earlier drop-offs at the same place.

The system returns a list of possible stopping poses in ranked order, each with a score. A pose is a position plus a heading. The motion planner takes the best one that it can actually reach and use.

The interviewer wants you to cover the model features, the ranking objective, the safety limits, and the way that human rules and laws interact with the model's score.

## Examples

The source gives no worked example. The bank wrote the two candidates below for practice. Both are legal and safe.

| Candidate | Distance to the door | Chance that the stop succeeds | Delay caused to other traffic |
|---|---|---|---|
| A | 10 m | 0.90 | 20 s |
| B | 45 m | 0.97 | 3 s |

Decide which one you would rank first for a typical passenger, and then for a passenger who walks with difficulty.

## Constraints

The source names four groups of limits:

- **Law:** The car must not stop where stopping is banned or beside a fire hydrant.
- **Safety:** The car needs a clear view of the lane and enough distance from intersections.
- **Passenger experience:** The stop should be close to the right door and well lit.
- **Operations:** The car must merge back into traffic later, and a hard merge has a cost.

The source gives no number of rides, city, hardware or latency target for the whole task. It gives one time limit, which appears in follow-up 3.

## Variants

The source reports no separate variant. The bank added the one below as extra practice, and nobody reported it.

1. **Pickup:** Choose the place where the car waits for a passenger who is still walking toward it.

## Follow-ups

The source names these topics. The wording here is ours.

1. Why do you need a model at all? Could you just write rules?
2. Should law and safety enter the score as large penalties?
3. The car arrives and finds another car parked in the chosen place. It has less than 2 seconds to choose again. What happens?
4. An oncoming vehicle blocks the place that you chose. What does the car do?
5. The whole block has no legal place to stop. What does the car do?
6. How do you make the scores mean something, so that the planner can use them as a short list?
7. Rare cases include an unusual request from the passenger, a construction zone and a special event. How does the system handle them, and how do they reach the training data?
8. Which metrics do you use offline and online?
9. How do you try new ways of proposing places without putting riders at risk?
10. How far do you personalize, given privacy and fairness?
11. Which machine learning system have you put into a safety-critical loop, and how did you find its rare failures?

## Assumptions

Each open point is settled here by a choice made for practice. None of these values come from the source or from Waymo.

1. **Traffic:** The service completes 100,000 rides per day. Those rides reach about 500,000 different destinations over a month.
2. **Search area:** The system looks at the destination block and one block on each side. Each block face is 100 m long.
3. **Timing:** The system makes a first choice before arrival and refreshes it while the car approaches.
4. **Speed near the curb:** The car approaches at 5 m/s and brakes at a comfortable 1.5 m/s².
5. **Success:** A drop-off succeeds when the car stops at the chosen place, the passenger leaves without help from support, and the car does not have to move and stop again.
6. **Destination:** The trip already has a destination point. Finding the correct entrance of the building is part of the task when the map has that data.
