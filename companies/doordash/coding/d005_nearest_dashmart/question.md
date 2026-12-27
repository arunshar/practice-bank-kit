# d005: Distance to the nearest DashMart on a grid

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, level untagged, round phone screen (60 minutes), reported Jul 2026, medium difficulty, low reported frequency, 3 mentions. The source is a reported DoorDash interview (Jul 2026).

## Problem

You receive a rectangular map of a neighborhood as a grid of characters. Each cell is one of three kinds:

- `d` is a DashMart.
- `x` is an obstacle, and nobody can move through it.
- `.` is open floor.

One step moves up, down, left or right to a neighboring cell. Diagonal steps are not allowed.

Return a grid of numbers with the same shape. Each value is the smallest number of steps from that cell to any DashMart.

The prompt is open on purpose in two places. You must agree with the interviewer on the value for an obstacle cell, and on the value for a cell that cannot reach any DashMart. The reference uses this contract:

- `nearest_dashmart_grid(grid, unreachable=-1, obstacle_rule=OBSTACLE_AS_OPEN)` returns the grid of values.
- A floor cell with no route to a DashMart gets the `unreachable` value.
- `OBSTACLE_AS_OPEN` gives each obstacle cell the number of steps it would have if every obstacle on the map were open floor. Obstacles still block the routes of all floor cells.
- `OBSTACLE_AS_UNREACHABLE` gives each obstacle cell the `unreachable` value.

## Examples

The source shows no numeric example. All the examples below are my own.

**Example 1:** This grid has two DashMarts and one floor cell that is cut off in the top right corner.

```text
d..x.
.xx.x
...d.
```

With `OBSTACLE_AS_OPEN` the result is:

```text
0  1  2  2 -1
1  2  2  1  2
2  2  1  0  1
```

With `OBSTACLE_AS_UNREACHABLE` the result is:

```text
0  1  2 -1 -1
1 -1 -1  1 -1
2  2  1  0  1
```

**Example 2:** A wall forces a detour, so the top right cell is 6 steps away and not 2.

```text
dx.        0 1 6
.x.   ->   1 2 5
...        2 3 4
```

**Example 3:** A map with no DashMart, such as `x.`, gives `-1 -1` under both rules.

## Constraints

The source states no size limits. The reference is meant for any grid of $R$ rows and $C$ columns that fits in memory. A route can be much longer than 1000 steps.

## Variants

1. **Query list (from the source):** You get the grid and a list of `(row, column)` locations. Return one value per location, in the order given. A location that is a DashMart returns 0. You must agree on the value for a location that is blocked or cut off. The reference signature is `nearest_dashmart_queries(grid, locations, unreachable=-1, obstacle_rule=OBSTACLE_AS_OPEN)`. For Example 1, the locations `(0,0), (2,1), (0,4), (0,3)` return `0, 2, -1, 2` with `OBSTACLE_AS_OPEN`. They return `0, 2, -1, -1` with `OBSTACLE_AS_UNREACHABLE`.

## Follow-ups

The first follow-up comes from the source. I added the others for practice.

1. What value should an obstacle cell get, and how does the code change for each choice?
2. How would you also return which DashMart is the nearest one?
3. What changes if there are only a few queries on a very large map?
4. What changes if a DashMart opens or closes while the service is running?
5. What changes if some cells take longer to cross than others?

## Assumptions

- **Obstacle value:** The default is `OBSTACLE_AS_OPEN`, because the source describes it as the usual answer. The source also says to confirm it with the interviewer.
- **Unreachable value:** The default is -1. The caller may pass any negative number or `math.inf`. Zero, positive finite numbers and NaN raise `ValueError`, because they could be confused with a real step count or cannot be compared.
- **Cut-off floor cell:** It gets the unreachable value under both rules, even when the obstacle next to it gets a positive number.
- **No DashMart:** Every cell gets the unreachable value, including obstacles under `OBSTACLE_AS_OPEN`.
- **Ties:** Two DashMarts at the same number of steps give the same value, so no tie rule is needed for the number itself.
- **Zero length:** A DashMart cell has the value 0. A cell that touches a DashMart has the value 1.
- **Empty input:** A grid with no rows returns `[]`. A grid whose rows are all empty returns the same number of empty rows.
- **Bad grid:** Rows of different lengths, any character other than `d`, `x` and `.`, or one plain string in place of a list of rows raise `ValueError`. Letters are case-sensitive.
- **Row type:** A row may be a string or a list of one-character strings. The input grid is not changed.
- **Bad location:** A negative index, an index past the edge, or a value that is not a whole number (a boolean included) raises `ValueError`. An empty location list returns `[]`, and repeated locations are allowed.
- **Unknown rule:** Any other `obstacle_rule` raises `ValueError`.
