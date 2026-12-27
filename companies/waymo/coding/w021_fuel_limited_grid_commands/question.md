# w021: Grid drive with fuel and ten repeating commands

**Metadata:** kind coding | topic shortest paths and grid search | role software engineer | level not stated | round onsite coding | reported Sep 2026 for an interview between Apr and Jun 2026 | mentions 1

**Source:** a reported Waymo interview (Sep 2026). Only a short summary was available. It gives the fuel numbers and the memory limit, but it gives no examples, no grid size and no solution.

## Problem

You drive a vehicle on a grid map. Some cells hold a gas station and some cells hold an obstacle. The vehicle starts in the center cell, and it must get to the last column without entering an obstacle.

The vehicle follows these rules:

- The tank holds 100 units at the start.
- Each move to a neighboring cell uses 1 unit.
- Each refuel adds 50 units.
- The memory holds only 10 commands. Each command is up, down, left, right or refuel.
- The vehicle runs the 10 commands in order, and then it starts again from the first one. It repeats this cycle for the whole drive.

Find 10 commands that bring the vehicle to the last column.

In this bank, the grid is a list of equal-length strings. The character `.` is a free cell, `#` is an obstacle and `G` is a gas station. Write these functions:

- `center(grid)` returns the start cell.
- `drive(grid, program, rules)` returns how many commands run before the vehicle is in the last column, or `None` if it never gets there.
- `find_program(grid, memory, rules)` returns one working program, or `None` if there is none.

`Rules` holds the fuel numbers, and its defaults are the numbers above.

## Examples

The source has no examples. All of these examples are mine.

**Example 1:** The wall cell blocks the straight road, so the first command leaves the middle row.

```
.......
....#..
.......
```

One valid answer is `up, right, right, right` followed by six `refuel` commands. The vehicle arrives after 4 commands.

**Example 2:** The grid is `...#.`. The obstacle closes the only road, so the answer is `None`.

**Example 3:** The grid is one row of 201 free cells. The goal is 100 columns away, and ten `right` commands use exactly 100 units. The answer is valid because the vehicle may arrive with an empty tank.

**Example 4:** The grid is one row of 203 free cells. The goal is 101 columns away and there is no station, so the answer is `None`.

**Example 5:** The grid is one row of 209 cells. The start is column 104, and the only station is column 155. The program `refuel, right, right, right` followed by six `refuel` commands arrives after 343 commands. The program `refuel` followed by nine `right` commands never stops on the station at the right moment, so it runs out of fuel.

## Constraints

- The source states 100 starting units, 1 unit per move, 50 units per refuel and 10 commands.
- The source does not state the grid size. The tests use grids up to 21 rows by 241 columns and a memory of at most 10 commands.

## Variants

The source reports no variants. These variants are mine.

1. **Strict refuel:** A refuel command off a station cell ends the drive as a failure. Set `strict_refuel=True`.
2. **Tank cap:** The tank can hold only `capacity` units, and extra fuel is lost.
3. **Smallest memory:** `smallest_memory(grid, limit, rules)` returns the smallest number of commands that has a working program.
4. **Wide map:** `find_program_wide_map(grid, memory, rules)` has the same contract as `find_program`. It must finish within seconds on a map of 21 rows by 203 columns, even when no program works.

## Follow-ups

The source reports no follow-ups. An interviewer could ask these questions, which are mine.

1. How do you know when a program will never arrive, so that the simulation can stop?
2. What changes if each station can be used only once?
3. What changes if the goal is one given cell of the last column?
4. What changes if the memory has no limit?
5. How would you find a program that uses the fewest moves?
6. Does more memory help in every case?

## Assumptions

1. **Center:** The start is row `rows // 2` and column `columns // 2`. An obstacle on that cell raises `ValueError`.
2. **Goal:** Any cell of the last column counts. The drive ends at the first arrival, even in the middle of a cycle.
3. **Start in the last column:** The vehicle has already arrived, so `drive` returns 0 and any program is valid.
4. **Edges:** A move off the grid is a failure, like a move into an obstacle.
5. **Refuel place:** Refuel adds fuel only on a station cell. On any other cell it does nothing, and it still uses its memory slot.
6. **Refuel cost and reuse:** Refuel uses no fuel. A station never runs dry, and two refuels in a row on it add 100 units.
7. **Tank cap:** The tank has no cap by default.
8. **Empty tank:** A move needs at least 1 unit before it starts. A vehicle may arrive with 0 units, and it may stand on a station with 0 units and refuel.
9. **Program length:** The answer holds exactly `memory` commands. Slots after the arrival can hold any command.
10. **Several answers:** Any working program is accepted.
11. **No answer:** The functions return `None` when no program works.
12. **Bad input:** An empty or ragged grid, an unknown character or command, an empty program, a memory below 1 and a negative fuel amount all raise `ValueError`. A capacity below the starting fuel does too.
