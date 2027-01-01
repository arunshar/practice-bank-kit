# j046: Worker task assignment on a support platform

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** online assessment and onsite coding. **Reported month:** Oct 2025 (last asked 9 Oct 2025). **Mentions:** 1 (a single report). **Difficulty:** medium.

**Source:** a reported Stripe interview (Oct 2025). The function, the data format, the four steps and Examples 1 to 4 come from the source. The other examples, the limits, the variants and the validation rules are mine. The source suggests that you finish all four steps in 45 minutes, and that you replay the example of each step before you start the next one.

## Problem

A support platform receives tasks one at a time. Each task goes to one worker as soon as it arrives, and it never moves afterwards. You write one function that chooses the worker, and it gains one rule in each step.

```python
def assign_tasks(workers, tasks) -> list[dict]                   # Steps 1 to 3
def assign_tasks(workers, tasks, offlineEvents) -> list[dict]    # Step 4
```

Handle the tasks in list order. Return one row for each task that somebody takes, in the same order:

```python
[{"taskId": "task1", "worker": "alice"}, {"taskId": "task2", "worker": "bob"}]
```

**Step 1, balance the work:** `workers` is a list of names. A task is `{"id": "task1", "duration": 5}`. The **workload** of a worker is the sum of the durations of all tasks given to that worker, and it starts at 0. Give each task to the worker with the smallest workload. The worker who comes first in the list wins a tie.

**Step 2, match the skill:** A worker is now `{"name": "alice", "specialty": "billing"}`, with exactly one specialty. A task also has a list `requiredSpecialties`. A worker qualifies when the worker's specialty is **any one** of the listed ones. Choose among the qualified workers as in Step 1. When nobody qualifies, skip the task, so it does not appear in the output.

**Step 3, client history:** A task also has an `accountId`. First find the qualified workers. Among them, look for workers who were given a task of the same account before. If there are any, choose the one with the smallest workload, even when another worker is less busy. Otherwise choose as in Step 2. The list order breaks every tie.

**Step 4, offline workers:** You also get `offlineEvents`, a list of rows such as `{"worker": "alice", "afterTaskIndex": 2}`. The index counts from 0, so alice leaves right after `tasks[2]` is handled. An offline worker gets no new tasks. The program keeps the history of that worker, but nobody has to come back.

## Examples

**From the source:** These are Examples 1 to 4. In all four, the durations of `task1` to `task5` are 5, 3, 7, 2 and 4.

**Example 1 (Step 1):** The workers are alice, bob and charlie.

| task | workloads before it | worker |
|---|---|---|
| task1 | 0, 0, 0 | alice |
| task2 | 5, 0, 0 | bob |
| task3 | 5, 3, 0 | charlie |
| task4 | 5, 3, 7 | bob |
| task5 | 5, 5, 7 | alice |

**Example 2 (Step 2):** Alice and charlie do billing, and bob and diana do technical work. The list order is alice, bob, charlie, diana.

| task | required | worker |
|---|---|---|
| task1 | billing | alice |
| task2 | technical | bob |
| task3 | billing, technical | charlie, because charlie and diana are both at 0 |
| task4 | billing | alice, because the workloads are 5 and 7 |
| task5 | technical | diana |

**Example 3 (Step 3) and Example 4 (Step 4):** Alice, bob and charlie all do billing, and every task needs billing. In Example 4, alice goes offline after index 2.

| task | account | Example 3 | Example 4 |
|---|---|---|---|
| task1 | acme | alice | alice |
| task2 | globex | bob | bob |
| task3 | acme | alice, who knows acme | alice |
| task4 | acme | alice | charlie, because alice is gone |
| task5 | globex | bob | bob, who knows globex |

**Mine:** The next three examples cover cases that the source only names.

**Example 5 (an event after a skipped task):** Alice and bob do billing. Task `t1` needs legal and `t2` needs billing, and alice leaves after index 0. Nobody takes `t1`, and alice still leaves, so the output has one row, which gives `t2` to bob.

**Example 6 (history without the skill):** Alice does billing and bob does technical work. All tasks belong to acme.

| task | duration | required | worker |
|---|---|---|---|
| t1 | 1 | billing | alice |
| t2 | 9 | technical | bob, because alice knows acme but does not have the skill |
| t3 | 1 | billing, technical | alice, because both know acme and she is less busy |
| t4 | 1 | technical | bob |

**Example 7 (everyone leaves):** With the tasks of Example 3, alice leaves after index 0, bob after index 1 and charlie after index 2. Alice, bob and charlie get `task1`, `task2` and `task3`. The output has no rows for `task4` and `task5`.

