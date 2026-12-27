# a007: Total distance from drop-offs to their nearest warehouse

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE | level: untagged | round: untagged | reported month: untagged | mentions: 4 | difficulty: medium | listed frequency: medium

**Source:** a reported Amazon interview. Only a short listing summary was available, and its end was incomplete. The summary gives the grid symbols, the total to return and the -1 rule. The interface, the examples and the limits below are mine.

## Problem

You get a map of a delivery area as an M by N grid. Each cell holds one character:

- `W` is a warehouse.
- `D` is a drop-off point.
- `#` is a blocked road that nobody can enter.
- `.` is an open road.

A driver moves one cell up, down, left or right per step. The distance of a drop-off is the smallest number of steps between it and any warehouse. Different drop-offs may use different warehouses, and one warehouse may serve any number of drop-offs.

Return the sum of these distances over all drop-offs. Return -1 if at least one drop-off cannot reach any warehouse.

Implement `total_delivery_distance(grid)`, where `grid` is a list of equal-length strings.

## Examples

The source showed no examples. All of these are mine.

**Example 1:** The answer is 4. The drop-off at the top right is 2 steps from the warehouse below it. The drop-off at the bottom left is 2 steps from the warehouse above it.

```text
W..D
.#..
D..W
```

**Example 2:** The answer is -1, because the block cuts the second drop-off off from the warehouse.

```text
WD#D
```

**Example 3:** The answer is 4, because the driver must go around the block.

```text
W#D
...
```

**Example 4:** The answer is 3. The two distances are 1 and 2, and the route to the far drop-off crosses the near one.

```text
WDD
```

## Constraints

The source summary showed no limits. These are my choices for practice:

- $1 \le M, N \le 1000$.
- Every row has the same length, and every cell is one of `W`, `D`, `#` and `.`.
- The grid may hold any number of warehouses and drop-offs, including none of either.

## Variants

The source says that some loops ask one of these two questions instead. It gives only their names, so I wrote the interfaces and the examples.

1. **Fewest steps from one start cell:** Implement `min_steps(grid, start, target)`. It uses the same grid and movement, and it returns the fewest steps from `start` to `target`, or -1 when no route exists. In the grid of Example 3, `start = (0, 0)` and `target = (0, 2)` give 4.
2. **Rotting Oranges (LeetCode 994):** Implement `minutes_to_rot(grid)`. Each cell is 0 (empty), 1 (a fresh orange) or 2 (a rotten orange). Every minute, each fresh orange that shares a side with a rotten one becomes rotten. Return the number of minutes until no fresh orange is left, or -1 if some orange stays fresh forever. For example, `[[2, 1, 0], [1, 1, 1]]` gives 3, and `[[2, 0, 1]]` gives -1.

## Follow-ups

The source showed no follow-ups. These are mine, chosen to match the scale and requirement changes that Amazon reports often describe.

1. Report the distance and the chosen warehouse for each drop-off, and mark the drop-offs that nobody can reach. Implement `nearest_warehouse_by_drop_off(grid)`.
2. Some roads take longer than others. What changes?
3. Some roads are one-way. What changes?
4. A new warehouse opens, or a road becomes blocked, while the service is running. How do you update the answer?
5. The map is too large for the memory of one machine. What do you do?
6. Each warehouse can serve only a limited number of drop-offs. Does your method still work?

## Assumptions

1. **Movement:** The driver moves in four directions and never leaves the grid. Every step costs 1.
2. **Crossing cells:** The driver may pass through `W`, `D` and `.` cells. Only `#` stops the driver.
3. **Open road symbol:** The source names only `W`, `D` and `#`. I use `.` for an open road.
4. **Trip length:** The distance is one way. A round trip is twice as long, and the interviewer should confirm which one counts.
5. **No drop-offs:** The answer is 0, even when the grid has no warehouse.
6. **Drop-offs without a warehouse:** The answer is -1.
7. **Touching cells:** A drop-off next to a warehouse has distance 1. A cell holds one symbol, so a drop-off never has distance 0.
8. **Ties:** Two warehouses at the same distance give the same total. In follow-up 1, the tie goes to the warehouse with the smallest row and then the smallest column.
9. **Bad input:** An empty grid, an empty row, rows of different lengths and an unknown cell value raise `ValueError`.
10. **Variant 1:** When `start` equals `target` on a cell that is not blocked, the answer is 0. A blocked `start` or `target` gives -1. A position outside the grid, including a negative one, raises `ValueError`.
11. **Variant 2:** A grid with no fresh orange gives 0.
12. **Side effects:** No function changes its input.
