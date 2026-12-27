# b077: Cheapest grid path with fuel and recharge cells

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE | level: untagged | round: 60 min slot | reported: month not shown | mentions: 1 | difficulty: untagged | source: a reported ByteDance interview (month not shown)

Only a short summary of this question was available. It gives a weighted grid, a fuel budget that drops with each step, marked refill cells, blocked cells and a minimum-cost goal. Its tags are Dijkstra, BFS and DP. It gives no examples, limits, variants or follow-ups. Another listing says that a BFS problem on a grid with fuel came with a sliding-window warmup in an SDE phone screen, but nothing confirms that it is this problem. The full wording below is a restatement, and the Assumptions section lists each point that the summary left open.

## Problem

A vehicle starts in the top-left cell of a grid and must reach the bottom-right cell. It moves one cell at a time, up, down, left or right.

- `costs[r][c]` is the price of entering that cell. `None` marks a blocked cell that the vehicle cannot enter.
- The tank starts full with `fuel` units. Each move burns one unit, so a move needs at least one unit in the tank.
- `stations` lists the open cells with a fuel station. Arriving at a station fills the tank back to `fuel`.

Return the smallest total price of a trip from start to goal. Return `-1` when no trip is possible.

```python
def min_cost_with_fuel(costs: CostGrid, stations: Iterable[Cell], fuel: int) -> int: ...
```

A `Cell` is a `(row, column)` pair that counts from zero.

## Examples

The source gives no example. All of these examples were written for this bank.

**Grid A:** `#` stands for `None` in both grids.

```text
0 9 1 1 1
1 9 1 9 1
1 1 1 9 1
```

| stations | fuel | answer | reason |
|---|---|---|---|
| none | `10` | `10` | The cheap winding route has 10 moves of price 1. |
| none | `9` | `14` | The cheap route is too long. A route with 6 moves enters one cell of price 9. |
| none | `6` | `14` | The 6-move route uses the last unit on the last move. |
| none | `5` | `-1` | Every route needs at least 6 moves. |
| `(2, 2)` | `6` | `10` | The station splits the cheap route into legs of 4 and 6 moves. |
| `(2, 2)` | `4` | `14` | The tank reaches the station with 0 units left, and the goal is 2 moves away. |
| `(2, 2)` | `3` | `-1` | The tank cannot reach the station. |

**Grid B:** The station is at `(0, 2)`, in a dead end.

```text
0 # 2 #
1 1 1 1
# # # 1
```

| fuel | answer | reason |
|---|---|---|
| `5` | `5` | The direct route has 5 moves. |
| `4` | `8` | The vehicle must visit the dead end, and it enters `(1, 2)` twice. |
| `3` | `-1` | The station is 4 moves away. |

**Smallest grid:** `costs = [[7]]` with `fuel = 0` gives `0`, because no cell is entered.

## Constraints

- The source gives no limits. Ask for the grid size and the largest fuel budget, because the running time depends on both.
- Prices are integers that are zero or more. This is an assumption.

## Variants

The source shows no variant. These three were added for this bank, and the last two cover rules that the summary leaves open.

1. **Return the route:** `min_cost_route` returns `(cost, route)` for one cheapest route, where `route` is the list of cells from start to goal. It returns `(-1, [])` when no trip is possible.
2. **Stations add a fixed amount:** `min_cost_top_up` takes `refills`, which maps each station to the units that it adds on every arrival. The tank starts with `start_fuel` units and holds at most `capacity` units. `capacity=None` means no limit.
3. **Each station works once:** `min_cost_top_up_once` has the same rules as variant 2, but a station can add its units only once. The driver may pass a station and save it for a later visit.

## Follow-ups

The source shows no follow-up. These were added for this bank.

1. **Smallest tank:** `min_fuel_needed` returns the smallest `fuel` that makes the base problem solvable, or `-1` when no tank is large enough. Can you do better than trying every value?
2. **Equal prices:** All cells have the same price. What becomes simpler?
3. **Hard terrain:** Entering a cell burns a number of units that depends on the cell. What changes?
4. **Negative prices:** Some cells pay a reward. Does the method still work?
5. **Large maps:** The grid is very large and the base solution is too slow. What do you try?

## Assumptions

1. **Where the price sits:** The price belongs to a cell and is paid on each entry, including a repeated entry.
2. **Start cell:** Its price is not paid at departure. If the interviewer counts it, add `costs[0][0]` to the answer.
3. **Directions:** There are four directions, and the vehicle cannot leave the grid or enter a blocked cell.
4. **Fuel boundary:** A move needs at least one unit. Arriving at a station or at the goal with exactly 0 units is allowed.
5. **Refill:** In the base problem, a station fills the tank to the starting budget. It is free, automatic and reusable.
6. **Station on the start or goal:** This is allowed. A station works on arrival, so a station on the start cell does nothing before the first move.
7. **No trip:** The answer is `-1`. This includes a blocked start or a blocked goal.
8. **Single cell:** When the start is also the goal and is open, the answer is `0`, even with `fuel = 0`.
9. **Ties:** `min_cost_route` may return any cheapest route.
10. **Zero prices:** They are allowed.
11. **Invalid input:** `ValueError` is raised for an empty grid, rows of different lengths, a negative price, negative fuel, a negative refill amount, or a start fuel above the capacity. It is also raised for a station that is outside the grid or on a blocked cell. A negative index counts as outside.
12. **Repeated stations:** A station that is listed twice counts as one station.
