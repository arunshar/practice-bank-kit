# j048: Cheapest flights within K stops

- **Kind:** coding
- **Topic:** shortest paths and grid search
- **Roles:** SWE
- **Level:** not tagged in the source
- **Round:** virtual onsite, coding
- **Reported month:** not tagged on the question, counted in the Q1 2026 trend report
- **Mentions:** 1 (a single report)
- **Source:** a reported Stripe interview

**What the source shows:** Only the title, a count of 1 and three topic keywords were available. The statement below follows the well-known standard form of this problem. The signatures, examples, limits, variants and follow-ups are mine.

## Problem

An airline network has `n` airports, numbered `0` to `n - 1`. Each entry of `flights` is a triple `(origin, destination, price)` and describes one flight in one direction.

You are given a start airport `src`, a goal airport `dst` and a stop limit `k`. A stop is an airport where you change planes, so the start and the goal are not stops. A route with `k` stops therefore uses `k + 1` flights.

Write `find_cheapest_price(n, flights, src, dst, k)`. It returns the lowest total price of a route from `src` to `dst` with at most `k` stops, or `-1` when no such route exists.

## Examples

All of these examples are mine, because the source shows none.

Example 1:

```text
n = 4, src = 0, dst = 3
flights = [(0, 1, 100), (1, 2, 100), (2, 3, 100), (0, 3, 500), (1, 3, 300)]
k = 0  ->  500    (0, 3)
k = 1  ->  400    (0, 1, 3)
k = 2  ->  300    (0, 1, 2, 3)
```

Example 2:

```text
n = 4, src = 0, dst = 3
flights = [(0, 1, 5), (0, 2, 1), (2, 1, 1), (1, 3, 1)]
k = 0  ->  -1
k = 1  ->  6      (0, 1, 3)
k = 2  ->  3      (0, 2, 1, 3)
```

Example 3:

```text
n = 3, src = 0, dst = 2
flights = [(0, 1, 10), (2, 1, 10)]
k = 5  ->  -1     (flights run in one direction only)
```

## Constraints

The source shows no limits. Practice with these:

- `1 <= n <= 1,000`, and there are up to 10,000 flights.
- `0 <= k`, and `k` may be far larger than `n`.
- Prices are integers of at least 0.
- Two airports may have several flights between them at different prices.

## Variants

These variants are mine. The source shows none.

1. **Return the route:** `cheapest_route(n, flights, src, dst, k)` returns the price and the list of airports. Example 1 with `k = 1` gives `(400, [0, 1, 3])`. No route gives `(-1, [])`.
2. **Price for every limit:** `prices_by_stop_limit(n, flights, src, dst, max_stops)` returns a list whose entry `k` is the answer for the limit `k`. Example 1 with `max_stops = 3` gives `[500, 400, 300, 300]`.
3. **Exact number of stops:** `price_with_exact_stops(n, flights, src, dst, stops)` requires exactly `stops` stops, and a route may visit an airport again. Example 1 with 3 stops gives `-1`.
4. **Airport codes:** `cheapest_price_by_code(flights, src, dst, k)` takes text codes such as `"SFO"`, and it gets no airport count.

## Follow-ups

These follow-ups are mine. The source shows none.

1. Dijkstra's algorithm finds cheapest paths. Can you use it unchanged here?
2. What happens when `k` is one billion?
3. Many users ask about the same start airport with different goals and limits. What do you store?
4. A coupon makes the price of one flight negative. Does your code still work?
5. Flights now have departure and arrival times, and each layover needs at least 45 minutes. What changes?
6. How would you test this code?

## Assumptions

- **Stop count:** `k` counts airports between the start and the goal. The limit is inclusive.
- **Same start and goal:** The price is 0 and the route is `[src]`, because no flight is needed. Variant 3 is different, since it must take exactly `stops + 1` flights and come back.
- **Direction:** A flight from `a` to `b` says nothing about a flight from `b` to `a`.
- **Repeated flights:** Several flights may join the same two airports. Each one is a separate choice.
- **Flight to the same airport:** A flight whose origin equals its destination is legal data. It counts as a flight.
- **Zero price:** A price of 0 is legal. A price below 0 raises `ValueError`.
- **Ties:** `cheapest_route` returns the cheapest route with the fewest flights. If several remain, it returns the lexicographically smallest list of airports.
- **Bad input:** An airport outside `0` to `n - 1`, `n < 1`, a negative limit, a flight that is not a triple, or any non-integer number raises `ValueError`. Booleans count as non-integers.
- **Airport codes:** A code is any non-empty string, compared exactly, so `"sfo"` and `"SFO"` differ. A start or goal that no flight mentions is valid and has no flights.
