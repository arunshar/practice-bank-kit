# w067: Car in a maze that reveals neighbors only on arrival

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Mar 2026 (last asked 25 Mar 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** easy

**Source:** a reported Waymo interview (Mar 2026). The source gives the interface and solving notes. It gives no example with data and no limits.

## Problem

A car looks for a goal in a maze. Nobody gives the car a map. When the car visits a position, it learns which neighboring positions it can reach from there.

You receive an object `maze` with three methods:

- `maze.current_position()` returns the position where the car starts.
- `maze.neighbors(position)` returns the positions that can be reached from `position` in one step. Calling it counts as a visit.
- `maze.is_goal(position)` returns `True` when `position` is a goal.

You may ask about the start, and about any position that an earlier call to `neighbors` has returned. A question about any other position is an error.

Write `find_path(maze)`. It returns a list of positions from the start to a goal, where each position is a neighbor of the one before it. It returns `None` when no goal can be reached. Any path without repeated positions is accepted. The maze may contain loops, and your program must still stop.

## Examples

The source has no example with data, so all of these are mine. `S` is the start, `G` is a goal, `#` is a wall and `.` is open. Positions are `(row, column)` pairs, and the car moves up, down, left or right. Your code never sees the picture.

**Example 1:**

```
S . #
# . #
G . .
```

The only path is `[(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)]`. The cell `(2, 2)` is a dead end.

**Example 2:** The goal is closed off, so the answer is `None`.

```
S . # .
. . # G
```

**Example 3:** There is no goal, and the four cells form a loop. The answer is `None`.

```
S .
. .
```

**Example 4:** The left part is a loop around a wall. The shortest path has 4 steps, and a longer path around the loop is also accepted in the base problem.

```
S . . . G
. # . # #
. . . # .
```

When the start itself is a goal, the answer is a list with only the start.

## Constraints

The source states no limits. I chose these.

- At most 100000 positions can be reached, except in variant 3.
- A position can be any hashable value, such as a pair of numbers or a name.
- A link may work in one direction only, except in variant 1.

## Variants

The source describes the ideas behind all three variants. The signatures and the exact rules are mine.

1. **The car must really drive:** The object is now a car on a grid, and it answers only about the cell on which it stands. A new method `move(direction)` takes `"U"`, `"D"`, `"L"` or `"R"` and drives one cell. When the car is in a dead end, it has to drive back, and each step back is one more call. Write `drive_to_goal(car)`. Return a path without the dead ends, and leave the car on the goal. When no goal can be reached, return `None` with the car back on its start.
2. **Shortest path:** Write `find_shortest_path(maze)`, which returns a path with the fewest steps.
3. **A map that may never end:** Write `find_path_within(maze, max_visits)`, which visits at most `max_visits` positions. It returns `None` only when it has visited everything that can be reached. When it needs more visits, it raises `VisitLimitReached`. A goal that is close must still be found on an endless map. For example, on an endless open grid with a goal 5 steps away, a limit of 100 must be enough.

## Follow-ups

The source discusses the first three. The others are likely ones that I chose.

1. Which search do you use when the interviewer asks for the shortest path, and why?
2. What limits the number of steps when the map is unknown?
3. How many `move` calls does the driving version need?
4. Each road now has a length. What changes?
5. The car knows the coordinates of the goal. How can this help?
6. A road closes while the car is driving. What do you do?
7. How would you test this without a real maze?

## Assumptions

- **Visiting:** In the base problem the car may continue from any revealed position. The driving cost between two such positions does not count. Variant 1 removes this freedom.
- **Goal check:** `is_goal` follows the same rule as `neighbors`, so it works only for the start and for revealed positions.
- **Several goals:** There may be several goals, and any of them is accepted. Variant 2 returns a path to a nearest one.
- **Repeated visits:** The code asks for the neighbors of a position at most once.
- **Start:** `current_position()` keeps its value in the base problem. In variant 1 it is the present cell of the car.
- **Visits in variant 3:** The start is the first visit, and a visited goal counts as a visit. When the goal is found on the last allowed visit, the path is returned.
- **Limit:** `max_visits` must be an integer of at least 1, or the call raises `ValueError`. Booleans are not accepted.
- **Roads in variant 1:** Each neighbor shares a side with the cell, and every road works in both directions.
- **Car that does not arrive:** Variant 1 raises `RuntimeError` when the car is not on the expected cell after a move.
- **Fixed maze:** The maze does not change during the search, except in follow-up 6.
