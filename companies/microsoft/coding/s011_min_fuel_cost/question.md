# s011: Minimum fuel cost to drive across a road network

**Metadata:** kind coding | topic shortest paths and grid search | role software engineer (full-time) | level not stated | round 90-minute online assessment, second and harder of two questions | reported Jul 2026 and Aug 2026 | mentions 2 | difficulty hard | frequency low

**Source:** reported Microsoft interviews (Jul 2026 and Aug 2026). The full task, the signature and one example were available. The numeric limits were not. The Jul 2026 report calls the round an onsite, but its format is the same 90-minute, two-question session. In that report the submitted code ran out of time.

## Problem

A country has `g_nodes` cities, and their labels run from 1 to `g_nodes`. Two-way roads join some of the cities. Road `i` joins `g_from[i]` and `g_to[i]`, and driving it in either direction uses `g_weight[i]` units of fuel.

Every city sells fuel. One unit costs `arr[i]` in city `i`. The first price in the list belongs to city 1.

You start in city `A` with an empty tank, and you want to reach city `B`. The tank has no size limit. You may buy any amount of fuel in any city that you visit.

Return the least money that you must spend on fuel. Return -1 when no route leads from `A` to `B`.

The signature in the source is `getMinCost(g_nodes, g_from, g_to, g_weight, arr, A, B)`. In this bank, write `get_min_cost(g_nodes, g_from, g_to, g_weight, arr, a, b)`.

## Examples

**Example 1 (from the source):**

```
g_nodes  = 5
g_from   = [4, 5, 5, 1, 3, 4, 4]
g_to     = [1, 3, 4, 5, 1, 2, 3]
g_weight = [1, 1, 8, 1, 3, 9, 5]
arr      = [9, 11, 3, 2, 10]
A = 3, B = 2
answer   = 27
```

The best route is 3, 5, 1, 4, 2. You buy 3 units in city 3 for 9, and you buy 9 units in city 4 for 18.

The other examples are mine.

**Example 2:**

```
g_nodes = 4, g_from = [1, 1, 3, 2], g_to = [2, 3, 2, 4], g_weight = [1, 1, 1, 10]
arr = [5, 5, 1, 5], A = 1, B = 4
answer = 16
```

The best route is 1, 3, 2, 4. You buy 1 unit in city 1 for 5, and you buy 11 units in city 3 for 11.

**Example 3:**

```
g_nodes = 3, g_from = [1, 1], g_to = [2, 3], g_weight = [1, 10]
arr = [5, 1, 9], A = 1, B = 3
answer = 16
```

The best route is 1, 2, 1, 3, so it visits city 1 twice.

**Example 4:** Two cities have no road between them. With `A = 1` and `B = 2` the answer is -1.

## Constraints

- The source gives `1 <= A, B <= g_nodes`.
- The source gives no limits on the number of cities, the number of roads, the weights or the prices. Ask for them.
- One write-up says that the answer can exceed 32 bits, so it returns a 64-bit integer. The Jul 2026 report itself shows a plain `int` return type.
- Hidden tests reject slow solutions.

## Variants

1. **Text input (from the source):** The input is text with `n m`, then `m` lines `u v w`, then the `n` prices, then `A B`. Write `solve_text(text)`.
2. **Show the trip (from the source's practice advice):** Return the route as well as the cost. In this bank, `get_trip_plan(...)` returns a `TripPlan` with the cost, the route and the purchases, or `None` when no route exists.
3. **Low memory (mine):** `get_min_cost_lean(...)` has the same contract as `get_min_cost`, but its extra memory must stay small when there are many different prices.
4. **Limited tank (mine):** The tank holds at most `capacity` units. Write `get_min_cost_limited_tank(..., capacity)`.

## Follow-ups

The first two come from the source's practice advice. The interview reports list no follow-ups, and the others are mine.

1. Why is it not enough to keep one best cost for each city?
2. Where does the running time come from?
3. Your first version is correct but runs out of time. What do you check?
4. What changes if the roads are one-way?
5. What changes if the car starts with some fuel in the tank?
6. How would you answer many questions with different `A` and `B` on the same map?
7. Can the answer overflow a 64-bit integer?

## Assumptions

1. **Tank at the start:** The tank is empty in city `A`. One of the two write-ups says so, and the example agrees.
2. **Same city:** The answer is 0 when `A == B`.
3. **Values:** Weights and prices are whole numbers of 0 or more. A negative value raises `ValueError`. A road of weight 0 and a price of 0 are legal.
4. **Labels:** A road end, `A` or `B` outside 1 to `g_nodes` raises `ValueError`. So does a price list or road list of the wrong length.
5. **Roads:** Parallel roads and roads from a city to itself are legal.
6. **Repeat visits:** A route may use a city or a road more than once.
7. **Equal prices and equal costs:** Only the cost is fixed. Any route and any purchases with the least cost are valid in the trip variant.
8. **Trip format:** The purchases follow the driving order and leave out amounts of 0. No fuel is left over at `B`. The purchases are empty when nothing needs to be bought.
9. **Text input:** Numbers use only the ten ASCII digits, and any whitespace separates them. A missing, extra or malformed number raises `ValueError`.
10. **Limited tank:** The capacity is a whole number of 0 or more. A road whose weight equals the capacity can be driven, and a car may arrive with an empty tank.
