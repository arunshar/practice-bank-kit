# h012: Task manager with quotas, expiring assignments and overdue history

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Difficulty:** hard. **Roles:** SWE. **Level:** not stated for the main version, and Senior Software Engineer for the variant. **Round:** online assessment on CodeSignal, length not shown for this question. **Reported month:** Sep 2026, with related reports in Jul and Aug 2026. **Mentions:** 2.

**Source:** a reported Airbnb interview (Sep 2026). The full rules for all four levels were available, with examples for levels 1 to 3 only. The variant comes from one candidate's memory and has no signatures or examples.

## Problem

Build an in-memory `TaskManager`. The work comes in four levels, and each level adds methods to the same class. Every method takes the current `timestamp` as its first argument.

**Level 1, basic operations:**
- `add_task(timestamp, name, priority) -> str` creates a task and returns its id. The ids run `task_id_1`, `task_id_2` and so on. Two tasks may have the same name and the same priority.
- `update_task(timestamp, task_id, name, priority) -> bool` overwrites both fields. It returns `False` when no such task exists.
- `get_task(timestamp, task_id) -> str | None` returns a JSON string with the key `name` first and `priority` second. Spaces that belong to the name stay, and the JSON has no other spaces. An unknown id gives `None`.

**Level 2, search and order:**
- `search_tasks(timestamp, name_filter, max_results) -> list[str]` finds the tasks whose name contains `name_filter`, with upper and lower case treated as different. It returns up to `max_results` ids. Higher priority comes first, and older tasks come first among equals. A `max_results` of zero or less gives `[]`.
- `list_tasks_sorted(timestamp, limit) -> list[str]` returns up to `limit` ids from all tasks in that same order. The age of a task follows the number in its id, so `task_id_2` comes before `task_id_10`.

**Level 3, users and assignments:**
- `add_user(timestamp, user_id, quota) -> bool` registers a user. The quota limits how many assignments the user can have active at one moment. It returns `False` when the user already exists.
- `assign_task(timestamp, task_id, user_id, finish_time) -> bool` starts an assignment that is active on `[timestamp, finish_time)`. It returns `False` when the task or the user does not exist, or when the user has no free slot.
- Each assignment takes one slot until it expires. A task may be given to several users, and it may be given to the same user more than once.
- `get_user_tasks(timestamp, user_id) -> list[str]` returns the task ids of the active assignments. The earliest finish time comes first, and an earlier start breaks ties. An unknown user gives `[]`.

**Level 4, completion and overdue work:**
- `complete_task(timestamp, task_id, user_id) -> bool` ends an active assignment, and its slot is free at once. If the user has several active assignments of that task, only the one that started first ends. It returns `False` when the task, the user or an active match is missing.
- `get_overdue_assignments(timestamp, user_id) -> list[str]` returns the assignments with `finish_time <= timestamp` that nobody completed before their own finish time. Repeated assignments are judged one by one, so a task id can appear more than once. The order is finish time, then start time. An unknown user, or a user with nothing overdue, gives `[]`.

## Examples

**Level 1 (from the source):**

```text
add_task(1, "Task 1", 5)                          -> "task_id_1"
add_task(2, "Task 1", 5)                          -> "task_id_2"
update_task(3, "task_id_1", "Updated Task 1", 4)  -> True
get_task(4, "task_id_1")                          -> {"name":"Updated Task 1","priority":4}
```

**Level 2 (from the source, on a new instance):**

```text
add_task(1, "Alpha", 10)                          -> "task_id_1"
add_task(2, "Bravo", 15)                          -> "task_id_2"
add_task(3, "Bravo Alpha", 5)                     -> "task_id_3"
list_tasks_sorted(4, 2)                           -> ["task_id_2", "task_id_1"]
search_tasks(6, "Bra", 5)                         -> ["task_id_2", "task_id_3"]
update_task(6, "task_id_1", "Alpha Updated", 20)  -> True
search_tasks(7, "Al", 1)                          -> ["task_id_1"]
```

**Level 3 (from the source, on a new instance):**

```text
add_user(1, "user1", 2)                           -> True
add_user(2, "user1", 1)                           -> False
add_task(3, "Task X", 10)                         -> "task_id_1"
add_task(4, "Task Y", 5)                          -> "task_id_2"
assign_task(6, "task_id_1", "user1", 15)          -> True
get_user_tasks(7, "user1")                        -> ["task_id_1"]
```

**Level 4 (written for this bank, continuing the level 3 example):**

