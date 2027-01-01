# b077: Cheapest grid path with fuel and recharge cells

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** untagged (the one linked report is about the first phone screen for a full-time role) | **Round:** phone screen or onsite coding, 60 minutes | **Reported month:** Apr 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** hard

**Source:** a reported ByteDance interview (Apr 2026). This entry uses the full page. The page gives the interface, the rules and one follow-up. It gives no worked example and no size limits. Entry b022 describes a phone screen in which a short warmup came before a much harder grid search with a fuel limit. That is most likely the same report.

## Problem

You get three grids of the same size, with `m` rows and `n` columns, and a fuel capacity `K`.

- `grid_cost[i][j]` is the price of entering cell `(i, j)`.
- `blocked[i][j]` is `True` when nobody can enter the cell.
- `recharge[i][j]` is `True` when the cell fills the tank back to `K`.

A vehicle starts in the top-left cell with a full tank of `K` units. It pays the price of the start cell at once. It then moves one cell at a time and must reach the bottom-right cell.

- A step into a cell without recharge uses one unit of fuel.
- A step into a recharge cell sets the fuel to `K`.
- The vehicle may arrive at the goal with exactly 0 units.

Return the smallest total price of a trip. Return `-1` when no trip reaches the goal.

```python
def minCost(grid_cost, blocked, recharge, K) -> int: ...
```

## Examples

The source gives no example. All of these were written for this bank. In the drawings, `#` is a blocked cell and a number is a price. Blocked cells still need some value in `grid_cost`, and that value is ignored.

**Grid A:** The recharge cell is `(2, 0)`, which has price 5. This grid has 3 rows, 3 columns and one recharge cell, and the page advises a trace on a grid of this kind with `K = 2`.

```text
3 1 1
1 9 1
5 1 1
```

| `K` | answer | reason |
|---|---|---|
| `4` | `7` | The route along the top and right edge has 4 steps and costs 3 + 1 + 1 + 1 + 1. |
| `3` | `11` | Each route without the recharge cell needs 4 units. The route along the left and bottom edge costs 3 + 1 + 5 + 1 + 1. |
| `2` | `11` | The same route reaches the recharge cell with 1 unit left and the goal with 0 units left. |
| `1` | `-1` | Two steps without recharge remain after the recharge cell. |

**Grid B:** The price of the start is 0 here.

```text
0 9 1 1 1
1 9 1 9 1
1 1 1 9 1
```

| recharge cells | `K` | answer | reason |
|---|---|---|---|
| none | `10` | `10` | The cheap winding route has 10 steps of price 1. |
| none | `9` | `14` | The cheap route is too long. A route with 6 steps enters one cell of price 9. |
| none | `6` | `14` | The 6-step route uses the last unit on the last step. |
| none | `5` | `-1` | Every route needs at least 6 steps. |
| `(2, 2)` | `6` | `10` | The recharge cell is the fourth step, and the cheap route then needs 6 more units. |
| `(2, 2)` | `3` | `14` | Three steps empty the tank, and the fourth step enters the recharge cell. Assumption 3 allows this. |
| `(2, 2)` | `2` | `-1` | The tank is empty before the vehicle stands next to the recharge cell. |

**Grid C:** The recharge cell is `(0, 2)`, in a dead end. The price of the start is 0.

```text
0 # 2 #
1 1 1 1
# # # 1
```

| `K` | answer | reason |
|---|---|---|
| `5` | `5` | The direct route has 5 steps. |
| `3` or `4` | `8` | The vehicle must visit the dead end, and it enters `(1, 2)` twice. |
| `2` | `-1` | The tank is empty before the vehicle stands next to the recharge cell. |

**Smallest grid:** `minCost([[7]], [[False]], [[False]], 0)` gives `7`, because the start price is paid.

## Constraints

- The source gives no limits. Ask for the grid size and the largest `K`, because the running time depends on both.
- Prices are integers that are zero or more. This is an assumption.

## Variants

The source shows no variant of the task. Variant 1 keeps the reported rules. Variants 2 to 4 are practice versions with this bank's own rules, which were written before the full page was available.

1. **Return the route:** `min_cost_route(grid_cost, blocked, recharge, K)` returns `(cost, route)` for one cheapest trip, where `route` is the list of cells from start to goal. It returns `(-1, [])` when no trip is possible.
2. **The bank's own rules:** `min_cost_with_fuel(costs, stations, fuel)` changes three things.
   - One grid holds the prices, and `None` marks a blocked cell. `stations` lists the open cells that refill the tank.
   - The start cell is free at departure. Its price is paid only if the route comes back to it.
   - Every move burns one unit, also a move into a station. A tank with 0 units cannot move at all.
3. **Stations add a fixed amount:** `min_cost_top_up(costs, refills, start_fuel, capacity=None)` uses the rules of variant 2, with one change. `refills` maps each station to the units that it adds on every arrival. The tank starts with `start_fuel` units and holds at most `capacity` units. `capacity=None` means no limit.
4. **Each station works once:** `min_cost_top_up_once` has the same arguments as variant 3, but a station can add its units only once. The driver may pass a station and save it for a later visit.

## Follow-ups

The source reports number 1 from the interviewer, and its notes ask you to prepare number 2. The others were added for this bank.

1. **Very large `K`:** `K` is so large that work in proportion to `m * n * K` is too much. What do you do? Write `min_cost_large_capacity(grid_cost, blocked, recharge, K)`, which returns the same answer as `minCost`.
2. **Equal prices:** All cells have the same price. Which simpler search is then enough, and why does it fail when prices differ? Write `fewest_moves(blocked, recharge, K)`, which returns the smallest number of moves, or `-1`.
3. **Smallest tank:** `min_fuel_needed(blocked, recharge)` returns the smallest `K` for which a trip exists, or `-1` when no tank is large enough. Can you do better than trying every value?
4. **Hard terrain:** Entering a cell burns a number of units that depends on the cell. What changes?
5. **Negative prices:** Some cells pay a reward. Does the method still work?
6. **Large maps:** The grid is very large and the base solution is too slow. What do you try?

## Assumptions

1. **Where the price sits:** The price belongs to a cell and is paid on each entry, including a repeated entry. The source says that the start price is paid.
2. **Directions:** There are four directions, and the vehicle cannot leave the grid. The source does not state the directions.
3. **Entering a recharge cell with 0 units:** The source does not settle this. Its text charges a unit only for a step into a cell without recharge, so the base problem allows the step. The stricter reading asks for one unit before every move. Ask the interviewer. Under the stricter reading, the answer is the result of variant 2 plus the start price.
4. **Refill:** A recharge cell is automatic and can be used again.
5. **Recharge on the start or goal:** This is allowed. The tank is full at the start, so a recharge mark there changes nothing at departure.
6. **Blocked and recharge:** A cell with both marks stays blocked.
7. **No trip:** The answer is `-1`. This includes a blocked start or a blocked goal. The same rule holds for the other functions that return a number.
8. **Single cell:** When the start is also the goal and is open, the answer is its price, even with `K = 0`. Variant 2 gives `0` there.
9. **Ties:** `min_cost_route` may return any cheapest route.
10. **Zero prices:** They are allowed.
11. **Invalid input:** `ValueError` is raised for an empty grid, rows of different lengths, grids of different shapes, a negative price on an open cell, or a negative `K`. Variants 2 to 4 also raise it for negative fuel, a negative refill amount, or a start fuel above the capacity. They raise it for a station that is outside the grid or on a blocked cell, too. A negative index counts as outside.
12. **Repeated stations:** In variant 2, a station that is listed twice counts as one station.
