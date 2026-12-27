# s082: Number of islands

**Metadata:** kind coding, topic graph traversal, topological order and union-find, role Software Engineer, level SDE2, round hiring event part 1 (combined with standard behavioral questions and a few conceptual ones), reported Jul 2026, 1 mention, difficulty not tagged.

**Source:** a reported Microsoft interview (Jul 2026). The candidate gave only the title of the question. The source added the full problem, the limits and one example, and this entry restates them.

## Problem

You receive a map with `m` rows and `n` columns. Each cell holds one character. The character `'1'` marks land, and the character `'0'` marks water.

Two land cells belong to the same island when you can walk from one to the other over land, moving only up, down, left or right. Everything outside the map is water, so an island may touch the border.

Write `count_islands(grid)`, which takes the rows of the map and returns the number of separate islands.

The source also gives a text format for test input. The first line holds `m` and `n`. Each of the next `m` lines holds `n` characters, and the characters may be written with or without spaces between them. The output is one integer. Write `count_islands_from_text(text)`, which reads this format and returns the count.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:** the answer is `1`.

```text
4 5
11110
11010
11000
00000
```

**Example 2:** the answer is `4`. The cells on the falling diagonal touch only at their corners, so they are three separate islands.

```text
3 4
1 0 0 1
0 1 0 1
0 0 1 0
```

**Example 3:** a 1 by 1 map gives `0` for `'0'` and `1` for `'1'`.

## Constraints

- `1 <= m, n <= 300`
- Every cell is the character `'0'` or the character `'1'`.

## Variants

The source shows no variants. Both of these are my additions, and they are common extensions of this problem.

1. **No search allowed:** Write a class `Grouping(size)` that holds the items `0` to `size - 1`, each in its own group at the start. It offers `find(item)`, `union(first, second)` and the attribute `group_count`. Then write `count_islands_with_grouping(grid)`, which counts the islands with that class and without walking through the map from cell to cell.
2. **Land that appears over time:** The map starts as all water, and cells become land one at a time. Write `counts_as_land_appears(rows, cols, positions)`, which returns the island count after each step. For a 3 by 3 map and the positions `(0,0), (0,1), (1,2), (2,1), (1,1)`, the answer is `[1, 1, 2, 3, 1]`.

## Follow-ups

The source shows no follow-ups. It says only that the round included a few conceptual questions, and it does not list them. These six are mine.

1. Which methods can solve this problem, and when would you pick each one?
2. May the function overwrite the map to save memory? What does that cost, and how much does it save?
3. The map is too large for memory and arrives one row at a time. How do you count the islands?
4. What changes if land also joins at the corners?
5. What changes if land can turn back into water?
6. The map is so large that it is split across many machines. How do you count the islands?

## Assumptions

- **Corners:** Cells that touch only at a corner are not joined.
- **Border:** An island that touches the border counts like any other island.
- **Cell values:** Only the strings `'0'` and `'1'` are valid. The integers 0 and 1, and any other value, raise `ValueError`.
- **Rows:** A row may be a list, a tuple or a string of characters. Rows of different lengths raise `ValueError`.
- **Empty input:** The constraints exclude an empty map. `count_islands` still accepts `[]` and `[[]]`, and it returns 0 because there is no land.
- **Large input:** The source states the limit of 300 per side, but the report does not confirm it. The code does not enforce it.
- **Input safety:** The functions do not change the grid.
- **Text blanks:** Spaces, tabs and carriage returns between characters are ignored, and so are blank lines.
- **Text errors:** `m` and `n` must be positive integers in ASCII digits without a sign. A wrong number of rows, a wrong row length or any other character raises `ValueError`.
- **Text output:** `count_islands_from_text` returns the integer, and the caller prints it.
- **Grouping:** A size of 0 is allowed. A bad size or a bad item raises `ValueError`, and booleans are rejected too.
- **Representative:** `find` may return any member of the group, as long as all members get the same answer until the next `union`.
- **Repeated union:** `union` returns `True` when it merges two groups. Joining two items that already share a group changes nothing and returns `False`. Joining an item with itself does the same.
- **Repeated land:** In variant 2, a position that is already land leaves the count unchanged and still adds one entry to the output.
- **Sizes in variant 2:** `rows` and `cols` must be at least 1, and a position outside the map raises `ValueError`.
