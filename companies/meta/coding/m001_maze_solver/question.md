# m001: Maze solver on an existing codebase, with gates, keys, doors and bombs

**Kind:** coding | **Topic:** shortest paths and grid search | **Difficulty:** medium | **Roles:** SWE, MLE, Infra Eng, Research Scientist | **Level:** E5 and level 6 | **Round:** phone screen and AI-enabled coding (60 minutes) | **Reported:** May 2026, Aug 2026, Sep 2026 | **Mentions:** 26

**Source:** a reported Meta interview (May, Aug and Sep 2026). The reports describe the parts in short summaries. They do not include the real starter code or the hidden tests, so the starter snippets and the function names below are mine.

## Problem

You receive a small Python project that solves grid mazes. It has a solver file, a printing helper and a test folder. You work through four or five parts in 60 minutes, and each part builds on the one before it.

**The maze:** The maze is a list of strings of equal length. A cell is a pair (row, column), counted from 0. One move goes one cell up, down, left or right. A move cannot leave the maze or enter a wall.

| Symbol | Meaning | Used from |
| --- | --- | --- |
| `S` | the single start | part 1 |
| `E` | the single exit | part 1 |
| `#` | a wall | part 1 |
| `.` | open floor | part 1 |
| `*` | the mark that the printer draws on the path | part 1, output only |
| `>` and `<` | gates | part 3 |
| `a` to `f` | keys | part 4 |
| `A` to `F` | doors, except that `E` is the exit | part 4 |
| `@` | a bomb (the reports do not name the symbol, so this one is mine) | part 5 |

**Part 1, fix the printer (AI is usually not allowed):** The printer draws the path over the maze, and the output is wrong. The start and exit symbols must stay visible. My version of the broken code is below. Write `render_path(grid, path)`, which returns the printed rows.

```python
def render_path(grid, path):
    canvas = [list(row) for row in grid]
    for row, col in path:
        canvas[row][col] = "*"
    return ["".join(row) for row in canvas]
```

**Part 2, fix the search:** The solver should return the fewest moves from `S` to `E`, or -1 when no route exists. On some mazes it never returns. Find out why, and fix it. My version of the broken code is below, where `find` and `open_neighbors` work correctly. Write `min_steps(grid, target="E")`. One report uses `T` for the exit, so the exit symbol is a parameter.

```python
def min_steps(grid):
    start, end = find(grid, "S"), find(grid, "E")
    waiting = [(start, 0)]
    while waiting:
        cell, steps = waiting.pop(0)
        if cell == end:
            return steps
        for neighbor in open_neighbors(grid, cell):
            waiting.append((neighbor, steps + 1))
    return -1
```

**Part 3, add gates:** A gate decides the direction of the next move. From a `>` cell the next move must go right, and from a `<` cell it must go left. Write `get_neighbors(grid, cell, forced=True)`, which lists the reachable cells as up, down, left, right. Then write `min_steps_with_gates(grid, forced=True)`.

**Part 4, add keys and doors:** Entering a lowercase cell picks up that key. An uppercase door can be entered only while you hold the matching key. Gates still work. Write `min_steps_with_keys(grid)`. Also write `find_route(grid, radius=2, shape="square")`, which returns the cells of one shortest route under all the rules, or `None`. The printer can then draw it.

**Part 5, add bombs (reported since April 2026):** Stepping on a bomb destroys the walls near it. Write `get_affected_area(height, width, cell, radius=2, shape="square")`, which lists the cells that the blast reaches, top row first and left to right. Then write `min_steps_with_bombs(grid, radius=2, shape="square")`, which returns the fewest moves with every rule active.

All functions that count moves return -1 when the exit cannot be reached. Malformed input raises `ValueError`.

## Examples

**From the source, plain maze with exit `T`:**

- Rows `S..`, `##.`, `..T` give 4.
- Rows `S#`, `#T` give -1.

**From the source, maze of digits (see Variants):**

- Rows `0001`, `1101`, `0000` with start (0, 0) and target (2, 3) give 5. One shortest route is (0,0), (0,1), (0,2), (1,2), (2,2), (2,3).

**From the source, described without a full grid:** One candidate had an 8 by 10 maze with rows in the style of `S.....#...E`. The path mark hid the `S`, a leftward move from `>` was not allowed, the letter pairs were `a`/`A` and `b`/`B`, and one bomb cleared a 5 by 5 block of walls when it was stepped on. The sample row has 11 characters, so it cannot be an exact row of a maze that is 10 wide.

**Mine:**

