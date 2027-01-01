# l012: Nearest fire station distance on a city grid with lakes

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** Senior Staff in one report and Senior in the other | **Round:** onsite coding, in an AI-assisted version and a conventional version | **Reported month:** Nov 2026 (last asked 11 Nov 2026) | **Mentions:** 2 related discussions, rated low in frequency | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Nov 2026). The source lists related reports from October and November 2026. It gives the rules in words, without a function signature, an example or the amounts in the price table.

## Problem

The task has several parts, and you get the next part only after you finish the one before it.

A city is drawn as a rectangular grid of integers. Each cell is one of three things:

- `0` is a fire station, and a city has several.
- `-1` is a home.
- `-2` is a lake.

**Part 1, the nearest station:** A fire truck moves one cell at a time, up, down, left or right. It cannot enter a lake, so it has to drive around the water. For every home, find the number of steps on the shortest route from any fire station.

Write `nearest_station_distances(city)`. It returns a new grid of the same shape. Each home cell holds its distance, and each station and lake cell keeps its code. A home that no truck can reach stays `-1`.

**Part 2, the cost of a response:** Every truck that is sent out costs the government money, and the price depends on the distance. There is one base price, and each distance has its own percentage of it:

- Distances 0 and 1 get a percentage discount off the base.
- Distance 2 pays exactly the base.
- Distances from 3 up pay a percentage surcharge, and the percentage grows with the distance.
- The total has an upper limit, called the cap.

Compute the price for every home. The source says that the interviewer supplies the exact percentages, and that you should settle the table and the cap before you write code. This entry uses a `PriceTable(base, discount_pct_at_0, discount_pct_at_1, surcharge_pct_step, cap)`. Write two functions:

- `service_cost(distance, table)` returns the price for one distance.
- `cost_grid(city, table)` returns a grid of prices, with `None` for lakes and unreachable homes.

**Part 3:** The source says that a third part exists and that no candidate reached it in the round. Its content is unknown.

The source gives the three codes, the four directions, the blocking lakes, the distance for each home and the order of the price tiers. The function names, the shape of the output, the value for an unreachable home and the form of the table are choices made here.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** Two stations and two lakes.

```text
city                    result
 0  -1  -1  -1           0   1   2   2
-1  -2  -2  -1           1  -2  -2   1
-1  -1  -1   0           2   2   1   0
```

**Example 2:** A lake forces a detour. The home in the top right corner is two columns from the station, but its route has six steps.

```text
city                    result
 0  -2  -1               0  -2   6
-1  -2  -1               1  -2   5
-1  -1  -1               2   3   4
```

**Example 3:** A lake cuts one home off.

```text
city                    result
 0  -1  -2  -1           0   1  -2  -1
```

**Example 4 (Part 2):** The made-up table is `PriceTable(200, 50, 20, 10, 270)`. The base is 200, the discounts are 50 and 20 percent, the surcharge grows by 10 percent per step, and the cap is 270.

| Distance | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Percent of the base | 50 | 80 | 100 | 110 | 120 | 130 | 140 | 150 |
| Price | 100 | 160 | 200 | 220 | 240 | 260 | 270 | 270 |

The prices in Example 3 are `100, 160, None, None`. The prices in Example 2 are `[[100, None, 270], [160, None, 260], [200, 220, 240]]`.

## Constraints

The source states no limits. Use these for practice:

- The grid has $R$ rows and $C$ columns, with $R \cdot C$ up to about $10^6$.
- There can be any number of stations, homes and lakes, including none of each.
- The input grid must stay unchanged.

## Variants

**Variant 1: response time per cell (from the source):** The round without AI uses the same city. It asks how coverage spreads out from all the stations, and it tracks the time at which each cell is reached. The source gives no exact output. Write `response_times(city, minutes_per_step)`, which returns a new grid where each reachable home holds its time in minutes. Stations stay `0`, lakes stay `-2` and unreachable homes stay `-1`. My example: with 3 minutes per step, Example 1 gives `[[0, 3, 6, 6], [3, -2, -2, 3], [6, 6, 3, 0]]`.

**Variant 2: full coverage time (mine):** Coverage moves one cell in four directions each minute. Write `full_coverage_time(city)`, which returns the first minute when every home is covered, or `-1` when some home is never covered. Example 1 gives `2`, Example 2 gives `6`, and Example 3 gives `-1`.

## Follow-ups

1. **Time (from the source):** What is the running time, and what happens to it when the city gets more stations? The interviewer asks this right after you state your first plan.
2. **Memory (from the source):** How much memory do the cells that wait to be processed need, and how can you reduce it?
3. **A new station opens (mine):** You already hold the result grid. Write `open_station(distances, row, col)`, which updates that grid in place when the home at `(row, col)` becomes a station. It returns the number of cells whose value changed.
4. **A bill for the city (mine):** Write `city_total(city, table, city_cap=None)`, which returns the sum of all the prices, limited by `city_cap` when one is given. With the table of Example 4, Example 3 gives `260` and Example 2 gives `1450`.
5. **Which station (mine):** How would you also report which station serves each home?
6. **Slow streets (mine):** What changes when some cells take longer to cross than others?
7. **A huge city (mine):** What changes when the grid does not fit in the memory of one machine?

## Assumptions

1. **Unreachable home:** it stays `-1` in the distance grid and in the grid of response times. A city with no station leaves every home at `-1`.
2. **Stations and lakes:** they keep `0` and `-2` in the output.
3. **Ties:** only the distance is returned, so two stations at the same distance need no tie rule.
4. **Touching:** cells that share only a corner do not touch. A home that shares an edge with a station has distance 1.
5. **Driving through:** a truck may pass through homes and other stations. Passing through a station never changes an answer, because that station is closer.
6. **Distance 0:** it belongs only to a station cell, because no home has distance 0. The source asks for the price of every home and also lists a price for distance 0. This entry uses that price for the station cell itself.
7. **Empty input:** a grid with no rows or with empty rows gives a new empty grid of the same shape. Its coverage time and its total cost are 0.
8. **No homes:** the coverage time is 0, even when there is no station.
9. **Bad input:** rows of different lengths, or any value that is not the integer 0, -1 or -2, raise `ValueError`. Python's `True` and `False` are rejected too.
10. **Surcharge growth:** the surcharge is `surcharge_pct_step * (distance - 2)` percent of the base from distance 3 on. The source says only that the percentage grows.
11. **Rounding:** money is an integer in the smallest unit. The price is rounded once, at the end, and a half rounds up. A base of 125 with a 50 percent discount costs 63.
12. **Cap:** the source says that the total is capped. The main reading caps the final price of one cell, which is `cap` in the table. Follow-up 4 uses the other reading, which caps the bill for the whole city. A price equal to a cap is allowed.
13. **What the city bill covers:** the total adds every priced cell, including the stations at distance 0. Unreachable homes add nothing.
14. **Price table:** every value is a non-negative integer. A discount is at most 100 percent, and the cap is not below the base. A bad table, a negative distance or a negative `city_cap` raises `ValueError`.
15. **Minutes per step:** the value is an integer of at least 1, and anything else raises `ValueError`.
16. **New station:** opening a station on an existing station changes nothing and returns 0. A lake cell or an index outside the grid raises `ValueError`, and a negative index counts as outside. The changed count includes the new station cell. The `distances` argument must be a grid that `nearest_station_distances` returned.
