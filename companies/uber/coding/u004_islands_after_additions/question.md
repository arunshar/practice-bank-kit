# u004: Count islands after each land addition

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE, SDE, and MLE on the shared page with u020 | level: SDE2 and L5a, the rest untagged | round: phone screen and onsite coding, 60 min | reported month: May, Jun and Sep 2026 (last asked 29 Sep 2026), and Apr 2026 for Variant 5 | mentions: 3 | difficulty: medium

**Source:** reported Uber interviews (May, Jun and Sep 2026). Two full question pages and three interview reports were available. The problem is well known as Number of Islands II (LC 305). The Jun 2026 report does not name this problem in the candidate's own text, so its round is not confirmed.

Variant 5 has its own question page, from a reported Uber interview (Apr 2026). That page lists a single report, last asked on 13 Apr 2026, in a phone screen for the SWE role, with medium difficulty. The problem is well known as Rotting Oranges (LC 994). It is a different question, so the 3 mentions above do not count it.

**Round context:** Some SDE2 phone screens ask for the plain island count on a finished grid first (u020) and then move to this version. In the May 2026 onsite, this was one of two coding problems.

## Problem

A map has $m$ rows and $n$ columns, and every cell is water at the start. You receive a list of positions. Each position `[r, c]` turns one cell into land, and the positions are applied in the given order.

An island is a group of land cells that are connected by steps up, down, left or right. After every position, report how many islands the map has at that moment.

Write `num_islands2(m, n, positions)`. It returns one count per position, in the same order. A position may name a cell that is already land. The map then stays the same, but the current count is still reported.

## Examples

**Example 1 (from the source):** `m = 3`, `n = 3` and `positions = [[0,0],[0,1],[1,2],[2,1]]` give `[1, 1, 2, 3]`.

The other examples are mine.

**Example 2:** Example 1 with `[1,1]` added at the end gives `[1, 1, 2, 3, 1]`.

**Example 3:** `m = 1`, `n = 3` and `positions = [[0,0],[0,0],[0,2],[0,1]]` give `[1, 1, 2, 1]`. The second position repeats the first one.

**Example 4:** `m = 3`, `n = 3` and `positions = [[0,2],[1,0]]` give `[1, 2]`.

**Example 5:** An empty list of positions gives `[]`.

## Constraints

The sources give different limits for $m$, $n$ and the number of positions $k$.

| Source | Map size | Positions |
| --- | --- | --- |
| Question page | $1 \le m, n \le 10^4$ and $m \cdot n \le 10^4$ | $0 \le k \le 10^4$ |
| May 2026 report | $1 \le m, n \le 10^5$ | $1 \le k \le 2 \cdot 10^5$ |
| Jun 2026 report | $1 \le m, n \le 10^4$ | $1 \le k \le 10^5$ |
| Sep 2026 report | $1 \le m, n \le 10^4$ | $1 \le k \le \min(10^5, m \cdot n)$ |

- Every position is inside the map, so $0 \le r < m$ and $0 \le c < n$.
- The May 2026 report says that $m \cdot n$ can be huge and that you must not build the whole grid. Solve for that case.

## Variants

1. **Largest island (from the source):** After each position, return the number of cells in the largest island. Write `largest_island_sizes(m, n, positions)`. Example 1 gives `[1, 2, 2, 2]`, and Example 2 gives `[1, 2, 2, 2, 5]`. The source says that this change decided several senior loops.
2. **Text input (from the source):** Write `solve_text(text)`. The input holds `m`, `n` and `k`, and then `k` lines with `r c`. Two reports put `m n k` on the first line, and one report puts `k` on its own line. The output is the counts, separated by spaces.
3. **One call at a time (mine):** Write the class `IslandMap(m, n)` with the methods `add_land(r, c)`, `count()` and `largest()`. The caller asks after any addition and does not know the later positions.
4. **Finished grid (from the source):** Write `num_islands(grid)`, where `grid` is a list of rows with the characters `1` for land and `0` for water. It returns the number of islands. Each side is between 1 and 100. Some interviewers name the data structure that they want here, so be ready to reuse the one from the main problem. The full entry for this version is u020.
5. **Rotting oranges (a full question of its own, from the source):** An interviewer may ask this without the island problem. A grid has $m$ rows and $n$ columns. Each cell holds `0` for an empty cell, `1` for a fresh orange or `2` for a rotten orange. Every minute, each fresh orange with a rotten orange directly above, below, left or right of it becomes rotten. Write `minutes_until_all_rotten(grid)`. It returns the smallest number of minutes until no orange is fresh, or `-1` when the rot cannot reach every fresh orange. The source names no function, so the name is mine.
   - **Limits (from the source):** Each side of the grid is between 1 and 10, and every cell is 0, 1 or 2.
   - **Example (from the source):** `[[2,1,1],[1,1,0],[0,1,1]]` gives `4`.
   - **Example (from the source):** `[[2,1,1],[0,1,1],[1,0,1]]` gives `-1`.
   - **Cases to test (from the source, with my grids):** In `[[0,2]]` no orange is fresh, so the answer is `0`. In `[[1,1]]` the oranges are fresh but none is rotten, so the answer is `-1`.
   - **Virus story (from the island sources):** These sources only mention that some loops tell a virus story in this style, and they do not state its full rules. I use the rules above, where `1` is a healthy cell and `2` is an infected cell, so the same function solves it. My example `[[2,1,1],[0,1,0],[0,1,1]]` gives `4`.

## Follow-ups

The first three come from the source, and the last three are mine.

1. Suppose that the full map does not fit in memory. What do you store?
2. Write your own test cases. The source names repeated positions, border cells and merges of several islands.
3. How do you return the size of the largest island after each addition?
4. Even the list of land cells does not fit on one machine. What do you do?
5. What changes if land can also turn back into water?
6. What changes if diagonal cells also connect?

The question page also mentions a separate helper that prints a tree. The May 2026 report shows that this helper belonged to the other coding problem in the same onsite, so it is not part of this question.

## Assumptions

1. **Connection:** Only up, down, left and right connect cells. A corner touch does not.
2. **Edges:** The map does not wrap around. The last cell of a row does not touch the first cell of the next row.
3. **Repeated position:** The map and both answers stay the same, and the output still gets one entry.
4. **No positions:** The result is an empty list. The text form accepts `k = 0` and returns an empty string.
5. **Bad position:** A position outside the map, a negative index, a value that is not an integer, or a position without exactly two values raises `ValueError`. `True` and `False` are not accepted as integers. In `IslandMap`, a rejected call changes nothing.
6. **Bad map size:** `m` or `n` below 1 raises `ValueError`.
7. **Upper limits:** The functions do not enforce the upper limits. Memory may grow with the number of land cells, but not with $m \cdot n$.
8. **Largest island:** The answer is a size, so ties do not matter. It is 0 while the map has no land.
9. **Text format:** Any whitespace may separate the numbers, so both layouts work. Numbers use the ASCII digits 0 to 9. A wrong amount of numbers raises `ValueError`.
10. **Finished grid:** The input is not modified. A grid with no rows has 0 islands. An empty row, rows of different lengths, one bare string, or any other cell value raises `ValueError`.
11. **Rotting oranges:** All changes of one minute happen at the same moment, so a newly rotten orange affects its neighbors from the next minute. The answer is 0 when no orange is fresh at the start, even when no orange is rotten. It is `-1` when at least one fresh orange can never rot. The input is not modified. The limit of 10 is not enforced. A grid with no cells returns 0, although the source limits exclude it. Rows of different lengths raise `ValueError`, and so does any value that is not the integer 0, 1 or 2.
