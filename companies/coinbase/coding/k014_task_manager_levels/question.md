# k014: Task management system with priorities, quotas and expiring assignments

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, full time | **Level:** a candidate with a master's degree, level not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels, passed | **Reported:** Feb 2026, and listed again in a May 2026 guide | **Mentions:** 1 | **Difficulty:** not stated | **Tags:** system design, data structures, simulation, sorting, hash map, time to live or time window

**Source:** a reported Coinbase interview (Feb 2026). The source gives the method names, their arguments and the rules. It names five test cases but shows no values. It also shows no return values, no error format and no limits. The return values in this file and all example values were written for this bank.

## Problem

Write a task manager that keeps everything in memory. The source accepts a set of functions or a program that reads commands. The work comes in four levels, and code from one level carries over to the next.

**The data:**
- A task has a unique integer id, a name and an integer priority. A larger number means a more important task.
- A user has a unique id, which is a string or an integer. A user also has a quota, which is the largest number of active assignments that the user may hold.
- An assignment links one task to one user. It has a `start_time` and a `ttl`, which is its lifetime.
- Every successful assign call makes a new assignment. One task can go to several users. It can also go to the same user several times, and each copy counts separately.

**The state of an assignment at time `t`:**
- It is active when it is not completed and `t < start_time + ttl`.
- It is expired when it is not completed and `t >= start_time + ttl`. An expired assignment can never be completed.

Write a class `TaskManager`. The source uses camel case names, such as `createTask`. This bank uses the Python form of the same names.

**Level 1:** Tasks.
- `create_task(task_id, name, priority)` adds a task and returns `True`. It returns `False` when the id is already used.
- `get_task(task_id)` returns `Task(name, priority)`, or `None` for an unknown id.
- `update_task(task_id, name, priority)` replaces both fields and returns `True`. It returns `False` for an unknown id.

**Level 2:** Listings by priority.
- `list_top_n_tasks_by_priority(n)` returns up to `n` task ids. The highest priority comes first, and the smaller id comes first on a tie.
- `list_top_n_tasks_by_priority_with_substring(n, substring)` does the same, but only for tasks whose name contains `substring`.

**Level 3:** Users and assignments.
- `add_user(user_id, quota)` returns `True`, or `False` when the id is already used.
- `assign_task(user_id, task_id, start_time, ttl)` returns `True` when it records the assignment. It fails with `False` when the new assignment would push the number of active assignments at `start_time` above the quota.
- `list_active_tasks(user_id, time)` returns the task ids of the assignments that are active at `time`.

**Level 4:** Completion and expiry.
- `complete_task(user_id, task_id, time)` completes one assignment of this task that the user has active at `time`, and returns `True`. When there are several, it completes the one with the earliest `start_time`. It returns `False` when there is none.
- `list_expired_tasks(user_id, time)` returns the task ids of the assignments that are expired at `time`.

Both assignment listings are in order of start time. The earlier assign call comes first on a tie. A task id appears once for each matching assignment.

## Examples

The source names the topics of examples 1 to 5. The values were written for this bank. Example 6 was written for this bank entirely. The user `ann` exists in examples 2 to 5 with a quota of 10, except where stated, and tasks 1, 2 and 3 exist.

**Example 1, priority listing and substring filter:**

| Call | Result |
|---|---|
| `create_task(1, "pay rent", 5)` | `True` |
| `create_task(2, "pay tax", 9)` | `True` |
| `create_task(10, "call bank", 9)` | `True` |
| `create_task(3, "repay loan", 5)` | `True` |
| `list_top_n_tasks_by_priority(3)` | `[2, 10, 1]` |
| `list_top_n_tasks_by_priority_with_substring(5, "pay")` | `[2, 1, 3]` |
| `update_task(3, "repay loan", 10)` | `True` |
| `list_top_n_tasks_by_priority_with_substring(2, "pay")` | `[3, 2]` |

**Example 2, quota at the start time, with a quota of 1:**

| Call | Result |
|---|---|
| `assign_task("ann", 1, 0, 10)` | `True` |
| `assign_task("ann", 2, 9, 5)` | `False` |
| `assign_task("ann", 2, 10, 5)` | `True` |
| `list_active_tasks("ann", 10)` | `[2]` |

**Example 3, copies of one task:**

| Call | Result |
|---|---|
| `assign_task("ann", 1, 0, 100)` | `True` |
| `assign_task("ann", 2, 1, 100)` | `True` |
| `assign_task("ann", 1, 2, 10)` | `True` |
| `list_active_tasks("ann", 3)` | `[1, 2, 1]` |
| `complete_task("ann", 1, 3)` | `True` |
| `list_active_tasks("ann", 3)` | `[2, 1]` |
| `list_expired_tasks("ann", 12)` | `[1]` |

The completed copy is the one that started at 0, although the other copy ends sooner.

**Example 4, an expired assignment:**

