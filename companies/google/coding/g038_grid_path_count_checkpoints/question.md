# g038: Grid path count with diagonal moves and checkpoints

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | roles SWE (useful for Research Engineer coding rounds) | level L4 | round phone screen, 45 minutes | reported Sep 2026 (last asked Sep 2026) | mentions 1 | difficulty medium (dp, grid)

**Source note:** This entry restates a reported Google interview (Sep 2026). The wording below is original.

## Problem

You are given a grid with n rows and m columns. Rows are numbered 0 at the top to n-1 at the bottom, and columns are numbered 0 on the left to m-1 on the right.

A walker starts in the bottom-left cell (n-1, 0) and must finish in the bottom-right cell (n-1, m-1).

From a cell (r, c) the walker may take one of three moves. It can step up and to the right to (r-1, c+1), straight right to (r, c+1), or down and to the right to (r+1, c+1). A move is legal only when the target cell is inside the grid.

Return the number of different paths from the start cell to the end cell.

## Examples

| n | m | answer | reason |
|---|---|--------|--------|
| 1 | any | 1 | Only the straight path along the single row exists. |
| any | 1 | 1 | The start and the end are the same cell. |
| 2 | 3 | 2 | The walker either stays on the bottom row or goes up once and comes back. |
| 3 | 4 | 4 | Column 2 holds the counts 1, 2 and 2 for rows 0, 1 and 2, and the end cell sums rows 1 and 2. |
| 3 | 5 | 9 | The answer equals the Motzkin number $M_4$ because the height limit never binds. |
| 10 | 10 | 835 | This is the Motzkin number $M_9$. |

These numbers were computed by hand and checked by the test suite. The source record gave no numeric examples.

## Variants and follow-ups

1. **Checkpoints, any order:** The grid has a set of checkpoint cells. Count only the paths that pass through every checkpoint.
2. **Checkpoints in a given order:** The checkpoints come as a list, and a path must visit them in list order. Count those paths and keep the extra space small.
3. **Implied variant, general endpoints and blocked cells:** The start row and the end row can be any row, and some cells may be blocked.
4. **Implied variant, very wide grid:** The width m is huge (for example $10^{18}$) while n is small, so the answer is reported modulo a prime.

## Assumptions

- **Grid size:** Both n and m are at least 1. A non-positive size raises an error.
- **Answer size:** Python integers are exact, so the base answer is returned exactly. An optional modulus is accepted for large inputs.
- **Checkpoint input:** Checkpoints arrive as a list of (row, column) pairs. A checkpoint outside the grid raises an error.
- **Two checkpoints in one column:** No path can visit two rows of one column, so the answer is 0.
- **Duplicate checkpoints, any order:** A repeated cell counts once.
- **Ordered list that is not left to right:** A path moves left to right, so a list whose columns do not strictly increase gives 0. A repeated cell in an ordered list also gives 0, because one visit cannot satisfy two list entries.
- **Checkpoint on the start or end cell:** This is allowed and adds no constraint. A checkpoint in column 0 on any other row gives 0.
- **Blocked checkpoint:** A checkpoint that is also blocked gives 0.
