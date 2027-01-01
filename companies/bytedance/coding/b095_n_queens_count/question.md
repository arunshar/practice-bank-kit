# b095: N-Queens II, count the placements

**Kind:** coding. **Topic:** backtracking and recursion. **Roles:** untagged. **Level:** untagged. **Round:** untagged. **Difficulty:** untagged. **Reported month:** not shown. **Mentions:** 1.

**Source:** a reported ByteDance interview (month not shown). The source shows only the title of this problem in a list of coding problems. The statement below is the standard form of the problem, in my own words, so ask the interviewer to confirm each detail.

## Problem

You receive an integer `n`. The board has `n` rows and `n` columns, and you must place `n` queens on it.

Two queens attack each other when they share a row, a column or a diagonal. The distance between them does not matter. Return the number of different placements in which no queen attacks another queen.

Only the count is needed. You do not have to return the boards.

Function name that the tests of this bank use:

- `count_queens(n)` returns the number of placements.

## Examples

The source shows no example. The rows for 1 and 4 are the usual examples of the standard problem, and I added the others:

| `n` | Answer | Reason |
|---|---|---|
| 1 | 1 | The only cell holds the only queen. |
| 2 | 0 | Any two cells of a 2 by 2 board attack each other. |
| 3 | 0 | No placement of three queens works. |
| 4 | 2 | The queens stand in columns 1, 3, 0, 2 or in columns 2, 0, 3, 1, read from row 0 to row 3. |
| 5 | 10 | Each of the five columns of row 0 starts two placements. |
| 6 | 4 | The count can fall when `n` grows. |
| 8 | 92 | This is the classic chess board. |

This is the first placement for `n = 4`, where `Q` is a queen:

```text
. Q . .
. . . Q
Q . . .
. . Q .
```

The second placement is its mirror image, and it counts as a different placement.

## Constraints

- The source shows no limits.
- The standard form uses $1 \le n \le 9$.

## Variants

The source shows no variant. I added these four for practice, and the tests cover them:

1. **Mirror symmetry:** `count_queens_symmetric(n)` returns the same count and searches only about half of the first row.
2. **No recursion:** `count_queens_iterative(n)` returns the same count with an explicit stack.
3. **Return the placements:** `list_placements(n)` returns every placement as a list of columns, one per row. The result for `n = 4` is `[[1, 3, 0, 2], [2, 0, 3, 1]]`.
4. **Blocked cells:** `count_queens_blocked(n, blocked)` also receives `(row, column)` cells that cannot hold a queen. For `n = 4`, blocking `(0, 1)` gives 1, and blocking `(0, 1)` and `(0, 2)` gives 0.

## Follow-ups

The source shows no follow-up. I wrote these as likely next questions:

1. How do you record which cells are attacked, and why did you choose that form?
2. How do you return the boards, and what does that cost?
3. Can you use symmetry to do less work?
4. Can you use rotations as well, or count boards that differ only by symmetry as one?
5. The interviewer raises `n` to about 16. What do you change?
6. What if only one valid placement is needed, for a very large `n`?
7. With $n \le 9$, would you simply store the nine answers?

## Assumptions

1. `n` is an integer of at least 1. Any other value raises `ValueError`, and this includes 0, negative numbers, floats and booleans. One can argue that the empty board has one empty placement, but the standard limits exclude it.
2. The code has no upper limit on `n`. The search time grows very fast, so the standard range up to 9 is the intended use.
3. The queens are identical. Two placements differ when at least one cell differs, so mirror images and rotations count separately.
4. Two queens on the same line attack each other at any distance. Neighboring cells, including cells that touch only at a corner, therefore attack each other.
5. Rows and columns are numbered from 0. Row 0 is the top row.
6. `list_placements` returns the lists in lexicographic order. It returns an empty list when no placement exists.
7. A blocked cell cannot hold a queen, but queens still attack across it. Repeated cells in the input have no extra effect.
8. A blocked cell outside the board raises `ValueError`, and this includes negative numbers.
