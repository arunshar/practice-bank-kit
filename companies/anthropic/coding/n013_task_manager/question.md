# n013: Four-level task manager with TTL, quotas and look-back

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Difficulty:** medium. **Roles:** SWE, MLE. **Level:** not stated. **Round:** online assessment on CodeSignal, 90 minutes, four levels. **Reported month:** Aug 2026 (last asked 21 Aug 2026). **Mentions:** 3.

**Source:** a reported Anthropic interview (Aug 2026). The page gives shape B with exact signatures. It gives shape A only as a short description of each level, so the exact interface of shape A was written for this bank. The page shows no examples.

## Problem

Two different task managers appear under the same assessment name. The signatures in the harness tell you in the first minute which one you have. In both, the work comes in four levels, and a level opens only after the tests of the one before it pass.

### Shape A: task lists with a time to live and a look-back

Build an in-memory `TaskListStore`. Every user has a separate list of tasks.

**Levels 1 and 2, basic operations:**
- `add_task(user, task_id, description, timestamp, ttl=None) -> bool` adds a task to the list of the user. It returns `False` when the user already has an existing task with this id.
- `update_task(user, task_id, description, timestamp) -> bool` replaces the description. It returns `False` when the user has no such task.
- `complete_task(user, task_id, timestamp) -> bool` finishes a task and takes it off the list. It returns `False` when the user has no such task.
- `get_task_list(user) -> list[tuple[str, str]]` returns the current `(task_id, description)` pairs in creation order.

**Level 3, time to live:** A task may have a `ttl`. Once `created_at + ttl` is reached, the task behaves as if it had been deleted. It is not listed, and it cannot be updated or completed.

**Level 4, look-back:** `get_task_list(user, at_timestamp)` returns the list exactly as it was at any past moment. You may not store a full copy of the list for each call.

### Shape B: priorities, quotas and overdue reporting

Build an in-memory `TaskManager`. Every method takes the current `timestamp` first.

**Level 1, basic operations:**
- `add_task(timestamp, name, priority) -> str` creates a task and returns its id. The ids run `task_id_1`, `task_id_2` and so on. Names may repeat.
- `update_task(timestamp, task_id, name, priority) -> bool` overwrites both fields. It returns `False` for an unknown id.
- `get_task(timestamp, task_id) -> str | None` returns a JSON string with the key `name` first and `priority` second. The JSON has no spaces outside the name. An unknown id gives `None`.

**Level 2, search and order:**
- `search_tasks(timestamp, name_filter, max_results) -> list[str]` returns up to `max_results` ids of the tasks whose name contains `name_filter`. Higher priority comes first, and older tasks come first among equals. A `max_results` of zero or less gives `[]`.
- `list_tasks_sorted(timestamp, limit) -> list[str]` returns up to `limit` ids from all tasks in the same order. A `limit` of zero or less gives `[]`.

**Level 3, users and assignments:**
- `add_user(timestamp, user_id, quota) -> bool` registers a user. It returns `False` when the user exists.
- `assign_task(timestamp, task_id, user_id, finish_time) -> bool` starts an assignment that is active on `[timestamp, finish_time)`. It returns `False` when the task or the user is missing, or when the number of active assignments of the user has reached the quota.
- The same task may be assigned to the same user many times. Each assignment takes its own slot. An assignment that reaches its finish time gives the slot back, even if nobody completed it.
- `get_user_tasks(timestamp, user_id) -> list[str]` returns the task ids of the active assignments. The order is finish time, then start time, both ascending.

**Level 4, completion and overdue work:**
- `complete_task(timestamp, task_id, user_id) -> bool` ends an active assignment, and its slot is free at once. With several active assignments of that task, the one with the earliest start ends. It returns `False` when nothing active matches.
- `get_overdue_assignments(timestamp, user_id) -> list[str]` returns the assignments with `finish_time <= timestamp` that were never completed. The order is finish time, then start time. A task id appears once for each such assignment.

## Examples

