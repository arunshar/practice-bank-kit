# l012: Nearest fire station distance on a city grid with lakes

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** Senior in one report, otherwise untagged | **Round:** onsite coding | **Reported month:** Oct 2026 | **Mentions:** 2 related discussions, marked as new or rising

**Source:** a reported LinkedIn interview (Oct 2026). Only two short summaries were available, and the first one is cut off after the cost table. The report behind the second summary was posted in October 2026 and labels its interview window as April to June 2026.

## Problem

A city is drawn as a rectangular grid of integers. Each cell is one of three things:

- `0` is a fire station.
- `-1` is a home.
- `-2` is a lake.

A fire truck moves one cell at a time, up, down, left or right. It cannot enter a lake, so it has to drive around the water.

For every home, find the length of the shortest route from any fire station. Return a new grid of the same shape. Each home cell holds its distance, and each station and lake cell keeps its code. A home that no truck can reach stays `-1`.

Write `nearest_station_distances(city)`.

The source gives the three codes, the four directions, the blocking lakes and the distance for each home. The shape of the output and the value for an unreachable home are choices made here.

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

## Constraints

The source states no limits. Use these for practice:

- The grid has $R$ rows and $C$ columns, with $R \cdot C$ up to about $10^6$.
- There can be any number of stations, homes and lakes, including none of each.
- The input grid must stay unchanged.

## Variants

**Variant 1: full coverage time (from the source, short summary only):** The second report uses the same city, but it tracks how coverage spreads from all the stations, or the response time across the grid. It compares the task to the "Rotting Oranges" problem and gives no exact input or output. The version here is my reading. Coverage starts at every station at minute 0 and moves one cell in four directions each minute. Write `full_coverage_time(city)`, which returns the first minute when every home is covered, or `-1` when some home is never covered. My example: Example 1 gives `2`, Example 2 gives `6`, and Example 3 gives `-1`.

## Follow-ups

1. **Part 2, tiered costs (from the source, cut off):** The price of serving a cell depends on its distance. Distances 0 and 1 get a discount, distance 2 pays the base price, distances from 3 up pay a surcharge that grows, and there is a cap on the total. The actual amounts are not visible. Use a `PriceTable(base, discount_at_0, discount_at_1, surcharge_step, cap)` and write three functions:
   - `service_cost(distance, table)` returns the price for one distance.
   - `cost_grid(city, table)` returns a grid of prices, with `None` for lakes and unreachable homes.
   - `city_total(city, table, city_cap=None)` returns the sum of all the prices, limited by `city_cap` when one is given.

   My example uses the made-up table `PriceTable(100, 50, 20, 10, 130)`. Distances 0 to 7 then cost 50, 80, 100, 110, 120, 130, 130 and 130. The prices in Example 3 are `50, 80, None, None`, and the city total is 130.
2. **A new station opens (mine):** You already hold the result grid. Write `open_station(distances, row, col)`, which updates that grid in place when the home at `(row, col)` becomes a station. It returns the number of cells whose value changed.
3. **Which station (mine):** How would you also report which station serves each home?
4. **Slow streets (mine):** What changes when some cells take longer to cross than others?
5. **A huge city (mine):** What changes when the grid does not fit in the memory of one machine?

## Assumptions

1. **Unreachable home:** it stays `-1` in the distance grid. A city with no station leaves every home at `-1`.
2. **Stations and lakes:** they keep `0` and `-2` in the output.
3. **Ties:** only the distance is returned, so two stations at the same distance need no tie rule.
4. **Touching:** cells that share only a corner do not touch. A home that shares an edge with a station has distance 1.
5. **Driving through:** a truck may pass through homes and other stations. Passing through a station never changes an answer, because that station is closer.
6. **Zero length:** distance 0 belongs only to a station cell. No home has distance 0, so the discount at distance 0 applies to the station cell itself.
7. **Empty input:** a grid with no rows or with empty rows is returned as a new empty grid of the same shape. Its coverage time and its total cost are 0.
8. **No homes:** the coverage time is 0, even when there is no station.
9. **Bad input:** rows of different lengths, or any value that is not the integer 0, -1 or -2, raise `ValueError`. Python's `True` and `False` are rejected too.
10. **Surcharge growth:** the surcharge is `surcharge_step * (distance - 2)` from distance 3 on. The source says only that it grows.
11. **Cap:** the source's "total cap" is ambiguous. The main reading caps the final price of one cell, which is `cap` in the table. The other reading caps the bill for the whole city, which is `city_cap`. A price equal to a cap is allowed.
12. **What the bill covers:** the total adds every priced cell, including the stations at distance 0. Unreachable homes add nothing.
13. **Price table:** all amounts are non-negative integers in the smallest money unit. A discount cannot exceed the base, and the cap cannot be below the base. A bad table, a negative distance or a negative `city_cap` raises `ValueError`.
14. **New station:** opening a station on an existing station changes nothing and returns 0. A lake cell or an index outside the grid raises `ValueError`, and a negative index counts as outside. The changed count includes the new station cell. The `distances` argument must be a grid that `nearest_station_distances` returned.
