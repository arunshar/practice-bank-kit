# s057: 15-puzzle: fewest moves to the solved state

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** untagged | **Round:** coding (45 min) | **Reported month:** untagged | **Difficulty:** medium | **Mentions:** 1 (a single report)

**Source:** a reported Microsoft interview (month untagged). Only a two-sentence listing summary was available. It gives the 4x4 board, the minimum move count and the `-1` result. The signature, the examples, the constraints, the variants and the follow-ups were written for this bank.

## Problem

A 4x4 tray holds 15 tiles with the numbers 1 to 15, and one cell is empty. A move slides a tile that is directly above, below, left or right of the empty cell into it. The tile and the empty cell trade places.

Write `min_moves(board)`. The board is a list of four rows, and `0` marks the empty cell. Return the fewest moves that bring the board to the solved state. Return `-1` when no sequence of moves can solve it.

The solved state is:

```
 1  2  3  4
 5  6  7  8
 9 10 11 12
13 14 15  0
```

## Examples

The source shows no example. All of these were written for this bank.

**Example 1:** The board is already solved, so the answer is `0`.

**Example 2:** The answer is `1`, because tile 15 slides left.

```
 1  2  3  4
 5  6  7  8
 9 10 11 12
13 14  0 15
```

**Example 3:** The answer is `6`. The tiles 1, 2, 3, 4, 8 and 12 slide in that order.

```
 0  1  2  3
 5  6  7  4
 9 10 11  8
13 14 15 12
```

**Example 4:** The answer is `-1`. Tiles 14 and 15 have traded places, and no sequence of legal moves repairs that.

```
 1  2  3  4
 5  6  7  8
 9 10 11 12
13 15 14  0
```

## Constraints

- The board holds each number from 0 to 15 exactly once. The function raises `ValueError` for anything else.
- The solvable 4x4 tests have answers of at most 40 moves.
- A board that cannot be solved must get its `-1` quickly.
- The input board must not change.

## Variants

The source shows none. These were added for this bank.

1. **Return the moves:** `min_move_path(board)` returns the tile numbers to slide, in order. It returns `[]` for a solved board and `None` when no solution exists. Any shortest solution is accepted.
2. **Other shapes and goals:** every function accepts a board with any number of rows and columns, and an optional `goal` board. One example is a goal with the empty cell first.
3. **Answer only yes or no:** `is_reachable(board, goal)` says whether the goal can be reached at all.
4. **Little memory:** `min_moves_low_memory(board)` returns the same number as `min_moves` without remembering the boards that it has visited.

## Follow-ups

The source shows none. These are the likely ones, written for this bank.

1. How do you know that a board has no solution without trying every state?
2. How many states does the 4x4 board have, and what does that do to your first solution?
3. How would you cut the memory use?
4. How would you handle a fully shuffled board, whose answer is often above 50 moves?
5. How would you serve many queries for the same small board, such as 3x3?
6. How would you test this code?

## Assumptions

- **Solved state:** the source does not say where the empty cell goes. This file puts it last, in the bottom right corner. The optional `goal` covers other choices.
- **Empty cell:** it is written as `0`.
- **What counts as a move:** one tile slides by one cell. Pushing three tiles in a row counts as three moves.
- **Already solved:** the answer is `0`, and the path is `[]`.
- **Ties:** several shortest solutions can exist, and any of them is valid. The count is unique.
- **Bad input:** a value that is not a list of rows, an empty board, rows of unequal length, repeated or missing numbers, negative numbers and values that are not plain integers (including `True`) raise `ValueError`. A goal of another shape does too.
- **Small shapes:** a 1x1 board is solved. On a single row or column, tiles cannot pass each other.
- **Difficulty of the tests:** no time limit is given in the source, so this bank limits the solvable 4x4 tests to 40 moves.
