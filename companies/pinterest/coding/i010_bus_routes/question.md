# i010: Fewest buses between two stops (Bus Routes, LC 815)

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE and MLE intern | level untagged | round phone screen, onsite coding and an MLE intern technical interview | reported Sep to Nov 2026 | mentions 3 | difficulty hard

**Source:** reported Pinterest interviews (Sep and Nov 2026). The reports only say that the question was the same as, or similar to, the public problem LeetCode 815. The statement below is therefore the standard form that the source gives for practice. The changes made in the real interviews were not recorded.

## Problem

A city runs several buses. The list `routes[i]` holds the stops of bus `i`, and that bus drives through its list in a loop forever.

You stand at the stop `source` and want to get to the stop `target`. You can only move by bus. You may get on or off a bus at any stop on its route. You may change to another bus at any stop that both buses serve. A ride on one bus counts as one bus, no matter how many stops it passes.

Write `numBusesToDestination(routes, source, target)`. It returns the smallest number of buses that you must board. It returns 0 when `source` equals `target`, and -1 when no sequence of buses gets you there.

## Examples

This is the only example in the source.

| routes | source | target | answer | reason |
|---|---|---|---|---|
| `[[1,2,7],[3,6,7]]` | 1 | 6 | 2 | Ride bus 0 to stop 7, then ride bus 1 to stop 6. |

I added these examples.

| routes | source | target | answer | reason |
|---|---|---|---|---|
| `[[1,5,7]]` | 7 | 1 | 1 | The bus loops, so it returns to stop 1. |
| `[[1,2],[3,4]]` | 1 | 4 | -1 | The two buses never meet. |
| `[[1,2]]` | 9 | 2 | -1 | No bus serves stop 9. |
| `[[1,2]]` | 9 | 9 | 0 | You are already there. |

## Constraints

- The source suggests a practice target of 20 minutes for the base problem.
- There are 1 to 500 routes.
- One route has 1 to $10^5$ stops, and all routes together have at most $10^5$ stops.
- Stop ids are non-negative integers. The source gives no upper limit for them.

## Variants

**MLE intern version (from the source):** One technical interview for an MLE intern used an original hard problem that was close to this one. It came after about ten minutes on past experience and three short questions on ML fundamentals. The source does not say what was different, so there is no separate statement to solve.

## Follow-ups

The onsite candidate said that the coding questions had follow-ups and that they were fairly basic. The follow-ups themselves were not recorded. All of the following are my own practice extensions.

1. **Show the trip:** Return the rides themselves as `(bus, board_stop, exit_stop)` triples. Write `bus_itinerary(routes, source, target)`.
2. **Every destination:** Return the fewest buses from one source to every stop that can be reached. Write `buses_to_all_stops(routes, source)`. How would you serve many queries?
3. **One-way buses:** Each bus drives its list once from first to last and then stops running, so you can only ride forward. Write `num_one_way_buses(routes, source, target)`.
4. **Fares:** Boarding bus `i` costs `fares[i]`. Return the lowest total fare. Write `cheapest_fare(routes, fares, source, target)`.
5. **Scale and change:** The network covers a whole country, and routes change during the day. What would you do differently?

## Assumptions

1. **Interview changes:** The real changes are unknown, so the code solves the standard form. Ask the interviewer what differs before you start.
2. **Equal stops:** The answer is 0 when `source` equals `target`, even when no bus serves that stop. The routes are not examined in that case.
3. **Unserved stops:** The answer is -1 when the two stops differ and no bus serves one of them.
4. **Changing buses:** Two buses connect only when they share the same stop id. Walking between stops is not allowed.
5. **Counting:** Every boarding counts as one bus. A target on the first bus therefore costs 1.
6. **Repeated stops:** A stop may appear twice in one route. In the looping problem this changes nothing. In the one-way variant every appearance is a real visit.
7. **Empty input:** The functions accept an empty list of routes and a route with no stops, although the constraints exclude both.
8. **Stop ids:** A valid id is any integer of at least 0. A negative id, a boolean or any other type raises `ValueError`. The limits on the number of routes and stops are not enforced.
9. **Fares:** A fare is an integer of at least 0. A negative fare, or a fare list of the wrong length, raises `ValueError`.
10. **Ties:** When several trips use the fewest buses, `bus_itinerary` may return any one of them.
11. **Unreachable results:** `bus_itinerary` returns `None` when no trip exists and `[]` when the stops are equal. `num_one_way_buses` and `cheapest_fare` return -1 and 0 in those cases.