The source shows no examples. The shape A examples were written for this bank. In shape B, levels 1 to 3 come from another company's report of the same question, and level 4 was written for the banks.

**Shape A, levels 1 and 2:**

```text
add_task("ann", "t1", "write draft", 1)      -> True
add_task("ann", "t2", "book room", 2)        -> True
add_task("ann", "t1", "again", 3)            -> False
update_task("ann", "t1", "edit draft", 4)    -> True
get_task_list("ann")                         -> [("t1", "edit draft"), ("t2", "book room")]
complete_task("ann", "t2", 5)                -> True
get_task_list("ann")                         -> [("t1", "edit draft")]
get_task_list("bob")                         -> []
```

**Shape A, levels 3 and 4 (new instance):**

```text
add_task("ann", "t1", "call bank", 10, 5)    -> True    exists on [10, 15)
add_task("ann", "t2", "pack", 12)            -> True
update_task("ann", "t1", "call bank now", 13) -> True
get_task_list("ann", 14)                     -> [("t1", "call bank now"), ("t2", "pack")]
get_task_list("ann", 15)                     -> [("t2", "pack")]
update_task("ann", "t1", "too late", 15)     -> False
complete_task("ann", "t2", 16)               -> True
get_task_list("ann", 11)                     -> [("t1", "call bank")]
get_task_list("ann", 12)                     -> [("t1", "call bank"), ("t2", "pack")]
get_task_list("ann", 16)                     -> []
```

**Shape B, level 1:**

```text
add_task(1, "Task 1", 5)                          -> "task_id_1"
add_task(2, "Task 1", 5)                          -> "task_id_2"
update_task(3, "task_id_1", "Updated Task 1", 4)  -> True
get_task(4, "task_id_1")                          -> {"name":"Updated Task 1","priority":4}
```

**Shape B, level 2 (new instance):**

```text
add_task(1, "Alpha", 10)                          -> "task_id_1"
add_task(2, "Bravo", 15)                          -> "task_id_2"
add_task(3, "Bravo Alpha", 5)                     -> "task_id_3"
list_tasks_sorted(4, 2)                           -> ["task_id_2", "task_id_1"]
search_tasks(6, "Bra", 5)                         -> ["task_id_2", "task_id_3"]
update_task(6, "task_id_1", "Alpha Updated", 20)  -> True
search_tasks(7, "Al", 1)                          -> ["task_id_1"]
```

**Shape B, levels 3 and 4 (new instance):**

```text
add_user(1, "user1", 2)                           -> True
add_user(2, "user1", 1)                           -> False
add_task(3, "Task X", 10)                         -> "task_id_1"
add_task(4, "Task Y", 5)                          -> "task_id_2"
assign_task(6, "task_id_1", "user1", 15)          -> True
get_user_tasks(7, "user1")                        -> ["task_id_1"]
assign_task(8, "task_id_1", "user1", 12)          -> True    the same task again
assign_task(9, "task_id_2", "user1", 30)          -> False   both slots are taken
complete_task(10, "task_id_1", "user1")           -> True    ends the one that started at 6
get_user_tasks(11, "user1")                       -> ["task_id_1"]
get_user_tasks(12, "user1")                       -> []
get_overdue_assignments(12, "user1")              -> ["task_id_1"]
get_overdue_assignments(20, "user1")              -> ["task_id_1"]
```

## Constraints

- The source gives no size limits. It says that a plain scan of the records of one user is fast enough for the hidden tests of shape B.
- The hidden tests compare the task ids and the JSON text of shape B as exact strings.
- In this bank, all times are integers of at least 1, a `ttl` is an integer of at least 1, and `priority` and `quota` are integers of at least 0.

## Variants

**Mixed run:** One reported run had levels 1 to 3 of shape B, and then a history look-back as level 4 in place of overdue reporting. The source gives no signature for that level. The bank adds this method to `TaskManager`:

```text
get_user_tasks_at(timestamp, user_id, at_timestamp) -> list[str]
```

