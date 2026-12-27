# g063: Rotten oranges and multi-source BFS (taxis), with a signal-propagation variant

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE, MLE | level not stated | round onsite coding and phone screen, 40 minutes | reported Sep 2026 (last asked 2026-09-08) | mentions 1 | difficulty medium

**Source:** a reported Google interview (Sep 2026). The record describes it as a variant of two classic grid problems, "01 matrix" and "rotting oranges".

## Problem

You get a rectangular grid. Some cells are sources, such as taxis, rotten oranges or gates. Some cells may be walls that nothing can cross. Movement goes one cell up, down, left or right per step.

For every other open cell, compute the number of steps to the nearest source. In the rotting-oranges form, a rotten orange spoils each fresh neighbor once per minute. You must return the number of minutes until no fresh orange remains, or -1 if some fresh orange can never spoil.

## Examples

**Rotting oranges:** The grid uses 0 for empty, 1 for fresh and 2 for rotten.

```
[[2,1,1],
 [1,1,0],
 [0,1,1]]   ->  4
```

The bottom-right orange spoils last, at minute 4.

**Taxi form:** The grid uses 1 for a taxi, 0 for open road and -1 for a wall. Each road cell gets its distance to the nearest taxi.

```
[[1, 0, 0],          [[0, 1, 2],
 [0,-1, 0],    ->     [1,-1, 1],
 [0, 0, 1]]           [2, 1, 0]]
```

## Variants

**Signal propagation:** A city grid holds signal sources `S`, blockers `B`, empty cells `.` and targets `T`. Every source starts emitting at time 0. In each time unit a signal moves one cell up, down, left or right, and it cannot enter a blocker. Return the earliest time at which every target holds a signal, or -1 if some target can never be reached.

```
["T.S..T",
 "BBBB.B",
 "T....."]   ->  8
```

The bottom-left target is the slowest, because the signal must go around the blocker row through column 4. This grid is an illustration built for this bank, since the record gives no signal example.

## Follow-ups

1. Sources move or appear and disappear over time. Compare recomputing the whole field on a schedule with updating it incrementally.
2. In the signal variant, you may destroy at most one blocker. Choose the blocker that minimizes the time for every target to get a signal. With the grid above, removing the blocker at row 1, column 0 gives 4.

**Assumptions:**

- Movement is four-directional, and every step costs exactly one time unit.
- In the rotting form, empty cells (0) stop the spread. A grid with no fresh orange returns 0, even when it has no rotten orange.
- In the taxi form, walls and road cells that no taxi can reach get -1. Taxi cells get 0.
- In the signal variant, sources and targets are open cells. A grid with no targets returns 0, and a grid with targets but no sources returns -1.
- In follow-up 2, one removed blocker is shared by all targets. Removal is optional, so the answer is never worse than the no-removal answer.
- In follow-up 1, a source can only sit on an open cell. Adding a source on a wall is ignored.
- Grids are small enough to hold in memory, about $10^6$ cells at most.
