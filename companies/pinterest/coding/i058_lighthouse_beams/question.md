# i058: Cells lit by lighthouse beams on a grid

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding, 60 minutes | **Reported month:** Mar 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Pinterest interview (Mar 2026). Only a short summary of the task was available. It gave no input format, no examples and no size limits.

## Problem

You have a two-dimensional grid with some walls. Some cells hold lighthouses. Each lighthouse shines beams in one or more directions. Each beam keeps one heading, and a wall or the edge of the grid ends it. Your job is to report every cell that any beam reaches.

The task leaves the direction format open on purpose. You are expected to ask about it, and also about reflection, rotation and corner behavior.

The signature used for practice is `lit_cells(grid, lighthouses)`.

- `grid` is a list of equal-length strings. The character `.` is an open cell and `#` is a wall. Row 0 is the top row.
- `lighthouses` is a list of `(row, col, directions)`. The `directions` value is a non-empty list of names from `N`, `NE`, `E`, `SE`, `S`, `SW`, `W`, `NW`.
- The result is a list of `(row, col)` tuples, sorted and without repeats.

## Examples

The source shows no examples. All examples below are our own.

**Example 1:** A wall stops one beam.

```text
grid = [".....",
        "..#..",
        ".....",
        "....."]
lighthouses = [(1, 0, ["E", "S"])]
output      = [(1, 0), (1, 1), (2, 0), (3, 0)]
```

**Example 2:** Beams cross, and one beam passes through another lighthouse.

```text
grid = ["...", "...", "..."]
lighthouses = [(1, 0, ["E"]), (0, 1, ["S"]), (1, 1, ["E"])]
output      = [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)]
```

**Example 3:** A diagonal beam meets two walls at a corner.

```text
grid = [".#",
        "#."]
lighthouses = [(0, 0, ["SE"])]
output      = [(0, 0), (1, 1)]
```

## Constraints

- The source states no size limits.
- For practice, assume a grid of up to $1000 \times 1000$ cells and up to $10^5$ lighthouse entries.
- Invalid input raises `ValueError`.

## Variants

The source names these as possible extensions. None is confirmed as part of the reported question. The exact rules are our own.

1. **Reflection:** `lit_cells_with_mirrors(grid, lighthouses)`. The grid may also hold the mirrors `/` and `\`.
2. **Rotation:** `lit_cells_at_time(grid, lighthouses, time)` and `first_time_lit(grid, lighthouses, target)`. Every beam turns 90 degrees clockwise at each time step.
3. **Merging and cycles:** Beams may join the same path or return to where they have been. Your program must still finish.

Mirror example (our own). The first row is shown as it looks, not as a Python literal.

```text
grid rows:  ..\
            ...
            ...
lighthouses = [(0, 0, ["E"])]
output      = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]
```

Rotation example (our own):

```text
grid = ["...", "...", "..."]
lighthouses = [(1, 1, ["N"])]
lit_cells_at_time(..., time=1)          = [(1, 1), (1, 2)]
first_time_lit(..., target=(2, 1))      = 2
first_time_lit(..., target=(0, 0))      = None
```

## Follow-ups

The source lists no interview follow-ups. It suggests asking these questions before you write code.

1. How are the directions encoded?
2. Is the lighthouse's own cell lit?
3. How do wall cells behave?
4. Do beams reflect?
5. Do lighthouses rotate?

Practice follow-ups of our own:

6. What changes when there are very many lighthouses?
7. What if walls are added or removed between queries?
8. What if the grid is huge but holds few walls and few lighthouses?

## Assumptions

Every item here is our own choice, because the source does not settle it.

- **Directions:** There are eight named directions. A four-direction task is a subset.
- **Own cell:** A lighthouse lights its own cell, even when every beam is blocked at once.
- **Walls:** A wall cell is never lit. The beam ends in the cell before it.
- **Edges:** A beam ends at the last cell inside the grid. It does not wrap around.
- **Corners:** A diagonal beam only checks the cell it enters. It passes between two walls that touch at a corner.
- **Other lighthouses:** A beam passes through them.
- **Placement:** A lighthouse must stand on a `.` cell. Two entries may share a cell, and their beams are combined.
- **Base rules:** The base problem has no reflection and no rotation. Mirror symbols are invalid there.
- **Mirrors:** A mirror cell is lit. A beam moving east turns north at `/` and south at `\`. A diagonal beam that runs along a mirror goes on unchanged, and one that hits it head on turns back.
- **Rotation:** Time is a whole number from 0. The given directions hold at time 0. Light travels at once, and walls do not move. The rotation variant has no mirrors.
- **Target:** A wall target returns None. A target outside the grid raises `ValueError`.
