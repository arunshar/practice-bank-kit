# j011: Task and subtask CSV hierarchy printer

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen and tech screen, about 60 minutes | **Reported:** Nov 2026 | **Mentions:** 5 (a separate trend report counts 4 for Aug to Oct 2026) | **Difficulty:** not stated

**Source:** a reported Stripe interview (Nov 2026). The four parts, two input rows and one output shape were visible. The source left the exact format open and showed no solution. The function names, the error rules and most examples below were added for this bank.

## Problem

You get CSV text in which every row describes either a task or a subtask. A subtask belongs to a parent. Print the rows so that the reader can see which subtask belongs to which parent. The rows come in any order, so a subtask can appear before its parent.

Each row has a date, a row type (`task` or `subtask`), one or two IDs, and a name. More columns can follow the name. The source describes two column orders for subtasks:

```text
date,task,task-id,name,...
date,subtask,subtask-id,parent-id,name,...     (called "subtask_first" here)
date,subtask,parent-id,subtask-id,name,...     (called "parent_first" here)
```

One reported version names the columns. A task row has `timestamp`, `task`, `task_id` and `task_name`. A subtask row has `timestamp`, `subtask`, `parent_id`, `task_id` and `task_name`, so it uses the `parent_first` order. In that version, you first turn the rows into a map from each parent to its children, and then you print.

The work comes in four parts:

- **Part 1:** Tell tasks apart from subtasks, and output the ID and the name of each task.
- **Part 2:** Output each task with its own subtasks beneath it.
- **Part 3:** Give the last subtask of a list a different format. In one reported version, a task has no connector, a subtask that is not last gets `├─`, and the last one gets `└─`.
- **Part 4:** Let a subtask have subtasks of its own, to any depth and in any number.

In some sessions the test cases are ready to run, but you write the code that reads standard input.

This entry uses these names:

```python
def parse_rows(text, layout="subtask_first") -> list[TaskRow]: ...
def task_lines(text) -> list[str]: ...                                        # Part 1
def grouped_lines(text, layout="subtask_first") -> list[str]: ...             # Part 2
def tree_lines(text, layout="subtask_first", style=BOX_STYLE,
               orphans="error") -> list[str]: ...                             # Parts 3 and 4
def detect_layout(text) -> str: ...                                           # Variant 2
def print_tree(source, target, layout="subtask_first") -> None: ...           # stdin to stdout
```

## Examples

**Example 1, input rows from the source (parent ID first):**

```text
01/01/2025,task,T1,cook dinner
01/01/2025,subtask,T1,T2,buy groceries
```

The source does not print the output for these rows. Under the assumptions below, the outputs are:

```text
Part 1:         T1 - cook dinner

Part 2:         T1:
                  T2 - buy groceries

Parts 3 and 4:  T1 - cook dinner
                └─ T2 - buy groceries
```

**Example 2, the Part 2 output shape from the source:** It only illustrates the format and does not belong to Example 1:

```text
parent task 1:
  subtask 1 - name
  subtask 2 - name
parent task 2:
  subtask 1 - name
  subtask 2 - name
```

**Example 3, one level of subtasks (added for this bank, subtask ID first):**

```text
01/02/2025,subtask,S1,T1,buy groceries
01/01/2025,task,T1,cook dinner
01/01/2025,task,T2,clean house
01/03/2025,subtask,S3,T2,vacuum
01/03/2025,subtask,S2,T1,chop onions
01/04/2025,task,T3,rest
```

```text
Part 2:                    Part 3:
T1:                        T1 - cook dinner
  S1 - buy groceries       ├─ S1 - buy groceries
  S2 - chop onions         └─ S2 - chop onions
T2:                        T2 - clean house
  S3 - vacuum              └─ S3 - vacuum
T3:                        T3 - rest
```

**Example 4, nested subtasks (added for this bank, subtask ID first):**

```text
01/05/2025,subtask,S5,S1,find coupons
01/02/2025,subtask,S1,T1,buy groceries
01/01/2025,task,T1,cook dinner
01/05/2025,subtask,S4,S1,write list
01/03/2025,subtask,S2,T1,chop onions
01/05/2025,subtask,S6,S2,sharpen knife
01/01/2025,task,T2,clean house
01/05/2025,subtask,S7,S5,check drawer
```