## Constraints

The source gives no limits. These are mine.

- There are 0 to 2,000 workers and 0 to 100,000 tasks.
- A list of required specialties has at most a few entries.
- The program may not look ahead or reorder the tasks.

## Variants

The source shows no variants. It only mentions that an offline worker could come back, which Variant 1 covers. Variant 3 holds earlier rules from this bank. All functions return rows in the same format.

1. **Workers come back:** `assign_with_status_events(workers, tasks, status_events)` takes rows with a third field, `status`, which is `"offline"` or `"online"`. Everybody starts online. For example, alice and bob take tasks of durations 3, 1 and 1 for acme, globex and acme. Alice goes offline after index 0 and comes back after index 1. The answer is alice, bob, alice, because her history is still there.
2. **Limited affinity:** `assign_with_affinity_gap(workers, tasks, offlineEvents, max_gap)` keeps all four steps. A worker who knows the account comes first only when their workload is at most `max_gap` above the smallest workload among the workers who can take the task. For example, alice and bob start idle, all tasks belong to acme, the durations are 2, 1, 1, 1, and `max_gap` is 2. The answer is alice, alice, bob, bob.
3. **Every skill and task limits:** `assign_with_limits(workers, tasks)` takes workers such as `{"name": "bob", "specialties": ["billing", "technical"], "maxTasks": 2}`. A worker now needs **every** listed specialty, and a worker who already holds `maxTasks` tasks is skipped. The history rule of Step 3 still applies. For example, alice does billing with a limit of 1, and bob is as above. Tasks that need both specialties, billing, billing and billing go to bob, alice and bob, and the last one is skipped.
4. **Live desk:** Tasks now finish. Write a class `SupportDesk(workers)` with `assign(task)`, `complete(task_id)` and `set_available(name, available)`. `assign` returns a name, or `None` when nobody can take the task. The workload counts only open tasks.

## Follow-ups

The first one comes from the source. The others are mine.

1. Step 1 has a simple solution with one heap. Why does that heap no longer fit after Steps 2 to 4, and what would you use?
2. What should the system do with a task that nobody can take?
3. One large account sends most of the tasks. What does the history rule do, and how would you change it?
4. Does the least busy rule finish all the work as early as possible?
5. Several dispatchers assign tasks at the same time. How do you keep the workloads correct?
6. The team grows to 100,000 workers, and tasks finish all the time. What changes in your data structures?
7. The dispatcher restarts. How do you recover the workloads and the account history?
8. Which cases would you test before you hand in the code?

## Assumptions

The source lists the empty input, one worker, a task that nobody can take, everyone offline, duplicate skills, a duration of 0, many ties and a history without the skill as cases to think about. The rules below fix the points that it leaves open.

- **Missing fields:** A task without `requiredSpecialties` fits every worker, and a task without `accountId` has no history rule. This lets one function handle the input of every step. An `accountId` is text, and an empty one counts as missing.
- **Empty skill list:** A task with an empty `requiredSpecialties` list is skipped, because no specialty is in the list.
- **Plain names:** A worker that is only a name has no specialty. It fits only tasks without `requiredSpecialties`.
- **Duplicates:** A specialty that appears twice in a task changes nothing. A worker who has several offline events leaves at the first one.
- **Skipped tasks:** A skipped task changes no workload and no history, but the events after its index still apply.
- **Handled before:** A worker knows an account after being given one task for it in this run. The history starts empty.
- **Events:** An index at or beyond the last task changes nothing. An index below 0 and an unknown worker name raise `ValueError`. In Variant 1, events after the same index apply in list order.
- **Skill names:** They must match exactly, including upper and lower case.
- **Affinity gap:** A difference equal to `max_gap` still counts as close enough. The smallest workload is taken over the online workers who qualify.
- **Limits in Variant 3:** `maxTasks` counts tasks and ignores durations. A missing limit or `None` means no limit, and a limit of 0 means that the worker never gets a task. A task with an empty or missing skill list fits every worker here.
- **Live desk:** Going away stops new tasks and leaves open tasks with the worker. An id that was assigned once can never be used again. A task that got `None` may be tried again with the same id. The history stays after a task finishes.
- **Bad input:** These cases raise `ValueError`: an empty or repeated worker name or task id, a duration, limit or gap that is not a whole number of at least 0, skills that are not a list of names, and an unknown status. On the live desk, an unknown worker name and a task id that is not open also raise it. The functions do not promise a certain error for another missing field.
