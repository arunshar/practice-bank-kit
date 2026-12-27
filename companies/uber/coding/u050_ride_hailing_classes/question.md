# u050: Ride-hailing low-level design with runnable code

- **Kind:** coding, asked as an onsite low-level design round
- **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor)
- **Difficulty:** not given
- **Roles:** Software Engineer
- **Level:** SDE II
- **Round:** onsite low-level design
- **Reported month:** Jul 2026
- **Mentions:** 1 between May and Oct 2026
- **Source:** a reported Uber interview (Jul 2026)

**What the source holds:** Only a short summary was available. It names the task, asks for code that runs, asks for design patterns and concurrency handling, and gives one follow-up about failed messages. It lists no operations, signatures, limits or examples. I chose the operations, the interface and every example below.

## Problem

Design the classes of a ride-hailing service such as Uber, and write complete code that runs. The interviewer looks for fitting design patterns and for correct behavior when many threads call the service at once.

The main rule is that one driver never serves two riders at the same time.

A trip works like this:

1. A rider asks for a ride from a pickup to a dropoff. The price is fixed at that moment.
2. The service offers the trip to one available driver near the pickup.
3. The driver accepts or declines. After a refusal, the service offers the trip to another driver.
4. The driver starts the trip at the pickup and completes it at the dropoff.
5. The rider may cancel until the trip starts.

`RideService(fares, matching, events, search_radius_m, candidate_limit, offer_seconds, clock)` supports these calls:

| Call | Result |
|---|---|
| `add_rider(rider_id)`, `add_driver(driver_id, rating)` | Registers a person. A new driver is offline. |
| `go_online(driver_id, location)`, `go_offline(driver_id)` | Starts or ends a driver's availability. |
| `update_location(driver_id, location)` | Records a new position. |
| `request_ride(rider_id, pickup, dropoff)` | Returns a `Trip` that is `OFFERED` or `NO_DRIVER`. |
| `accept(trip_id, driver_id)`, `decline(trip_id, driver_id)` | Answers an offer and returns the `Trip`. |
| `start(trip_id, driver_id)`, `complete(trip_id, driver_id)` | Moves the trip forward and returns the `Trip`. |
| `cancel(trip_id, rider_id)` | Cancels the trip and returns the `Trip`. |
| `trip(trip_id)`, `driver_status(driver_id)` | Returns the current state. |

A trip is `REQUESTED`, `OFFERED`, `ACCEPTED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED` or `NO_DRIVER`. A driver is `OFFLINE`, `AVAILABLE`, `RESERVED` (has an offer) or `ON_TRIP` (has accepted).

`DriverMap` holds the positions of the available drivers. It offers `put(driver_id, location)`, `remove(driver_id)` and `nearest(point, limit, radius_m, skip)`, which returns up to `limit` driver ids by distance.

The way to pick a driver and the way to price a trip must be easy to replace. `MatchingPolicy.order(pickup, candidates)` returns the candidates in the order to try them. `FarePolicy.fare(meters)` returns whole cents. `DistanceFare(base_cents, cents_per_km, minimum_cents)` is the basic price.

## Examples

All examples are mine, because the source has none. Positions are in meters, and the fare is 200 cents plus 100 cents per kilometer.

**Example 1, a full trip:** D1 is at (300, 0) and D2 is at (100, 0).

| Step | Call | Result |
|---|---|---|
| 1 | R1 requests (0, 0) to (3000, 0) | T1 is offered to D2 for 500 cents. D2 is RESERVED. |
| 2 | D2 accepts T1 | T1 is ACCEPTED. D2 is ON_TRIP. |
| 3 | R2 requests (0, 0) to (0, 1000) | T2 is offered to D1, because D2 is busy. |
| 4 | D2 starts and completes T1 | T1 is COMPLETED. D2 is AVAILABLE at (3000, 0). |

**Example 2, refusals:** D1 is at (100, 0) and D2 is at (200, 0). R1 requests a ride from (0, 0), and T1 is offered to D1. D1 declines, and T1 is offered to D2. D2 declines, and T1 ends as NO_DRIVER. Both drivers are AVAILABLE, and R1 can request again.

