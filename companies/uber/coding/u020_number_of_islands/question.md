# u020: Count islands in a grid

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE, MLE | level: SDE2, with notes about senior loops | round: phone screen and onsite coding (60 minutes) | reported month: Sep 2026 | mentions: 1 | difficulty: medium | listed frequency: medium

**Source:** a reported Uber interview (Sep 2026). A full question page, one interview report and a trend listing were available. The report says that the phone screen asked the base problem and then the version in which land is added.

## Problem

You get a map with $m$ rows and $n$ columns. Each cell holds the character `1` for land or `0` for water. Everything outside the map is water.

Two land cells belong to the same island when you can walk from one to the other over land, and each step goes up, down, left or right.

Implement `num_islands(grid)`, which returns the number of islands. The grid is a list of $m$ rows, and each row holds $n$ one-character strings.

In the interview report, the input was text. The first line held `m n`, and the next $m$ lines held the rows as strings. The output was one integer. Implement `num_islands_from_text(text)` for that format.

## Examples

**Example 1 (from the source):** The answer is 3.

```text
4 5
11000
11000
00100
00011
```

The other examples are mine.

**Example 2:** The answer is 2, because a corner touch does not connect cells.

```text
10
01
```

**Example 3:** The answer is 1, because the bottom row joins the two arms.

```text
101
101
111
```

**Example 4:** The answer is 0, because the map has no land.

```text
000
000
```

## Constraints

- The question page gives $1 \le m, n \le 100$, and the interview report gives $1 \le m, n \le 300$.
- Every cell is `0` or `1`.

## Variants

1. **Land is added over time:** Implement `num_islands2(m, n, positions)`. The $m$ by $n$ map starts as all water, and each position `[r, c]` turns one cell into land. Return a list with the number of islands after each operation.
   - A position may repeat. Repeated land leaves the count unchanged, and the list still gets an entry for it.
   - An empty list of positions gives `[]`.
   - Limits from the source: $1 \le m, n \le 10^4$, $1 \le mn \le 10^4$, at most $10^4$ positions, and every position is inside the map.
   - My example: `m = 3`, `n = 3` and positions `[[0,0],[0,2],[2,1],[0,1],[0,0],[1,1]]` give `[1,2,3,2,2,1]`.
   - Question u004 covers this variant in full, with larger limits.
2. **Spread of a virus:** Some loops describe an infection that moves through the grid and ask for the number of rounds. The source only names this variant, so the rules here are my choice. Implement `spread_rounds(grid)`, where `0` is an empty cell, `1` is a healthy cell and `2` is an infected cell. In each round, every healthy cell that shares a side with an infected cell becomes infected. Return the number of rounds until no healthy cell is left, or `-1` when some healthy cell can never be infected.
   - My example: `[[2,1,1],[0,1,0],[1,1,1]]` gives `4`.
   - My example: `[[2,0,1]]` gives `-1`.

## Follow-ups

The first three come from the source, and the last three are mine.

1. The map is too large for memory. What do you store, and how do you count? The bank asks for two pieces of code:
   - `num_islands_from_cells(land_cells)` receives only the `(row, column)` pairs of the land cells.
   - The class `IslandStream(width)` receives the map one row at a time through `add_row(row)`. Its method `count()` returns the number of islands in the rows received so far, and it may not store the whole map.
2. Return the size of the largest island after each added cell. Implement `largest_island_sizes(m, n, positions)`. The example of Variant 1 gives `[1,1,1,3,3,5]`. The source says that this twist decided several senior loops.
3. Solve the base problem again with union-find, even if a search already worked. Implement `num_islands_second_method(grid)`.
4. What goes wrong with a recursive search on a large map that is all land?
5. May you change the grid to mark visited cells?
6. What changes if a cell can also turn back into water?

## Assumptions

1. **Connection:** Only cells that share a side are joined. A corner touch does not join them, and the map does not wrap around.
2. **Size limits:** The two sources disagree on the limit (100 and 300). The code enforces no upper limit and is tested at 300 by 300.
3. **Cell values:** A cell is the string `"0"` or `"1"`. Any other value, including the integer 1, raises `ValueError`. A row may be a string or a list of one-character strings.
4. **Input changes:** No function modifies its input.
5. **Empty map:** A grid with no rows, or with only empty rows, has 0 islands. The source limits exclude this case.
6. **Bad shape:** Rows of different lengths raise `ValueError`. So does a grid that is one bare string, because Python would read each character as a row.
7. **Text format:** Both sizes are at least 1 and use the ASCII digits 0 to 9. Spaces around a line and blank lines at the start or end are ignored. A wrong number of rows, a wrong row length or a bad character raises `ValueError`.
8. **Added land:** `m` and `n` must be integers of at least 1. A position that is not two integers inside the map raises `ValueError`, and this includes negative numbers. The product limit is not enforced.
9. **Largest size:** The size is the number of cells. Only the number is returned, so ties do not matter.
10. **Spread rules:** All infections of one round happen at the same time, and empty cells block the spread. The answer is 0 when no cell is healthy at the start, and `-1` when healthy cells exist but no cell is infected. Cells are integers here, and any other value raises `ValueError`.
11. **List of land cells:** The pairs hold integers of at least 0. A repeated pair counts once. The land cells fit in memory, even when the full map does not.
12. **Stream of rows:** The width is an integer of at least 1 and never changes. The caller may ask for the count at any time, and it is 0 before the first row. A bad row raises `ValueError` and leaves the count unchanged.
