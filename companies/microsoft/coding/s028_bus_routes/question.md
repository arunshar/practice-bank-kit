# s028: Fewest buses between two stops, with the itinerary

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not reported | **Round:** onsite coding, the algorithm problem of a virtual onsite round | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Microsoft interview (Oct 2026). The source gives the task, one worked example, four edge cases and five follow-up questions. The answers to the follow-ups and the approach section were not available. The candidate said that the problem belongs to the same family as LeetCode 815.

## Problem

A city has several bus lines. You get `routes`, where `routes[i]` lists every stop that bus line `i` visits. You also get a `source` stop and a `destination` stop.

A passenger on a line can get off at any stop of that line. When two lines share a stop, the passenger can change from one to the other there. The passenger starts at `source` on foot and moves between stops only by bus.

Write `min_buses(source, destination, routes)`. It returns the smallest number of buses that the passenger must board to get from `source` to `destination`.

- When `source` equals `destination`, the answer is 0.
- When no sequence of buses reaches `destination`, the answer is -1.

## Examples

Examples 1 to 5 come from the source. Examples 6 to 8 are mine.

| # | `source` | `destination` | `routes` | Answer | Reason |
|---|---|---|---|---|---|
| 1 | 10 | 70 | `[[10, 20, 30], [25, 30, 40, 50], [50, 60, 70], [20, 80]]` | 3 | Ride route 0 from 10 to 30, route 1 from 30 to 50, and route 2 from 50 to 70. |
| 2 | 10 | 10 | the routes of example 1 | 0 | The passenger is already there. |
| 3 | 10 | 30 | `[[10, 20, 30]]` | 1 | One line serves both stops. |
| 4 | 10 | 70 | `[[10, 20, 30], [40, 50], [60, 70]]` | -1 | The lines share no stop. |
| 5 | 10 | 70 | `[[20, 30], [40, 50, 70]]` | -1 | No line serves the source. |
| 6 | 30 | 10 | `[[10, 20, 30]]` | 1 | A line runs in both directions. |
| 7 | 1 | 9 | `[[1, 2], [2, 3], [3, 9], [1, 5, 6, 7, 8, 9]]` | 1 | The direct line passes more stops, and it is still one bus. |
| 8 | 4 | 4 | `[]` | 0 | The passenger needs no bus, even though no line serves stop 4. |

The source discusses example 2 without repeating the routes, so using the routes of example 1 is my choice.

## Constraints

The source gives no size limits, so ask for them in the interview. The solution here targets about 100,000 entries over all routes together. A stop is an integer label.

## Variants

Variant 1 comes from the source as a follow-up. Variants 2 to 4 are mine.

1. **Itinerary:** `find_itinerary(source, destination, routes)` returns the rides in order. Each ride is a `Leg(route, board, alight)`. It returns an empty list when the source equals the destination, and `None` when the destination cannot be reached.
2. **Printed itinerary:** `format_itinerary(legs)` turns that result into one line of text. Example 1 gives `take route 0, 10 -> 30, transfer to route 1, 30 -> 50, transfer to route 2, 50 -> 70`.
3. **One source, every stop:** `buses_to_all_stops(source, routes)` returns a dictionary from each reachable stop to its smallest number of buses.
4. **One-way lines:** `min_buses_one_way(source, destination, routes)` treats each route as an ordered list. A bus runs only from the front of the list to the back and does not loop.

## Follow-ups

Questions 1 to 6 come from the source, in my words. Questions 7 to 10 are mine.

1. Print the whole itinerary and name each change of bus.
2. Why does your search return the minimum?
3. What happens when the destination cannot be reached?
4. What happens when the source equals the destination?
5. What changes in the code when you must return the actual rides and not only the count?
6. Define your size variable, then give the exact cost and the strict worst case.
7. Several itineraries use the same number of buses. How would you pick the one that passes the fewest stops?
8. Many passengers ask about the same network. What do you compute once, and what do you compute for each question?
9. One line closes for the day. What changes?
10. Each ride and each change now takes a known time, and the passenger wants the fastest trip. What changes?

## Assumptions

- **Direction:** A line runs both ways in the base problem, so any stop on it reaches any other stop on it. The source never mentions a direction, and variant 4 covers the one-way case.
- **Ties:** The source gives no rule for several shortest itineraries. Any itinerary with the fewest buses is correct, and the tests check validity and length.
- **Equal stops:** The answer is 0 buses and an empty itinerary when source equals destination, even when no line serves that stop.
- **Zero-length rides:** An itinerary never holds a ride that gets on and off at the same stop.
- **Same line twice:** The base problem never needs the same line twice. A one-way trip can need it, and each boarding then counts as one bus.
- **Repeated data:** A stop may appear twice in one route, and two routes may be equal. An empty route is allowed and serves nobody.
- **Labels:** A stop must be an `int`, and negative labels and zero are ordinary labels. Any other type, including `bool`, raises `ValueError`.
- **Route numbers:** Routes are numbered from 0 by their position in the list. `format_itinerary` raises `ValueError` for a negative route number, for a ride of zero length, and for two rides that do not meet at one stop.
- **Text:** The printed form of an empty itinerary is `already at the destination`. The printed form of `None` is `the destination cannot be reached`. The source's own sample does not name the first route, and I add it because the passenger needs it.
