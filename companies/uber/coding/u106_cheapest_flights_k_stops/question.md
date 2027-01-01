# u106: Cheapest flight route with at most k stops

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Jan 2026 (last asked 2026-01-28) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Jan 2026). The answer is reused from the snowflake bank (f042) and extended with what this page asks.

## Problem

An airline network has `n` cities, numbered `0` to `n - 1`. Each flight is a triple `(origin, destination, price)`, and it goes one way only.

You want to travel from the city `src` to the city `dst`. Your trip may touch down in at most `k` cities between the two ends.

Write `find_cheapest_price(n, flights, src, dst, k)`. It returns the lowest total price of such a trip, or `-1` when no trip fits the stop limit. The source shows the five inputs under these names, but it shows no function name.

## Examples

Examples 1 and 2 come from the source. They share this network with `n = 4`:

```text
flights = [[0,1,100], [1,2,100], [2,0,100], [1,3,600], [2,3,200]]
```

| # | src | dst | k | Output | Reason |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | 3 | 1 | `700` | 0, 1, 3 costs 700. The cheaper trip 0, 1, 2, 3 has two stops. |
| 2 | 0 | 3 | 2 | `400` | 0, 1, 2, 3 costs 400. |

Examples 3 to 7 are mine. They share this network with `n = 5`:

```text
flights = [(0, 1, 50), (1, 2, 60), (2, 4, 70), (0, 2, 150), (1, 4, 300), (3, 4, 10)]
```

| # | src | dst | k | Output | Reason |
| --- | --- | --- | --- | --- | --- |
| 3 | 0 | 4 | 0 | `-1` | No direct flight exists. |
| 4 | 0 | 4 | 1 | `220` | 0, 2, 4 costs 220, and 0, 1, 4 costs 350. |
| 5 | 0 | 4 | 2 | `180` | 0, 1, 2, 4 costs 180. |
| 6 | 0 | 3 | 4 | `-1` | No flight arrives at city 3. |
| 7 | 2 | 2 | 0 | `0` | The trip is already over. |

## Constraints

These limits come from the source.

- $1 \le n \le 100$
- $0 \le$ number of flights $\le n(n-1)/2$
- Each flight has exactly three entries, and both cities are from 0 to $n - 1$.
- Each price is an integer from 1 to $10^4$.
- $0 \le k < n$

The code accepts inputs above the upper limits, and it also accepts a price of 0.

## Variants

The source lists no variants. These four are mine.

1. **Return the trip:** Write `find_cheapest_route(n, flights, src, dst, k)`. It returns `(price, cities)`, where `cities` runs from `src` to `dst`. It returns `None` when no trip fits. Assumption 7 gives the tie rule.
2. **Every stop limit at once:** Write `cheapest_prices_by_stop_limit(n, flights, src, dst, max_stops)`. Entry `i` of the returned list is the answer for the limit `i`, for `i` from 0 to `max_stops`.
3. **Exact number of stops:** Write `find_cheapest_price_exact_stops(n, flights, src, dst, k)`. The trip must have exactly `k` stops, and it may visit a city more than once.
4. **Flights arrive one at a time:** Write a class `CheapestFareTracker(n, src, dst, k)`. Its method `add_flight(origin, destination, price)` records one flight and returns the current answer. Its method `current_price()` returns the current answer without a change.

## Follow-ups

The first two come from the source's notes. The others are mine.

1. Why can a method that fixes the cheapest price of each city once give a wrong answer here? Repair it, and write the result as `find_cheapest_price_repaired(n, flights, src, dst, k)`. It returns the same answers as the base function.
2. Build a small input that exposes a faulty solution whose answer uses more stops than `k` allows.
3. How little extra memory can you use?
4. What happens when `k` is much larger than `n`?
5. What changes when the flights arrive as a stream?
6. How would you use several threads?
7. What changes when flights have departure and arrival times?
8. How would you test it?

## Assumptions

1. **Meaning of a stop:** A stop is a touchdown between `src` and `dst`. A trip with `k` stops therefore uses `k + 1` flights, and a direct flight has zero stops.
2. **Same start and end:** The source does not exclude this case. When `src == dst`, the answer is 0 and the route is `[src]`. Variant 3 is different: there the trip must really use `k + 1` flights and come back.
3. **Prices:** A price is an integer of at least 0. Zero is allowed, although the source's limits start at 1. A negative price raises `ValueError`.
4. **Repeated and circular flights:** Several flights may join the same pair, and any of them may be used. A flight from a city to itself is legal, and it counts as one flight.
5. **Bad input:** A city outside `0` to `n - 1`, `n < 1`, a negative stop limit, a non-integer or a Boolean raises `ValueError`. A flight that is not a triple also raises it. A rejected flight leaves the tracker unchanged.
6. **Large stop limit:** `k` may be `n` or more, and the answer is still correct.
7. **Ties in variant 1:** Among the cheapest trips, return one with the fewest flights. If several remain, return the one whose list of cities is smallest in dictionary order.
8. **Input is read only:** No function changes the `flights` list.
