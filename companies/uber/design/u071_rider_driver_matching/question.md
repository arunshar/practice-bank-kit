# u071: Rider to driver matching and the core ride system

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** Senior in one report, untagged in the other | **Round:** onsite system design, 60 min | **Reported month:** Jun 2026 | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). The answer is adapted from the meta bank (m097), with parts from the amazon bank (a155).

## Problem

Design the central system of a ride service such as Uber. A rider asks for a trip, and the system finds a suitable driver close by and assigns that driver to the trip.

The system must do these jobs:

1. It takes in a constant flow of driver positions, at millions of updates per second.
2. It keeps a geographic index of those positions that is recent enough to dispatch from.
3. It finds eligible drivers near a rider with low latency.
4. It carries each match through a clear life cycle, so the rider side and the driver side always agree.
5. It never gives one driver to two riders at the same time.
6. It keeps working when the network is unstable, when a service fails, or when a region is cut off.

Your answer should cover these topics:

- the split into services: location ingestion, candidate search, matching, trip state, notifications and storage
- the data models, and the database and consistency level for active trips, driver availability and trip history
- the path of a location update from the phone to the index
- the path of a ride request from creation to assignment
- how concurrent requests for one driver are controlled
- how the load is spread over cities and regions, so that no single partition takes the world's traffic
- degraded modes, disaster recovery and monitoring

This is a marketplace problem. Correct driver availability and correct assignment matter more than drawing a map.

## Examples

The reports give no example input or output. This bank made the two small cases below to fix the expected behavior.

**Case 1: one request**

| Step | Event | Expected result |
|---|---|---|
| 1 | Drivers D1 and D2 are online near rider R1. | A search around R1 finds both. |
| 2 | R1 requests a ride, and the phone sends the request twice. | One trip exists. |
| 3 | The system reserves D1 and sends the offer. | No other rider can reserve D1 while this offer is open. |
| 4 | D1 does not answer in time. | The reservation expires, and D2 gets the offer. |
| 5 | D2 accepts, and then D1 sends a late accept. | D2 keeps the trip, and D1 is told that the offer has expired. |
| 6 | D2 completes the trip. | D2 becomes available again. |

**Case 2: two requests at the same time**

The table shows pickup times in minutes.

| | D1 | D2 |
|---|---|---|
| R1 | 2 | 3 |
| R2 | 3 | 10 |

A greedy match that serves R1 first gives R1-D1 and R2-D2, for a total of 12 minutes. The best joint match is R1-D2 and R2-D1, for a total of 6 minutes.

## Constraints

The reports give one rough number, which is the update rate. The other values are this bank's choices, so ask for the real ones in the room.

| Item | Value | Origin |
|---|---|---|
| Location updates | millions per second | reported |
| Riders (active trips) per driver at one time | at most one | reported |
| Drivers per trip at one time | at most one | chosen |
| Drivers online at peak | 8 million | chosen |
| Update interval | every 4 seconds | chosen |
| Ride requests | 60 million per day, of which 50 million become completed trips | chosen |
| Peak load | 3 times the daily average | chosen |
| Position age in the index | under 2 seconds at p99 | chosen |
| Nearby search | under 50 ms at p99 | chosen |
| Request to first driver offer | under 5 seconds at p95 | chosen |

## Variants

1. **Rider to driver matching system:** This form starts from the match. It stresses the freshness of the index, service boundaries, database choice, and scaling by city or region without one global hot partition.
2. **Core ride-sharing system:** This form comes from a Senior onsite. It has the same core, and it asks more directly for the working of the geographic index, behavior when a region is isolated, disaster recovery and monitoring.

The search service alone is a separate question in this bank, u073.

## Follow-ups

The first six come from the points that the interviewer pressed on in one report.

1. How does the geographic search stay efficient?
2. Where does the latency go, and how do you keep it low?
3. What breaks first when the load grows ten times?
4. Why did you draw the service boundaries there?
5. Which database holds each kind of data, and why?
6. What consistency does each kind of data need?

The next four come from the preparation advice and the discussion list in the reports.

7. What do you do in an area with very few drivers?
8. Which states does a trip pass through between the request, the driver's accept and the start of the ride?
9. How do locks, compare-and-swap, idempotency keys and retries compare for the assignment step?
10. What happens when a region is cut off, and how do you recover?

This bank adds three likely ones.

11. What happens when a driver accepts while the rider cancels?
12. How do you handle a stadium or an airport?
13. What happens to a driver who works near the border of two markets?

## Assumptions

Each choice below is ours, because the prompt leaves the point open.

1. **Product:** One rider party books one car on demand. Pooled and scheduled rides are out of scope.
2. **Scale:** 8 million online drivers send a position every 4 seconds, which gives 2 million updates per second. This meets the reported "millions".
3. **Who chooses:** The system picks the driver and offers the trip to one driver at a time.
4. **Offer window:** A driver has 12 seconds to answer. The system searches for at most 3 minutes and then tells the rider.
5. **Eligible driver:** The driver is available, offers the requested vehicle type, and sent a position within the last 15 seconds.
6. **Nearby:** Distance selects a shortlist, and road travel time ranks it.
7. **Consistency:** Driver reservations and trip state are strongly consistent. Positions may be a few seconds old.
8. **When the two goals conflict:** During a network partition, the side that cannot reach a database majority stops making new assignments. Trips that already started continue.
9. **Markets:** Each metro area is one market with one home region. A driver belongs to one market at a time and changes market only while available.
10. **Trip length:** An average trip takes 5 minutes for pickup and 15 minutes of driving.
11. **External services:** Road routing, pricing and payments already exist, and we call them through interfaces.
12. **Out of scope:** Onboarding, chat, ratings and food delivery are left out.
