# h039: Sliding puzzle on a 2 by 3 board

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** untagged | **Round:** onsite, second coding round | **Reported:** Jul 2026 (interviews from Apr to Jun 2026) | **Mentions:** 1 | **Difficulty:** untagged | **Frequency:** untagged

**Source:** a reported Airbnb interview (Jul 2026). The report covers an onsite in Beijing. The candidate gave only the title of this question, and the page added a full statement with two examples. The hint and test panels were closed in the source pages.

## Problem

A small board has two rows and three columns. It holds the numbers 0 to 5, and each number appears once. The numbers 1 to 5 are tiles, and 0 marks the empty cell.

In one move, you slide a tile into the empty cell. The tile must be directly above, below, left or right of the empty cell, so the tile and the empty cell trade places.

The goal is this board:

```text
1 2 3
4 5 0
```

Write `min_moves(board)`. It returns the smallest number of moves that turns `board` into the goal. It returns -1 when no sequence of moves can do it.

The source gives the input as text, with two lines of three integers. Write `parse_board(text)` to turn that text into a list of two rows.

## Examples

The first two examples come from the source. The others are mine.

```text
1. [[1, 2, 3], [4, 0, 5]]  ->  1     (source) slide the 5 to the left
2. [[1, 2, 3], [5, 4, 0]]  -> -1     (source) the goal cannot be reached
3. [[1, 2, 3], [4, 5, 0]]  ->  0     (mine) the board is already solved
4. [[4, 1, 2], [5, 0, 3]]  ->  5     (mine)
5. [[1, 2, 4], [0, 5, 3]]  -> 10     (mine) the 4 and the empty cell do not touch
6. [[4, 5, 0], [1, 2, 3]]  -> 21     (mine)
```

## Constraints

- The source fixes the board at 2 rows and 3 columns.
- The source says that the six values are the distinct numbers 0, 1, 2, 3, 4 and 5.
- The source gives no time limit.

## Variants

The source shows no variants. These four are mine, and they are common ways to extend this problem.

1. **Return the moves:** Implement `shortest_tile_moves(board)`. It returns the tiles to slide, in order, for one shortest solution. It returns an empty list for a solved board and `None` when the goal cannot be reached. For example, `[[1, 2, 3], [0, 4, 5]]` gives `[4, 5]`.
2. **Answer every board at once:** Implement `all_min_moves()`. It returns a dictionary from each board that can reach the goal to its smallest number of moves. A key is the tuple of six numbers, read row by row.
3. **Solvable or not, for any size:** Implement `is_solvable(board)` for a board with any number of rows and columns. The goal is 1, 2, 3 and so on, row by row, with 0 in the last cell. It must answer quickly for a 4 by 4 board.
4. **Fewest moves, for any size:** Implement `min_moves_any_size(board)` with the same goal as variant 3. It must handle every 3 by 3 board in reasonable time.

## Follow-ups

The source shows no follow-ups. These are mine, so prepare a short spoken answer to each one.

1. How many boards are there, and how many of them can reach the goal?
2. The service must answer millions of queries for the same goal. What changes?
3. How would you make one search visit fewer boards?
4. What changes for a 4 by 4 board?
5. What changes when each tile has its own cost to slide?
6. How would you test this code?

## Assumptions

- **Goal:** The goal is fixed at `1 2 3` over `4 5 0`. The caller cannot change it.
- **Move count:** One move slides one tile by one cell. Sliding two tiles together counts as two moves.
- **Touching:** Two cells touch only when they share an edge. Diagonal cells do not touch, and the end of row one does not touch the start of row two.
- **Solved input:** A solved board returns 0 moves and an empty list of tiles.
- **Ties:** Several shortest solutions can exist. Variant 1 may return any of them.
- **Bad boards:** A board or a row that is not a list or tuple, a wrong shape, a missing or repeated number, a number out of range, or a value that is not a plain integer raises `ValueError`. Booleans and floats are rejected.
- **Bad text:** `parse_board` ignores blank lines and extra spaces. It raises `ValueError` for any token other than the ASCII digits 0 to 5, so `+1` and `05` are errors.
- **Input safety:** The functions never change the board that they receive.
- **Boards with one row or one column:** Variants 3 and 4 accept them. A 1 by 1 board holds only 0 and is solved.
