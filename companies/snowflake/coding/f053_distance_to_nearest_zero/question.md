# f053: 01 Matrix: distance to the nearest zero

**Metadata:** kind coding | topic shortest paths and grid search | difficulty medium | roles SWE | level untagged | round not stated | reported month not stated | mentions 1 (single report)

**Source:** a reported Snowflake interview (month not stated). Only a title and a one-line summary were available. They name a standard public problem (LeetCode 542). The page shows no signature, examples or limits, so those details follow the standard form of the problem or are my choices.

## Problem

You get a matrix `mat` with `m` rows and `n` columns. Every cell holds `0` or `1`.

One step moves up, down, left or right into a neighboring cell. Every cell can be walked through, whatever it holds.

Write `nearest_zero_distances(mat)`. It returns a new matrix of the same shape. Each cell of the result holds the smallest number of steps from that cell to any cell of `mat` that holds `0`. A cell that holds `0` gets the distance 0. The input does not change.

## Examples

The source page shows no examples. The first two belong to the standard public form of the problem, and the others are mine.

| Input | Result | Reason |
|---|---|---|
| `[[0, 0, 0], [0, 1, 0], [0, 0, 0]]` | `[[0, 0, 0], [0, 1, 0], [0, 0, 0]]` | The center touches a zero. |
| `[[0, 0, 0], [0, 1, 0], [1, 1, 1]]` | `[[0, 0, 0], [0, 1, 0], [1, 2, 1]]` | The bottom middle cell is two steps from its nearest zeros. |
| `[[1, 1, 0], [1, 1, 1], [1, 1, 1]]` | `[[2, 1, 0], [3, 2, 1], [4, 3, 2]]` | The only zero is in the top-right corner. |
| `[[0, 1, 1, 1, 0]]` | `[[0, 1, 2, 1, 0]]` | Each cell takes the closer of the two zeros. |

## Constraints

- The source gives no limits. The usual limit is $1 \le mn \le 10^4$, and I use up to $10^6$ cells as a working size.
- All rows have the same length.
- At least one cell holds `0`.

## Variants

The source shows no variants. All of these are mine.

1. **Tight memory:** Write `overwrite_with_distances(mat)`. It replaces the values in `mat` itself with the distances and returns `None`. Apart from the matrix, use only a fixed number of extra variables.
2. **Which zero:** Write `nearest_zero_positions(mat)`. It returns a new matrix with the `(row, col)` of the nearest zero for each cell. A zero names itself. On a tie, choose the smaller row, then the smaller column. For the second example the result is `[[(0, 0), (0, 1), (0, 2)], [(1, 0), (0, 1), (1, 2)], [(1, 0), (0, 1), (1, 2)]]`.
3. **Eight directions:** Write `nearest_zero_distances_diagonal(mat)`. A diagonal move also counts as one step. For the third example the result is `[[2, 1, 0], [2, 1, 1], [2, 2, 2]]`.
4. **Walls:** Write `nearest_zero_distances_with_walls(mat)`. A cell may also hold `-1`, which is a wall that nobody can enter. The moves are the four side moves again. Walls stay `-1` in the result, and a cell that cannot reach a zero holds `None`. For `[[0, -1, 1], [1, -1, 1], [1, 1, 1]]` the result is `[[0, -1, 6], [1, -1, 5], [2, 3, 4]]`.
5. **A cell becomes zero:** Write `add_zero(distances, row, col)`. The matrix `distances` is a correct result of the base problem. The given cell now becomes a zero. Correct the distances in place, and return how many cells changed, including the new zero. For `[[0, 1, 2, 3]]` and the cell `(0, 3)`, the matrix becomes `[[0, 1, 1, 0]]` and the result is 2.

## Follow-ups

The source shows no follow-ups. These are the ones that I would expect.

1. What does a separate search from every cell cost?
2. Would a depth-first search give the right answer?
3. Which of your methods still work when there are walls?
4. A zero becomes a one. How do you repair the distances?
5. The matrix is on disk, and only a few rows fit in memory. What do you do?
6. What changes if you need the straight-line (Euclidean) distance?

## Assumptions

- **Moves:** The summary does not say which moves count. I use the four side neighbors, as in the standard form. Two cells that touch only at a corner are two steps apart. Variant 3 covers the other reading.
- **Output:** The base function returns a new matrix. Only variants 1 and 5 change their input.
- **Ones do not block:** A path may pass through ones and zeros. Passing through a zero never makes the distance to the nearest zero smaller.
- **Ties:** A tie does not matter for distances. `nearest_zero_positions` breaks it by the smaller row and then the smaller column.
- **No zero at all:** The standard form rules this out. If a matrix has cells but no zero, the base function and variants 1 to 3 raise `ValueError`. Variant 4 does not raise, and every open cell holds `None`.
- **Empty input:** `[]` and `[[]]` hold no cells. The functions return an equal empty matrix, or leave it alone in variant 1.
- **Bad input:** Rows of different lengths, or a value outside the allowed set, raise `ValueError`. A boolean is not an allowed value. Variant 1 changes nothing when it raises.
- **`add_zero` input:** An index outside the matrix, including a negative one, raises `ValueError`. A cell that already has the distance 0 returns 0 and changes nothing. The function trusts that the given distances are correct.
