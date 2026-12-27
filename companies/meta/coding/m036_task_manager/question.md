# m036: Task manager: filter, dedupe and prioritize tasks

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty not stated by the source (medium is the bank's estimate) | roles Data Engineer (the earlier record also listed SWE) | level not stated | round not stated | reported month Nov 2026 | mentions 1

**Source:** a reported Meta interview (Nov 2026). The full question was available, with one example. The report's title mentions a multi-level design, but the source shows no second part.

## Problem

Write a class `TaskManager` that is built from a list of existing tasks. It has a method `print_prioritized_tasks()`.

Each task has eight fields: an id, a description, a completion flag, an optional due date (`YYYY-MM-DD`), an optional parent task id, an optional assignee, a high priority flag and a creation timestamp. Ids are unique. A parent id, when given, always belongs to an existing task.

The method prints tasks under these rules:

1. Keep a task only if it is not completed and has no assignee.
2. Two kept tasks are duplicates when they have the same description and the same due date. Keep only the first of them in input order.
3. Tasks with a due date come first, earliest date first. Tasks without a due date come after all of them.
4. For equal due dates, high priority comes first. Tasks without a due date follow this rule among themselves.
5. For equal priority, the earlier creation timestamp comes first.
6. Print one line per task: `Task ID: {id}, Description: {description}`. If the task has a parent, add `, parent: {parent description}` to the line. The parent may have been filtered out, so look for it among all tasks.

Print nothing when no task qualifies.

**Text input:** The first line is $n$, with $1 \le n \le 10^5$. Then come $n$ lines, one task each:

```text
id|description|completed(0/1)|due date or -|parent id or -|assignee or -|high priority(0/1)|created timestamp
```

The class name, the method name, the fields, the rules and both formats come from the source. These Python names are mine:

- `Task(task_id, description, created_at, due_date=None, high_priority=False, completed=False, assignee=None, parent_id=None)` is one task.
- `TaskManager(tasks=())` takes the tasks in input order.
- `parse_tasks(text)` returns the tasks of a text input, and `report_from_text(text)` returns the printed output for it.
- `add_task(task)`, `complete_task(task_id)` and `assign_task(task_id, assignee)` change the manager.
- `prioritized_tasks()` returns the tasks in the order in which they are printed.

## Examples

### Example 1 (from the source)

Input:

```text
5
1|Write report|0|2024-05-10|-|-|0|100
2|Fix bug|0|2024-05-10|-|-|1|200
3|Buy milk|0|-|-|-|0|50
4|Write report|0|2024-05-10|-|-|1|300
5|Plan trip|0|2024-04-01|-|-|0|400
```

Output:

```text
Task ID: 5, Description: Plan trip
Task ID: 2, Description: Fix bug
Task ID: 1, Description: Write report
Task ID: 3, Description: Buy milk
```

Task 4 is dropped as a duplicate of task 1, although task 4 has high priority.

### Example 2 (mine)

The tasks are given in the order of their ids, and every date is in March 2026.

| Id | Description | Created | Due | Priority | State | Parent |
|---|---|---|---|---|---|---|
| 1 | Launch site | 1 | 10 | normal | assigned to Ana | none |
| 2 | Write copy | 2 | 5 | normal | open | 1 |
| 3 | Fix login | 3 | 5 | high | open | 1 |
| 4 | Write copy | 4 | 5 | high | open | none |
| 5 | Order snacks | 5 | none | high | open | none |
| 6 | Check links | 6 | 5 | normal | completed | none |
| 7 | Draft title | 7 | 20 | normal | open | 2 |
| 8 | Tidy wiki | 0 | none | normal | open | none |
| 9 | Fix login | 9 | 12 | normal | open | 7 |
| 10 | Call vendor | 10 | 1 | normal | open | 8 |

`print_prioritized_tasks()` prints:

```text
Task ID: 10, Description: Call vendor, parent: Tidy wiki
Task ID: 3, Description: Fix login, parent: Launch site
Task ID: 2, Description: Write copy, parent: Launch site
Task ID: 9, Description: Fix login, parent: Draft title
Task ID: 7, Description: Draft title, parent: Write copy
Task ID: 5, Description: Order snacks
Task ID: 8, Description: Tidy wiki
```

- Task 4 is dropped because task 2 has the same description and due date and comes first.
- Tasks 3 and 9 share a description but have different due dates, so both stay.
- Task 1 is not listed because it is assigned, but its description still appears as a parent.

## Constraints

- The source limits the text input to $1 \le n \le 10^5$ tasks. A manager built in code may also be empty.
- A chain of parents can be as long as the number of tasks.
- Bad input raises `ValueError`, and a rejected call changes nothing.

## Variants

The title of the report mentions a multi-level design, and an earlier summary spoke of a part 2 with several levels. The source gives no rules for it. The three variants below are my readings, so ask the interviewer which one applies.

1. **Nested list:** Write `task_tree()`, which returns `(depth, task)` pairs. Each task comes directly before everything below it, and siblings follow the order of the base problem. A task sits below its nearest listed ancestor, or at depth 0 when it has none. `print_task_tree()` prints the descriptions with two spaces per level.

   Example 2 gives this output:

   ```text
   Fix login
   Write copy
     Draft title
       Fix login
   Order snacks
   Tidy wiki
     Call vendor
   ```
2. **Urgent groups first:** Write `task_tree_by_urgency()`. It has the same nesting, but siblings are ordered by the most urgent task in each group. A group is a task and everything listed below it. Example 2 gives the `(depth, id)` pairs (0, 8), (1, 10), (0, 3), (0, 2), (1, 7), (2, 9), (0, 5). Task 8 moves to the front because task 10 below it is due first.
3. **Full parent path:** Write `ancestor_path(task_id)`, which returns the descriptions from the topmost ancestor down to the task. For task 9 it returns `["Launch site", "Write copy", "Draft title", "Fix login"]`.

## Follow-ups

The source shows no follow-ups. These are mine:

1. A screen shows only the first `count` tasks. Write `top_prioritized_tasks(count)`.
2. Tasks change all the time and the list is read often. How do you avoid doing all the work again for each read?
3. What changes if a task can move to another parent?
4. What if a parent may only be done after all of its children?
5. How would you do this in SQL when the tasks live in a database?
6. How would you support more than two priority levels, or another sort order for each user?

## Assumptions

- **First duplicate:** The source says the first qualifying record in input order. It stays first even if its creation timestamp is later. The dropped copy has no effect, so its priority and parent are not merged into the kept one.
- **Filter before duplicates:** The word "qualifying" in the source means that a completed or assigned copy does not hide an open copy.
- **Equal descriptions:** Descriptions are compared exactly, including case and spaces. Two undated tasks with the same description are duplicates. An undated task and a dated one are not.
- **Full tie:** The source gives no rule. Tasks that tie on due date, priority and timestamp keep their input order.
- **Parent order:** A parent may stand after its child in the list given to the constructor. `add_task` needs the parent to be in the manager already. A parent cannot change later.
- **Cycles:** The source does not mention them. A task that is its own ancestor raises `ValueError`.
- **Parent suffix:** A task without a parent gets no suffix. A task with a completed or assigned parent is still listed. The parent id 0 is a real parent.
- **Due date:** In code it is a calendar `date` without a time. A `datetime` or a string raises `ValueError`. Past dates get no special rule. A task due on the last date that Python supports still comes before an undated task.
- **Timestamp:** It is any integer, and a smaller one is earlier. Booleans are rejected here and for ids.
- **Ids:** They are integers of 0 or more.
- **Flags:** In code, `completed` and `high_priority` are `True` or `False`. Other values, such as 0 or `"0"`, raise `ValueError`.
- **Description:** It must be one non-blank line. An assignee is `None` or a non-empty string.
- **Text input:** Numbers use the ASCII digits 0 to 9, and only the timestamp may start with a minus sign. A date has exactly the shape `YYYY-MM-DD` and must exist. Every task line has exactly eight fields, so a description cannot hold `|`. The first line must match the number of task lines. Empty lines at the end and Windows line endings are accepted.
- **Unlisted ancestors in variants 1 and 2:** A child skips completed, assigned and dropped duplicate ancestors, and it moves up to the nearest listed one. The children of a dropped duplicate do not move to the copy that was kept.
- **Duplicates in variants 1 and 2:** The duplicate rule covers the whole manager, even when the two copies have different parents.
- **Empty result:** Nothing is printed, and the lists are empty. A `count` larger than the list returns the whole list, and a negative one raises `ValueError`.
