# u024: Generate a random Minesweeper board

**Metadata:** kind: coding | topic: probability and statistics | roles: SWE | level: untagged | round: onsite coding 1 | reported month: May 2026 | mentions: 1 | difficulty: untagged

**Source:** a reported Uber interview (May 2026). The original report is one line long: generate several mines at random and print the whole 2D array. The fuller statement, the limits and Example 1 come from the write-up attached to that report.

## Problem

Build the starting board of a Minesweeper game.

You get the number of rows $m$, the number of columns $n$ and the number of mines $k$. Place the $k$ mines on $k$ different cells, chosen at random. Then return the full board with every cell shown:

- A mine cell holds `*`.
- Any other cell holds the number of mines in the cells that touch it by a side or by a corner. A cell has at most eight such neighbors, so the number is from 0 to 8.

Every set of $k$ cells must be equally likely.

Implement three functions:

- `generate_board(m, n, k, seed=None)` returns the random board as a list of rows, and each cell is a one-character string. The same seed gives the same board.
- `board_from_mines(m, n, mines)` returns the board for mine positions that are already known. This part has no randomness, so it can be tested exactly.
- `format_board(board)` returns the printed form, with one line per row and one space between cells.

## Examples

**Example 1 (from the source, with one digit corrected):** For $m=3$, $n=4$, $k=2$, one possible board has mines at row 0 column 0 and at row 2 column 0.

```text
* 1 0 0
2 2 0 0
* 1 0 0
```

The source prints the middle row as `2 2 1 0`. That does not follow its own rule, because no mine touches the cell at row 1 column 2.

The other examples are mine.

**Example 2:** For $m=3$, $n=3$ and mines on all cells except the center, the center holds 8.

```text
* * *
* 8 *
* * *
```

**Example 3:** For $m=2$, $n=3$, $k=0$, only one board exists.

```text
0 0 0
0 0 0
```

**Example 4:** For $m=1$, $n=5$ and mines at columns 1 and 3, the board is `1 * 2 * 1`.

## Constraints

- $1 \le m, n \le 200$
- $0 \le k \le m \cdot n$

## Variants

The source gives no variants. These four were written for this bank.

1. **Your own sampler:** Write `sample_distinct(total, count, rng)`, which returns `count` different integers from 0 to `total - 1` as a set. Every such set must be equally likely. The only random call you may use is `rng.randrange`.
2. **Safe cells:** Write `generate_board_with_safe_cells(m, n, k, safe_cells, seed=None)`. No mine may land on a safe cell, and every placement that obeys this must be equally likely. A game uses this to protect the first click.
3. **Check a board:** Write `is_valid_board(board)`, which tells whether every number on a finished board is right.
4. **Huge board, few mines:** Write `sparse_counts(m, n, mines)`. It returns only the cells that are not mines and have a count of at least 1, as a dictionary from `(row, column)` to the count. It must work when $m$ and $n$ are $10^9$ and there are few mines.

## Follow-ups

The source gives no follow-ups. These were written for this bank.

1. How do you know that every set of $k$ cells is equally likely?
2. What goes wrong if you draw random cells and retry on a repeat?
3. How do you test a function whose output is random?
4. Is it the same if each cell becomes a mine with probability $k/(mn)$?
5. How do you make sure that the first click never hits a mine?
6. The board is served by an online game. What could go wrong with the seed and with the data you send?

## Assumptions

- **Fair placement:** The source only says that placement is random and has no repeats. This entry requires every set of $k$ cells to be equally likely.
- **Too many mines:** A value of $k$ above $m \cdot n$ raises `ValueError`. The code on the source page lowers $k$ to $m \cdot n$ without a message. An error is safer because it does not hide a caller's mistake.
- **Bad sizes:** A size below 1, a negative $k$, a boolean or a value that is not an integer raises `ValueError`. The limit of 200 is not enforced.
- **Output type:** Counts are strings such as `"2"`, so all cells have one type. The source allows a 2D array or printed rows, and `format_board` covers the second form. It adds no newline at the end.
- **Touching:** Corner contact counts. A cell is not its own neighbor, and the board does not wrap around at its edges.
- **Mine positions:** Positions are `(row, column)` pairs counted from 0. A position outside the board, a negative index or a repeated mine raises `ValueError`.
- **Seed:** The seed is an integer or `None`. With `None`, each call gives a fresh board. A call does not disturb the shared random state of the program.
- **Safe cells:** A repeated safe cell counts once. A safe cell outside the board raises `ValueError`, and so does a $k$ that is larger than the number of cells left.
- **Board check:** An empty board or rows of different lengths raise `ValueError`. Any cell that is not `*` or the exact right digit makes the result `False`. A board of only mines is valid.
