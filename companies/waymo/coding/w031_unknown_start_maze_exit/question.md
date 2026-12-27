# w031: One move sequence that works from every start cell

**Kind:** coding | **Topic:** shortest paths and grid search | **Role:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** May 2026 | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported Waymo interview (May 2026). The source gives the rules and solving notes. It gives no worked example, no size limits and no follow-up questions, so those parts below are mine.

## Problem

A maze is a list of equal-length strings. The character `#` is a wall, `.` is an empty cell, and `E` is the only exit. Every empty cell has a path to `E`.

A robot stands on an empty cell, but nobody tells you which one. It accepts the commands `U`, `D`, `L` and `R`, and each command moves it one cell up, down, left or right. When the next cell is a wall or lies outside the maze, the robot stays where it is and the command is used up.

The robot reports nothing back. You must write down the whole list of commands before it starts.

Return one string of commands that leaves the robot on `E` after the last command, whichever empty cell it started from. You may assume that such a string exists.

Write these functions:

- `shortest_universal_sequence(maze)` returns a shortest such string.
- `is_universal_sequence(maze, commands)` says whether a given string works.
- `final_cell(maze, start, commands)` returns the `(row, column)` where a robot from `start` ends.

The section on variants adds optional arguments and one more function.

## Examples

The source has no example with data. It only suggests that you trace a 3 x 3 maze by hand with two start cells and one exit. I wrote all of the examples below, and Example 2 follows that suggestion.

**Example 1:**

```
Maze:    .E.
Output:  LLR
```

A robot on the left cell stays, stays again, and then moves right onto `E`. A robot on the right cell moves to `E`, then to the left cell, and then back to `E`. No string of two commands works. `RRL` is also correct.

**Example 2:**

```
Maze:    .#.
         ...
         #E#
Output:  DLDRD
```

The table traces two of the start cells. Rows and columns count from 0, and the exit is (2,1).

| Start | D | L | D | R | D |
|---|---|---|---|---|---|
| (0,0) | (1,0) | (1,0) | (1,0) | (1,1) | (2,1) |
| (0,2) | (1,2) | (1,1) | (2,1) | (2,1) | (2,1) |

**Example 3:**

```
Maze:    ...
         ...
         ..E
Output:  DDRR
```

**Example 4:**

```
Maze:    ...
         .E.
         ...
Output:  UUDLLR
```

**Example 5:**

```
Maze:    ...
         .#.
         .E.
Output:  UULLDDR
```

Each output is one of several shortest answers, and any shortest string is accepted.

## Constraints

The source states no limits. I use these limits for practice:

- For the shortest string, the maze has at most about 25 open cells.
- For the large-maze variant, the maze has at most about 500 open cells.
- The maze has at least one cell and exactly one `E`.

## Variants

The source reports no variants. Variant 1 comes from its solving notes, and the other two are mine.

1. **Large maze:** Write `universal_sequence_for_large_maze(maze)`. The string must work, but it need not be shortest. It may have at most $n^3$ commands, where $n$ counts the open cells with `E` included.
2. **Known candidate starts:** Both solvers and the checker take `starts`, a collection of `(row, column)` cells. The robot is on one of them. The list may include `E`.
3. **Robot stops at the exit:** With `stop_at_exit=True`, the robot stays on `E` as soon as it gets there and ignores later commands. The shortest solver, the checker and `final_cell` support this. For Example 1 the answer drops to two commands, such as `LR`.

## Follow-ups

The source reports no follow-ups. I expect these questions:

1. Can you prove that a valid string exists for every maze that meets the rules?
2. How would you make the shortest search faster?
3. Can you bound the length of the string for the large maze?
4. What changes when many robots stand in the same maze and all hear the same commands?
5. What changes when the robot tells you after each command whether it was blocked?
6. What if a command can fail silently, so that the robot sometimes stays where it is?
7. How would you test the code when many answers are correct?

## Assumptions

- **Passing over the exit:** The source does not say whether the robot stops when it reaches `E` early. I treat `E` as a normal cell, so the robot can leave it again. Only the position after the last command counts. Variant 3 covers the other reading.
- **Shortest or any:** The source asks only for a string that works, and its notes describe both a shortest answer and a longer one. The base function returns a shortest string.
- **Ties:** Any shortest string is accepted.
- **Start on the exit:** By default the robot starts on a `.` cell, so `E` is not a start. This choice can change the answer. For the maze `##.#`, `..E.`, `..##`, the shortest length is 5, and it becomes 6 when `E` is also a start.
- **Empty answer:** Return `""` when there is no start cell, or when `E` is the only one.
- **Repeated starts:** A repeated cell in `starts` counts once.
- **Bad input:** Raise `ValueError` for an empty maze, rows of unequal length, an unknown character, zero or several exits, and an empty cell that cannot reach `E`. Do the same for a start that is a wall or lies outside, which includes negative indices, and for a command outside `UDLR`.
