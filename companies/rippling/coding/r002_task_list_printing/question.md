# r002: Task manager that deduplicates, filters, sorts and prints tasks

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not stated | difficulty medium | round phone screen and onsite coding, 60 minutes, with AI and no-AI versions | last reported Nov 2026 | mentions 9 (reports from May to Nov 2026)

**Source:** a reported Rippling interview (Nov 2026). The full question page was available except for one section about the approach. The source gives the rules, the output formats and one example. It does not give method names for the list form, so those names are mine.

Variant 3 comes from a reported Rippling interview (Sep 2026). One report names a full time Software Engineer onsite. It gives the rules, a size limit and one example. Its hints and its solution were not available, and it shows no follow-ups.

## Problem

You receive an unsorted list of tasks. Print the work that somebody can pick up now, in the right order.

A `Task` has these fields, in this order: `task_id`, `description`, `is_done`, `due_date`, `parent_id`, `assignee`, `is_high_priority` and `created_at`. A due date is text such as `"2026-06-01"`, or `None`. A `parent_id` of `-1` means that the task has no parent. An empty `assignee` means that nobody has the task.

**Part 1:** Write `select_tasks(tasks)`, `task_lines(tasks)` and `print_tasks(tasks)`.

1. Two tasks with the same description and the same due date are duplicates. Keep only the first one.
2. Keep a task only if it has no assignee and is not done.
3. Sort by due date, earliest first. For equal due dates, high priority comes before normal priority. If the priority is equal too, the oldest creation time comes first.
4. Print one line per task in exactly this format:

   ```text
   Task ID: {id}, Description: {description}
   ```

   A task that has a parent gets this text at the end of the same line:

   ```text
   , parent: {parent_task_description}
   ```

`select_tasks` returns the tasks, `task_lines` returns the lines, and `print_tasks` prints them.

**Part 2:** The parent now also decides when a task runs. Write `execution_order(tasks)`, `execution_lines(tasks)` and `print_execution_order(tasks)`.

1. A parent runs before its child, and the child runs immediately after its parent is finished.
2. If a task is filtered out, all of its descendants are filtered out too. This holds even for a grandchild that is open and unassigned.
3. The lines have the same format as in part 1.

## Examples

**Example 1 (from the source, for part 2):**

```text
Task(1, "Grandparent - should not appear because assigned", false, "2026-06-01", -1, "user123", false, 1000)
Task(2, "Parent - should not appear because grandparent is filtered", false, "2026-06-02", 1, "", false, 2000)
Task(3, "Grandchild - should not appear because grandparent is filtered", false, "2026-06-03", 2, "", true, 3000)
Task(4, "Unrelated task - should appear", false, "2026-06-10", -1, "", false, 4000)
```

Only task 4 appears. Task 1 is assigned, so tasks 2 and 3 disappear with it. The source states this result in words, and the printed line below follows from the format:

```text
Task ID: 4, Description: Unrelated task - should appear
```

**Example 2 (written for this bank):** The rows are in input order, and every date is in July 2026.

| Id | Description | Done | Due | Parent | Assignee | High | Created |
|---|---|---|---|---|---|---|---|
| 1 | Set up payroll | no | 07-10 | none | none | no | 100 |
| 2 | Send offer letter | no | 07-05 | 1 | none | no | 200 |
| 3 | Order laptop | no | 07-05 | 1 | none | yes | 300 |
| 4 | Send offer letter | no | 07-05 | none | none | yes | 50 |
| 5 | Book desk | yes | 07-01 | none | none | no | 60 |
| 6 | Print badge | no | 07-02 | 5 | none | no | 400 |
| 7 | Plan lunch | no | none | none | none | yes | 10 |
| 8 | Check tax form | no | 07-03 | 2 | none | no | 500 |

Part 1 prints:

```text
Task ID: 6, Description: Print badge, parent: Book desk
Task ID: 8, Description: Check tax form, parent: Send offer letter
Task ID: 3, Description: Order laptop, parent: Set up payroll
Task ID: 2, Description: Send offer letter, parent: Set up payroll
Task ID: 1, Description: Set up payroll
Task ID: 7, Description: Plan lunch
```

Part 2 prints:

```text
Task ID: 1, Description: Set up payroll
Task ID: 3, Description: Order laptop, parent: Set up payroll
Task ID: 2, Description: Send offer letter, parent: Set up payroll
Task ID: 8, Description: Check tax form, parent: Send offer letter
Task ID: 7, Description: Plan lunch
```

- Task 4 is dropped because task 2 comes first in the input with the same description and due date.
- Task 6 appears in part 1. It disappears in part 2 because its parent, task 5, is done.

## Constraints

- The source gives no size limits. I use up to $10^5$ tasks as a working size.
- A chain of parents can be as long as the list.
- A child may come before its parent in the input list.
- Bad input raises `ValueError`. The Assumptions section lists the cases.

