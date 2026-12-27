# j046: Worker task assignment on a support platform

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** untagged on the listing. **Reported month:** untagged on the listing. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported Stripe interview. Only a short summary was available. It names four parts that add one rule each: the least busy worker, the needed skills, a preference for a worker who handled the account before, and a rule that skips some workers. The text stops before it says which workers the fourth rule skips. The function names, the data format, the exact rules, the examples and the limits below are mine.

## Problem

A support platform receives tasks one at a time. Each task goes to one worker as soon as it arrives, and it never moves afterwards. You write the program that chooses the worker.

| Record | Fields |
|---|---|
| `Worker` | `name`, `skills` (a set of names), `max_tasks` (a whole number or `None` for no limit) |
| `Task` | `task_id`, `effort` (a whole number, at least 1), `skills` (the set that the task needs), `account` (text, empty when unknown) |

The **load** of a worker is the sum of the efforts of all tasks given to that worker. Every load starts at 0. In Parts 1 to 4 no task finishes, so a load never goes down.

Each function takes `workers` and `tasks`. It returns a list with one entry per task, in task order. The entry is the worker's name, or `None` when nobody can take the task.

**Part 1, least busy:** Give the task to the worker with the smallest load. The worker who comes first in the input wins a tie. Write `assign_least_busy(workers, tasks)`.

**Part 2, skills:** Consider only workers who have every skill that the task needs. Choose among them as in Part 1. Write `assign_with_skills(workers, tasks)`.

**Part 3, affinity:** Look at the qualified workers who were given a task for the same account earlier. If there are any, choose the least busy of them, even when another worker has a smaller load. Otherwise choose as in Part 2. Write `assign_with_affinity(workers, tasks)`.

**Part 4, limits:** Skip every worker who already holds `max_tasks` tasks. This also applies to a worker who knows the account. Then choose as in Part 3. Write `assign_with_limits(workers, tasks)`.

All functions raise `ValueError` for bad input, as the Assumptions list explains.

## Examples

The source shows no examples. All of these are mine.

**Example 1, Part 1:** The workers are `ann`, `bob` and `cat`.

```text
t1 effort 5  ->  ann
t2 effort 2  ->  bob
t3 effort 1  ->  cat
t4 effort 3  ->  cat    loads were 5, 2, 1
t5 effort 1  ->  bob    loads were 5, 2, 4
t6 effort 4  ->  bob    loads were 5, 3, 4
```

**Example 2, Part 2:** `ann` has {billing}, `bob` has {billing, fraud}, and `cat` has no skills.

```text
t1 effort 1 needs billing         ->  ann
t2 effort 4 needs fraud           ->  bob
t3 effort 1 needs nothing         ->  cat
t4 effort 1 needs billing, fraud  ->  bob
t5 effort 1 needs french          ->  None
t6 effort 1 needs billing         ->  ann    loads were ann 1, bob 5
```

**Example 3, Part 3:** `ann` has {billing} and `bob` has {billing, fraud}.

```text
t1 effort 5 needs billing, account acme  ->  ann
t2 effort 1 needs billing, account zeta  ->  bob
t3 effort 1 needs billing, account acme  ->  ann    she knows acme, although bob has less load
t4 effort 1 needs fraud,   account acme  ->  bob    ann does not have the skill
t5 effort 1 needs billing, account acme  ->  bob    both know acme now, loads were 6 and 2
```

**Example 4, Part 4:** `max_tasks` is 2 for `ann`, 1 for `bob` and 0 for `cat`. Every effort is 1.

```text
t1 account acme  ->  ann
t2 account acme  ->  ann
t3 account acme  ->  bob     ann is full
t4 account zeta  ->  None    everybody is full
```

## Constraints

The source gives no limits. These are mine.

- There are 0 to 2,000 workers and 0 to 100,000 tasks.
- Few distinct skill sets appear among the tasks, for example at most 50.
- Tasks are handled in list order. The program may not look ahead or reorder them.

## Variants

The source shows no variants. All three are mine, and each one keeps the rules of Part 4.

1. **Limited affinity:** Write `assign_with_affinity_gap(workers, tasks, max_gap)`. A worker who knows the account comes first only when their load is at most `max_gap` above the smallest load among the workers who can take the task. For example, `ann` and `bob` start idle, all tasks belong to `acme`, the efforts are 2, 1, 1, 1, and `max_gap` is 2. The answer is `ann`, `ann`, `bob`, `bob`.
2. **Shifts:** This is a second reading of the rule that was cut off. `Worker` gets `shift`, a pair `(start, end)` in minutes or `None` for always, and `Task` gets `minute`, its arrival time. Workers are skipped outside their shift. Write `assign_with_shifts(workers, tasks)`. For example, with `ann` on `(0, 60)` and `bob` on `(60, 120)`, tasks at minutes 59, 60, 119 and 120 go to `ann`, `bob`, `bob` and `None`.
3. **Live desk:** Tasks now finish, and workers can go away and come back. Write a class `SupportDesk(workers)` with `assign(task)`, `complete(task_id)` and `set_available(name, available)`. The load and the limit count only open tasks.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. What should the system do with a task that nobody can take?
2. One large account sends most of the tasks. What does the affinity rule do, and how would you change it?
3. Does the least busy rule finish all the work as early as possible?
4. Several dispatchers assign tasks at the same time. How do you keep a worker below the limit?
5. The team grows to 100,000 workers, and tasks finish all the time. What changes in your data structures?
6. The dispatcher restarts. How do you recover the loads and the account history?
7. How would you test this program when the hidden tests do not show the expected output?

## Assumptions

- **Fourth rule:** The source cuts it off. I chose workers who are at their task limit. Variant 2 covers workers who are off shift, and Variant 3 covers workers who are marked as away.
- **Meaning of busy:** The load is the sum of efforts. With the default effort of 1, the load is the number of tasks.
- **Limit unit:** `max_tasks` counts tasks and ignores effort. A worker who holds exactly `max_tasks` tasks is full, and a limit of 0 means that the worker never gets a task.
- **Ties:** The worker who comes first in the `workers` input wins. Names do not matter. The same rule decides between two workers who know the account.
- **Affinity against load:** Affinity wins over a smaller load. Skills and limits win over affinity.
- **Handled before:** A worker knows an account after being given one task for it in this run. The history starts empty, and it stays after a task finishes. An empty account never creates a preference.
- **No worker:** The answer is `None`. The task is not kept for later, and it changes no load and no history.
- **Skills:** Names must match exactly, including upper and lower case. A task that needs no skills fits every worker.
- **Affinity gap:** A difference equal to `max_gap` still counts as close enough. The smallest load is taken over workers with the skills and with room.
- **Shifts:** The start minute is included and the end minute is excluded. A shift with equal start and end never works. A shift cannot cross midnight. Task minutes may come in any order.
- **Live desk:** Going away stops new tasks and leaves open tasks with the worker. An id that was assigned once can never be used again. A task that got `None` may be tried again with the same id.
- **Fields of later parts:** Earlier parts ignore them when they choose, but bad values still raise `ValueError`.
- **Bad input:** These cases raise `ValueError`: an empty or repeated worker name or task id, an effort below 1, a negative limit, gap or minute, a shift that ends before it starts, a number that is a boolean or not whole, and skills that are not a set. On the live desk, an unknown worker name and a task id that is not open also raise it.
