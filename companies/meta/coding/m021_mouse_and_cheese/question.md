# m021: Mouse and cheese: collect the most reward on a grid path

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | difficulty medium (source tag) | roles SWE, MLE | level not stated | round phone screen and onsite coding (listed as a 40-minute coding slot) | reported month Mar 2026 | mentions 3

**Source:** a reported Meta interview (Mar 2026). The full question was available. It gives two versions: a visible grid of rewards, and an unknown maze that only the mouse can explore. It gives one example for the first version and one follow-up. It gives no size limits. Walls, function names in Python and several edge rules are my choices, and they are listed under Assumptions.

## Problem

A mouse stands in the top-left cell of an `m` by `n` grid. The cheese is in the bottom-right cell. Each cell holds an integer reward, which may be zero or negative. The mouse moves one cell right or one cell down at a time. It collects the reward of every cell on its path, including the first and the last cell.

Write `max_reward(grid)`. The input is a list of rows. Return the largest total that a path can collect.

In my extension, a cell may also be a wall, written `None`. The mouse cannot enter a wall, and the function returns `None` when no path reaches the cheese.

## Examples

The first row is the source example. The other rows are mine.

| `grid` | Result | Reason |
|---|---|---|
| `[[1, 3, 1], [1, 5, 1], [4, 2, 1]]` | 12 | The path collects 1, 3, 5, 2 and 1. |
| `[[0, 2, 1], [4, 1, 6], [3, 0, 2]]` | 13 | The path collects 0, 4, 1, 6 and 2. |
| `[[0, 2, 1], [4, None, 6], [3, 0, 2]]` | 11 | The middle cell is a wall, so the path collects 0, 2, 1, 6 and 2. |
| `[[-1, -2], [-3, -4]]` | -7 | Both paths lose reward, and this one loses less. |
| `[[7]]` | 7 | The mouse already stands on the cheese. |
| `[[1, None], [None, 1]]` | `None` | Walls block both first moves. |

## Constraints

- The source gives no size limits. I use up to $10^6$ cells as a working size for the visible grid.
- The grid has at least one row and one column, and all rows have the same length.
- Rewards are integers of either sign.

## Variants

The source gives variant 1 only, with the method names `move(dir)`, `canMove(dir)` and `isCheese()`, which I write in Python style. Its follow-up leads to variants 3 and 7, whose exact contracts are mine. Variants 2, 4, 5 and 6 are mine.

1. **Find the cheese in an unknown maze:** You see no grid. You receive a `mouse` object, and a direction is `"U"`, `"D"`, `"L"` or `"R"`.
   - `mouse.can_move(direction)` returns whether the mouse can step that way. It does not move the mouse.
   - `mouse.move(direction)` takes one step.
   - `mouse.is_cheese()` returns whether the mouse stands on the cheese.

   Write `find_cheese(mouse)`. Return `True` if the mouse can reach the cheese, and `False` otherwise. The mouse must be back at its starting cell when the function returns.
2. **The mouse can turn:** The mouse now faces one way. `mouse.can_move()` asks about the cell ahead, and `mouse.move()` steps into it. `mouse.turn_left()` and `mouse.turn_right()` turn it by 90 degrees. `mouse.is_cheese()` is unchanged. Write `find_cheese_turning(mouse)` with the same result as variant 1. The mouse must end in its starting cell and face the same way as at the start.
3. **Cheapest path in four directions:** Each open cell now holds a cost of at least 0. The mouse may move up, down, left and right. Write `min_cost_any_direction(grid)`, which returns the smallest total cost from corner to corner, or `None` when no path exists. For the source grid read as costs, the result is 7.
4. **Rewards in a hidden grid:** You receive a `mouse` object with `can_move(direction)` and `move(direction)`, and `move` returns the reward found in the cell that the mouse enters. Write `max_reward_hidden(mouse, rows, cols)`. The scored path still uses only right and down moves, but the mouse may step in all four directions while it looks around. Return the best total without the start cell, or `None` when no path works. The mouse must be back at the start when the function returns.
5. **Collect everything in a hidden grid:** Write `collect_all_hidden(mouse)` for the mouse of variant 4. The size is unknown and the mouse may use all four directions. Return the sum of the rewards of all cells that it can reach, without the start cell, and bring the mouse back to the start.
6. **Return the path:** Write `best_moves(grid)`, which returns the moves of a best right/down path as a string such as `"DRRD"`. It returns `None` when no path works. The source grid gives `"RDDR"`.
7. **Most reward in four directions:** Write `max_reward_any_direction(grid)`. The mouse may move up, down, left and right, but it may enter each cell at most once. Only small grids are expected.

For the grid `[[0, 2, 1], [4, 1, 6], [3, 0, 2]]`, variant 4 returns 13, variant 5 returns 19, variant 6 returns `"DRRD"` and variant 7 returns 19.

## Follow-ups

The first follow-up is from the source. The others are mine.

1. Now the mouse may move in all four directions. What changes, and what do you need to ask about the goal?
2. Why does it fail to step to the larger neighbor each time?
3. How much memory do you need if only the total is wanted?
4. In variant 4, why does the function need `rows` and `cols`?
5. Two mice start together and both walk to the cheese. A shared cell pays only once. How do you maximize their joint total?
6. How would you test a function that only sees a mouse object?
7. In the unknown maze, can you return the fewest steps from the start to the cheese?

## Assumptions

- **Moves:** The base problem allows only right and down, as the source states.
- **Corners:** The path runs from the top-left cell to the bottom-right cell, and both cells count in the total.
- **Walls:** The source shows no walls. I add them as `None`.
- **No path:** The result is `None`. It is not 0, because 0 can be a real total. A wall on either corner also gives `None`.
- **One cell:** A grid with one open cell gives its own reward or cost, and its move string is empty.
- **Ties:** A function that returns only a number is not affected by ties. `best_moves` compares the tied paths at the first step where they differ, and it returns the one that goes down there.
- **Bad visible input:** An empty grid, an empty row, rows of different lengths, or a cell that is neither a plain integer nor `None` raises `ValueError`. `True` and `False` do not count as integers here. `min_cost_any_direction` also raises `ValueError` for a negative cost.
- **Unknown maze result:** The source does not say what to return. I return whether the cheese is found.
- **Unknown maze shape:** The maze is finite. The cheese may be in any cell. It may be the start cell, which needs no step, and it may be out of reach.
- **Directions:** In variant 1 a direction is absolute and does not depend on where the mouse faces. The source also mentions turning the mouse, which its method list does not support. Variant 2 is my reading of that case, so ask which interface you have.
- **Ending position:** Variants 1, 2, 4 and 5 bring the mouse back to the start, also when the cheese is found.
- **Hidden start cell:** In variants 4 and 5 the start cell is open. No method reveals its reward, so it counts as 0. In variant 4 the start is the top-left cell.
- **Repeat visits:** In variants 4 and 5, `move` returns the true reward on the first entry to a cell. A later entry may return 0, because the reward is already collected.
- **Walls and borders in a hidden grid:** `can_move` returns `False` for both, and the mouse cannot tell them apart. A wall may fill a cell or stand between two neighboring cells.
- **Stepping back:** A step that was allowed is also allowed in the opposite direction.
- **Hidden size:** `rows` and `cols` must be plain integers of at least 1. Other values raise `ValueError`.
- **Input:** No function changes the caller's grid.
