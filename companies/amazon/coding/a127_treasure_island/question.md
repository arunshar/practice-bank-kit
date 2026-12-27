# a127: Treasure Island: shortest path to treasure in a grid

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** no month given | **Mentions:** 1 (a default count) | **Difficulty:** not stated

**Source:** a reported Amazon interview (no month given). Only the title was available. It names a treasure, a grid and a shortest path. The statement below follows the widely known form of this problem, and I wrote the examples, variants and follow-ups. Confirm each rule with the interviewer.

## Problem

You have a map of an island, drawn as a grid of letters.

- `O` is a safe cell.
- `D` is a dangerous cell, and you may not enter it.
- `X` is the treasure. The map has exactly one.

You begin in the top-left cell, which is safe. One step takes you up, down, left or right to a neighboring cell. You may not leave the map.

Write `min_steps_to_treasure(grid)`. It returns the smallest number of steps that brings you to `X`. It returns `-1` when you cannot reach the treasure.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** The answer is `8`. The only shortest route goes right twice, down twice, left twice and then down twice.

```
O O O D
D D O O
O O O D
O D D D
X O O O
```

**Example 2:** The answer is `-1`, because both neighbors of the first cell are dangerous.

```
O D
D X
```

**Example 3:** The answer is `0` for the one-cell map `X`, because you already stand on the treasure.

## Constraints

- The source gives no limits. These are mine.
- The grid has $R \ge 1$ rows and $C \ge 1$ columns, and every row has the same length.
- Plan for up to about $10^6$ cells, so a route can be hundreds of thousands of steps long.
- The function must not change the grid.

## Variants

The source lists none, so these are mine.

1. **Return the route:** `shortest_route(grid)` returns the cells of one shortest route, from the first cell to the treasure. It returns an empty list when there is no route.
2. **Many starts and many treasures:** The map marks one or more starting cells with `S` and holds one or more `X`. `min_steps_from_any_start(grid)` returns the fewest steps from any `S` to any `X`, or `-1`. For the map below the answer is `2`.

   ```
   S D X
   O D O
   O O S
   ```

3. **A limited number of dangerous cells:** `min_steps_with_crossings(grid, max_crossings)` may enter a `D` cell at most `max_crossings` times in total. In Example 1 the answer is `8` with 0 crossings and `4` with 1 crossing.

## Follow-ups

The source lists none, so these are mine.

1. The interviewer allows you to change the grid. What do you save, and what do you risk?
2. Each cell now has its own cost to enter. What changes?
3. The map stays fixed, but thousands of people ask for their distance from different cells. How do you answer them quickly?
4. You know where the treasure is. Can you look at fewer cells?
5. The dangerous cells change over time in a known repeating pattern. What changes?
6. You must collect every treasure on the map. What changes?

## Assumptions

The source leaves all of these points open, so I made each choice below.

- **Letters:** Only the capital letters `O`, `D` and `X` are valid, and `S` is valid only in Variant 2. Any other cell raises `ValueError`.
- **Shape:** A grid is a list or tuple of rows. A row is a string, a list or a tuple. An empty grid, an empty row or rows of different lengths raise `ValueError`.
- **Start:** A dangerous top-left cell breaks the promise in the problem, so it raises `ValueError`. This also holds in Variant 3.
- **Treasure count:** Zero or several `X` cells raise `ValueError`, except in Variant 2, which needs at least one.
- **Zero steps:** If the first cell is `X`, the answer is `0` and the route is that single cell.
- **Unreachable treasure:** The answer is `-1`. This differs from bad input, which raises an error.
- **Touching:** Walking next to a `D` cell is safe. Diagonal moves are not allowed, so two dangerous cells that touch at a corner block the way between them.
- **Ties:** When several routes are equally short, any one of them is correct.
- **Variant 2:** The top-left cell has no special role. At least one `S` must exist, and walking over another `S` is allowed.
- **Variant 3:** Each entry into a `D` cell counts as one crossing. `max_crossings` is a non-negative integer. A negative number, a boolean or a non-integer raises `ValueError`.
