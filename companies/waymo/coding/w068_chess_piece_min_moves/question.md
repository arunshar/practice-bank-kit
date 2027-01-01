# w068: Fewest moves for a chess piece on a fixed board

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Apr 2026 (last asked 8 Apr 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Apr 2026). The source gives the task, two follow-ups and solving notes. It gives no examples, no signature and no limits, because the candidate has to choose them.

## Problem

A chess piece stands on a square of a board with a fixed size. Find the smallest number of moves that takes it to a target square.

The interviewer gives no code to start from. You choose how the piece moves, what the input and the output look like, and at least one test case. You also write `main` and every helper.

The source uses the jumps of a knight as its example. It also says that interviewers sometimes change the piece to a king, a rook or a queen, to see whether the code can take another set of moves.

My version of the task is this. Write `min_moves(rows, cols, source, target, piece="knight")`. A square is a `(row, column)` pair that starts at 0. The pieces are `"knight"`, `"king"`, `"rook"`, `"bishop"` and `"queen"`, and they move as in chess. Return the smallest number of moves, or `-1` when no moves lead to the target. No other piece is on the board.

Also write `main`, which reads one case from standard input and prints the answer. Write `solve(text) -> str` for the part between the input and the output:

- Line 1 holds `rows cols piece`.
- Line 2 holds the row and column of the source, and then the row and column of the target.
- Each further line holds the row and column of one blocked square, which follow-up 1 explains. There may be none.

## Examples

The source shows no examples. All of these are mine.

| Board | Piece | Source | Target | Result | Reason |
|---|---|---|---|---|---|
| 8 x 8 | knight | `(0, 0)` | `(1, 2)` | `1` | This is one jump. |
| 8 x 8 | knight | `(0, 0)` | `(7, 7)` | `6` | These are opposite corners. |
| 8 x 8 | knight | `(0, 0)` | `(1, 1)` | `4` | Both routes with two jumps leave the board. |
| 3 x 3 | knight | `(0, 0)` | `(1, 1)` | `-1` | No jump reaches the center of this board. |
| 8 x 8 | king | `(0, 0)` | `(7, 5)` | `7` | A king moves one row per move at most. |
| 8 x 8 | rook | `(0, 0)` | `(7, 5)` | `2` | The rook needs one move per axis. |
| 8 x 8 | bishop | `(0, 0)` | `(0, 1)` | `-1` | A bishop stays on squares of one color. |
| 2 x 5 | bishop | `(0, 0)` | `(0, 4)` | `4` | On two rows, each move covers one column. |
| 8 x 8 | queen | `(0, 0)` | `(1, 2)` | `2` | The target is on no line with the queen. |
| 8 x 8 | rook | `(5, 5)` | `(5, 5)` | `0` | The piece is already there. |

The text `8 8 knight`, followed by the line `0 0 7 7`, gives `6`.

## Constraints

The source states no limits. I chose these.

- `1 <= rows, cols <= 300` for the functions that take a board.
- The source and the target lie on the board, and they may be the same square.

## Variants

Variants 1, 3 and 4 come from the source. Variant 2 is mine. All signatures are mine.

1. **Blocked squares:** Some squares are blocked, and no piece may enter them. Write `min_moves_blocked(rows, cols, source, target, blocked, piece="knight")`. On a 3 x 3 board, a rook goes from `(0, 0)` to `(0, 2)` with `(0, 1)` blocked. The result is `3`.
2. **Show the route:** Write `shortest_route(rows, cols, source, target, piece="knight")`. It returns the squares of one shortest route, from the source to the target, or `None`.
3. **Endless board:** The board has no edges, and coordinates can be negative and as large as `10**18` in size. Write `min_moves_unbounded(source, target, piece="knight")`. A knight needs `2` moves from `(0, 0)` to `(1, 1)` here.
4. **Endless board without a formula:** The interviewer wants the same kind of search as in the base problem. Write `min_knight_moves_by_search(source, target)`. The two squares are at most 200 apart on each axis.

## Follow-ups

The source mentions the topics of the first three. The others are likely ones that I chose.

1. Someone follows one sequence of moves to its end before trying another. Why is that the wrong choice here?
2. Why does your search stop on a board without edges?
3. What changes in your code when the piece changes?
4. How fast is your code for a rook or a queen, which can have many squares to choose from?
5. The endless board has some blocked squares. What can go wrong?
6. Many queries arrive for the same board. What do you precompute?
7. How do you test the code when nobody gives you an answer key?

## Assumptions

- **Count:** The source asks for the number of moves in one place and for the path in another. The base problem returns the number, and variant 2 returns the squares.
- **Blocked squares:** A knight jumps over them. A king, rook, bishop or queen cannot pass through them, and a sliding piece stops in front of them. The source does not discuss sliding pieces here.
- **Blocked source or target:** The result is `-1`, even when both are the same square.
- **Repeated blocked squares:** They have no extra effect.
- **Ties:** Any route with the fewest moves is accepted.
- **Invalid input:** A bad size, an unknown piece, a square that is not a pair of integers or a square off the board raises `ValueError`. This also holds for blocked squares. Booleans are not accepted as integers.
- **Text form:** Blank lines are ignored. Numbers use the digits 0 to 9. Any other text raises `ValueError`.
- **Limits:** The code does not enforce the upper limits.
