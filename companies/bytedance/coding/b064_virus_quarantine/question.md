# b064: Quarantine a spreading virus on a grid

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, level untagged, round onsite coding, reported month Nov 2026, difficulty hard, mentions 1 (a single report).

**Source:** a reported ByteDance interview (Nov 2026). The full statement was available. It gives the grid values, the daily rule, the rule that ends the process and the output. The candidate compared the task to LeetCode 749. The statement shows no example, no size limits and no rule for ties, so those points follow the standard form of that problem or are our own.

**Round:** The pages for b066 and b067 show the same stage and the same date, so the three questions may come from one onsite. No page says so. The page for b067 adds that its candidate found the onsite hard overall, and that a separate team match followed after the pass.

## Problem

You are given a grid with $R$ rows and $C$ columns. A cell holds 1 if it is infected and 0 if it is healthy. Two infected cells belong to the same region when you can walk between them through infected cells, moving up, down, left or right.

A wall can be built on the edge between two neighboring cells, and the virus cannot cross it. You have enough material to close in exactly one region per day. Each day has two steps:

1. **Quarantine:** Look at every region that is not walled in yet. A region threatens a healthy cell when it could infect that cell tonight. Choose the region that threatens the most different healthy cells. Build a wall on every edge between that region and a healthy cell. This region never spreads again.
2. **Spread:** After the walls are up, every other region that is not walled in infects all the healthy cells that it threatens. The spread is one step only, so a cell that is infected tonight does not infect others until the next night. Regions that now touch become one region.

The days repeat until no healthy cell is at risk or no virus is left outside the walls. Return the total number of walls that were built.

Write `contain_virus(grid) -> int`.

## Examples

The source shows no example. All of these examples are our own.

| Grid | Walls | Reason |
|---|---|---|
| `[[0,1,0]]` | 2 | The cell threatens both neighbors. The grid border needs no wall. |
| `[[1,1,1],[1,0,1],[1,1,1]]` | 4 | One healthy cell is threatened, but it has four edges to close. |
| `[[1,0,0,0,0,1,0]]` | 3 | The right cell threatens 2 cells and gets 2 walls. The left cell spreads once, and then its region gets 1 wall. |
| `[[1,1,0,0],[1,0,1,0],[1,1,0,0]]` | 6 | The left region needs 5 walls but threatens only 3 cells. The single cell threatens 4 cells, so it gets the first 4 walls. The left region spreads, and then it needs 2 more. |
| `[[0,0,1,0],[1,0,0,1]]` | 5 | The top cell threatens 3 cells and gets 3 walls. The other two regions spread and merge, and the merged region needs 2 walls. |
| `[[0,0],[0,0]]` | 0 | Nothing is infected. |
| `[[1,1],[1,1]]` | 0 | Nothing is left to save. |

## Constraints

- The standard form uses $1 \le R, C \le 50$. The source states no limits.
- Each cell is 0 or 1.
- The standard form promises that one region threatens strictly the most cells on each day. The source does not mention ties.

## Variants

The source shows no variant. These three are our own practice versions.

1. **Daily log:** Return one record per day with the first cell of the walled region, the number of cells it threatened and the number of walls. The function is `quarantine_log(grid)`.
   - Example: `[[0,0,1,0],[1,0,0,1]]` gives `((0,2), 3, 3)` and then `((0,0), 1, 2)`.
2. **Several crews:** Up to `crews` regions can be walled on the same day, in order of threat. Return the total walls. The function is `contain_virus_crews(grid, crews)`.
   - Example: `[[1,0,1,0,1,0]]` gives 2, 4 and 5 walls for 1, 2 and 3 crews.
3. **Fewest infected cells:** Compare the greedy rule with the best possible choices. `infected_at_end(grid)` counts the infected cells when the greedy rule stops. `fewest_infected(grid)` returns the smallest count over every daily choice, for grids with few regions only.
   - Example: `[[0,0,1,0],[1,0,0,1]]` ends with 7 infected cells under the greedy rule, and the best choice ends with 6.

## Follow-ups

The source shows no follow-up. These questions are our own.

1. Can you avoid scanning the whole grid every day?
2. Does the daily greedy rule minimize the number of infected cells?
3. What happens when two regions threaten the same number of cells?
4. What changes if the grid is huge but only a few cells are infected?
5. What changes if the virus also spreads diagonally?
6. How would you test this simulation?

## Assumptions

- **Output (source rule):** The function returns the total number of walls that were built.
- **One region per day (source rule):** Exactly one region is walled each day, and it is the region that would infect the most healthy cells that night.
- **Order within a day (source rule):** The other regions spread only after the walls are built.
- **Stop (source rule):** The process ends when no healthy cell is at risk or no virus is left outside the walls. Both cases mean that no region outside the walls threatens a healthy cell.
- **Perimeter:** The source asks for one wall on each edge that the region shares with a healthy cell. We count only the edges between the region and healthy cells. The grid border and the edges that face an already walled region need no new wall.
- **Threat (source rule):** We count different healthy cells. A cell that touches a region on three sides counts once, but it needs three walls.
- **Ties (ours):** The region whose first cell comes earliest in row-major order is walled first. The first cell is the smallest (row, column) in the region on that day. A different tie rule can give a different total.
- **Touching:** Regions connect only through a shared edge. Two cells that meet at a corner are separate regions.
- **Walled regions:** A walled region stays infected and never merges with another region, even when the cell across the wall becomes infected later.
- **Shared threat:** A healthy cell can be threatened by two regions. If one of them is walled, the other one still infects the cell that night.
- **No threat:** A region that threatens no healthy cell gets no walls and takes no day.
- **Bad input:** The grid and its rows must be non-empty lists or tuples, and all rows must have the same length. Each cell must be the integer 0 or 1. A negative number, a boolean, a float or a string raises `ValueError`.
- **Crews:** `crews` must be an integer of at least 1, or the function raises `ValueError`. All regions of one day are chosen before any region spreads.
- **Exhaustive search:** `fewest_infected` must wall one threatening region each day. It raises `ValueError` when more than 8 regions threaten a cell at the start.
- **Size limits:** The code does not enforce the limit of 50.
- **Input is unchanged:** No function changes the caller's grid.
