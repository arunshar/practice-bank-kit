# g037: Grid delivery round trip visiting every delivery point

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE (useful for Research Engineer coding rounds), level L4, round Onsite Coding 2, reported Sep 2026 (interview window Jul to Sep 2026), mentions 1. Source: a reported Google interview (Sep 2026).

## Problem

You get a rectangular grid of characters. The cell `S` is the depot where the courier starts, and the courier must also finish there. A `#` cell is blocked, a `.` cell is open, and a `D` cell is a delivery point that is also open. The courier moves one cell up, down, left or right per step, and each step costs 1. The courier may pass through any non-blocked cell, including `S` and `D` cells, as many times as needed.

Return the minimum number of steps for a walk that starts at `S`, visits every `D` at least once and ends at `S`. Return -1 when some delivery point cannot be reached. The interviewer wants an exact algorithm that exploits the small number of delivery points. They also want you to explain how to cut down the path search when the grid is very large.

**Input format:** The first line holds `R C`. The next `R` lines each hold one grid row of length `C`. The output is a single integer.

**Constraints:** $1 \le R, C \le 100$, the number of `D` cells is between 0 and 9, and exactly one `S` exists.

## Examples

The source report gave no worked examples. The examples below are constructed for this bank and checked against an independent brute force.

| Grid rows | Answer | Reason |
|---|---|---|
| `S.D`, `...` | 4 | Two steps right and two steps back. |
| `S#D`, `.#.`, `...` | 12 | The wall forces a 6-step detour each way. |
| `S#D` | -1 | The delivery point is walled off. |
| `S..` | 0 | No deliveries means the courier stays home. |
| `D.S.D` | 8 | Two steps left and back, then two steps right and back. |

## Variants

1. **One-way route:** The courier visits every `D` but may stop at the last delivery without returning. For `D.S.D` the answer is 6.
2. **Report the route:** Return the minimum cost and one optimal order of the delivery points.
3. **Weighted cells:** Entering a cell has a positive cost that depends on the cell type, such as mud or traffic.
4. **Very large grid:** The grid is much bigger than 100 by 100, while the number of deliveries stays small.

## Follow-ups

1. With fewer than 10 delivery points, how do you solve the ordering exactly? The expected answer is DP or backtracking over the traveling salesperson problem.
2. On a large grid, how do you shrink the pathfinding search space?
3. What happens if the number of deliveries grows to 20, or to 50?

## Assumptions

- **Revisits:** Any open cell, including `S` and every `D`, may be crossed many times. A `D` counts as visited the first time the courier stands on it.
- **Empty delivery set:** With zero `D` cells the answer is 0.
- **Unreachable deliveries:** If any `D` is unreachable from `S`, the answer is -1. Reachability is symmetric on this grid, so the return leg is never the only obstacle.
- **Malformed input:** A grid with no `S` or more than one `S` is invalid input, and the code raises `ValueError`.
- **Grid edges:** The grid border is a wall. No wrap-around exists.
- **Weighted variant:** Each cell cost is at least 1 and is charged on entry. The start cell is free.
