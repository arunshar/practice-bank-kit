# w004: Smallest total distance to all buildings

**Kind:** coding | **Topic:** shortest paths and grid search | **Role:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Jul 2026 and Sep 2026 | **Difficulty:** hard | **Mentions:** 2 (the Q4 2026 trend guide counts 2 from May to Oct 2026, and the question page shows only the band "Low")

**Source:** a reported Waymo interview (Sep 2026). The report says that the prompt was the known problem LeetCode 317 with no changes. The source gives a short list of requirements and no sample input.

## Problem

You are given a map as a grid with `m` rows and `n` columns. Each cell is one of three things:

- `EMPTY = 0` is open land. You can build on it and move through it.
- `BUILDING = 1` is a building. You cannot move through it.
- `OBSTACLE = 2` is an obstacle. You cannot move through it.

You want to build one house on an empty cell. One step moves up, down, left or right to a neighboring cell. A route from the house to a building may use only empty cells before its last step, and that last step enters the building.

The distance from the house to a building is the number of steps on a shortest route. Write `shortest_total_distance(grid)`, which returns the smallest possible sum of the distances from the house to every building. Return `-1` when no empty cell can reach all of the buildings.

## Examples

The source shows no examples. It only advises you to test an empty cell that is walled off from a building, and to work through a 3 x 3 grid with two buildings by hand. I wrote all of the grids below.

**Example 1:** This is a 3 x 3 grid with two buildings.

```
grid = [[1, 0, 0],
        [0, 0, 0],
        [0, 0, 1]]
output = 4
```

Every empty cell has a total of 4. The center, for example, is 2 steps from each building.

**Example 2:** The leftmost cell is walled off from the second building.

```
grid = [[0, 1, 0, 0, 1]]
output = 3
```

Column 0 touches the first building but cannot reach the second one. Columns 2 and 3 both have a total of 3.

**Example 3:** Obstacles split the map.

```
grid = [[1, 0, 2],
        [0, 2, 0],
        [2, 0, 1]]
output = -1
```

**Example 4:** An obstacle forces a detour.

```
grid = [[1, 2, 1],
        [0, 2, 0],
        [0, 0, 0]]
output = 6
```

**Example 5:** Other buildings shut one building in.

```
grid = [[1, 1],
        [0, 1]]
output = -1
```

The only empty cell touches two buildings, and no route leads to the building in the top right corner.

## Constraints

The source states no limits. Ask for the grid size and the number of buildings. For practice, handle a 100 x 100 grid with about 20 buildings in a few seconds of Python, and do not fail on a corridor with thousands of cells.

## Variants

The source reports no variants. I added these two for practice, and they are not part of the reported interview.

- **Variant 1 (mine):** Write `best_house_cells(grid)`. It returns every empty cell that reaches the smallest total, as a list of `(row, column)` pairs. List them by row and then by column. Return an empty list when the base answer is `-1`.
- **Variant 2 (mine):** Write `shortest_total_distance_open(grid)`. The house must still stand on an empty cell, but routes may now cross any cell, including buildings and obstacles. Return the smallest total, or `-1` when the grid has no empty cell.

## Follow-ups

The source reports no follow-ups. I added these questions for practice.

1. What changes when there are far more buildings than empty cells?
2. How would you stop early when large parts of the map cannot hold the answer?
3. What changes when moving into a cell has a cost that depends on the cell?
4. A new building is added to the map. Can you update the answer without starting over?
5. How would you handle a map that is very large and holds very many buildings?

## Assumptions

- **Cell codes:** The source does not show the encoding. I use 0 for empty land, 1 for a building and 2 for an obstacle, which is the usual form of the known problem.
- **Bad input:** A grid with no rows, a grid with no columns, rows of different lengths, or a cell that is not the integer 0, 1 or 2 raises `ValueError`. Booleans and floats are rejected too.
- **No buildings:** The sum over zero buildings is 0. The answer is 0 when an empty cell exists and `-1` when none exists.
- **No empty cell:** The answer is `-1`, because the house has no place to stand.
- **Touching rule:** A house next to a building is at distance 1 from it. No house can be at distance 0, because it cannot stand on a building.
- **Diagonals:** Diagonal contact does not count as a step.
- **Ties:** The base problem returns only the total, so ties do not matter. Variant 1 returns all tied cells.
- **Input safety:** The functions leave the grid unchanged.
