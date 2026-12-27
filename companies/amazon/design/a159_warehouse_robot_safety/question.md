# a159: Warehouse robot that avoids people

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** intern, robotics team | **Round:** coding slot run as an architecture and pseudocode discussion, 60 minutes | **Reported month:** not stated | **Mentions:** 1 (single report)

**Source:** a reported Amazon interview (month not stated). Only a two-line summary was available, and the full page was not available.

## Problem

A robot drives around a warehouse where people also work. Design the part of the robot that notices people and keeps the robot from hitting them.

The prompt is open on purpose. You choose the sensors, and you choose the data structures as the design develops. The slot is booked as a coding round, but it is a discussion of architecture with pseudocode. The source rates it hard and tags it as open-ended with an ambiguous specification.

The practice version in this bank asks you to cover these areas:

1. Choose the sensors and say what each one can miss.
2. Turn sensor readings into a list of people with positions and speeds.
3. Decide when the robot keeps going, slows, stops or takes another route.
4. Name the data structures for the map, the people and the recent sensor history.
5. Write pseudocode for the main control loop.
6. Explain what the robot does when a sensor, a program or the network fails.

## Examples

The source shows no example. These scenes were written for this bank as practice data.

| Scene | State | Expected behavior |
|---|---|---|
| A | The robot drives at 1.5 m/s in a 3 m aisle. A person stands 12 m ahead on one side. | The robot slows early and passes only if the side gap is large enough. |
| B | The robot nears a rack corner and cannot see the cross aisle. | The robot slows before the corner because a person may step out. |
| C | A person walks straight at the robot. | The robot slows, then stops before the person arrives. |
| D | A person passes behind a pallet for 1 second. | The robot still acts as if the person is there. |
| E | The front lidar stops sending data. | The robot stops at once and reports a fault. |

## Constraints

- The slot lasts 60 minutes.
- The source gives no numbers for speed, robot size, load, sensors, response time or fleet size. State your own and show how the design depends on them.
- The source does not say whether people wear tags, or whether people and robots share aisles. Ask about both.

## Variants

The source reports no variant.

## Follow-ups

The source reports no follow-up. These practice follow-ups were written for this bank:

1. Can the robot use only cameras?
2. What changes if the floor is wet or the load is heavy?
3. How do you handle a person who is hidden behind a rack corner?
4. A person stands in the aisle and does not move. What does the robot do?
5. How do you know that a new person detector is safe to release?
6. How do 200 robots share what they see?
7. Which part would you write first, and how would you test it?

## Assumptions

All of these are choices made for this bank, because the source leaves them open.

- **Scope:** We design detection and avoidance on one robot. Task assignment, global routing and robot arms are out of scope.
- **Robot:** It is a wheeled robot, 1.2 m long and 0.8 m wide, with a top speed of 1.5 m/s. It drives forward along its path.
- **Braking:** It slows at 2.0 m/s² with a full load on a dry floor. A real team must measure this number.
- **People:** They share the aisles with robots and are not required to wear tags. They walk at up to 1.6 m/s. They may be standing, crouching, carrying boxes or partly hidden.
- **Site:** Aisles are 3 m wide, with racks on both sides and blind corners. A map of the fixed racks exists.
- **Fleet:** There are 200 robots, and each one works 20 hours a day.
- **Network:** Wi-Fi can fail at any time, so no safety decision depends on it.
- **Goal order:** Avoiding injury comes first. Finishing the trip quickly comes second.
- **Safe state:** Stopping is safe for this robot on a flat floor. That would not be true on a ramp or for a robot that must balance.