**Example 3, failed messages (for follow-up 1):** The queue allows 2 attempts and waits 10 seconds after the first failure. It holds E1 and E2 for T1, and E3 for T2. The broker rejects every T1 message.

| Time | What happens |
|---|---|
| 0 | E1 fails and E3 is delivered. E2 waits behind E1. |
| 9 | Nothing is due. |
| 10 | E1 fails again and becomes a dead letter. |
| 1000 | The broker works again. An operator replays E1, and then E1 and E2 are delivered in that order. |

## Constraints

The source gives no limits. This file uses these:

- One process holds up to 100,000 drivers and 100,000 riders in memory.
- Any number of threads may call any method at the same time.
- Coordinates are whole meters and may be negative.

## Variants

The source gives no variants. I added these as likely ones, and the code covers them:

1. **Another matching rule:** `BestRatedDriver` picks the highest rating among the nearest `candidate_limit` drivers.
2. **Surge pricing:** `SurgeFare(inner, percent)` multiplies the price of another policy.
3. **Offers that time out:** `expire_offers()` treats an unanswered offer as a refusal and returns how many offers it ended.

## Follow-ups

**From the source:**

1. What do you do when publishing a message to Kafka fails? The report mentions a dead letter queue and delayed retries as suggested answers. The code uses `TripEventQueue(max_attempts, retry_seconds)` with `add`, `deliver_due(publish, now)`, `pending`, `dead_letters` and `replay(event_id)`.

The report says that other questions also mixed high-level and low-level design, but it does not list them.

**Added by me as likely next questions:**

2. How does the rule of one rider per driver hold when the service runs on many servers?
3. Can the locks deadlock?
4. How do you support several vehicle types?
5. What changes when a driver cancels after accepting?
6. How do you stop a client retry from creating a second trip?
7. How would you test the concurrency?

## Assumptions

1. **Scope:** Payments, ratings after a trip, chat, maps and shared rides are out of scope.
2. **Distance:** Distance is $|dx| + |dy|$ in whole meters, as on a street grid. It ranks drivers and prices trips.
3. **Ties:** Equal distances go to the smaller driver id in string order. Equal ratings go to the shorter distance and then to the smaller id.
4. **Radius:** A driver at exactly `search_radius_m` is included.
5. **One offer at a time:** A trip is offered to one driver at a time, and never twice to the same driver.
6. **One trip per rider:** A rider with an active trip cannot request another one.
7. **No driver:** The trip ends as `NO_DRIVER`. It does not wait for a driver to appear.
8. **Offer time:** An offer ends when it is exactly `offer_seconds` old. `accept` fails from then on, and `expire_offers` passes the trip on.
9. **After a trip:** A driver becomes available at the dropoff after a completed trip. After a cancelled or refused trip, the driver is available at the last known position.
10. **Leaving:** A driver can go offline only while `AVAILABLE`. An offline driver cannot send positions.
11. **Price:** Prices round up to a whole cent. A trip of zero meters is allowed and costs the base or minimum price. A cancelled trip is not charged.
12. **Errors:** Unknown ids and malformed input raise `ValueError`. `RideError` is a kind of `ValueError` for calls that the current state does not allow. A rejected call changes nothing.
13. **Failing policy:** A policy may reorder or drop candidates, and any other driver that it returns is ignored. If it raises an error, the trip ends as `NO_DRIVER`, the rider is free again, and the error reaches the caller.
14. **Ids:** Trips are T1, T2 and so on, and events are E1, E2 and so on. A rejected request uses no trip id.
15. **Retries:** Failure number $n$ of an event delays it by `retry_seconds` times $2^{n-1}$. The delay stops growing after 60 doublings. An event is due at exactly its due time.
16. **Event order:** Events of one trip are delivered in order. A dead letter holds back the later events of its trip until someone replays it. Other trips continue.
17. **Memory only:** The code keeps everything in memory. The solution explains what a durable version needs.
