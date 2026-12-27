# q004: Match-3 board: list the matches, clear and drop, then repeat until stable

**Metadata:** kind coding. Topic arrays, hashing and prefix sums. Roles SWE. Level IC3 and early career. Rounds are the 45 minute phone screen and the virtual onsite coding round. Reported Sep and Oct 2026, last asked 30 Oct 2026. Mentions 3 (trend guide count, May to Oct 2026). Difficulty medium.

**Source:** a reported Roblox interview (Oct 2026). A second report from Oct 2026 has the same two parts. An early-career report from Sep 2026 only named the problem, so its rules here come from the practice card attached to that report.

## Problem

You write the core step of a tile-matching game. The board has `m` rows and `n` columns. Each cell holds a positive integer that names a tile type, and equal integers are the same type. The value 0 means that a cell is empty.

A **match** is a stretch of three or more neighboring cells with the same non-zero value, all in one row or all in one column. A match covers the full stretch, so four 7s side by side are one match of length 4.

**Part 1:** Write `match_summary(grid)`. It returns one `(value, length)` pair for each match.

- The matches that lie in rows come first. Go through the rows from top to bottom, and through each row from left to right.
- The matches that lie in columns come next. Go through the columns from left to right, and through each column from top to bottom.
- One cell can be part of a row match and a column match. Report both of them.

**Part 2:** Write `crush_once(board)`. It plays exactly one round and returns the new board.

- Decide which cells are matched by looking at the board as it was given.
- Every matched cell becomes 0.
- The non-zero values in each column then fall to the bottom of that column. They keep their top-to-bottom order, and the zeros end up above them.
- New matches that appear after the fall stay on the board.

## Examples

**Example 1 (from the source):**

```text
grid = [[1, 2, 3, 4],
        [7, 7, 7, 7],
        [5, 2, 7, 1],
        [6, 2, 7, 3]]

match_summary(grid) = [(7, 4), (7, 3)]

after the clear step   [[1, 2, 3, 4], [0, 0, 0, 0], [5, 2, 0, 1], [6, 2, 0, 3]]
crush_once(grid)     = [[0, 0, 0, 0], [1, 2, 0, 4], [5, 2, 0, 1], [6, 2, 3, 3]]
```

Row 1 holds four 7s, and column 2 holds 7s in rows 1 to 3. Column 1 reads 2, 7, 2, 2, so it has no match.

**Example 2 (mine):** `match_summary([[5, 5, 5, 6, 6, 6]])` is `[(5, 3), (6, 3)]`, and `crush_once` of that board is `[[0, 0, 0, 0, 0, 0]]`.

**Example 3 (mine):** `match_summary([[1, 1], [1, 1]])` is `[]`, because no stretch has length three.

## Constraints

- The interview reports give no size limits.
- The practice card for the two-part form assumes `1 <= m, n <= 500` and `1 <= grid[r][c] <= 10^9`. The report does not confirm these limits.
- The practice card for the repeated form uses `1 <= m, n <= 50` and `0 <= board[r][c] <= 2000`.

## Variants

1. **Matches with positions:** Write `find_matches(board)`, where 0 marks an empty cell. It returns `(row, col, direction, length)` tuples. The row and column are the 0-based first cell of the match, and the direction is `"V"` for a column match or `"H"` for a row match. All `"V"` matches come first and all `"H"` matches follow. Inside each group, start cells go from the top left to the bottom right. `crush_once(board)` keeps its meaning. This example is from the source:

   ```text
   board = [[1, 2, 2, 2],
            [1, 3, 4, 5],
            [1, 3, 3, 3],
            [6, 7, 8, 9]]

   find_matches(board) = [(0, 0, "V", 3), (0, 1, "H", 3), (2, 1, "H", 3)]
   crush_once(board)   = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 3, 4, 5], [6, 7, 8, 9]]
   ```

2. **Repeat until stable:** Write `crush_until_stable(board)`. It plays rounds until the board has no match and returns the final board. The source gives no example. This one is mine, and it continues Example 1. The fall in round 1 puts three 2s together in column 1, so a second round clears them.

   ```text
   crush_until_stable(grid) = [[0, 0, 0, 0], [1, 0, 0, 4], [5, 0, 0, 1], [6, 0, 3, 3]]
   ```

3. **JSON in, JSON out:** The practice card for the two-part form reads `{"grid": [[...], ...]}` and prints an object with `matches` and `grid`. Write `match_report(text)`, which takes the input text and returns the output text. For Example 1 the output holds `"matches": [[7, 4], [7, 3]]` and the board after one round.

4. **Plain text in, plain text out:** The practice card for the repeated form starts with a line `m n`, and `m` lines of `n` space-separated integers follow. The output is the stable board in the same row format, without the size line. Write `stabilize_text(text)`.

## Follow-ups

One candidate did not finish a follow-up in a session with this problem and an autocomplete problem. The report does not say what it asked or which problem it belonged to. The follow-ups below are mine, and they are likely next questions.

1. Can you play the repeated version on the given board without a second board or a list of cells? Write `crush_until_stable_in_place(board)`, which changes the board and returns `None`.
2. Does the repeated version have to end, and how many rounds can it take?
3. The board is large and each round clears only a few cells. How do you avoid a full scan in every round?
4. How does the code change when a match needs `k` cells?
5. A player swaps two neighboring tiles. How do you check quickly that the swap creates a match?
6. New random tiles now fill the empty cells after each fall. What changes?

## Assumptions

1. **Order of directions:** `match_summary` lists row matches first, and `find_matches` lists column matches first. The two reported forms differ, so each function follows its own form.
2. **Order inside a group:** In `find_matches`, both groups are sorted by start row and then by start column. The source only says top left to bottom right, and this is my reading for column matches.
3. **Zero:** A 0 never matches, and it separates the stretches on its two sides. The base form promises positive values, but every function accepts zeros.
4. **Touching stretches:** Two stretches of different values may touch, and each one is reported. Diagonal neighbors never count.
5. **Shortest match:** Length 3 is a match and length 2 is not.
6. **One round with nothing to clear:** `crush_once` still lets values fall. A board that starts with a gap under a tile changes even when it has no match.
7. **Stable:** A board is stable when it has no match. `crush_until_stable` therefore returns a board without a match exactly as given, even when a tile sits above a gap. This agrees with the practice card's reference behavior.
8. **Input is kept:** Every function except `crush_until_stable_in_place` leaves its input unchanged and returns a new board.
9. **Empty boards:** `[]` and boards with empty rows are allowed. They have no matches and come back with the same shape. In the plain text format, `m` and `n` must be at least 1.
10. **Bad input:** A row of a different length, a negative value or a value that is not an `int` raises `ValueError`. `True` and `False` also count as bad values. The size limits from the practice cards are not enforced.
11. **Bad text:** Numbers in the plain text format use only the ten ASCII digits. A wrong count of rows or values raises `ValueError`. Blank lines before and after the content are ignored. JSON that does not parse, or that has no `grid` list, also raises `ValueError`.