```text
T1 - cook dinner
├─ S1 - buy groceries
│  ├─ S5 - find coupons
│  │  └─ S7 - check drawer
│  └─ S4 - write list
└─ S2 - chop onions
   └─ S6 - sharpen knife
T2 - clean house
```

## Constraints

- The source gives no numeric limits. The tests here use up to 60,100 rows and a chain of 3,000 levels.
- Rows come in any order.
- The number of subtasks per parent and the depth have no stated limit.

## Variants

1. **Parent ID first (from the source, less common):** The two ID columns of a subtask are swapped. Pass `layout="parent_first"`.
2. **Unknown column order (added for this bank):** Nobody tells you which order the file uses. `detect_layout(text)` returns it.
3. **Another drawing style (from the source's practice advice):** The indentation and the last-child marker are configurable. `tree_lines` takes a style, which is a tuple of four strings. In order, they go before a child that is not last, before the last child, below a child that is not last, and below the last child. `BOX_STYLE` is the default. `SPACE_STYLE` gives plain two-space indentation.
4. **Missing parents allowed (added for this bank):** `orphans="root"` prints a subtask with an unknown parent as if it were a task.

## Follow-ups

The source lists no follow-ups beyond the four parts. These likely questions were added for this bank:

1. How would you sort the siblings by name, ID or date?
2. What happens when the nesting is very deep?
3. A name contains a comma. What breaks?
4. How do you treat duplicate IDs, missing parents and loops?
5. The file does not fit in memory. What can you still do?
6. New rows keep arriving. How do you keep the printed tree current?
7. How would you test this in the interview?

## Assumptions

1. **Column order:** The default is subtask ID first, because the source calls the other order the minority version. The caller states the order.
2. **Label:** An ID and a name are joined as `ID - name`, with a plain hyphen and one space on each side.
3. **Part 2 format:** The task line is `ID:`, which follows the shape in Example 2. Each subtask line has two spaces before its label. A task without subtasks still gets its line.
4. **Parts 3 and 4 format:** One space follows each connector. Direct children start in column 0. Below a child that is not last, deeper lines start with `│` and two spaces. Below a last child, they start with three spaces. An only child counts as the last child.
5. **Order:** Tasks keep their input order, and so do the subtasks of one parent. Dates do not affect the order.
6. **Dates:** The date is kept as text and is not checked, so an empty date is fine.
7. **IDs:** IDs are exact text, so `1` and `01` differ, and so do `t` and `T`. Tasks and subtasks share one set of IDs. A repeated ID raises `ValueError`, even when both rows are identical. The functions for the four parts and `print_tree` do this check, but `parse_rows` and `detect_layout` do not. Part 1 checks only the task IDs, because it takes no column order.
8. **Missing parent:** It raises `ValueError` by default. Under `orphans="root"`, the subtask becomes a root at its input position and keeps its own subtasks. Any other value of `orphans` raises `ValueError`.
9. **Nesting in Part 2:** The parent must be a task. A subtask of a subtask raises `ValueError` there and works in Part 4.
10. **Loops:** A subtask that is its own parent, or a longer loop, raises `ValueError` in both `orphans` modes.
11. **Cells:** Spaces around a cell are removed, also when they are inside double quotes, so `" cook "` becomes `cook`. Double quotes protect a comma, and two double quotes inside them mean one. A comma or the end of the line must directly follow a closing quote, so a space there raises `ValueError`. An unquoted comma ends the name, and later columns are ignored.
12. **Bad rows:** An unknown row type, too few columns, an empty ID, an empty name, an open quote, or a line break inside an ID or a name raises `ValueError`. Row types are lowercase. A header line is an unknown row type.
13. **Blank input:** Blank lines are skipped. Empty text gives an empty list.
14. **Printing:** Each line ends with one line break. An invalid file prints nothing.
15. **Unknown column order:** `detect_layout` expects a valid hierarchy. It returns `subtask_first` when there are no subtasks. It raises `ValueError` when the rows support both orders or neither.