It returns what `get_user_tasks` would have returned at the past moment `at_timestamp`. This example was written for the bank and assumes that `task_id_1`, `task_id_2` and user `u` with quota 3 exist:

```text
assign_task(5, "task_id_1", "u", 20)    -> True
assign_task(6, "task_id_2", "u", 10)    -> True
complete_task(8, "task_id_1", "u")      -> True
get_user_tasks_at(30, "u", 5)           -> ["task_id_1"]
get_user_tasks_at(30, "u", 7)           -> ["task_id_2", "task_id_1"]
get_user_tasks_at(30, "u", 8)           -> ["task_id_2"]
get_user_tasks_at(30, "u", 10)          -> []
```

## Follow-ups

The source shows no follow-ups. These questions were written for this bank.

1. One user in shape A has millions of finished tasks and only a few open ones. How do you keep the call for the current list fast?
2. Look-back calls on such a user are also frequent. What would you change?
3. The history grows without end. What do you do?
4. Changes can arrive with timestamps out of order. What breaks?
5. In shape B there are millions of tasks, and `list_tasks_sorted` runs far more often than updates. What changes?
6. Several threads call `assign_task`. How do you keep the quota correct?

## Assumptions

**Shape A:**
1. **Interface:** The source names the methods and shows `user` and `task_id` as the first arguments of `add_task`. The remaining arguments, the return types and the class name are choices of this bank.
2. **Expiry boundary:** A task exists on `[created_at, created_at + ttl)`, so it is gone at `created_at + ttl` itself. One sentence of the source says "beyond" that time, but its advice also drops a task at equality.
3. **Updates and the ttl:** An update does not extend the ttl. A failed update changes nothing.
4. **Completion:** A completed task leaves the list, because the source describes these four methods as create, update, delete and read. Ask whether the real tests want a "done" mark on the task.
5. **Reused ids:** An id can be added again after its task expired or was completed. The new task goes to the end of the list, and the past of the old one stays readable. Two users can use the same id.
6. **Same timestamp:** Several changes may share a timestamp. A look-back includes all changes at `at_timestamp` itself. A task that is added and completed at the same timestamp is never listed.
7. **Default time:** `get_task_list(user)` uses the timestamp of the latest accepted change call by any user, even if that call returned `False`.
8. **Later times:** `at_timestamp` may be later than the latest change. The answer then applies the ttl and assumes no further changes. A read does not move the clock.

**Shape B:**
9. **Repeated timestamps:** Equal timestamps are accepted, because the level 2 example uses 6 twice.
10. **`finish_time <= timestamp`:** The source leaves this open. The bank returns `False` and records nothing.
11. **Boundary:** At `finish_time` an assignment is inactive, its slot is free, it cannot be completed, and it is overdue.
12. **Full ties:** When finish and start are both equal, the assignment that was made first comes first. When several assignments of one task have the same earliest start, `complete_task` ends the one that was made first, even if another one finishes sooner.
13. **Updates:** `update_task` may change a task that has active assignments. It does not touch the assignments or the creation order.
14. **Ids and creation order:** An id must match exactly, so `task_id_0`, `task_id_-1` and `task_id_01` are unknown. Creation order follows the number, so `task_id_2` comes before `task_id_10`.
15. **JSON:** Quotes and backslashes in a name are escaped as JSON requires. Accented letters are written as they are.
16. **Search:** Upper and lower case differ. An empty `name_filter` matches every task.
17. **Users:** A second `add_user` leaves the first quota in place. A quota of 0 refuses every assignment. An unknown user gives `[]` in the read methods.
18. **Mixed run:** The look-back includes all changes at `at_timestamp` itself. An `at_timestamp` later than `timestamp` raises `ValueError`. An assignment ends at its finish time or its completion time, whichever comes first.

**Both shapes:**
19. **Invalid values:** A time below 1, a decreasing timestamp, a negative priority or quota, a `ttl` below 1, a `bool` passed as one of these values, or a name or description that is not a string raises `ValueError`. The call changes nothing, and the clock does not move.
