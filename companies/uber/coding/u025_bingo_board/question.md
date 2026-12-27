# u025: Random 3x9 Bingo board generator

**Kind:** coding | **Topic:** probability and statistics | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, object-oriented design, 60 minutes | **Reported:** Jun 2026 (last asked 6 Jun 2026) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). The report gives the rules and a few notes. It gives no example board and no function signature.

## Problem

Write a generator that returns a random Bingo board. The board has 3 rows and 9 columns, and it follows these rules:

1. Each row holds exactly 5 numbers and 4 blanks. A blank is written as `0`.
2. Each column has its own range of values. Column 0 holds values from 1 to 10, column 1 from 11 to 20, column 2 from 21 to 30, and so on. Column 8 holds values from 81 to 90.
3. The board is filled cell by cell. At each cell, the program decides at random whether to place a number or a blank. The decision must take into account what the row already holds, so that every rule can still be met at the end.

The round is about object-oriented design, so keep the rules, the random choices and the check of a board in separate parts. Write:

- `BoardRules(rows=3, columns=9, numbers_per_row=5, values_per_column=10, min_per_column=0, sorted_columns=False)`, which holds the rules and rejects rules that no board can meet.
- `BingoBoardGenerator(rules, rng)` with a method `generate()`, which returns a new board as a list of rows.
- `is_valid_board(board, rules)`, which returns `True` or `False`.

The last two fields of `BoardRules` belong to the variants.

## Examples

The report has no examples. All of these were written for this bank.

This board is valid:

```text
 1  0 21  0 41  0 61  0 81
 0 12  0 32 42  0  0 72 90
10 20  0  0 43 55  0 80  0
```

Each of these single changes to it makes it invalid:

```text
Change                      Reason
row 0, column 0 becomes 0   row 0 has only 4 numbers
row 0, column 1 becomes 11  row 0 has 6 numbers
row 0, column 0 becomes 11  11 is outside the range of column 0
row 0, column 8 becomes 80  80 is outside the range of column 8
row 1, column 4 becomes 41  41 appears twice
```

## Constraints

- The size is fixed at 3 by 9 in the report. The classes above accept other sizes, which is a choice of this bank.
- The output is random, so a test checks the rules on many boards. It does not compare against one expected board.
- The report states no time limit and no memory limit.

## Variants

The report raises only the first variant, as a point to clarify. The other four were written for this bank.

1. **Ordered columns:** Numbers in a column must increase from top to bottom, as on a standard card. Blanks between them are ignored. Set `sorted_columns=True`.
2. **No empty column:** Every column must hold at least one number. Set `min_per_column=1`. A larger minimum is allowed when some board can meet it.
3. **Every board equally likely:** Write `generate_uniform()`, which returns each valid board with the same probability.
4. **Count the boards:** Write `count_boards()`, which returns how many different valid boards exist. The default rules give 824975441610163200000. With 2 rows, 3 columns, 2 numbers per row and 2 values per column, the answer is 60. It falls to 27 with ordered columns, and to 48 with at least one number in every column.
5. **A sheet of six:** Write `generate_sheet()`, which returns 6 boards that together use each number from 1 to 90 exactly once.

## Follow-ups

The report suggests the first two. The others were written for this bank.

1. Must the numbers in a column be in increasing order, and what changes if they must?
2. How do you check a generator whose output is random?
3. Does `generate()` return every valid board with the same probability?
4. What goes wrong if each cell is decided by a fair coin?
5. How would you make a game reproducible for support or for an audit?
6. How would you give one million players different boards?
7. The interviewer now asks for a random minesweeper board with exactly `k` mines. What carries over?
8. What if every column must hold an exact count of numbers that is given in advance?

## Assumptions

- **Distinct numbers:** The report does not say whether a number can repeat. Here no number appears twice on a board. The column ranges do not overlap, so only repeats inside one column matter.
- **Order in a column:** The report leaves this open. The default has no order rule, and variant 1 adds it. The order is strict, because repeats are not allowed.
- **Count per column:** The report mentions column constraints and gives only the value ranges. By default a column can hold 0, 1, 2 or 3 numbers. Variant 2 adds a minimum.
- **Range ends:** Both ends of a range are included. The value 10 belongs to column 0, and 11 belongs to column 1.
- **What random means:** In `generate()`, every allowed placement of blanks is equally likely, and the values are then drawn evenly. Variant 3 asks for the stronger rule on whole boards. A sheet has no promise about equal probability.
- **Source of randomness:** The caller can pass a `random.Random` object. Equal seeds and equal calls give equal boards. Without one, the generator makes its own.
- **Bad rules:** A size below 1, a value of the wrong type, a boolean in place of an integer, more numbers per row than columns, more rows than values per column, or an unreachable minimum raises `ValueError`.
- **Bad boards:** `is_valid_board` returns `False` for a wrong shape or a wrong cell type. It does not raise an error for the board.
- **Sheet:** `generate_sheet()` raises `ValueError` when the numbers do not divide evenly into boards, or when `min_per_column` is not 0.
