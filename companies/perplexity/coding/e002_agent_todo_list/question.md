# e002: Dependency-aware ToDo list for AI agents

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 60 min | **Difficulty:** hard | **Reported month:** May 2026 | **Mentions:** 4

**Source:** a reported Perplexity interview (May 2026). The full question was available, with reference code and tests for Parts 1 and 2.

## Problem

AI agents share a list of tasks, and some tasks must wait for others. Build the task manager in four parts. Each new part must leave the earlier parts working, so every earlier call and test must still pass.

The interviewer usually hands over a skeleton with three classes. `TaskStatus` holds the states READY, IN_PROGRESS, SUCCEEDED, FAILED and BLOCKED. `Task` is one job, and `ToDoList` manages all of them.

**Part 1, basic tasks:**

- `add_task(task_id, description)` creates a task with status READY and returns it. A repeated ID is an error.
- `get_task(task_id)` returns the task. An unknown ID is an error.
- `update_status(task_id, new_status)` sets the status. An unknown ID is an error.

**Part 2, dependencies:**

- `add_task` also takes `dependencies`, a list of parent task IDs.
- A new task starts BLOCKED if any parent has not SUCCEEDED. It starts READY if it has no parents or all of them have SUCCEEDED.
- When a task becomes SUCCEEDED, look at its children. A BLOCKED child becomes READY if all of its parents have now SUCCEEDED.
- When a task becomes FAILED, its children, their children and everything further down become FAILED too.

**Part 3, queries:**

- `get_tasks_by_status(status)` returns the tasks in one state.
- `get_ready_tasks()` and `get_blocked_tasks()` are shortcuts for two of those states.
- `get_task_dependencies_info(task_id)` is a debug helper from the reference code. It returns a dictionary with the keys `task_id`, `status`, `dependencies`, `dependency_statuses` and `dependents`.

**Part 4, tags, priority and order:**

- `add_task` also takes `tags`, a set of labels such as "Backend", and an integer `priority`. A higher number is more important, and the default is 0.
- `get_tasks_by_tag(tag)` returns the tasks with that label.
- `get_ready_tasks_sorted_by_priority()` returns the READY tasks, most important first.
- `get_topological_order()` returns all task IDs so that each parent comes before its children.

The practice file also asks for `execution_order(dependencies)` and `add_dependency(task_id, parent_id)`. These two are my additions for the question about circular dependencies. The first orders a plain mapping from task ID to parent IDs. The second adds a parent to a task that already exists. Both raise an error on a cycle.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 6 are mine.

**Example 1, basic calls:**

```text
add_task("task1", "First task")        -> task1 is READY
update_status("task1", IN_PROGRESS)    -> task1 is IN_PROGRESS
update_status("task1", SUCCEEDED)      -> task1 is SUCCEEDED
add_task("task1", "Duplicate")         -> ValueError
get_task("nonexistent")                -> ValueError
```

**Example 2, a chain:** task2 depends on task1, and task3 depends on task2.

| After this call | task1 | task2 | task3 |
|---|---|---|---|
| the three `add_task` calls | READY | BLOCKED | BLOCKED |
| `update_status("task1", SUCCEEDED)` | SUCCEEDED | READY | BLOCKED |
| `update_status("task2", FAILED)` | SUCCEEDED | FAILED | FAILED |

**Example 3, two parents:** t3 depends on t1 and t2.

| After this call | t3 |
|---|---|
| the three `add_task` calls | BLOCKED |
| `update_status("t1", SUCCEEDED)` | BLOCKED |
| `update_status("t2", SUCCEEDED)` | READY |

**Example 4, priority:** the READY tasks low (-1), m1 (0), top (9) and m2 (0) were added in that order. The sorted list is top, m1, m2, low.

**Example 5, order:** d has parents b and c, and both of those have parent a. The orders `a b c d` and `a c b d` are both correct.

**Example 6, a cycle:** `execution_order({"a": ["b"], "b": ["a"]})` raises ValueError.

## Constraints

The source gives no input sizes. This entry uses these limits:

- Everything runs in memory and in one thread.
- A chain of parents can be thousands of tasks long.
- Errors are raised as `ValueError`, as in the reference tests.

## Variants

1. **Enforced transitions (reported):** `update_status` accepts only the changes in this table and raises an error for any other.

   | From | Allowed next states |
   |---|---|
   | READY | IN_PROGRESS, FAILED |
   | IN_PROGRESS | SUCCEEDED, FAILED |
   | BLOCKED | READY, FAILED |
   | SUCCEEDED | none |
   | FAILED | none |

2. **Relaxed table (reported):** Examples 2 and 3 move a task from READY straight to SUCCEEDED, which the strict table rejects. Either leave transitions unchecked or add that one change to the table.
3. **Failed parent at creation (my addition):** a new task whose parent has already FAILED starts FAILED.

The source also lists the question under other titles. They describe the same task as an object-oriented task list with cascading dependencies or cascading failure.

## Follow-ups

1. What happens when the list of parents is empty?
2. What happens when a task has no children?
3. What happens when several parents finish at the same time?
4. How do you detect circular dependencies?
5. How do you add tags and priority without breaking `add_task("id", "desc")`?

## Assumptions

- **Unknown parent:** `add_task` raises ValueError, as the reference code does. A failed call changes nothing. A task therefore cannot name itself as a parent. `execution_order` raises ValueError for a parent that is not a key of the mapping, and `add_dependency` raises it when either ID is unknown.
- **Repeated parent:** the same parent ID given twice counts once.
- **Failed parent at creation:** the new task starts BLOCKED by default, because the rule says that any parent that has not SUCCEEDED blocks it. `ToDoList(inherit_failure=True)` selects variant 3.
- **Transitions:** `ToDoList()` allows every change, so the source examples pass. `ToDoList(transitions=STRICT_TRANSITIONS)` and `ToDoList(transitions=RELAXED_TRANSITIONS)` select the two tables. With a table, setting the current status again is an error.
- **Automatic changes:** unblocking and failure spreading do not consult the table. A failure also overrides a descendant that is READY, IN_PROGRESS or SUCCEEDED.
- **Failure depth:** every descendant becomes FAILED, even one that sits below a task that had already FAILED.
- **Leaving SUCCEEDED or FAILED:** this is possible only without a table. It does not change existing children by itself. A later success still unblocks a child that is BLOCKED.
- **List order:** the status and tag queries return tasks in the order they were added. READY tasks with equal priority also keep that order.
- **Topological order:** it covers every task in any status, and any valid order is accepted.
- **Debug helper:** `status` is a `TaskStatus`, and `dependency_statuses` holds status text such as "READY". The two ID lists are sorted.
- **Input checks:** an ID must be a non-empty string. A priority must be an integer, and a boolean does not count as one. A new status must be a `TaskStatus`. Parents and tags must be collections of strings, so a bare string is an error. Tags are case-sensitive.
- **Late parent:** `add_dependency` works only on a READY or BLOCKED task, and then sets its status by the creation rule. Adding a parent that is already there changes nothing.
