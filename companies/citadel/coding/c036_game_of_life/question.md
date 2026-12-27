# c036: Game of Life on fixed, sparse and infinite boards

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE, All | level not stated | round Citadel Securities phone screen 2 of 2, 60 min | reported month not stated | mentions 1

**Source:** a reported Citadel interview (month not stated). Only a one-sentence summary was available. It names the game, a 2D board and three harder steps, which are follow-ups 1 to 3 below. It gives no signature, no example and no limits. The rules below are the standard rules of the game. The function names, the examples, the limits, the variants and follow-ups 4 to 7 were written for this bank.

## Problem

Conway's Game of Life runs on a 2D grid of cells. Each cell is either alive (`1`) or dead (`0`). A cell has up to eight neighbours, which are the cells that touch it along a side or at a corner.

One step turns the board into its next generation. All cells change at the same moment, so every rule looks only at the old board:

- A live cell with two or three live neighbours stays alive.
- A live cell with any other number of live neighbours dies.
- A dead cell with exactly three live neighbours becomes alive.
- Any other dead cell stays dead.

Write `next_board(board)`. It takes the board as a list of rows and returns the next generation as a new board. The board has a fixed size, and everything outside it counts as dead. The input must stay unchanged.

The interviewer makes the task harder in steps once this version works, so leave time for them.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:**

```
board        next generation
0 1 0 0      1 1 1 0
1 1 1 0      1 0 0 1
0 0 1 1      0 0 1 1
```

The cell in row 1, column 1 is alive and has four live neighbours, so it dies. The cell in row 0, column 0 is dead and has three live neighbours, so it becomes alive.

**Example 2:**

```
board        next generation
1 1 1        0 1 0
0 0 0        0 1 0
0 0 0        0 0 0
```

**Example 3:** `[[1]]` becomes `[[0]]`, and `[[1, 1, 1, 1]]` becomes `[[0, 1, 1, 0]]`.

## Constraints

The source states no limits. Practice with these limits, which were chosen for this bank:

- The board has `m` rows and `n` columns, with `0 <= m, n <= 1000`. It need not be square.
- Each cell is the integer `0` or `1`.

## Variants

The source reports no variants. All of these are practice additions.

1. **Many generations:** `live_cells_after(live, generations)` returns the set of live cells after the given number of steps on a board without borders. `live` holds `(row, column)` pairs. For example, a horizontal line of three cells returns to itself after 2 steps.
2. **Joined edges:** `next_board_wrapped(board)` joins the top edge to the bottom edge and the left edge to the right edge. The board in example 2 then becomes all ones.
3. **Rows arrive one at a time:** `next_rows(rows)` reads the rows of a fixed board from an iterable and yields the rows of the next generation. The full board may not fit in memory.
4. **Packed rows:** `next_packed_rows(rows, width)` takes each row as one integer, where bit `c` is column `c`, and returns the same format. In example 1 the rows are `[2, 7, 12]` with width 4, and the result is `[7, 9, 12]`. Try to avoid a loop over the columns.

## Follow-ups

The summary reports these three, in this order:

1. **In place:** Update the board without building a second one. Write `advance_in_place(board)`, which changes `board` and returns nothing.
2. **Sparse board:** The board is large, but only a few cells are alive. Write `next_live_cells_bounded(live, rows, cols)`. It takes the live cells as `(row, column)` pairs plus the board size, and it returns the set of live cells of the next generation.
3. **Infinite board:** The board has no borders. Write `next_live_cells(live)`. For the line in example 2, the input `{(0, 0), (0, 1), (0, 2)}` gives `{(-1, 1), (0, 1), (1, 1)}`. The fixed board in example 2 loses the cell in row -1.

These practice follow-ups are additions:

4. When is the plain grid better than the sparse version?
5. How would you detect that a pattern has started to repeat, and does every pattern repeat?
6. How would you split one step across several threads?
7. How can the infinite board go wrong in C++, and what would you do for a very large number of generations?

## Assumptions

- **Rules:** The summary only names the game, so this entry uses the standard rules stated in the problem.
- **Outside the board:** Cells outside a fixed board are dead, and they stay dead even when they have three live neighbours. Variant 2 is the only version with joined edges.
- **Touching:** Two cells that share only a corner are neighbours. A cell is not its own neighbour, except through joined edges on a very small board (see the next point).
- **Joined edges on small boards:** Variant 2 counts all eight neighbour positions. When the board has fewer than three rows or columns, two positions can land on the same cell, and each one counts. So `[[1]]` sees eight live neighbours and dies.
- **Empty boards:** A board with no rows, or with rows of length zero, is valid and returns the same shape.
- **Bad boards:** Rows of different lengths, or a cell that is not the integer `0` or `1` (booleans included), raise `ValueError`. The in-place version checks the full board first, so a bad board stays unchanged. Variant 3 raises when it reads the bad row.
- **Row objects:** The rows of an in-place board are separate list objects.
- **Live cells:** Each cell is a tuple of two integers. Any other shape or type raises `ValueError`, and so do booleans. Repeated cells count once. The input is not changed.
- **Coordinates:** On a board without borders, coordinates can be negative. In follow-up 2, a cell with a negative index or an index past the end raises `ValueError`.
- **Sizes and counts:** `rows`, `cols`, `width` and `generations` are integers of at least 0. Anything else, booleans included, raises `ValueError`. Zero generations return the starting cells.
- **Packed rows:** A row that is negative, not an integer, or too large for `width` raises `ValueError`.
