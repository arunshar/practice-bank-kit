# p045: Validate a partly filled Sudoku board

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not tagged, round phone screen (45 minutes), difficulty easy, reported Jun 2026, 1 mention, reported frequency single report.

**Source:** a reported Apple interview (Jun 2026). The question page gave the full base problem in a short form, with no examples and no follow-ups.

## Problem

You receive a 9 by 9 Sudoku board in which some cells hold a digit and the others are empty. Decide whether the digits that are already on the board obey the Sudoku rules.

The board obeys the rules when all three statements hold:

1. Each row holds any given digit at most once.
2. Each column holds any given digit at most once.
3. Each of the nine 3 by 3 boxes holds any given digit at most once. The boxes are the fixed blocks that tile the board.

Empty cells play no part in the check. You do not have to solve the puzzle, and you do not have to say whether a solution exists.

Write `is_valid_board(board)`, which returns `True` when the board obeys the rules and `False` when it does not. The board is a list of nine rows, and each row is a list of nine one-character strings. A digit is one of `'1'` to `'9'`, and an empty cell is `'.'`.

## Examples

The source shows no examples, so all of these are mine. Each line of a block is one row, written as a string to save space.

**Example 1:** the answer is `True`. The digit 5 appears nine times, and no two copies share a row, a column or a box.

```text
5........
...5.....
......5..
.5.......
....5....
.......5.
..5......
.....5...
........5
```

**Example 2:** the answer is `False`, because row 4 holds two 7s. Rows and columns count from 0.

```text
.........
.........
.........
.........
7.......7
.........
.........
.........
.........
```

**Example 3:** the answer is `False`, because column 2 holds two 3s.

```text
..3......
.........
.........
.........
.........
.........
.........
.........
..3......
```

**Example 4:** the answer is `False`. The two 4s are in different rows and different columns, but they are in the same box.

```text
.........
.........
.........
...4.....
.........
.....4...
.........
.........
.........
```

**Example 5:** the answer is `True`, although nobody can finish this board. The last cell of row 0 needs a 9, and column 8 already has one. The question is only about the digits on the board now.

```text
12345678.
.........
.........
.........
........9
.........
.........
.........
.........
```

**Example 6:** a board with 81 empty cells gives `True`.

## Constraints

- The board has exactly 9 rows and 9 columns.
- Every cell is `'.'` or one of the ASCII characters `'1'` to `'9'`. The character `'0'` is not allowed.

## Variants

The source lists no variants. These three are my additions, and each one is a natural next request.

1. **Show the clashes:** Write `find_conflicts(board)`, which returns every cell whose digit also appears elsewhere in its row, column or box. The result is a list of `(row, col)` pairs in increasing order. A game would paint these cells red. For a board with a 6 at `(0,0)`, `(0,8)` and `(1,1)` and a 2 at `(8,8)`, the answer is `[(0, 0), (0, 8), (1, 1)]`.
2. **Other board sizes:** Write `is_valid_general_board(board, box_rows, box_cols)`. Each box has `box_rows` rows and `box_cols` columns, and the side of the board is `n = box_rows * box_cols`. Cells are integers, where `0` is empty and `1` to `n` are values. Take a 6 by 6 board with a 3 at `(0,0)` and `(1,2)` and nothing else. The answer is `False` for boxes of 2 rows by 3 columns, and `True` for boxes of 3 rows by 2 columns.
3. **Check each move:** Write a class `LiveBoard` that starts empty. `place(row, col, digit)` writes the digit and returns `True` when the board still obeys the rules. Otherwise it changes nothing and returns `False`. `clear(row, col)` empties a cell, and `rows()` returns a copy of the board. For example, `place(0, 0, '5')` gives `True` and `place(0, 8, '5')` then gives `False`. After `clear(0, 0)`, the call `place(0, 8, '5')` gives `True`.

## Follow-ups

The source lists no follow-ups. These are my additions.

1. How would you use less memory for the bookkeeping?
2. How would you decide whether a legal board can be completed?
3. How would you check a very large board that arrives one row at a time?
4. Which tests would you write first?
5. Would you use several threads for this?

## Assumptions

1. **Empty marker:** The source does not name the empty character. This bank uses `'.'`.
2. **Cell type:** The source does not give the cell type. The base problem uses one-character strings, and variant 2 uses integers because values can pass 9.
3. **Legal is not solvable:** A board that breaks no rule now is legal, even when it has no solution.
4. **Bad input:** A board of the wrong shape, a board or row that is not a sequence, or a board with any cell outside the allowed set, raises `ValueError`. This holds even when the board also has a repeated digit. Non-ASCII digits, `'0'`, the empty string, longer strings such as `'12'` and integers in the base problem are all bad cells. In variant 2, `True` and `False` are bad cells too.
5. **No mutation:** The checking functions leave the board unchanged.
6. **What is a clash:** A digit never clashes with itself. In variant 1, two cells clash when they are different cells with the same digit in a shared row, column or box.
7. **Box sizes:** In variant 2, `box_rows` and `box_cols` are integers of at least 1, and anything else raises `ValueError`. A 1 by 1 board is allowed.
8. **Filled cells in variant 3:** Placing on a filled cell replaces the old digit, and the old digit does not count against the new one. Placing the same digit again returns `True`. When the new digit is refused, the old digit stays. Clearing an empty cell does nothing.
9. **Bad moves in variant 3:** A row or column that is not an integer from 0 to 8, or a digit outside `'1'` to `'9'`, raises `ValueError`. Negative indices are bad.