## Variants

Variants 1 and 2 come from the Nov 2026 source, and variant 3 comes from the Sep 2026 source. The Nov 2026 source also reports an onsite version with three parts, where finishing two of them is the target.

1. **Record form without AI:** This phone screen models a task as a Java record and asks for `addTask` and `printTasks`. The Python names here are `TaskRecord` and `TaskBoard`.

   - **Fields:** `task_id`, `description`, `due_date`, `is_priority_task`, `created_date`, `assignee`, `is_done` and `parent_task_id`. Both dates are integers.
   - **Part 1:** `add_task(task)` stores a task. `task_lines()` and `print_tasks()` show the unassigned tasks that are not done. The smaller due date comes first, and `-1` means no due date and goes last. Next, priority tasks come first, and then the smaller created date.
   - **Format:** A task without a parent prints as `{taskId}: {taskDescription}`. A task with a parent prints as `{taskId}: {taskDescription}: {parentTaskId}: {parentTaskDescription}`.
   - **Part 2:** A task now also knows the ids of its children. The filter and order of the top tasks stay the same. Every printed task is followed by its children, and the same filter and order apply to them. Write `child_task_ids(task_id)`, `nested_task_lines()` and `print_nested_tasks()`.
   - **Part 3:** Its content is not known. The source guesses that it asks for an execution order.
   - **Changes:** I added `complete_task(task_id)` and `assign_task(task_id, assignee)`, so that the first follow-up has changes to handle.

   This example is mine. The records are added in this order:

   | Id | Description | Due | Priority | Created | Parent |
   |---|---|---|---|---|---|
   | 1 | Launch | 20 | no | 1 | -1 |
   | 2 | Write docs | -1 | yes | 2 | 1 |
   | 3 | Fix bug | 8 | no | 3 | 1 |
   | 4 | Buy domain | 8 | yes | 4 | -1 |
   | 5 | Add test | 3 | no | 5 | 3 |

   `print_tasks()` and then `print_nested_tasks()` print:

   ```text
   5: Add test: 3: Fix bug
   4: Buy domain
   3: Fix bug: 1: Launch
   1: Launch
   2: Write docs: 1: Launch
   ```

   ```text
   4: Buy domain
   1: Launch
   3: Fix bug: 1: Launch
   5: Add test: 3: Fix bug
   2: Write docs: 1: Launch
   ```

2. **Task scheduler with AI:** This phone screen presents the problem as a scheduler. Part 1 must be fast when reads are far more common than changes. Part 2 adds parents and children with two special rules. Write `scheduler_order(tasks)` for the list form.

   - If a parent is already done, a child that is due after that parent no longer needs to run.
   - A child that is due before one of its ancestors must move up. The source uses the chain T1, T2, T3, T4, where each task is the parent of the next one. T4 is due before T3 but not before T2. T4 then runs ahead of T3, so the order is T1, T2, T4, T3.

   For example 2 above, the order of ids is 8, 3, 2, 1, 7 (my example).

3. **Display order from JSON:** Write `display_order(payload)`. It takes the text of one JSON object and returns the text of one JSON array of task ids. The function name is mine.

   - **Input:** `priority_rank` maps each priority label to a number, and a smaller number means a higher priority. `tasks` is a list. Each task has `id`, `description`, `due_date` (`YYYY-MM-DD`), `priority`, `completed` and `parent_id`, which may be `null`.
   - **Duplicates:** Tasks with the same description and due date are copies of each other. Only the copy whose `id` comes first in text order survives.
   - **Filter:** Completed tasks are removed. There is no assignee in this variant.
   - **Parents:** A task whose parent is no longer present after these steps counts as a top task.
   - **Order:** The top tasks, and the direct children of each task, are ordered by priority rank, then description, then due date, then id, all ascending.
   - **Output:** Each task is listed, followed at once by everything below it, before its next sibling appears.
   - **Limits:** There are between 1 and 200,000 tasks. The parent links that remain contain no cycle.

   This example is from the source:

   ```json
   {"priority_rank":{"P0":0,"P1":1,"P2":2},"tasks":[
   {"id":"1","description":"Parent","due_date":"2025-07-10","priority":"P1","completed":false,"parent_id":null},
   {"id":"2","description":"Child B","due_date":"2025-07-12","priority":"P2","completed":false,"parent_id":"1"},
   {"id":"3","description":"Child A","due_date":"2025-07-11","priority":"P0","completed":false,"parent_id":"1"},
   {"id":"4","description":"Standalone","due_date":"2025-07-01","priority":"P0","completed":false,"parent_id":null}]}
   ```

   The output is:

   ```json
   ["4","1","3","2"]
   ```

   The rules of this variant differ from the main problem. It keeps another copy, filters less, keeps the children of a removed parent and sorts by other fields. Follow the rules of the version that the interviewer gives you.

