# a014: Number of islands with area and streaming follow-ups

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE, SDE new grad, SDE intern | level: untagged | round: onsite coding | reported month: Aug 2026 and Oct 2026 | mentions: 3 | difficulty: medium | listed frequency: low

**Source:** reported Amazon interviews (Aug 2026 and Oct 2026). A listing summary, a full question page and one interview report were available. The question page says that new-grad candidates got this in an onsite round that mixed coding and behavioral questions. It came after a problem on the most frequent values. Intern candidates got it alone. The interview report had it in the third round, together with behavioral questions.

## Problem

You get a map with $m$ rows and $n$ columns. Each cell holds the character `1` for land or `0` for water.

Two land cells belong to the same island when you can walk from one to the other over land, and each step goes up, down, left or right. Cells that touch only at a corner are not connected by that touch.

Return the number of islands.

Implement `count_islands(grid)`, where `grid` is a list of $m$ rows and each row is a string of length $n$.

In the interview report, the input was text. The first line held `m n`, and the next $m$ lines held the rows. The output was one integer. Implement `count_islands_from_text(text)` for that format.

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

**Example 3:** The answer is 1. The two arms belong to one island because the bottom row joins them.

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

The first two limits come from the interview report.

- $1 \le m, n \le 300$.
- Every cell is `0` or `1`.
- Every row has the same length. The text format in the report implies this.

## Variants

1. **Largest area:** Return the area of the largest island, which is its number of cells. Implement `largest_island_area(grid)`. Example 1 gives 4, Example 2 gives 1, Example 3 gives 7 and Example 4 gives 0.
2. **Count and area together:** Return both numbers from one call and visit the map only once. Implement `count_and_largest_area(grid)`, which returns the pair `(count, largest)`. Example 1 gives `(3, 4)`.
3. **Rows as a stream:** The map arrives one row at a time, and you may not store all of it. Implement the class `IslandStream(width)` with the methods `add_row(row)`, `count()` and `largest_area()`. The two answers must be correct for the rows received so far. This table is my own trace of Example 3:

| Row received | `count()` | `largest_area()` |
| --- | --- | --- |
| `101` | 2 | 1 |
| `101` | 2 | 2 |
| `111` | 1 | 7 |

## Follow-ups

The first five come from the source, and the last one is mine.

1. How do you get the size of the largest island in the same pass as the count?
2. You now receive only one row at a time, and the full map does not fit in memory. How do both answers stay correct after each row?
3. May you change the grid to mark visited cells? What do you do if you may not?
4. Can the stream end in the middle of an island, and what changes if it can?
5. Write the count both with a loop and with recursion. What goes wrong with recursion on a large map that is all land?
6. How little memory can a streaming solution use?

## Assumptions

1. **Connection:** Only up, down, left and right connect cells. A corner touch does not.
2. **Edges:** The map does not wrap around. Land on the border is normal land.
3. **Input changes:** The caller keeps the grid, so the functions do not modify it.
4. **Cell values:** One source page shows a matrix of 0s and 1s, and the report shows characters. I use the characters `0` and `1`. Any other value, including the integer 1, raises `ValueError`. A row may be a string or a list of one-character strings.
5. **Empty map:** A grid with no rows has 0 islands and a largest area of 0. A row of length 0 raises `ValueError`. So does a grid that is one bare string, because Python would read each character as a row.
6. **Uneven rows:** Rows of different lengths raise `ValueError`.
7. **No land:** The largest area is 0.
8. **Ties for the largest area:** The answer is only the area, so ties do not matter.
9. **Row width of the stream:** The source leaves this open. I assume that the width is known before the first row and never changes. A width that is not an integer of at least 1 raises `ValueError`.
10. **When the stream is queried:** The source leaves this open too. I assume that the caller may ask after any row, and also before the first row, when both answers are 0.
11. **End of the stream:** The stream may end at any row, and no closing call exists. An island that touches the last row counts with the cells received so far.
12. **Bad stream row:** A row with the wrong length or a wrong character raises `ValueError` and leaves the earlier answers unchanged.
13. **Stream memory:** The stored state may grow with the row width, but not with the number of rows.
14. **Text format:** Both sizes are at least 1 and use the ASCII digits 0 to 9. Spaces around a line and blank lines at the start or end are ignored. A wrong number of rows, a wrong row length or a bad character raises `ValueError`. The functions do not enforce the upper limit of 300.
