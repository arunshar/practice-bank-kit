# f027: Kanban board in React and TypeScript

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite coding | reported Aug 2026 | mentions 1 | difficulty medium | frequency single report

**Source:** a reported Snowflake interview (Aug 2026). The full question page was available. It gives the requirements and two follow-ups. It shows no example, no status names and no starter code.

## Problem

Build a small kanban board with React and TypeScript. The board shows tasks in columns, and each column holds the tasks of one status.

- The statuses have a fixed order from left to right.
- The board has no drag and drop. Each task has a left control and a right control, and a click moves the task to the adjacent status on that side.
- A control is hidden when the task cannot move any further in that direction.

In the interview you write the React code. This bank also checks the state logic with Python tests, so write a class `Board(tasks, statuses)` with these methods. The Python names are mine.

- `tasks_in(status)` returns the tasks of one column from top to bottom. In the base board they follow the order of the `tasks` argument.
- `controls(task_id)` returns the visible controls as a tuple: `("right",)`, `("left", "right")`, `("left",)` or `()`.
- `move(task_id, direction)` returns the board after one click. The old board must stay unchanged.

A `Task` has an `id`, a `title` and a `status`. The default statuses are `todo`, `in_progress` and `done`.

## Examples

The source shows no examples, so all of these are mine. They start from this task list.

| id | title | status |
|---|---|---|
| a | Write spec | todo |
| b | Build API | in_progress |
| c | Fix login | todo |
| d | Set up CI | done |
| e | Add tests | in_progress |

**Example 1 (mine):** The first row shows the columns at the start, and the second row shows them after one click.

| Board | todo | in_progress | done |
|---|---|---|---|
| Start | a, c | b, e | d |
| `move("a", "right")` | c | a, b, e | d |

At the start, task a shows only the right control, task b shows both, and task d shows only the left control. The call `move("a", "left")` at the start changes nothing.

## Constraints

- The source gives no limits for the base problem. A small board has tens of tasks.
- Task ids are unique, and a move never changes an id or a title.
- A task moves by one status for each click.

## Variants

The source lists no separate variants. Its two follow-ups below ask for more code or more design.

## Follow-ups

These two come from the source.

1. **Moved tasks go to the bottom (write the code):** Whenever the status of a task changes, the task becomes the last one in its new column. Write `BottomBoard(tasks, statuses)` with the same methods, plus `ids_in(status)`, which returns the ids of one column from top to bottom. A column that a move does not touch must return the very same tuple object as before, and a task that did not move must stay the very same `Task` object.

   **Example 2 (mine):** The moves run one after another from the starting list.

   | Move | todo | in_progress | done |
   |---|---|---|---|
   | `move("a", "right")` | c | b, e, a | d |
   | `move("b", "left")` | c, b | e, a | d |
   | `move("a", "left")` | c, b, a | e | d |

2. **The board has 100,000 tasks (discuss):** What changes in the design? Cover the cost of rendering and the cost of a state update.

   The source asks only for a talk here. I added one function so that you can practice a part of it. Write `visible_rows(scroll_top, viewport_height, row_height, total, overscan)`, which returns `(first, stop)` for the rows that a scrolled column must draw. The row at `stop` is not drawn.

   **Example 3 (mine):** The column has 100,000 rows of 60 pixels, and the viewport is 600 pixels high.

   | scroll_top | overscan | Result |
   |---|---|---|
   | 0 | 0 | (0, 10) |
   | 30 | 0 | (0, 11) |
   | 60 | 0 | (1, 11) |
   | 6000 | 3 | (97, 113) |

These are mine.

3. A user clicks the right control twice very fast. What happens?
4. What happens to keyboard focus and to a screen reader when a task moves?
5. The board must save each move on a server. How do you handle a failed save or two users who move the same task?
6. How would you test the board?

## Assumptions

- **Statuses:** The source does not name them. I use todo, in progress and done, and the Python classes accept any list of distinct names.
- **Order in the base board:** The source gives no order before follow-up 1. I keep the order of the task list, so a task that moves away and back returns to its old place.
- **Order in the follow-up board:** The columns start in the order of the task list. Only a real status change sends a task to the bottom, and this holds for left and right moves.
- **Move past an edge:** The board ignores it and returns the same board object. The task keeps its place in the column.
- **Bad input in Python:** An unknown id, direction or status raises `ValueError`. So do an empty or repeated id, a repeated status and an empty list of statuses.
- **Bad input in the browser:** The TypeScript reducer ignores an unknown id, because an error in a reducer would take down the page.
- **Hidden control:** The button is not rendered at all. A disabled button would still be visible.
- **Partly visible rows:** Row `i` covers pixels `i * row_height` up to, but not including, `(i + 1) * row_height`. A row counts when it shares at least one pixel with the viewport. A row that only touches the edge does not count.
- **Empty view:** A column with no rows or a viewport of zero height gives `(0, 0)`, even with overscan.
- **Scroll position out of range:** The function uses the nearest valid position. This happens when a column gets shorter.
- **Whole pixels:** The Python function accepts only integers. A browser can report a fraction, so the TypeScript version accepts one.
- **Row height:** All rows have the same height.
