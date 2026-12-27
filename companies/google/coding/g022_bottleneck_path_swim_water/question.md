# g022: Path that minimizes the maximum cell (Swim in Rising Water family), with safety and mouse-and-cat variants

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level L4 (the mouse-and-cat version was an L4 phone screen) | round onsite coding and an L4 phone screen | reported Sep 2026, last asked Sep 2026 | mentions 1 | difficulty medium (graph, heap)

Sources: a reported Google interview (Sep 2026).

## Problem

You receive a rectangular grid of integer heights, a start cell and an end cell. From any cell you may step to the neighbor above, below, left or right. The cost of a path is the largest height among all cells on it, and the start and end cells count. Return the smallest cost that any start-to-end path can achieve.

This is the bottleneck-path family. The best-known member is Swim in Rising Water, where the start is the top-left corner and the end is the bottom-right corner.

## Examples

**Example 1:** The grid has five rows, `[0, 1, 2, 3, 4]`, `[24, 23, 22, 21, 5]`, `[12, 13, 14, 15, 16]`, `[11, 17, 18, 19, 20]` and `[10, 9, 8, 7, 6]`. The start is `(0, 0)` and the end is `(4, 0)` in (row, col) form, which is the bottom-left cell with height 10. The answer is `16`. One optimal path runs along the top row to 4, drops to 5 and 16, and then walks left along row 2 to 12, then 11 and 10.

**Example 2 (corner to corner):** On the same grid, from `(0, 0)` to `(4, 4)`, the answer is also `16`. On the grid `[[0, 2], [1, 3]]` from the top-left to the bottom-right, the answer is `3`, because the end cell itself has height 3.

The source text ends after Example 1, so the examples beyond it were built for this bank.

## Variants

1. **Weighted graph with safety values:** You receive an undirected graph whose edges each carry a safety value, plus a start node, an end node and a safety threshold. Only edges whose value stays under the threshold may be used. Among the usable start-to-end paths, find the one whose largest edge value is smallest, and return that value. Return -1 when no usable path exists. The reported wording of this objective was ambiguous, and this bank reads it as a min-max path over the edges that pass the threshold. The candidate should confirm that reading and ask whether the threshold test is strict or inclusive.
2. **Mouse and cat (L4 phone screen):** The grid is N by N. It holds a mouse start `S`, a piece of cheese `T`, impassable water cells and land cells. The warm-up asks whether the mouse can reach the cheese at all, moving in four directions over land. The main question adds a single cat `C`. Each cell's danger is its Manhattan distance to the cat. Find the path from `S` to `T` that makes the smallest cat distance along it as large as possible, and return that value. The objective is flipped to max-min, but the bottleneck structure is the same.

## Follow-ups

1. **Network Delay Time:** You receive a directed graph with nonnegative edge weights, the node count and a source node. A signal leaves the source at time 0 and travels along edges. Return the time when the last node receives the signal, which is the largest shortest-path distance from the source. Return -1 when some node is unreachable.
2. **Why Dijkstra works here:** The interviewer may ask you to justify Dijkstra for a max-along-path cost, since the textbook proof uses sums.
3. **Second approach:** Binary search on the answer with a BFS or DFS reachability check also works. Be ready to compare it with the heap solution.
4. **Testing:** Be ready to test a start equal to the end, a disconnected graph and edge values exactly at the threshold.

## Assumptions

**Assumptions:**

- The grid is rectangular with at least one cell when it is not empty. An empty grid returns -1.
- Heights are arbitrary integers. They may be negative, repeated or very large, and the code does not require a permutation of 0 to N squared minus 1.
- The cost includes the start cell and the end cell. When the start equals the end, the answer is that cell's height.
- A start or end outside the grid raises `ValueError`.
- In the safety variant, edges are undirected and nodes are numbered 0 to n-1. The threshold test is strict by default (value < threshold), and a flag switches it to inclusive. When the start equals the end, the answer is 0 because no edge is needed.
- In the mouse-and-cat variant, the grid uses `S`, `T`, `C`, `#` for water and `.` for land. Distance to the cat is geometric Manhattan distance, so water does not change it. Every cell on the path counts, `S` and `T` included. The cat cell is walkable with distance 0. The function returns -1 when the cheese is unreachable, and it raises `ValueError` when there is no cat.
- In Network Delay Time, nodes are numbered 1 to n and edges are directed triples `(u, v, w)` with `w >= 0`. Self-loops and parallel edges are allowed.
