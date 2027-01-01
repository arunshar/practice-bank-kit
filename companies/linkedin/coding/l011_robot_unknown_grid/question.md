# l011: Robot path in an unknown grid

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE, MLE | **Level:** Staff in one report, otherwise untagged | **Round:** onsite coding, and a data coding round on the MLE track | **Reported:** Aug to Nov 2026 (last asked 13 Nov 2026) | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Aug 2026 and Nov 2026). One report gives a full statement with an interface and one example. The other report gives a shorter statement, a variant and some advice.

## Problem

A robot stands in a two-dimensional grid. Each cell is either open or a wall, and nobody gives you the map. You learn about the grid only by calling methods on the robot.

You receive the robot, its start cell `(sr, sc)` and a target cell `(tr, tc)`. Both cells are open. Return a shortest route from the start to the target as a list of the moves `"U"`, `"D"`, `"L"` and `"R"`. Return an empty list when no route exists.

The robot has three methods:

- `robot.can_move(direction)` returns `True` when one step in that direction is free. The robot does not move.
- `robot.move(direction)` tries to take one step. It returns `True` after a step, and it returns `False` and stays in place when a wall blocks it.
- `robot.move_to(r, c)` places the robot on any cell that it has already explored and knows to be open. It returns nothing.

You may store what you learn, and you may call `move_to` as often as you like. The robot's real position must match the position that your code believes it has.

Write `shortest_path(robot, start, target) -> list[str]`.

## Examples

**Example 1 (from the source):** the hidden grid is below, where `S` is the start, `T` is the target, `#` is a wall and `.` is open.

```
S . #
# . T
. . .
```

The start is `(0, 0)`, the target is `(1, 2)`, and one shortest answer is `["R", "D", "R"]`.

**Example 2 (added for this bank):** the target is closed off, so the answer is `[]`.

```
S # .
# # T
```

**Example 3 (added for this bank):** every shortest answer has 10 moves, and the only possible first move leads away from the target.

```
. . . . .
. # # # .
. S # T .
. # # # .
. . . . .
```

## Constraints

- The robot discovers at most $10^4$ open cells. This limit comes from the source.
- The start and the target are open cells.
- The size of the grid is unknown to your code.

## Variants

1. **Turning robot (from the source):** the robot has a heading and no absolute directions. It can turn, step forward, test for a wall straight ahead, and go to a cell that it has already explored. The candidate must keep the stored heading correct as well as the position. This report asks for a path and does not say that it must be shortest. The exact method names were not reported, so this bank uses `turn_left()`, `turn_right()`, `wall_ahead()`, `move_forward()` and `move_to(r, c)`. Write `shortest_path_turning(robot, start, heading, target) -> list[str]`.
2. **Mouse in a maze (from the source, MLE data coding round):** a mouse replaces the robot, and it can teleport only to a position that it has already visited. Candidates found the teleport rule unusual and advised asking about it first. The source rates an answer higher when it makes use of the known target position. Write `shortest_path_guided(robot, start, target) -> list[str]`, which must still return a shortest route and should visit few cells.

## Follow-ups

The source shows no follow-up questions. These were added for this bank.

1. The robot loses `move_to` and has only `can_move` and `move`. Write `shortest_path_no_jump(robot, start, target) -> list[str]`. How many physical steps does the robot take?
2. The target coordinates are unknown, and the robot can only tell when it is standing on the target. What changes?
3. The caller must tell "already there" apart from "unreachable". How do you change the return value?
4. Walls can appear or vanish while the robot is working. What do you do?

## Assumptions

- **Coordinates:** a cell is `(row, column)`. `"U"` lowers the row by 1, `"D"` raises it by 1, `"L"` lowers the column by 1, and `"R"` raises it by 1. Negative coordinates are legal, because the origin of an unknown grid is arbitrary.
- **Border:** the edge of the grid behaves like a wall.
- **Start state:** the robot begins on the start cell, and that cell counts as explored.
- **Explored:** a cell counts as explored only after the robot has stood on it. Seeing that a step is free does not count. This is the strictest reading, so code that obeys it also works under a looser one.
- **Jump cost:** a jump is free, and it does not count in the route. The route may use only single steps.
- **Heading:** `move_to` keeps the heading of a turning robot. Each turn is 90 degrees.
- **Output of the turning variant:** it also returns absolute moves `"U"`, `"D"`, `"L"` and `"R"`. The starting heading is given as one of the same four letters, and any other value raises `ValueError`.
- **Ties:** any shortest route is accepted.
- **Zero length:** when the start equals the target, the answer is `[]`. The base problem uses the same value for an unreachable target.
- **Final position:** the robot may finish anywhere, because only the returned list is graded.
- **Thin walls:** the source example draws walls as whole cells. The tests also place thin walls between two open cells, because a maze may have them. A passage works the same way in both directions.
- **Bad input:** a start or target that is not a tuple of two integers raises `ValueError`, and booleans are not integers here.
- **Fixed world:** the grid does not change during the search, except in follow-up 4. If `move` or `move_forward` returns `False` for a step that the robot had reported as free, every function raises `RuntimeError`.
