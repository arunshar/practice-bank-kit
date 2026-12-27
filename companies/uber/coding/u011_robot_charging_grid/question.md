# u011: Robot route with battery and charging cells

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE | level: untagged | round: phone screen, one problem in 45 min | reported: Sep 2026 (last asked 28 Sep 2026) | mentions: 2 | difficulty: hard | source: a reported Uber interview (Sep 2026)

The source gives the rules and the order of the three goals. It shows no example grid, no size limit and no function signature. The signatures and all grids below were written for this bank.

## Problem

A robot stands on a 2D grid. Every cell holds one of five marks.

| mark | meaning |
|---|---|
| `S` | The start. |
| `D` | The destination. |
| `.` | An open cell. |
| `C` | A charging cell. |
| `#` | A blocked cell that the robot cannot enter. |

The robot moves up, down, left or right, one cell at a time. Each move uses one unit of battery. When the robot enters a `C` cell, its battery goes back to full capacity at once.

Find the best route from `S` to `D`. Compare two routes by these goals, in this exact order:

1. The better route enters fewer charging cells.
2. If that ties, the better route needs a smaller starting battery capacity.
3. If that also ties, the better route has fewer moves.

Return the three numbers `(charges, capacity, moves)` of the best route, or `None` when the robot cannot reach `D`.

```python
def best_route_metrics(grid: Sequence[str]) -> tuple[int, int, int] | None: ...
```

## Examples

The source shows no worked example. It suggests three cases to test: no charger needed, a charger detour that lowers the capacity but adds a charge, and an unreachable `D`. Grids 1, 2 and 5 follow those suggestions. All of the grids are ours.

**Grid 1:** The answer is `(0, 3, 3)`.

```text
S..D
```

**Grid 2:** The answer is `(0, 6, 6)`. A detour through `C` would need a capacity of only 4, but it adds a charge, so it loses.

```text
S.....D
...C...
```

**Grid 3:** The answer is `(1, 6, 12)`. The top route has metrics `(1, 7, 8)`. It is shorter, but it needs a larger battery.

```text
SC......D
.#######.
....C....
```

**Grid 4:** The answer is `(2, 5, 11)`. The way over the top has metrics `(2, 5, 13)`, so the number of moves decides.

```text
...C...####
S#####C####
C....C....D
```

**Grid 5:** The answer is `None`.

```text
S.#.D
C.#.C
```

## Constraints

- The source gives no grid size. Ask for the size and for the number of charging cells, because the running time depends on both.
- The grid has exactly one `S` and exactly one `D`. This is an assumption.

## Variants

1. **Other wording of the second goal (from the source):** The goal is sometimes stated as the smallest maximum battery that the trip needs. Is this the same goal? Explain why.
2. **Return the route (from the source):** The source says to ask whether the answer is the three numbers or the route. `best_route(grid)` returns the cells of one best route, with both ends included, or `None`.
3. **Swap the last two goals (added here):** The source warns that mixing up goals 2 and 3 is a typical mistake. `best_metrics_moves_before_capacity(grid)` makes the swap on purpose. The order is fewest charges, then fewest moves, then smallest capacity. The returned tuple is still `(charges, capacity, moves)`. Grid 3 now gives `(1, 7, 8)`.
4. **Fixed battery (added here):** The capacity is given, and charges are free. `fewest_moves_with_capacity(grid, capacity)` returns the fewest moves, or `None`. In the grid below, capacity 4 gives `4`, capacity 3 gives `6`, and capacity 2 gives `None`.

```text
S...D
##C##
```

## Follow-ups

The source lists no separate follow-up questions. The first three come from its notes, and the rest were added here.

1. Is it enough to remember which `(row, column)` cells were visited?
2. How large is the state space of your search?
3. If the robot enters the same `C` twice, does it matter whether that counts once or twice?
4. Can a heap ordered by `(charges, capacity, moves)` return a wrong answer?
5. What changes when moves have different battery costs?
6. What changes when a charger adds a fixed amount and does not fill the battery?
7. The grid is very large and has many chargers. What would you improve?

## Assumptions

1. **Return value:** The main function returns the three numbers. Variant 2 returns the route.
2. **Unreachable destination:** The answer is `None`.
3. **Repeated charger:** Every entry into a `C` cell counts as one charge.
4. **Start battery:** The robot leaves `S` with a full battery. The start itself is not a charge.
5. **Exact zero:** The robot may arrive at `C` or `D` with exactly 0 units. A move needs at least one unit.
6. **End of the trip:** The trip ends when the robot first enters `D`. The robot may cross `S` again, and `S` then acts as an open cell.
7. **Automatic charging:** The robot cannot enter a `C` cell without charging.
8. **Ties:** When several routes share the best three numbers, `best_route` may return any of them.
9. **Invalid input:** `ValueError` is raised for an empty grid, rows of different lengths, an unknown mark, a missing or repeated `S` or `D`, or a negative capacity.
