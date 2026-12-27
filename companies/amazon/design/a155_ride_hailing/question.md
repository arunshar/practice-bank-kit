# a155: Ride-hailing service like Uber

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not tagged | **Round:** not tagged | **Reported:** month not tagged | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** single report

**Source:** a reported Amazon interview (month not tagged). Only a short listing summary was available, so this entry separates what was reported from what I added.

## Problem

Design the backend of a service that connects people who need a ride with nearby drivers.

The report gives only that prompt. It also names three areas where the interviewer pushed for detail:

1. Drivers send GPS positions very often. Explain how the service removes duplicate positions and limits how many it writes.
2. The service must find drivers near a point. Compare a Quadtree with H3 as the spatial index.
3. Driver positions are read from a cache. Explain how you would use the Redis GEO commands for this.

The listing also tags the question with location, geohash, caching and scaling.

A full answer needs the normal ride flow around those areas. I scoped it as follows:

- A rider asks for a price and requests a ride.
- The service offers the ride to a nearby driver, who accepts or declines.
- The rider follows the car on a map until pickup and through the trip.
- The trip ends and a fare is recorded.

## Examples

The source shows no examples. I wrote the three below to fix the meaning of the terms.

**Example 1 (mine), duplicate and late positions from driver `d7`:**

| Arrival | Sequence | Position | Expected result |
|---|---|---|---|
| 1 | 41 | (44.9740, -93.2277) | Stored, because it is the first position |
| 2 | 41 | (44.9740, -93.2277) | Dropped, because it is a network retry |
| 3 | 43 | (44.9752, -93.2277) | Stored, because the driver moved about 133 m |
| 4 | 42 | (44.9746, -93.2277) | Not used for the live position, because sequence 43 is newer |
| 5 | 44 | (44.9752, -93.2276) | The last-seen time is refreshed, and the index is not rewritten, because the driver moved about 8 m |

**Example 2 (mine), two riders and one driver:** Riders `r1` and `r2` request rides at the same moment, and `d7` is the closest driver to both. Exactly one request claims `d7`. The other request moves to its next candidate.

**Example 3 (mine), a silent driver:** Driver `d9` is available and loses signal. After 30 seconds without a message, searches stop returning `d9`, even if the old position is still in Redis.

## Constraints

The report gives no numbers. It implies these needs:

- **Write rate:** Position updates arrive at a high rate, so storing every one is too costly.
- **Lookup:** The search for nearby drivers must be fast.
- **Scale:** The design must keep working as the number of drivers grows.

The Assumptions section supplies the numbers that the answer uses.

## Variants

No variant was reported. These two are mine, and they are useful for practice:

- **Location only:** The interviewer drops trips and payments and spends the whole round on ingesting positions and finding drivers.
- **Delivery couriers:** One courier carries several orders, so a driver is no longer simply free or busy.

## Follow-ups

The summary records three areas of interviewer focus. I turned them into questions 1 to 3 and added questions 4 to 10.

1. How do you remove duplicates and throttle driver GPS writes?
2. Would you choose a Quadtree or H3, and why?
3. How do you use Redis GEO, and where does it stop being enough?
4. How do you make sure that one driver never gets two trips?
5. A concert ends and 20,000 people ask for a ride in one small area. What happens?
6. The Redis cluster for a city loses its data. What do riders see?
7. How would you match many riders and drivers together, in place of one at a time?
8. How would you compute surge pricing?
9. How would you run the service in several regions?
10. How would you handle a driver who sends false positions?

## Assumptions

- **Drivers:** One million drivers are online at the peak.
- **Trips:** There are 10 million trips a day, and the peak is 400 requests per second.
- **Busy time:** A driver is busy for 20 minutes per trip. This covers 5 minutes to the pickup and 15 minutes with the rider.
- **GPS interval:** A simple client sends one position every 4 seconds.
- **Movement mix:** Of the available drivers, 40% are moving and 60% are parked or in slow traffic.
- **Freshness:** A new position is visible to search within 2 seconds at p99.
- **Matching speed:** The first offer reaches a driver within 3 seconds at p99.
- **Offer rule:** Each ride is offered to one driver at a time, and an offer lasts 15 seconds.
- **Search radius:** The search starts at 2 km and widens to 4 km and then 8 km. After 2 minutes without a match, the rider sees that no driver was found.
- **Hard rule:** A driver has at most one active trip or open offer. This rule needs strong consistency.
- **Soft data:** A live position may be a few seconds old, and losing one position is acceptable.
- **Out of scope:** Shared rides, scheduled rides, driver sign-up and the card processor are outside the first version. The routing engine is an existing service that returns travel times.
- **Level:** The level is not tagged, so the answer is written for SDE II and marks what a senior answer adds.