| Part | Rows | Result | Reason |
| --- | --- | --- | --- |
| 1 | `S..`, `##.`, `..E` with path (0,0), (0,1), (0,2), (1,2), (2,2) | `S**`, `##*`, `..E` | `S` and `E` stay visible |
| 3 | `S>E` | 2 | the gate points at the exit |
| 3 | `S<E` | -1 | the gate sends you back to the start |
| 3 | `S<E`, `...` | 4 | you go around the gate |
| 4 | `a.S.A.E` | 8 | you fetch the key first and then turn back |
| 4 | `SAE` | -1 | no key exists |
| 5 | `S@##E` | 4 | both walls are within 2 columns of the bomb |
| 5 | `S@###E` | -1 | the third wall is 3 columns away |
| 5 | `@S#E` | 4 | the wall stays down after you leave the bomb |

## Constraints

- One report allows up to 100 rows and 100 columns for keys and doors, with at most 6 kinds of key.
- One report allows up to 2000 rows and 2000 columns for the plain maze with exit `T`.
- One report allows up to 1000 rows and 1000 columns for the maze of digits, where start and target are guaranteed to be open.
- No report limits the number of bombs or the total number of moves.
- These limits come from written-up question cards and not from the interviewers, so ask for the real ones.

## Variants

1. **Maze of digits (senior Android screen, Sep 2026):** `0` is open and `1` is a wall. The start and target are given as coordinates. Write `min_steps_binary(maze, start, target)`. The candidate only called it a common maze solver, so the exact format is not confirmed.
2. **Softer gates:** The example in the source only says that a leftward move from `>` is forbidden. Under that reading, a gate blocks the opposite direction and allows the other three moves. Pass `forced=False` for this rule.
3. **Blast shape:** The common shapes are a square that reaches 2 cells in every direction, diagonals included, and a plus sign that reaches 1 cell. Pass `shape="square"` or `shape="plus"` with a radius.
4. **Energy in place of bombs:** Every cell has an energy cost, and you want the smallest total cost to reach the exit. Write `min_energy(costs, start, target)`, where `None` is a wall.
5. **Second maze in one round (level 6 MLE, May 2026):** The round had two maze problems, and the report does not describe either one further.

## Follow-ups

The source supports the first two and the fourth. The rest are my own guesses at natural next questions.

1. Explain every piece of code that the AI assistant wrote.
2. When does a bomb go off (on entry, on exit, or next to it), and do the walls stay down?
3. Can a shortest route in part 4 pass through the same cell twice? What does that mean for your code?
4. A test in the starter project still fails after a sound fix. What do you do?
5. What happens to your solution when the maze has many bombs?
6. How would the answer change if the walls came back after one move?
7. The plain maze has 2000 rows and 2000 columns. What do you change?

## Assumptions

1. **Exit against door:** `E` is the exit, so there is no door for key `e`. The key is allowed on the floor and has no effect. The report lists both meanings and does not resolve them.
2. **Printer:** The mark covers every path cell except `S` and `E`, so it also covers keys, doors, gates, bombs and destroyed walls. A repeated cell is drawn once. A path cell outside the maze raises `ValueError`. The printer does not check that the path is connected. One report also mentions malformed output in the style of a diff, but gives no detail, so I leave it out.
3. **Gates:** A gate limits the move out of its cell. It can be entered from any side. A gate that points at a wall or at the border is a dead end.
4. **Keys:** Picking up is automatic, keys are never used up, and a key opens every door with its letter. A door without a key in the maze acts like a wall.
5. **Bomb trigger:** A bomb goes off when you enter its cell. Being next to it does nothing.
6. **Blast:** The blast changes walls only. Doors, keys, gates and other bombs survive, and walls do not shield what is behind them. A cell at a distance of exactly the radius is reached. Radius 0 reaches only the bomb's own cell. The default is radius 2 with the square shape.
7. **After the blast:** Destroyed walls stay open for the rest of the walk. The bomb's cell stays walkable, and entering it again changes nothing.
8. **Zero moves:** `S` and `E` are different cells, so an answer in the letter mazes is at least 1. In the digit and energy variants, equal start and target give 0.
9. **Energy:** You pay a cell's cost each time you enter it. You do not pay for the start cell at the beginning. Costs are whole numbers and are at least 0.
10. **Bad input:** An empty or ragged maze, an unknown symbol, a missing or repeated `S` or exit, a coordinate outside the maze (negative ones included), and a start or target on a wall raise `ValueError`. Each part accepts only the symbols introduced up to that part. The helpers `render_path` and `get_neighbors` are exceptions, because they assume a valid maze. They do not check the symbols or count `S` and `E`. They still reject an empty or ragged maze and a cell outside it, and `get_neighbors` also rejects a wall cell.
11. **Input format:** The functions take rows that are already parsed. Some cards read the size and the rows from standard input.
12. **Ties:** Any shortest route is a correct result of `find_route`.
