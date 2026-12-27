# f094: Game board with drops, group removal and falling pieces

**Metadata:** kind coding, topic shortest paths and grid search, role SWE, level not shown, round phone screen and onsite coding, reported Jan 2026 (last asked 22 Jan 2026), mentions 1, difficulty medium.

**Source:** a reported Snowflake interview (Jan 2026). The full question page was visible, including its solution text, and it had no comments.

## Problem

You build a small utility that behaves like a Connect Four board with `m` rows and `n` columns. Row 0 is the top row. Columns are numbered from 0.

- An empty cell holds the string `"0"` (the digit zero).
- A piece is a color letter such as `"R"`, `"Y"` or `"B"`.

The interview has three parts.

**Part 1, drop a piece:** `drop(color: str, col: int) -> list[list[str]]`

- The piece falls to the lowest empty row of column `col`.
- A full column is an error.
- Return the grid after the drop.

**Part 2, remove touching pieces:** `remove_duplicate() -> list[list[str]]`

- Pieces of the same color belong to one group when they connect up, down, left or right.
- Every group of 2 or more pieces is removed, so its cells become `"0"`.
- Return the updated grid.

**Part 3, falling pieces:** After pieces are removed, the pieces above the gaps fall down and fill them. `drop` and `remove_duplicate` must still work correctly when they are called in any order.

This bank uses the following class. The class name and the constructor come from the source. `from_rows`, `grid` and `remove_until_stable` are additions of this bank.

```python
class GridGame:
    def __init__(self, rows: int, cols: int)
    @classmethod
    def from_rows(cls, board: list[list[str]]) -> "GridGame"
    def grid(self) -> list[list[str]]
    def drop(self, color: str, col: int) -> list[list[str]]
    def remove_duplicate(self) -> list[list[str]]
    def apply_gravity(self) -> list[list[str]]
    def remove_duplicate_and_fall(self) -> list[list[str]]
    def remove_until_stable(self) -> list[list[str]]   # follow-up 1
```

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are ours.

**Example 1 (from the source):** The board is 3 by 3 and empty. The call `drop("Y", 1)` runs four times. The first three calls fill column 1 from the bottom to the top. The fourth call fails because the column is full. The board after the third call is:

```text
0 Y 0
0 Y 0
0 Y 0
```

**Example 2 (from the source):** `remove_duplicate()` turns the left board into the right board.

```text
R Y 0          R 0 0
B Y Y    =>    0 0 0
B R 0          0 R 0
```

The three connected Y pieces and the two B pieces are removed. The two R pieces do not touch each other. This board has a piece with an empty cell under it, so build it with `from_rows`.

**Example 3 (ours):** `apply_gravity()` on the right board of Example 2 gives:

```text
0 0 0
0 0 0
R R 0
```

**Example 4 (ours):** The two R pieces of Example 3 now touch. `remove_until_stable()` on the left board of Example 2 therefore ends with an empty board. `remove_duplicate_and_fall()` on the same board stops at the board of Example 3.

## Constraints

- The source shows no size limits.
- This bank assumes `rows >= 1` and `cols >= 1`.

## Variants

1. **Combined step:** The source also names `remove_duplicate_and_fall()`. It removes the groups and then lets the pieces fall, once.

## Follow-ups

The source shows no follow-up beyond Parts 2 and 3. The questions below are ours.

1. Falling pieces can form new groups. Keep removing and dropping until no group is left.
2. How fast can `drop` be, and what has to stay true after the other methods run?
3. A group now needs `k` pieces before it is removed. What changes?
4. The board is very large and each call changes only a few cells. How do you avoid looking at the whole board?
5. Should the methods return the live grid or a copy?

## Assumptions

1. **Columns and rows:** Both are 0-based, and row 0 is the top. Example 1 fills the middle column with `col = 1`.
2. **Errors:** A full column raises `ValueError`. A column outside `0..cols-1` also raises `ValueError`, and this includes negative numbers. A `col` that is not an `int`, or is a `bool`, raises `ValueError`. A failed drop changes nothing.
3. **Colors:** A color is a string with exactly one letter (`str.isalpha`). Upper and lower case are different colors. Anything else, including `"0"`, raises `ValueError`.
4. **Touching:** Only up, down, left and right neighbors connect. Diagonal neighbors do not. A single piece stays, and two pieces are enough to remove a group.
5. **One pass:** `remove_duplicate` removes the groups that exist when it is called. It does not move any piece. `remove_duplicate_and_fall` runs one removal and then one fall. Groups that the fall creates stay until the next call.
6. **Drop on a board with gaps:** After `remove_duplicate`, a piece can sit above an empty cell. A later `drop` follows the stated rule and takes the lowest empty row of the column, even below that piece. A physical disc would stop on top of the piece, so ask the interviewer which rule they want.
7. **Returned grid:** Every method returns a new copy. Changing it does not change the game.
8. **`from_rows`:** It accepts any rectangular board of `"0"` and color letters, with at least one row and one column. Gaps under pieces are allowed. It copies its input. Bad input raises `ValueError`.
9. **Board size:** `rows` and `cols` must be `int` values of at least 1.
10. **Repeating (follow-up 1):** `remove_until_stable` removes first and lets the pieces fall second, and then repeats. No piece falls before the first removal. The result has no floating piece and no group.
