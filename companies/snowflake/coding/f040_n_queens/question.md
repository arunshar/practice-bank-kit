# f040: N-Queens

- **Kind:** coding
- **Topic:** backtracking and recursion
- **Roles:** SWE
- **Level:** untagged
- **Round:** untagged
- **Reported month:** not shown
- **Mentions:** 1
- **Difficulty:** hard
- **Source:** a reported Snowflake interview (month not shown)

**Source coverage:** Only a one-sentence summary was available. It says to put n queens on an n by n board with no two attacking each other. It does not say what to return. The signature, the examples and the limits below follow the standard form of the problem, so confirm each one with the interviewer.

## Problem

You receive an integer `n`. The board has `n` rows and `n` columns, and you must place `n` queens on it.

Two queens attack each other when they share a row, a column or a diagonal. The distance between them does not matter. Return every board in which no queen attacks another queen.

A board is a list of `n` strings, one per row from top to bottom. Each string has `n` characters. `Q` marks a queen and `.` marks an empty cell.

Function name that the tests of this bank use:

- `solve_n_queens(n)` returns the list of all boards.

## Examples

The source shows no example. The boards for 1 and 4 are the usual examples of the standard problem, and I added the others.

| `n` | Number of boards | Reason |
|---|---|---|
| 1 | 1 | The result is `[["Q"]]`. |
| 2 | 0 | Any two cells of a 2 by 2 board attack each other. |
| 3 | 0 | No placement of three queens works. |
| 4 | 2 | Both boards are shown below. |
| 6 | 4 | The number can fall when `n` grows, because `n = 5` has 10 boards. |
| 8 | 92 | This is the classic chess board. |

For `n = 4` the result is:

```text
[[".Q..", "...Q", "Q...", "..Q."],
 ["..Q.", "Q...", "...Q", ".Q.."]]
```

The second board is the mirror image of the first, and it counts as a different board.

## Constraints

- The source shows no limits.
- The standard form uses $1 \le n \le 9$.

## Variants

The source shows no variant. I added these three for practice, and the tests cover them:

1. **One board:** `first_board(n)` returns the first board of the full result, or `None` when no board exists.
2. **Count only:** `count_queens(n)` returns the number of boards and builds none of them. The answer for `n = 4` is 2.
3. **Blocked cells:** `count_queens_blocked(n, blocked)` also receives `(row, column)` cells that cannot hold a queen. For `n = 4`, blocking `(0, 1)` gives 1, and blocking `(0, 1)` and `(0, 2)` gives 0.

## Follow-ups

The source shows no follow-up. I wrote these as likely next questions:

1. The caller wants to read the boards one at a time. What do you change?
2. How cheap can the test for one row become?
3. Can the shape of the board save you some work?
4. How would you count boards that differ only by a rotation or a mirror image as one?
5. The interviewer raises `n` to about 16 and wants only the count. What do you change?
6. What if only one board is needed, for a very large `n`?
7. How would you test your function?

## Assumptions

1. **What to return:** The base problem returns all boards. The source does not settle this, so one board and the count are variants.
2. **Valid input:** `n` is an integer of at least 1. Any other value raises `ValueError`, and this includes 0, negative numbers, floats and booleans.
3. **No solution:** The result is an empty list for `n = 2` and `n = 3`.
4. **Different boards:** Two boards differ when at least one cell differs, so mirror images and rotations count separately. The queens are identical.
5. **Touching cells:** Queens attack at any distance. Two cells that touch at a side or only at a corner therefore attack each other.
6. **Order of the result:** The standard form accepts any order. This bank compares boards by the column of the queen in row 0, then row 1, and so on, with smaller columns first.
7. **Numbering:** Rows and columns start at 0. Row 0 is the top row.
8. **Upper limit:** The code sets no upper limit on `n`. The running time grows very fast, so the standard range up to 9 is the intended use.
9. **Blocked cells:** A blocked cell cannot hold a queen, but queens still attack across it. Repeated cells have no extra effect. A cell outside the board raises `ValueError`, and this includes negative numbers.
