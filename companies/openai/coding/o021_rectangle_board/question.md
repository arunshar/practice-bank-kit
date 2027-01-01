# o021: Rectangle board with point coverage counts and undo

**Kind:** coding (topic stacks, queues and monotonic structures). **Roles:** SWE, RS. **Level:** untagged, and one report comes from a candidate who targeted Staff. **Round:** phone screen and onsite coding. **Last asked:** Nov 2026. **Mentions:** 4 linked discussions, and 2 in the trend count for Aug to Oct 2026. **Difficulty:** medium. **Frequency label:** medium. **Source:** a reported OpenAI interview (Nov 2026).

The rules of the five parts below follow the page of the five-part question. It names `count_at` and gives no other method names or signatures, so those were written for this bank. The warm-up comes from another page. That page says only the three operations were reported, and that its detailed rules were added for practice.

## Problem

Build a board that holds axis-aligned rectangles, tells how many of them cover a given place, and can take changes back.

### Warm-up: three commands on a plane

Write `PlaneBoard` with these methods:

- `add(x1, y1, x2, y2) -> None` places a rectangle. The two points are opposite corners, and they may come in any order.
- `count(x, y) -> int` returns how many rectangles now on the board cover the point. The edges and corners belong to the rectangle.
- `undo() -> bool` takes back the latest `add` that is still in effect. It returns `False` and changes nothing when there is none.

A call to `count` is not a change, so `undo` skips it. Two identical rectangles count as two. A rectangle may have zero width, zero height or both.

Then write `run_commands(text) -> list[int]`. The first line of the text holds the number of commands $q$. Each later line is `ADD x1 y1 x2 y2`, `COUNT x y` or `UNDO`. Return one number for each `COUNT`, in order.

### The five-part grid version

The board is now a grid of cells, and each rectangle has an id. Write `GridBoard(rows, cols)`. The parts arrive one at a time.

1. **Add and count:** `add(rect_id, r1, c1, r2, c2) -> None` places a rectangle that covers every cell between two opposite corner cells, with both corners included. `count_at(row, col) -> int` returns how many rectangles cover the cell.
2. **Replace and remove by id:** When `add` gets an id that is already on the board, the new rectangle replaces the old one. `remove(rect_id) -> bool` takes the rectangle off the board.
3. **Fast counts:** `count_at` must now run in $O(1)$ time. Adding and removing may cost time in proportion to the area of the rectangle.
4. **Undo:** `undo() -> bool` takes back the most recent successful change. A replace is one such change, and its undo brings the previous rectangle back.
5. **Remove at a cell:** `remove_at(row, col) -> set[str]` removes every rectangle that covers the cell and returns the removed ids. One `undo` call brings all of them back.

`remove` returns `False` and changes nothing when the id is not on the board.

The class also has a small helper, `get(rect_id)`, which returns the rectangle as `(top, left, bottom, right)`, or `None` when the id is not on the board. The helper was added for this bank.

## Examples

**Example 1 (warm-up, from the source):**

```text
7
ADD 0 0 2 2
ADD 1 1 3 3
COUNT 1 1
UNDO
COUNT 1 1
UNDO
COUNT 1 1
```

The answers are `2`, `1`, `0`.

**Example 2 (grid version, written for this bank):** The board is `GridBoard(4, 5)`.

| Call | Result |
|---|---|
| `add("A", 0, 0, 1, 2)` | |
| `add("B", 1, 1, 3, 3)` | |
| `count_at(1, 2)` | `2` |
| `add("A", 3, 3, 3, 4)`, which replaces the old `A` | |
| `count_at(1, 2)`, `count_at(3, 3)` | `1`, `2` |
| `remove("C")` | `False` |
| `undo()` | `True` |
| `count_at(1, 2)`, `count_at(3, 3)` | `2`, `1` |
| `remove_at(1, 1)` | `{"A", "B"}` |
| `count_at(1, 1)` | `0` |
| `undo()` | `True` |
| `count_at(1, 1)` | `2` |
| `undo()`, `undo()`, `undo()` | `True`, `True`, `False` |

