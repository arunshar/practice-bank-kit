# s085: Fewest moves in a grid when one move covers up to k cells

**Metadata:** kind coding | topic shortest paths and grid search | role Software Engineer | level Principal position (exact level not known) | phone screen | reported Jun 2026 | difficulty untagged | 1 mention

**Source:** This is a reported Microsoft interview (Jun 2026). The candidate's own report is one line. It says that the task was a standard grid search with a limit `k`, and that one move could apparently cover up to `k` steps. The full statement below follows the written-up version on the same source, so its details are not confirmed by the candidate.

## Problem

You are given a grid with `n` rows and `m` columns. A `.` cell is free, and a `#` cell is an obstacle. You also receive an integer `k`, a start cell `(sx, sy)` and a target cell `(tx, ty)`. The coordinates are 1-indexed.

One move works as follows:

- You choose one of the four directions: up, down, left or right.
- You travel between 1 and `k` cells in that direction.
- The move may not leave the grid, enter an obstacle or jump over an obstacle.

Return the smallest number of moves that takes you from the start to the target. Return `-1` when the target cannot be reached.

**Function form:** `min_moves(grid, k, start, target)` takes the grid as a list of strings and the two cells as pairs.

**Text form:** `min_moves_from_text(text)` takes the same data as text. The first line is `n m k`, the next `n` lines are the grid rows, and the last line is `sx sy tx ty`.

## Examples

**Example 1 (from the source):** You go right from (1,1) to (1,3), and then down to (3,3).

```
3 3 2
...
...
...
1 1 3 3
->  2
```

The other examples are mine.

**Example 2:** This is the same grid with `k = 1`, so each move covers one cell.

```
grid = ["...", "...", "..."], k = 1, start = (1,1), target = (3,3)  ->  4
```

**Example 3:** The obstacles force a detour through the bottom row.

```
grid = [".#.", ".#.", "..."], k = 2, start = (1,1), target = (1,3)  ->  3
```

**Example 4:** A column of obstacles cuts the grid in two, and a large `k` does not help.

```
grid = [".#.", ".#."], k = 5, start = (1,1), target = (1,3)  ->  -1
```

**Example 5:** You go up to (1,1), and then right to (1,3).

```
grid = ["...", "..#"], k = 2, start = (2,1), target = (1,3)  ->  2
```

**Example 6:** The start is also the target.

```
grid = ["."], k = 1, start = (1,1), target = (1,1)  ->  0
```

## Constraints

These limits come from the source:

- `1 <= n, m <= 1000`
- `1 <= k <= 1000`
- Every cell is `.` or `#`.
- The start and the target are inside the grid, and both are free.

## Variants

The source shows no variant. I added these three, because they test the wording of the move rule or extend the output.

1. **Return the route:** `shortest_route` returns the cells where the moves of one best route begin and end, from the start to the target. It returns `None` when no route exists.
2. **Turns inside a move:** The candidate's one line could also mean that a move is up to `k` single steps that may change direction. `min_moves_with_turns` answers that reading. In the open 3 by 3 grid from corner to corner, the answer is 2 for `k = 3` and 1 for `k = 4`.
3. **Jumping allowed:** `min_moves_jumping` lets a straight move pass over obstacles, but the move must end on a free cell in the grid. For `grid = [".#."]` from (1,1) to (1,3), the answer is 1 for `k = 2` and `-1` for `k = 1`.

## Follow-ups

The source shows no follow-up. These are mine.

1. Your loop looks like `n * m * k` work. Can you give a tighter bound for your code?
2. What happens when `k = 1`, and when `k` is larger than the grid?
3. How would you answer many targets for one fixed start?
4. What changes when a move of length `L` costs `a + b * L`, with positive `a` and non-negative `b`?
5. What changes when the piece does not choose its distance, and slides until something stops it?
6. What changes when diagonal moves are also allowed?

## Assumptions

- **Coordinates:** The first number is the row and the second is the column, although the names are `sx` and `sy`. The source's written solution reads them this way.
- **Move shape:** A move is one straight segment. Variant 2 covers the other reading.
- **Move length:** Both 1 and `k` are allowed lengths. A move of length zero does not exist.
- **Start equals target:** The answer is 0.
- **Obstacles and edges:** A move may stop next to an obstacle or an edge. There is no wrap-around.
- **Jumping variant:** Each obstacle that the move passes over counts toward its length.
- **Ties:** Several best routes can exist, and `shortest_route` may return any of them.
- **Limits:** The code does not enforce the upper limit of 1000 for `n`, `m` or `k`.
- **Bad input:** These cases raise `ValueError`: an empty grid, an empty row, rows of different lengths, another cell character, a `k` that is below 1 or not an integer, and a start or target that is outside the grid, blocked or not a pair of integers. Booleans are rejected too.
- **Bad text:** Numbers in the text form use only the ASCII digits 0 to 9. Blank lines are ignored. A wrong count of lines, cells or numbers raises `ValueError`.
- **Side effects:** The input grid is not changed.
