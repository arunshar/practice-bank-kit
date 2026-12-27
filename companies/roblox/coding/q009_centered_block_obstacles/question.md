# q009: Obstacle checks for centered blocks on a number line

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE, level untagged, round online assessment, reported Oct 2026, medium difficulty, 1 mention (a single report). The source is a reported Roblox interview (Oct 2026).

## Problem

You have a line of integer cells that has no end in either direction. Every cell is free at the start. You receive a list of operations and handle them from first to last.

- `[1, x]` puts an obstacle on cell `x`. The input promises that `x` is free at that moment.
- `[2, x, size]` asks a yes or no question. Picture a block whose middle cell is `x` and which reaches `size - 1` cells to the left and `size - 1` cells to the right. The question is whether the block fits, which means that no obstacle sits on any of its cells, both end cells included. A block that fits gives the result `"1"`.

The question only looks at the line. It never puts the block there, so only operations of type 1 change the line.

Report the results of the type 2 operations in the order in which they appear.

The report leaves two output details open. It does not say what a blocked question produces, and it does not say whether the results form a list or one joined string. Ask about both before you code. The reference uses this contract:

- `process_operations(operations, blocked="0") -> list[str]` returns one string per question.
- `process_operations_joined(operations, blocked="0") -> str` returns the same results as one string.

## Examples

**Example 1 (the range is from the source):** With `x = 0` and `size = 3`, the question looks at the cells -2, -1, 0, 1 and 2.

The source shows no full input with its output. Examples 2 to 4 are my own, and they use `"0"` for a blocked question.

**Example 2:**

```text
operations = [[2, 0, 3], [1, 3], [2, 0, 3], [1, -2], [2, 0, 3], [2, 0, 2]]
list       = ["1", "1", "0", "1"]
joined     = "1101"
```

The obstacle at 3 is just outside the cells -2 to 2. The obstacle at -2 is on the left end cell, so it blocks size 3. Size 2 looks only at -1 to 1, so it fits.

**Example 3:**

```text
operations = [[1, -5], [2, -5, 1], [2, -4, 1], [2, -7, 2], [2, -7, 3]]
list       = ["0", "1", "1", "0"]
```

A block of size 1 covers only its middle cell.

**Example 4:** Two overlapping questions both succeed, because a question leaves nothing behind.

```text
operations = [[2, 0, 5], [2, 1, 5]]
list       = ["1", "1"]
```

## Constraints

- The source gives no limits on the number of operations, on the coordinates or on `size`.
- Coordinates can be negative, and the source gives no bounds for them.
- The block covers `2 * size - 1` cells.
- For practice, plan for up to 200,000 operations with coordinates and sizes up to about $10^9$. These numbers are my assumption.

## Variants

The full page and the short listing summary describe the same task, and the source reports no variant. The variants below are my own additions for practice.

- **V1, large input:** `process_operations_batch(operations, blocked="0") -> list[str]` returns the same results as the base problem. The whole list is known before you start, and no single operation may cost time proportional to the number of obstacles.
- **V2, removal:** `process_operations_with_removal(operations, blocked="0") -> list[str]` also accepts `[3, x]`, which clears the obstacle on cell `x`.
- **V3, build on success:** `process_operations_building(operations, blocked="0") -> list[str]` changes the rule of type 2. A block that fits is now built, and its cells stop being free for all later operations. A blocked question still changes nothing.
- **V4, largest block:** `largest_block_size(obstacles, x) -> int | None` returns the largest `size` that fits with its middle on `x`. It returns `0` when `x` holds an obstacle and `None` when the line has no obstacles, because then every size fits.

## Follow-ups

The source lists no follow-up questions. An interviewer could reasonably ask these:

1. Why can you not use an array indexed by coordinate?
2. Your insert may shift many elements. When does that matter, and what would you change?
3. What changes if all operations are known before you start?
4. What changes if obstacles can be removed?
5. What changes if a successful question builds the block?
6. How would you answer "what is the largest block that fits here"?
7. How would you extend this to a two-dimensional grid with square blocks?
8. How would you test this when the assessment uses hidden tests?

## Assumptions

- **Blocked result:** A blocked question produces `"0"`. The source does not confirm this value, so it is a parameter named `blocked`.
- **Output shape:** The main function returns a list, and a second function returns the joined string.
- **End cells:** Both ends count. An obstacle exactly on `x - (size - 1)` or `x + (size - 1)` blocks the block. An obstacle one cell farther out does not.
- **Smallest size:** `size` is at least 1, and size 1 covers one cell. A size of 0 or less raises `ValueError`.
- **Occupied cell:** The input promises that `x` is free in `[1, x]`. The code raises `ValueError` when that promise is broken.
- **Removal:** In V2, `[3, x]` raises `ValueError` when `x` holds no obstacle. The other functions reject type 3.
- **Building:** In V3, two built blocks may sit side by side, but they may not share a cell. Placing an obstacle on a built cell raises `ValueError`. Blocks never go away.
- **Malformed input:** An operation that is not a list or a tuple, an unknown type, a wrong number of fields, or a field that is not an integer raises `ValueError`. A boolean does not count as an integer.
- **Repeated obstacles in V4:** A repeated coordinate in `obstacles` has no extra effect, and the list can be in any order.
- **Input safety:** The functions do not change the list that they receive.
