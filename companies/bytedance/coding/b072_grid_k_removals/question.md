# b072: Grid shortest path with k obstacle removals

**Metadata:** kind coding | topic shortest paths and grid search | role SWE (Growth team) | level untagged | first round, 45 minute slot | reported month not shown | difficulty medium | 1 mention

**Source:** This is a reported ByteDance interview (month not shown). Only a short summary was available. It named a shortest path in a grid, a follow-up with up to k removals, and little else. The rest of this statement follows the usual form of the problem.

## Problem

You are given a rectangular grid with `rows` rows and `cols` columns. A cell that holds `0` is free, and a cell that holds `1` is an obstacle.

A walker starts in the top-left cell and wants to reach the bottom-right cell. One step moves the walker to the cell directly above, below, left or right, and the walker may not leave the grid.

1. **Base question:** Obstacles block the walker. Return the smallest number of steps, or `-1` when the target cannot be reached.
2. **Extended question:** You also receive an integer `k`. The walker may remove at most `k` obstacles and then use those cells as free cells. Return the smallest number of steps, or `-1` when `k` removals are not enough.

## Examples

The source shows no example. All of the examples below are mine.

**Example 1:** A detour is not needed here, because the free route is already as short as possible.

```
grid = [[0, 0, 0],
        [1, 1, 0],
        [0, 0, 0]]
k = 0  ->  4
```

**Example 2:** The target is cut off until one obstacle is removed.

```
grid = [[0, 1],
        [1, 0]]
k = 0  ->  -1
k = 1  ->  2
```

**Example 3:** Column 5 is a solid wall, so every route needs at least one removal.

```
grid = [[0, 1, 0, 0, 0, 1, 0],
        [0, 1, 0, 1, 0, 1, 0],
        [0, 0, 0, 1, 0, 1, 0]]
k = 0  ->  -1
k = 1  ->  12
k = 2  ->  8
```

**Example 4:** The start is also the target.

```
grid = [[0]], k = 0  ->  0
```

## Constraints

The source gives no limits. The usual form has these limits, and the solution does not depend on them:

- `1 <= rows, cols <= 40`
- `0 <= k <= rows * cols`
- Every cell is `0` or `1`.

## Variants

The source shows no variant. I added these two, because an interviewer can reach them in one step from the main question.

1. **Return the route:** Return the cells of one shortest route instead of its length, or `None` when no route exists.
2. **Fewest removals:** Ignore the number of steps. Return the smallest number of obstacles that must be removed to connect the start to the target.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. Allow up to `k` obstacles to be removed along the path.
2. What happens when `k` is very large?
3. How do you report the shortest length for every budget from 0 to `k`?
4. What changes when free cells have different positive costs to enter?
5. Could you search faster in practice on a large grid?

## Assumptions

- **Length:** The answer counts steps, so a route through `c` cells has length `c - 1`. An interviewer who counts cells gets the same answer plus one.
- **Base question:** The source does not say whether the first question has obstacles. I assume that they are present and that they block the walker. On a grid with no obstacles the answer is always `rows + cols - 2`. It equals the extended question with `k = 0`.
- **Moves:** There are four directions, and diagonal moves are not allowed.
- **Start and target:** Either one may be an obstacle, and removing it uses one unit of `k`. When both are the same cell, it is counted once.
- **Single cell:** A grid with one free cell has answer 0. A grid with one obstacle has answer 0 when `k >= 1` and `-1` when `k = 0`.
- **Budget:** `k` is a maximum, so unused removals are fine. The budget is spent only on obstacles that the route enters.
- **Ties:** Several shortest routes can exist. The route variant may return any of them, and it does not promise to use the fewest removals among them.
- **Bad input:** An empty grid, an empty row, rows of different lengths, a cell other than the integers 0 and 1, and a `k` that is negative or not an integer all raise `ValueError`. Booleans are rejected too.
- **Side effects:** The input grid is not changed.