The failed `remove` is never undone, because it did not change the board. The first `undo` therefore takes back the replace.

## Constraints

- **Warm-up (from the source page, added there for practice):** $1 \le q \le 5000$, and every coordinate is an integer with absolute value at most $10^9$.
- **Grid version:** The source gives no limits. Assume at most $1000 \times 1000$ cells.
- **Required cost from Part 3 on (from the source):** `count_at` runs in $O(1)$, and adding or removing a rectangle costs time in proportion to its area.
- **Time:** The source calls the amount of code high for one round. It suggests two practice targets. Write Parts 1 to 3 in 25 minutes and check `count_at` against a full recount. Then write undo and the removal at a cell in 20 minutes.

## Variants

- **Plane version:** This is the warm-up above. It has no ids, no replace and no remove, and its coordinates are far larger than a grid could be.
- **Grid version:** This is the five-part problem above.
- **Separate replace (this bank's own):** An earlier edition of this entry guessed different rules for Part 2, and they remain useful practice. In `SeparateReplaceBoard`, `add` returns `True` for a new id and `False` for an id that is on the board. `replace(rect_id, r1, c1, r2, c2)` returns `True` for an id that is on the board and `False` for any other. A call that returns `False` changes nothing. All other methods stay the same.
- **Related titles:** The source lists four practice problems with similar names, and only the titles were visible. They are a rectangle manager with a point overlap query, an overlap counter with add and remove, a grid with replace, remove, undo and batch remove, and a board with point queries and undo. The parts above cover each named operation.

## Follow-ups

The source raises one question to settle before you code: what does a failed call, such as removing an unknown id, do to the undo history?

**Reported results:** Time ran out for one candidate during Part 3. A second candidate solved all five parts and needed hints along the way. A third completed Part 3, talked through Part 4 without completing the code, and did not pass.

The questions below were written for this bank.

1. How would you add `redo`?
2. How would you make `remove_at` faster when the board holds many rectangles that do not cover the cell?
3. What would you do if areas are huge and an update in proportion to area is too slow?
4. How would you handle many more commands on the plane, for example $q = 10^5$?
5. How would you limit the memory of the undo history?
6. How would you make the board safe for several threads?

## Assumptions

1. **Which model:** The five-part page uses grid cells, and the warm-up page uses a plane. This entry solves both, and the grid version is the main one.
2. **Touching rule:** Both models include the border. On the plane, two rectangles that share only an edge or a corner both cover the shared points. On the grid, two rectangles in neighbouring cells share no cell.
3. **Zero size:** On the plane, a rectangle with zero width or height covers a segment or a point. On the grid, equal corners cover exactly one cell.
4. **Corner order:** Opposite corners may come in any order in both versions.
5. **Grid bounds:** Rows run from 0 to `rows - 1` and columns from 0 to `cols - 1`. A corner or a queried cell outside the grid raises `ValueError`. Nothing is clipped, and a negative index is never read from the end.
6. **Order of checks:** Bad arguments raise `ValueError` before the id is looked up. A call that raises changes nothing and adds nothing to the undo history.
7. **Types:** Coordinates and sizes must be plain integers, and `True` and `False` are rejected. The grid sizes must be at least 1. An id must be a string, and the empty string is allowed.
8. **Replace with the same rectangle:** This is a successful change, so it uses one `undo`.
9. **Remove at an empty cell:** It returns an empty set, and it is not a change.
10. **Undo:** The source asks only for the undo of the most recent successful change. This entry also lets repeated calls go further back, one change at a time. `undo` returns `False` when nothing is left. An undo is not itself a change. An id may be added again after it is removed.
11. **Failed calls:** A failed call adds nothing to the undo history, so the next `undo` takes back the last change that worked.
12. **Command text:** Command words are upper case. Numbers use the ASCII digits with an optional minus sign. Blank lines are skipped. A wrong command count, an unknown command or a wrong number of arguments raises `ValueError`. The upper limits on $q$ and the coordinates are promises about the input, so the code does not check them.
