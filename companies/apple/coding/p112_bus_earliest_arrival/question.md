# p112: Earliest arrival time from bus timetables

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Apr 2026 | **Mentions:** 1 | **Difficulty:** hard | **Frequency:** single report

**Source:** a reported Apple interview (Apr 2026). The source names the inputs and the output in a few words. It gives no function, no data format, no example and no limits. The format below is mine. One part of the code started from a train timetable task in the google bank (g006).

## Problem

You receive the timetables of several bus routes. Each route has these parts:

- an ordered list of stops
- the travel time between each pair of neighboring stops
- the times at which buses leave, and how long a bus waits at a stop

A query is a triple `(start_location, end_location, departure_time)`. The rider stands at the start from the departure time on. The rider may change buses wherever two routes share a stop, and may wait at a stop for as long as needed.

Return the earliest time at which the rider can be at the end location. The source also expects you to talk about your test cases and the running time.

**The format in this bank:** A route is a `BusRoute` with four fields.

| Field | Meaning |
|---|---|
| `stops` | The names of the stops in driving order. |
| `travel` | `travel[i]` is the time from `stops[i]` to `stops[i + 1]`. |
| `departures` | The times at which a bus leaves `stops[0]`, in any order. Every bus drives the whole route. |
| `waits` | `waits[i]` is how long a bus stands at `stops[i + 1]`. The first and the last stop have no entry. An empty list means no standing time anywhere. |

All buses of one route have the same travel times and waits. Write `earliest_arrival(routes, start_location, end_location, departure_time)`. It returns `None` when no trip exists.

## Examples

The source shows no example. All of these are mine. They share three routes:

```text
route 0: stops A, B, C, D   travel 10, 15, 10   waits 2, 3   departures 0, 30, 60
route 1: stops B, E, D      travel 5, 8         no waits     departures 11, 20, 45
route 2: stops A, E         travel 25                        departures 5
```

| # | Start | End | Departure time | Answer | Reason |
|---|---|---|---|---|---|
| 1 | A | D | 0 | 24 | Route 0 reaches B at 10. Route 1 leaves B at 11 and reaches D at 24. |
| 2 | A | D | 1 | 58 | The bus at 0 is gone. The best trip ends with the route 1 bus that leaves B at 45. |
| 3 | A | D | 46 | 100 | Only the last bus of route 0 is left, and route 1 has finished. |
| 4 | A | D | 61 | `None` | No bus leaves A any more. |
| 5 | B | D | 11 | 24 | A bus that leaves at exactly the departure time can be used. |
| 6 | B | D | 12 | 33 | The route 0 bus leaves B at 12 and reaches D at 40. Route 1 leaves at 20 and is faster. |
| 7 | D | A | 0 | `None` | Buses drive in one direction only. |
| 8 | C | C | 5 | 5 | The rider is already there. |

## Constraints

The source states no limits. I use these for practice:

- up to 100 routes, 50 stops per route and 200 departures per route
- times are integers of at least 0, and a travel time or a wait may be 0

## Variants

The source's preparation notes name the topics of variants 1 to 4: repeated queries, transfer limits, overnight schedules and real-time delays. The exact rules are mine.

1. **Repeated queries:** Write a class `TripPlanner(routes)` with two methods. `earliest_arrival(start, end, time)` returns the time. `earliest_trip(start, end, time)` returns the rides of one best trip, as tuples `(route, board_stop, board_time, exit_stop, exit_time)`. For example 1 it returns `[(0, "A", 0, "B", 10), (1, "B", 11, "D", 24)]`.
2. **Limited changes:** Write `earliest_arrival_limited(routes, start, end, time, max_changes)`. The rider may change buses at most `max_changes` times. For example 1, the answer is 40 with no change and 24 with one change.
3. **Overnight schedule:** The same timetable repeats every day. Write `earliest_arrival_daily(routes, start, end, time, day_length=1440)`. A bus that left before midnight is still on the road after midnight. Take a route X, Y, Z with travel times 20 and 20 and departures 300 and 1430. From Y at time 5 the answer for Z is 30, because the bus of the day before passes Y at 10.
4. **Delays and uneven speeds:** Now each part of each bus trip has its own two times, so a later bus can overtake an earlier one. Write `earliest_arrival_by_legs(legs, start, end, time)`, where a leg is `(from_stop, to_stop, departure, arrival)`. For the legs `("A","B",0,10)`, `("B","D",9,15)`, `("B","D",12,40)` and `("B","D",20,30)`, the answer from A to D at time 0 is 30.

## Follow-ups

The first four come from the source's notes. The others are mine.

1. How does your answer change for many queries on one timetable?
2. What changes when the rider may change buses only a few times?
3. How do you handle buses that run past midnight?
4. What do you do when live delays arrive?
5. Which test cases would you write first?
6. What if the rider needs a few minutes to change from one bus to another?
7. What if the rider may also walk between nearby stops?
8. How would you find the trip that leaves as late as possible and still arrives by a given time?

## Assumptions

- **Exact minute:** The rider can board a bus that leaves at the moment of arrival or at the departure time. Changing buses takes no time.
- **Waits:** "Waiting times" in the source could mean the standing time of a bus or the time a rider waits for the next bus. I model the first one with `waits`. The second one follows from the departures.
- **Riding through:** A rider may stay on a bus through any number of stops.
- **Same start and end:** The answer is the departure time, even if no route uses that stop.
- **Unknown stop:** A start or end that no route names gives `None`, unless the two are equal.
- **Circular routes:** A route may visit a stop more than once. A route without departures is allowed and never runs.
- **Bad input:** A route with fewer than two stops, a wrong number of travel times or waits, or a time that is negative, a Boolean or not an integer raises `ValueError`. So does a leg that arrives before it departs. `max_changes` must be an integer of at least 0, and `day_length` must be an integer of at least 1. This check also runs when the start equals the end, except that `TripPlanner` checks the routes in its constructor.
- **Overnight rule:** Every departure must lie before `day_length`, and otherwise the function raises `ValueError`. The day pattern also holds for the days before day 0. The answer counts from the same midnight as the departure time, so it can be larger than `day_length`.
- **Ties:** `earliest_trip` may return any trip with the earliest arrival.
