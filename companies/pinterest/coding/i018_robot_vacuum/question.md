# i018: Robot vacuum on an eight-direction grid

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level untagged | round phone screen and onsite coding, 60 minutes | reported Aug 2026 | mentions 1 | difficulty medium | frequency low

**Source:** a reported Pinterest interview (Aug 2026). The source gives three short parts and one phone screen variant. It has no examples, no signatures and no size limits, so those are mine.

## Problem

A robot vacuum stands on one cell of a grid with `rows` rows and `cols` columns. In one move it goes to any of the eight cells around it, so it can move up, down, left, right or diagonally. It may not leave the grid. It may visit a cell more than once.

Solve three parts in order.

1. **Open grid:** No cell is blocked. Return all cells that the vacuum can visit.
2. **One obstacle:** One cell is blocked, and the vacuum may not enter it. Return all cells that it can still visit.
3. **Second vacuum:** A second vacuum starts on another cell. The source leaves the output to you on purpose. You may return the cells that at least one of the two can reach when each works alone. You may also return a coordinated plan that covers the cells in the best way. Agree on one meaning with the interviewer before you write code.

Write these functions. A cell is a tuple `(row, column)` that counts from 0.

- `reachable_cells(rows, cols, start, blocked=(), allow_squeeze=True)` answers parts 1 and 2. It accepts any number of blocked cells.
- `union_reachable_cells(rows, cols, starts, blocked=(), allow_squeeze=True)` answers the first meaning of part 3.
- `coverage_plan(rows, cols, first, second, blocked=())` answers the second meaning of part 3 for small grids. It returns the pair of positions after every tick, and it uses the fewest ticks. In one tick each vacuum moves to a neighbor or waits. After a tick the two may not share a cell. During a tick they may not swap cells or cross on the two diagonals of one 2 by 2 square.

The first two functions return the cells row by row, and from left to right within a row.

## Examples

The source has no examples. I wrote all of these.

**Reachable cells:**

| rows, cols | start | blocked | allow_squeeze | answer |
|---|---|---|---|---|
| 2, 3 | (0,0) | none | True | all six cells |
| 1, 5 | (0,1) | (0,2) | True | (0,0), (0,1) |
| 3, 3 | (0,0) | (1,1) | True | the eight cells around the center |
| 2, 2 | (0,0) | (0,1), (1,0) | True | (0,0), (1,1) |
| 2, 2 | (0,0) | (0,1), (1,0) | False | (0,0) |

**Union of two vacuums:** On a 1 by 5 grid with (0,2) blocked, starts (0,0) and (0,4) give (0,0), (0,1), (0,3) and (0,4).

**Coordinated plan:**

| rows, cols | first, second | blocked | fewest ticks |
|---|---|---|---|
| 1, 6 | (0,2), (0,3) | none | 2 |
| 1, 5 | (0,0), (0,1) | none | 3 |
| 3, 3 | (0,0), (2,2) | none | 4 |
| 2, 4 | (0,3), (1,3) | (0,0), (0,2) | 3 |

For the first row, `[((0,2),(0,3)), ((0,1),(0,4)), ((0,0),(0,5))]` is a correct answer.

**Final matrix variant:** The grid has the rows `...`, `.#.` and `...`, and the start is (0,0).

| rule at a blocker | answer rows |
|---|---|
| the whole walk stops | `VVV`, `.#V`, `.VV` |
| only that direction is skipped | `VVV`, `V#V`, `VVV` |

## Constraints

- The source states no limits.
- I assume at least one row and one column, and up to about $10^5$ cells for reachability.
- `coverage_plan` accepts at most `MAX_PLAN_CELLS = 10` cells that must be visited.

## Variants

**Final matrix phone screen (from the source):** The robot moves by the same eight-direction rule and records each cell that it visits. It stops when it meets a blocker, and the function returns the final matrix. The source says that the order of movement and the meaning of a blocker were not fully given. Ask these three questions:

- How does the robot choose its next direction?
- Is the blocker cell marked?
- Does a blocker end only the current path, or the whole walk?

Write `final_matrix(grid, start, stop_everything=True, order=DIRECTIONS)`. The input rows use `.` for an open cell and `#` for a blocker. The output uses `V` for a visited cell.

## Follow-ups

Follow-ups 1 to 3 come from the source. The rest are my own practice extensions.

1. **Obstacle:** Add the blocked cell without rewriting part 1. When can one blocked cell really cut the grid?
2. **Two vacuums that avoid collisions:** What changes when the two may not collide?
3. **Minimum coverage time:** Both vacuums move at the same time. Find the schedule that visits every reachable cell in the fewest ticks.
4. **Tight diagonals:** May the vacuum squeeze between two blocked cells that touch at a corner? Support both answers.
5. **Large grids:** How would you plan coverage when the grid has thousands of cells?
6. **Unknown map:** The vacuum does not know the grid and only learns that a move failed. How does it cover every cell?

## Assumptions

1. **Start:** The start counts as visited. A blocked start or a start outside the grid raises `ValueError`.
2. **Input checks:** A cell must be a tuple of two plain integers inside the grid. Anything else raises `ValueError`, also for a blocked cell. A negative index is never read as counting from the end. A grid without cells raises `ValueError`. A blocked cell may be listed twice.
3. **Tight diagonals:** By default the vacuum may move diagonally between two blocked cells, because the problem allows all eight moves without a condition. With `allow_squeeze=False`, that move is refused when both side cells are blocked. One blocked side cell does not refuse it.
4. **Union:** The vacuums do not affect each other, and they may share a start. An empty list of starts raises `ValueError`.
5. **What a plan must cover:** Together the two vacuums must visit every cell that at least one of them can reach. Cells that neither can reach are not required.
6. **Ticks:** In one tick each vacuum moves to a neighbor or waits. The number of ticks is the length of the returned list minus 1. It is 0 when the two starts already cover everything.
7. **Collisions:** After a tick the two may not be on the same cell. During a tick they may not swap cells, and they may not cross on the two diagonals of one 2 by 2 square. One vacuum may enter a cell that the other leaves in the same tick, as long as it is not a swap. Equal starts raise `ValueError`.
8. **Plan details:** Tight diagonals are allowed in a plan. When several shortest plans exist, any one is correct. More than `MAX_PLAN_CELLS` cells to visit raises `ValueError`.
9. **Final matrix movement:** The robot tries the directions in a fixed order, which is clockwise from up by default. It ignores cells outside the grid and visited cells, and it takes the first open cell. When no direction is left, it goes back the way it came and continues from there.
10. **Final matrix blocker:** The robot meets a blocker when it tries to enter it. By default this ends the whole walk. With `stop_everything=False` it only skips that direction. A blocker stays `#` in both cases.
11. **Final matrix input:** The input list is not changed. Rows of different lengths, other characters, a blocked start, or an order that lacks one of the eight directions raise `ValueError`.
