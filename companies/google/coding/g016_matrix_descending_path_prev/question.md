# g016: 2D descending path with a look-back to the previous cell

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | roles SWE | level L5 | round Onsite Coding 1 of an in-person L5 loop | source a reported Google interview (report dated Oct 2026, loop held Jul to Sep 2026) | mentions 1

## Source note

The report gave only a sketch of this problem, and no full statement survives. The reporter called it a "matrix dump" problem. The reporter solved it with DFS first and then added DP. The reporter said the hard part was choosing the state, because the rule looks one step back. The statement below fills the gaps with stated assumptions, and an interviewer may pick different ones.

## Problem

You get a grid of integers with `m` rows and `n` columns. A walk starts at any cell and moves one step at a time to an adjacent cell. The first step must go to a cell whose value is strictly smaller than the starting cell. Every later step must go to a cell whose value is strictly smaller than the current cell or strictly smaller than the previous cell.

Return the number of cells on the longest legal walk. A walk of one cell is always legal, so the answer is at least 1 for a non-empty grid.

The rule is the same as saying that the next value must be strictly smaller than the larger of the previous value and the current value.

## Examples (data)

| Grid | Moves | Answer | One longest walk (values) |
|---|---|---|---|
| `[[5, 3], [1, 4]]` | 4-dir | 4 | 5, 3, 4, 1 |
| `[[9, 1, 8, 2, 7]]` | 4-dir | 6 | 9, 1, 8, 2, 7, 2 |
| `[[5, 3, 4]]` | 4-dir | 4 | 5, 3, 4, 3 (the walk returns to the 3) |
| `[[3, 9], [9, 1]]` | 4-dir | 2 | 9, 3 |
| `[[3, 9], [9, 1]]` | 8-dir | 4 | 9, 1, 3, 1 |
| `[[2, 2], [2, 2]]` | 4-dir | 1 | any single cell |
| `[[7]]` | 4-dir | 1 | 7 |
| `[]` | 4-dir | 0 | none |

The same grids under the classic rule (next smaller than current only) give 2 for `[[5, 3], [1, 4]]` and 2 for `[[9, 1, 8, 2, 7]]`. This gap shows what the look-back adds.

## Variants

1. **Classic rule:** the next cell must be smaller than the current cell only. This is the longest decreasing path in a matrix, the mirror of the well-known increasing version.
2. **Both rule:** the next cell must be smaller than the current cell and also smaller than the previous cell.
3. **Eight directions:** diagonal neighbors also count as adjacent.
4. **Count the walks:** return the number of legal walks of any length, including single cells, modulo $10^9 + 7$.
5. **Return the walk:** return the cells of one longest walk, not only its length.

## Follow-ups

The report named only the DFS-then-DP path and the difficulty of choosing the state. Follow-ups 3 to 6 are extra practice and were not in the report.

1. Why does the walk always end, even though it may revisit a cell?
2. What is the state, and why is the current cell alone not enough?
3. The grid is large (for example $2000 \times 2000$). How do you avoid a recursion-depth crash and keep memory reasonable?
4. Generalize the look-back to the last `k` cells. How does the state change?
5. What if the walk must be a simple path, so no cell may repeat?
6. What if the comparison is non-strict (smaller than or equal)?

## Assumptions

- **Objective:** The task asks for the longest walk, measured in cells. Counting walks is listed as a variant.
- **Moves:** The base problem uses four directions. Eight directions are a variant.
- **First step:** The first step has no previous cell, so it must go to a strictly smaller value than the start.
- **"Previous cell":** The previous cell is the cell visited just before the current cell on this walk. It is not a fixed neighbor.
- **Strictness:** All comparisons are strict. Equal values never allow a step.
- **Revisits:** A walk may revisit a cell as long as every step follows the rule. The rule alone guarantees that the walk is finite.
- **Empty input:** An empty grid, or a grid with empty rows, returns 0.
- **Values:** Values are arbitrary Python integers, including negatives and very large numbers.
