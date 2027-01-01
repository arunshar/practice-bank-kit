# p003: Number of islands

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE and Infra Eng, level not tagged, round phone screen, difficulty medium, reported Oct 2026, Aug 2026 and Dec 2025, 3 mentions, reported frequency low for Problem 1 and single report for Problem 2.

**Source:** These are reported Apple interviews.

- **Problem 1 (Oct 2026 and Aug 2026):** The source gives the full problem.
- **Problem 2 (Dec 2025, SWE phone screen):** The source gives the full statement, two examples and the limits.

## Problem

**Problem 1, a fixed map:** You receive a map as a two-dimensional grid of one-character strings. The character `'1'` marks land, and the character `'0'` marks water.

Two land cells belong to the same island when you can walk from one to the other over land, moving only up, down, left or right. Everything outside the grid is water, so an island may touch the border.

Write `count_islands(grid)`, which returns the number of separate islands.

**Problem 2, land that appears over time:** The map has `m` rows and `n` columns, and at the start every cell is water. You receive a list `positions`. Step `i` turns the cell in row `r` and column `c` into land, where `positions[i] = [r, c]` and both numbers start at 0.

Return a list `answer` in which `answer[i]` is the number of islands right after step `i`. Islands follow the same rule as in Problem 1. The source gives no function name, so this bank uses `counts_as_land_appears(rows, cols, positions)`.

## Examples

**Problem 1:** Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

**Example 1:** the answer is `1`.

```text
grid = [["0","1","1","1","0"],
        ["0","1","0","1","0"],
        ["1","1","0","0","0"],
        ["0","0","0","0","0"]]
```

**Example 2:** the answer is `4`.

```text
grid = [["1","1","0","0","1"],
        ["1","1","0","0","1"],
        ["0","0","1","0","0"],
        ["0","0","0","1","1"]]
```

**Example 3:** `grid = [["0"]]` gives `0`.

**Example 4:** `grid = [["1","0"],["0","1"]]` gives `2`, because the two land cells touch only at a corner.

**Problem 2:** The first two rows come from the source, and the other two are mine.

| `m` | `n` | `positions` | Answer | Reason |
|---|---|---|---|---|
| 3 | 3 | `[[0,0],[0,1],[1,2],[2,1],[1,1]]` | `[1,1,2,3,1]` | Cell (1, 1) touches all three islands, so they merge. |
| 1 | 1 | `[[0,0]]` | `[1]` | The only cell becomes the only island. |
| 2 | 2 | `[[0,0],[0,1],[1,0],[1,1]]` | `[1,1,1,1]` | The last cell touches two cells of the same island. |
| 1 | 3 | `[[0,0],[0,0],[0,2],[0,0]]` | `[1,1,2,2]` | A repeated position changes nothing. |

## Constraints

**Problem 1:**

- The number of rows and the number of columns are each between 1 and 100.
- Every cell is the string `'0'` or the string `'1'`.

**Problem 2 (from the source):**

- `m` and `n` are each between 1 and 10,000.
- The product `m * n` is between 1 and 10,000.
- `positions` holds between 0 and 10,000 entries.
- Every position names a cell of the map.

## Variants

**Union-find only (from the source):** This version came from a phone screen for an infrastructure role that focuses on Kubernetes. The interviewer hands you a rough, unfinished union-find class, and you complete it first. You then count the islands with that class alone, and DFS and BFS are banned. The report does not show the skeleton. This bank uses a class `Grouping` with `find`, `union` and `group_count`, and a function `count_islands_with_grouping(grid)`.

## Follow-ups

Follow-ups 1 to 3 come from the source, with Problem 1. Follow-ups 4 to 7 are mine.

1. Compare DFS, BFS and union-find before you write code. When would you pick each one?
2. How do you check `find` and `union` before you use them on the grid?
3. The same phone screen ended with about ten quick Kubernetes questions, and only one is recorded. A pod needs a token to call an external service, so how do you supply it? The questions came fast and with little feedback.
4. The grid is too large for memory and arrives one row at a time. How do you count the islands?
5. What changes if land also joins at the corners?
6. What changes if land can turn back into water?
7. In Problem 2, the map is a billion cells wide and high, but only a few thousand cells become land. What do you change?

## Assumptions

- **Corners:** Cells that touch only at a corner are not joined.
- **Border:** An island that touches the border counts like any other island.
- **Cell values:** Only the strings `'0'` and `'1'` are valid. The integers 0 and 1, and any other value, raise `ValueError`.
- **Shape:** Rows of different lengths raise `ValueError`.
- **Empty input:** The constraints exclude an empty grid. The functions still accept `[]` and `[[]]`, and they return 0 because there is no land.
- **Large input:** The code does not enforce the upper limits of either problem.
- **Input safety:** The functions do not change the grid or the list of positions.
- **Skeleton:** The items in `Grouping` are the integers from 0 to `size - 1`. A size of 0 is allowed. A bad size or a bad item raises `ValueError`, and booleans are rejected too.
- **Group count:** `Grouping(size)` starts with every item in its own group. The attribute `group_count` holds the current number of groups.
- **Representative:** `find` may return any member of the group, as long as all members get the same answer until the next `union`.
- **Repeated union:** Joining two items that already share a group changes nothing and returns `False`. Joining an item with itself does the same.
- **Repeated land:** The source does not say whether `positions` may repeat a cell in Problem 2. Here a position that is already land leaves the count unchanged and still adds one entry to the output.
- **Sizes in Problem 2:** `rows` and `cols` must be integers of at least 1, and a position must hold exactly two integers that name a cell of the map. Any other number raises `ValueError`, and so do a boolean, a position with one number and a position with three numbers.
- **Positions as a stream:** `positions` may be any iterable, such as a list or a generator.
