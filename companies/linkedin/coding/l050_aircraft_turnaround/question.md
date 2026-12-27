# l050: AI Coding: aircraft turnaround with runways and gates

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** Senior, application track. **Round:** onsite AI Coding, three parts. **Reported month:** Aug 2026. **Mentions:** 1 report, which the trends report also lists.

**Source:** a reported LinkedIn interview (Aug 2026). Only a short recollection was available. It gives the input and output in general terms, the rule that picks a resource, the delay rule, and the times that parts 1 and 2 count. It gives no signatures, no examples and no constraints. The candidate did not finish part 3 and reported no rules for it. The row formats, the order of service and every number below are choices made for this bank.

**Round notes from the source:** The candidate spent a long time on understanding the text and warned against asking the assistant for the full answer at once. A reply from someone who claims to work at the company advises the opposite balance: use the assistant as much as possible, check its output quickly, and show that you understand it. That reply says that most tasks in this round have four or five parts, about twice the work of a normal coding round.

## Problem

An airport must assign its shared resources to a set of aircraft. All times are whole minutes, and every resource is free from time 0.

The same choice rule holds everywhere. A request takes the resource of the needed type that becomes free earliest. If several become free at the same earliest time, it takes the one with the smallest id. If that resource is still busy when the aircraft is ready, the aircraft waits, and all its later times shift.

**Part 1, runways only:** Each aircraft is a row `(aircraft_id, arrival, landing_time, departure_time)`. The last two values are durations. The aircraft holds one runway without a break for `landing_time + departure_time` minutes. Aircraft are served by arrival time, and equal arrivals are served by the smaller aircraft id. Write `assign_runways(aircraft, runway_ids)`. It returns one row `(aircraft_id, runway_id, start, end)` per aircraft, in input order.

**Part 2, runways and gates:** Each aircraft is a row `(aircraft_id, arrival, landing_time, departure_time, taxi_time, turnaround_time)`. A visit has these steps.

1. The aircraft asks for a runway at `arrival` and holds it for `landing_time`.
2. It taxis for `taxi_time` and then asks for a gate.
3. It holds the gate for `turnaround_time`.
4. It taxis for `taxi_time` and then asks for a runway again. This may be a different runway.
5. It holds that runway for `departure_time` and leaves.

The airport serves requests in the order of the time at which they are made. When several aircraft have a request at the same time, the smaller aircraft id is served first. Landings and departures share the runways and have equal priority.

Write `schedule_turnarounds(aircraft, runway_ids, gate_ids)`. It returns one row per aircraft, in input order: `(aircraft_id, landing_runway, landing_start, gate_id, gate_start, departure_runway, departure_start, departure_end)`.

**Part 3:** The report gives no rules. The variants below are our practice versions.

## Examples

The source shows no examples. Every example here is ours.

**Example 1, part 1:** The runways are `[1, 2]`.

| aircraft_id | arrival | landing_time | departure_time | result |
|---|---|---|---|---|
| 1 | 0 | 3 | 2 | `(1, 1, 0, 5)` |
| 2 | 1 | 2 | 2 | `(2, 2, 1, 5)` |
| 3 | 2 | 4 | 1 | `(3, 1, 5, 10)` |
| 4 | 5 | 1 | 1 | `(4, 2, 5, 7)` |

Aircraft 3 is ready at 2, but both runways are busy until 5. The tie goes to runway 1.

**Example 2, part 1:** The runways are `[1, 2]`, and the aircraft are `(1, 0, 4, 2)`, `(2, 1, 1, 1)` and `(3, 10, 1, 1)`. The answer is `[(1, 1, 0, 6), (2, 2, 1, 3), (3, 2, 10, 12)]`. Both runways are free at time 10, and aircraft 3 takes runway 2 because it became free at 3, before runway 1 did.

**Example 3, part 2:** There is one runway with id 1 and one gate with id 1. The aircraft are `(1, 0, 2, 2, 1, 5)` and `(2, 1, 2, 2, 1, 4)`.