```text
assign_task(8, "task_id_1", "user1", 12)          -> True    the same task again
assign_task(9, "task_id_2", "user1", 30)          -> False   both slots are taken
complete_task(10, "task_id_1", "user1")           -> True    ends the one that started at 6
get_user_tasks(11, "user1")                       -> ["task_id_1"]
get_user_tasks(12, "user1")                       -> []
get_overdue_assignments(12, "user1")              -> ["task_id_1"]
get_overdue_assignments(20, "user1")              -> ["task_id_1"]
```

## Constraints

- `priority` and `quota` are integers of at least 0.
- `timestamp` and `finish_time` are integers of at least 1. They count seconds since the system started.
- The source says that timestamps strictly increase, but its own level 2 example uses 6 twice.
- The source gives no size limits.

## Variants

**Task query system (senior assessment, Jul 2026):** This version comes from a candidate's memory. A task has a timestamp, an id and a description.
- **Level 1:** Create, read, update and delete tasks through a given interface.
- **Level 2:** Add a priority that can be set. Return all tasks with the highest priority first, and the earliest timestamp first among equals.
- **Level 3:** Add users, each with a maximum number of assigned tasks. A task can belong to several users. Support assign and unassign. Whole tasks expire, and an expired task disappears and gives its slots back. The candidate found this level hard.
- **Level 4:** Return how many tasks a user had at a given time in the past.

The source has no signatures for this version. The bank uses this interface:

```text
TaskQuerySystem()
create_task(timestamp, task_id, description, priority=0, expires_at=None) -> bool
get_task(timestamp, task_id) -> str | None
update_task(timestamp, task_id, description) -> bool
delete_task(timestamp, task_id) -> bool
set_priority(timestamp, task_id, priority) -> bool
list_tasks(timestamp) -> list[str]
add_user(timestamp, user_id, quota) -> bool
assign_task(timestamp, task_id, user_id) -> bool
unassign_task(timestamp, task_id, user_id) -> bool
assigned_count_at(timestamp, user_id, past_time) -> int | None
```

The listing page also shows two related titles without any text. One is a task management system, and the other adds expiring assignments and overdue tracking.

## Follow-ups

In the source, the later levels are the follow-ups. The questions below are written for this bank.

1. There are millions of tasks, and `list_tasks_sorted` runs far more often than updates. What changes?
2. `search_tasks` becomes the slowest call. How do you speed up a substring search?
3. One user can have a very large quota. Which calls become slow, and how do you fix them?
4. Several threads call the manager. How do you keep the quota correct?
5. The overdue history grows without end. What do you do?
6. Calls can arrive with timestamps out of order. What breaks?

## Assumptions

1. **Missing task in `update_task`:** It returns `False`. The source notes that one example shows `None` for this case, but the method contract says `False`.
2. **Repeated timestamps:** Equal timestamps are accepted, because the level 2 example needs them. A smaller timestamp than the last accepted one raises `ValueError`.
3. **`finish_time <= timestamp`:** The source leaves this open. The bank returns `False` and records nothing, so the call can never create overdue work. Ask about this in a real round, or let the given tests decide.
4. **Boundary:** An assignment is active at `finish_time - 1`. At `finish_time` it is inactive, its slot is free, it cannot be completed, and it is overdue.
5. **Full ties:** Two assignments can share both finish and start time only when timestamps repeat. The one that was assigned first then comes first. The same rule decides which one `complete_task` ends.
6. **Invalid values:** A negative priority or quota, a time below 1, a `bool` used as a priority, a quota or a time, or a name that is not a string raises `ValueError`. The call changes nothing, and the clock does not move. The type of `limit` and `max_results` is not checked.
7. **Ids:** An id must match exactly. `task_id_0`, `task_id_-1` and `task_id_01` are unknown.
8. **Limits:** A `limit` of zero or less gives `[]`, the same as `max_results`. An empty `name_filter` matches every task.
9. **Updates:** An update does not change the age of a task and does not touch its assignments.
10. **JSON:** Quotes and backslashes in a name are escaped as JSON requires. Accented letters and other non-ASCII characters are written as they are.
11. **Duplicate user:** The second `add_user` leaves the first quota in place. A quota of 0 means that every assignment is refused.
12. **Variant, expiry:** A task exists on `[creation time, expires_at)`. The candidate's sketch removes a task only when its expiry is strictly before the current time, so confirm this boundary. An `expires_at` that is not after the creation time makes `create_task` return `False`.
13. **Variant, assignment:** A user can hold a task only once, so a second assign returns `False`. A deleted or expired id can be used again for a new task.
14. **Variant, past count:** The answer includes every change that happened at `past_time` itself. It is 0 before the user was added and `None` for an unknown user. A `past_time` after `timestamp` raises `ValueError`.
