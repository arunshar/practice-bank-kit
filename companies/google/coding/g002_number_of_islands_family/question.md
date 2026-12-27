# g002: Number of Islands family (static count, streaming add-land, lakes, diagonal and satellite variants)

**Metadata:** kind coding | topic graph traversal and union-find | roles SWE, MLE, Frontend, FDE | level intern, new grad, L4, senior frontend | round phone screen, onsite coding, virtual onsite coding (40-minute slot) | reported Dec 2025 to Oct 2026, last asked 19 Oct 2026 | mentions 4

Sources: a reported Google interview (Apr 2026 to Jun 2026, new grad), a reported Google interview (May 2026 to Jul 2026, frontend loop), a reported Google interview (2026, L4), and a reported Google interview (Oct 2026, FDE). The source links 6 related reports. That number covers every month, so it is not comparable with the mention count, which covers only the Aug to Oct 2026 window. The oldest link is an intern onsite from Dec 2025.

## Problem

You receive a rectangular grid in which every cell is either land or water. Two land cells belong to the same island when you can walk from one to the other through land cells, and each step moves up, down, left or right. Return the number of islands in the grid.

Interviewers accept DFS, BFS or Union-Find for this base question. They then push on with one or more follow-ups, so the static count should be finished quickly.

## Examples

**Example 1:** The grid `[[1,1,0,0],[1,1,0,0],[0,0,1,1],[0,0,1,1]]` has two 2 by 2 blocks of land, so the answer is `2`.

**Example 2 (streaming):** Start with an all-water grid and add land at `[0,0]`, then `[0,1]`, then `[1,1]`. The counts after each addition are `[1, 1, 1]`, because each new cell touches the island that already exists.

**Example 3 (diagonal):** With eight-way connectivity, the grid `[[1,1,0],[0,1,0],[0,0,1]]` gives `1`. The cell at (2,2) joins through its diagonal neighbor (1,1).

**Example 4 (diagonal):** With eight-way connectivity, the grid `[[1,0,0],[0,1,0],[0,0,1]]` gives `1`, because the three cells form one diagonal chain. With four-way connectivity the same grid gives `3`.

## Variants

1. **Diagonal connectivity (frontend virtual onsite):** Cells also connect through their four diagonal corners, so each cell has up to eight neighbors. The grid can be as large as 1000 by 1000, and the solution must not crash from recursion depth. That rules out naive recursive DFS in Python.
2. **Lightly modified new-grad version:** One new-grad phone round used island counting with small changes that the report did not describe. The candidate should confirm the connectivity rule and the definition of an island before coding.
3. **Satellite image version (L4):** The grid is a satellite image where `"X"` marks land and `"."` marks water. The candidate also receives a coordinate (r, c). Part 1 is a BFS over connected regions in the island-counting style.
4. **FDE GenAI DSA round:** The static count opened the round, and the streaming add-land follow-up came right after it.

## Follow-ups

1. **Streaming add-land:** The grid starts as all water. Land cells arrive one at a time, and you must report the island count after each arrival.
2. **Lakes:** Count the inland lakes. The full text of this follow-up was not available, but its preparation tip says that a water region touching the grid border is not a lake. This bank therefore treats a lake as a connected water region that does not touch the border.
3. **Union-Find rewrite:** After a working BFS, rewrite the solution with Union-Find. In one onsite this rewrite was required explicitly, and it used up the rest of the time.

## Assumptions

**Assumptions:**

1. The base problem uses four-way connectivity. The diagonal variant switches to eight-way connectivity through a flag.
2. An empty grid, or a grid with zero columns, has zero islands and zero lakes.
3. The grid is rectangular. Land is the integer `1` in the base problem and the string `"X"` in the satellite version. The code takes a `land` value so both encodings work.
4. Lake water connects four-way, which matches the base connectivity. A water region that touches any border cell is open sea and is not a lake. Every water region that does not touch the border is fully enclosed by land, so it counts as one lake regardless of its size.
5. In the streaming follow-up, the grid size `m` by `n` is known in advance. Adding a cell that is already land is legal and leaves the count unchanged. A position outside the grid raises a `ValueError`.
6. In the satellite version, the coordinate (r, c) asks for the size of the land region that contains that cell. A water cell returns `0`. The interviewer may instead want a yes or no answer ("is this cell land?") or the cells of the region, and both follow directly from the same BFS. The solution also exposes the cell set.
7. The solution may not modify the input grid. A mutating version that overwrites visited land is a fine space optimization, but only when the interviewer allows it.