| time | what happens |
|---|---|
| 0 to 2 | Aircraft 1 lands. |
| 2 to 4 | Aircraft 2 lands, one minute late. |
| 3 to 8 | Aircraft 1 is at the gate. |
| 8 to 12 | Aircraft 2 is at the gate. It was ready at 5. |
| 9 to 11 | Aircraft 1 departs. |
| 13 to 15 | Aircraft 2 departs. |

The answer is `[(1, 1, 0, 1, 3, 1, 9, 11), (2, 1, 2, 1, 8, 1, 13, 15)]`.

## Constraints

The source states none. We choose these.

- There are up to 20,000 aircraft, and there may be hundreds of runways and gates.
- Every id, time and duration is an integer of at least 0.
- Aircraft ids are distinct. Runway ids are distinct, and so are gate ids. A runway and a gate may share an id.
- There is at least one resource of each type.

## Variants

The source has three parts, and its third part is unknown. These two variants are ours, and both are in the tests.

1. **Whole visits booked one at a time:** The report does not say whether requests are served in time order. In this reading, the aircraft with the smallest `(arrival, aircraft_id)` books its landing, its gate and its departure. Only then does the next aircraft book anything. A booking never goes into an idle gap before a resource's latest booking. Write `schedule_trip_by_trip(aircraft, runway_ids, gate_ids)` with the formats of part 2. **Example 4:** The input of example 3 gives `[(1, 1, 0, 1, 3, 1, 9, 11), (2, 1, 11, 1, 14, 1, 19, 21)]`.
2. **Gate sizes:** Each gate is `(gate_id, size)`, and each aircraft row has its size as a seventh value. An aircraft may use a gate whose size is at least its own. The choice rule applies to the gates that fit. Write `schedule_with_gate_sizes(aircraft, runway_ids, gates)`, with requests in time order as in part 2. **Example 5:** The runways are `[1, 2]` and the gates are `[(1, 2), (2, 1)]`. The aircraft are `(1, 0, 1, 1, 1, 10, 1)`, `(2, 1, 1, 1, 1, 4, 2)` and `(3, 2, 1, 1, 1, 3, 1)`. The answer is `[(1, 1, 0, 1, 2, 1, 13, 14), (2, 2, 1, 1, 12, 2, 17, 18), (3, 1, 2, 2, 4, 2, 8, 9)]`.

## Follow-ups

The only reported follow-up is part 3, which has no known rules. These are ours.

1. Does this rule give the smallest total delay or the earliest finish of the last aircraft?
2. How many runways does part 1 need so that no aircraft waits?
3. An aircraft now keeps its gate until its departure runway is ready. What changes?
4. An aircraft now also stays on the runway after landing until a gate is free. What can go wrong?
5. New arrivals and delays come in while the plan is running. How do you update the plan?
6. Two consecutive runway uses need a safety gap. How do you add it?
7. How do you check code that the assistant wrote for this problem?

## Assumptions

- **Part 1 time:** The report says only that the time counts landing time and departure time. We read both as durations and hold one runway for their sum. The report does not rule out a runway that is used twice at two scheduled clock times. Ask about this first.
- **Order of service:** Part 1 goes by `(arrival, aircraft_id)`. Part 2 goes by `(request time, aircraft_id)`. The report does not give a tie rule between aircraft.
- **Earliest free means the free time itself:** When several resources are already free, the one that has been free longest wins. The smallest id decides only when the free times are equal.
- **Never used:** An unused resource has free time 0, so unused resources tie with each other.
- **Touching:** A use covers `[start, end)`. The next use may start exactly at `end`.
- **Zero length:** A duration of 0 is allowed. The aircraft still waits for the resource, and the resource's free time becomes the start of that use.
- **Taxi:** The taxi time is the same in both directions. Taxiways have no limit, and an aircraft that waits for a gate or a runway blocks nothing.
- **Gate:** The gate is held for exactly the turnaround time.
- **No aircraft:** The answer is an empty list, but the resource lists must still be valid.
- **Output:** Rows follow the input order of the aircraft. The order of the resource lists does not matter.
- **Invalid values:** A negative, non-integer or boolean value raises `ValueError`. So does a row of the wrong length, a repeated id, an empty resource list, or an aircraft that fits no gate.