## Follow-ups

The first four come from the source, and the last two are mine.

1. Make `printTasks` fast when it is called very often. It should not filter and sort on every call.
2. Show the children of each task at every depth, with the same filter and order.
3. A child can have an earlier due date than a task above it. How do you handle that?
4. A parent can be finished before its child starts. What do you do with that child?
5. How would you test code that an AI assistant wrote for this problem?
6. How would you do this in SQL when the tasks live in a database?

## Assumptions

The source leaves many points open and tells candidates to agree on them with the interviewer. These are my choices.

- **Order of the first two steps:** Duplicates are dropped first and the filter runs second, as in the statement. A finished first copy therefore hides an open later copy. The argument `dedupe_first=False` gives the other reading. In part 2 that reading also ignores tasks below a filtered ancestor when it looks for duplicates.
- **First duplicate:** "First" means the position in the input, even if a later copy was created earlier. Nothing is merged from the dropped copy.
- **Same description:** Spaces at both ends are removed, for comparing and for printing. The case of letters matters. Two undated tasks with the same description are duplicates.
- **Scope of the parent rule:** The descendant rule belongs to part 2 only. In part 1 a task with a filtered parent still prints, with the description of that parent.
- **Dropped duplicates in part 2:** A dropped duplicate counts as filtered, so its descendants disappear too. They do not move to the copy that was kept.
- **Siblings and roots in part 2:** They follow the order of part 1. "Immediately after its parent" means that each task is followed directly by its whole group of descendants, one child group after another.
- **Full tie:** Tasks that tie on due date, priority and creation time keep their input order, or the order of adding in the record form.
- **No due date:** `None` sorts last in the list form, just as `-1` does in the record form. In the record form 0 is a normal date.
- **Boolean fields in example 1:** The source does not label the arguments. I read the first boolean as done and the second one as high priority. With the other reading task 3 would be done itself, and the example would not test the grandchild rule as well.
- **Bad values:** These raise `ValueError`: an id below 1, an id that is used twice, a blank or multi-line description, a due date that is not a real `YYYY-MM-DD` date, an integer due date below -1, a creation time below 1, a flag that is not a boolean, and an assignee that is not text or holds only spaces.
- **Bad parents:** An unknown parent id raises `ValueError`, and so does a cycle of parents. In the record form a parent must be added before its child, and a rejected call changes nothing.
- **Duplicates in the record form:** That prompt does not mention them, so all tasks are stored by default. `TaskBoard(drop_duplicates=True)` makes `add_task` drop a later copy and return `False`. The check covers all stored tasks, including finished ones.
- **Children in the record form:** The board builds the list of child ids from `parent_task_id`, so the two cannot disagree. `child_task_ids` returns every direct child in the order of adding, including finished and assigned ones. The top tasks are those without a parent, and each task prints once. A hidden parent hides its descendants, as in the list form.
- **Done parent in the scheduler:** A child that is due on the same day as its done parent, or earlier, still runs, and it no longer waits for any task. Only the direct parent counts. An undated child counts as due after a dated parent, but not after an undated one. A parent that is assigned and done counts as done.
- **Moving up in the scheduler:** A task moves above an ancestor only if it is due strictly earlier. It stops at the first ancestor that is not due later, and it is then ordered among the children of that ancestor. A task that moves up takes its own remaining children with it. An open task runs only if its parent runs, so an assigned ancestor still removes its descendants. A done parent is the one exception, and the rule above decides about its children. A dropped duplicate also removes its descendants, even when the duplicate is done.
- **Empty input:** The lists are empty and nothing is printed.
- **Order of the steps in variant 3:** Copies are dropped first and completed tasks are removed second, as the rules are listed. A completed task with the first id therefore removes its whole group of copies.
- **Text comparisons in variant 3:** Ids and descriptions compare character by character as Python strings, so `"10"` comes before `"2"` and `"Z"` before `"a"`. Descriptions are not trimmed or folded, so a trailing space makes a different description.
- **Children of a dropped copy in variant 3:** They do not move to the surviving copy. They become top tasks, because their parent is no longer present.
- **Unknown parents in variant 3:** A `parent_id` that names no task also makes a top task. This differs from the other forms, which raise `ValueError`.
- **Cycles in variant 3:** A cycle among the remaining tasks raises `ValueError`. A cycle that is broken by a removed task is accepted.
- **Bad values in variant 3:** These raise `ValueError`: text that is not a JSON object, a missing key, a rank that is not an integer, an id that is empty, repeated or not a string, a description that is not a string, a due date that is `null` or not a real date, a priority without a rank, a `completed` value that is not a boolean, and a `parent_id` that is neither a string nor `null`.
- **Empty input in variant 3:** The source starts at one task. I return `[]` for an empty task list.