| Call | Result |
|---|---|
| `assign_task("ann", 1, 5, 10)` | `True` |
| `complete_task("ann", 1, 15)` | `False` |
| `list_expired_tasks("ann", 15)` | `[1]` |
| `complete_task("ann", 1, 14)` | `True` |
| `list_expired_tasks("ann", 15)` | `[]` |

The fourth call goes back in time, which Assumption 3 allows.

**Example 5, both listings at one time:**

| Call | Result |
|---|---|
| `assign_task("ann", 1, 0, 5)` | `True` |
| `assign_task("ann", 2, 1, 20)` | `True` |
| `assign_task("ann", 3, 2, 3)` | `True` |
| `list_active_tasks("ann", 5)` | `[2]` |
| `list_expired_tasks("ann", 5)` | `[1, 3]` |

**Example 6, the command form (see Variants):**

| Input line | Output line |
|---|---|
| `createTask 1 "pay rent" 5` | `true` |
| `createTask 1 again 7` | `false` |
| `getTask 1` | `{"name":"pay rent","priority":5}` |
| `getTask 2` | `null` |
| `addUser ann 1` | `true` |
| `assignTask ann 1 0 10` | `true` |
| `assignTask ann 1 9 10` | `false` |
| `listActiveTasks ann 9` | `[1]` |
| `completeTask ann 1 10` | `false` |
| `listExpiredTasks ann 10` | `[1]` |

## Constraints

- The source gives no numeric limits.
- All data stays in memory, and many calls arrive one after another.
- The order of every listing must be the same on every run.
- The candidate counted only about 10 tests for each level. Several corner cases that the candidate had prepared for were not tested.

## Variants

1. **Command processor (coded as `run_commands(lines, manager=None)`):** The source allows a program on standard input and output. The source does not show the text format, so the format of example 6 was written for this bank. Each line has a command name in the source's camel case and its arguments. Double quotes hold a name with spaces together. Quotes and backslashes work as in a Unix shell, so an apostrophe or a backslash in a name needs double quotes or single quotes around it. The answer is one line of compact JSON. A line that is not a valid command raises `ValueError` with its line number.
2. **Strict window (coded as `TaskManager(require_started=True)`):** This variant was written for this bank. An assignment is active only when `start_time <= t < start_time + ttl`, so an assignment that starts in the future does not count yet.
3. **Very many listing calls (coded as `FrequentListingTaskManager`):** This variant was written for this bank, and it comes from follow-up 1. Task changes are rare, and the two priority listings are called all the time. The results must stay the same.

The May 2026 guide adds no other version. It lists only the keywords priority, TTL, quota and expired tasks.

## Follow-ups

The first one comes from the source, which gives no answer to it. The second one builds on the candidate's remark that the two listing calls are alike. The others were written for this bank.

1. Is it enough to sort the tasks on every listing call, or do you need to maintain a heap?
2. The two listing methods of level 2 are nearly the same. How do you avoid writing the logic twice?
3. An assignment may start in the future. Does a quota check at `start_time` alone keep the user within the quota at every moment?
4. How would you answer "which tasks were active at time `t`" when some of them were completed after `t`?
5. A user holds a million expired assignments. What happens to each call, and how would you limit the output?
6. How would you make this safe for many threads, or for many servers?
7. How would you spend the 90 minutes?

## Assumptions

1. **Return values:** The source says only that a call fails. A call that changes data returns `True` or `False`. `get_task` returns `None` for an unknown id. A listing for an unknown user returns an empty list.
2. **Future start:** The printed rule for "active" checks only the end time. The base class follows it literally, so an assignment with a later `start_time` already counts as active. Variant 2 has the other reading. Both give the same results when the times of the calls never decrease.
3. **Order of the calls:** The source does not say that times increase, so any call may use any time. Every answer depends only on the given time and on the calls made so far.
4. **Completion has no history:** A completed assignment is gone from both listings for every query time, including times before the completion.
5. **Exact end:** At `start_time + ttl` the assignment is expired. Its quota slot is free at that same moment, so a new assignment may start there.
6. **Quota:** The number of active assignments after the call may equal the quota. A quota of 0 is allowed, and then every assign call fails. A failed call records nothing.
7. **Order of listings:** The source asks only for a consistent order. Assignment listings use the start time and then the order of the assign calls.
8. **Tie in completion:** When two copies have the same earliest start time, the copy from the earlier assign call is completed.
9. **Substring:** The match respects case. The empty string matches every task.
10. **Size `n`:** A zero or negative `n` gives an empty list. A large `n` gives all matches.
11. **Ids:** Any integer is a valid task id or priority, including negative ones and zero. The user ids `1` and `"1"` are different users. In the command form, every user id is text.
12. **Lifetime:** `ttl` must be at least 1. A lifetime of 0 would never be active, so it is an error.
13. **Bad arguments:** A wrong type, a negative quota or a `ttl` below 1 raises `ValueError` and changes nothing. A boolean is not accepted as an integer.
14. **Integers in commands:** An integer is an optional minus sign and ASCII digits. A plus sign, an underscore or a digit from another script is an error.
15. **Updates:** Changing a task does not change its assignments.
