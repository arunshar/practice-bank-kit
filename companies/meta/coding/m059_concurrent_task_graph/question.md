# m059: Run dependent tasks concurrently

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** E5 | **Round:** onsite coding (second onsite coding round) | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Sep 2026). Only a title and a short summary were available. A trend table gives a title about graph dependencies and concurrent execution, with two keywords and one mention. An E5 candidate report says that the second onsite coding round was a graph or dependency problem, and it lists three follow-up topics. No source gives a statement, an interface, an example or a constraint. The problem below is the standard form of this task, and the function names, rules and examples are mine.

## Problem

You have a set of named tasks. Each task has an action, which is a function that returns a result. A task may have prerequisites, which are other tasks that must succeed before it starts.

Write `run_tasks(tasks, dependencies, max_workers=4, priorities=None)`. It runs every task once and returns a dictionary from task name to result.

- **Order:** A task starts only after all of its prerequisites have succeeded.
- **Inputs:** An action receives one dictionary, which maps each direct prerequisite to its result.
- **Concurrency:** Tasks that do not depend on each other may run at the same time. At most `max_workers` actions run at once. A worker must not stay idle while some task is ready to start.
- **Cycle:** Raise `CycleError` before any action runs when the prerequisites contain a cycle. Its `cycle` field lists the tasks of one cycle. Each task there has the next one as a prerequisite, and the last task has the first one.
- **Failure:** When an action raises, start no new task and let the running actions end. Then raise `TaskFailedError`. Its `task` field names the first failure, and its `completed` field holds the results of the tasks that succeeded.

The argument `priorities` belongs to Variant 3, and you can ignore it in the base problem.

```python
tasks = {"a": lambda r: 2,
         "b": lambda r: r["a"] + 1}
dependencies = {"b": ["a"]}      # b needs a
run_tasks(tasks, dependencies)   # {"a": 2, "b": 3}
```

## Examples

The source gives no examples. All of these are mine.

| Tasks and prerequisites | Workers | Result |
| --- | --- | --- |
| `a` returns 2. `b` returns a + 1. `c` returns 10a. `d` returns b + c. `b` and `c` need `a`, and `d` needs `b` and `c`. | any | `{"a": 2, "b": 3, "c": 20, "d": 23}`, and `b` and `c` may overlap |
| `quick` ends at once, `next` needs `quick`, and `slow` ends only after `next` has run | 2 | It finishes, because `next` does not wait for `slow`. |
| `a` needs `b`, and `b` needs `a` | any | `CycleError`, and no action runs |
| `first` returns 7, `bad` raises, `child` needs `bad`, and `other` needs nothing | 1 | `TaskFailedError` with `task="bad"` and `completed={"first": 7}` |
| no tasks | any | `{}` |

## Constraints

The source states no limits. I use these.

- There are up to about $10^5$ tasks and $10^6$ prerequisite entries, and one chain may contain thousands of tasks.
- Task names are distinct strings.
- `max_workers` is a positive integer.
- The actions mostly wait for input and output, so threads in one process are suitable.

## Variants

The source shows no variants. These three are mine, and they follow from its follow-up topics.

1. **Waves:** Write `parallel_waves(names, dependencies)`. It groups the tasks into the smallest number of waves, where all prerequisites of a task are in earlier waves. Each task goes into the earliest possible wave. For the first example the result is `[["a"], ["b", "c"], ["d"]]`.
2. **Failure isolation and retries:** Write `run_tasks_report(tasks, dependencies, max_workers=4, max_attempts=1)`. It calls a failing action again until `max_attempts` calls have been made. After a final failure it skips the tasks that depend on it, directly or indirectly, and runs everything else. It returns `RunReport(results, errors, skipped)`. If `b` fails in the first example, then `a` and `c` succeed and `d` is skipped.
3. **Priorities:** Among the ready tasks, the one with the larger number in `priorities` starts first. Also write `remaining_work(durations, dependencies)`. It returns, for each task, the largest total duration of a chain that starts at the task and moves to tasks that depend on it. For durations `a: 1, b: 1, c: 1, d: 4`, where `d` needs `c`, the result is `{"a": 1, "b": 1, "c": 5, "d": 4}`.

## Follow-ups

**From the source, which lists only topics:**

1. What changes when the graph and the data are very large?
2. How do you execute the work concurrently, and how do you keep it correct?
3. Which optimization strategies apply?

**Mine:**

4. What should happen when a task fails, hangs or runs twice?
5. How would you test this code?

## Assumptions

- **Interface:** The source gives none. Tasks are a dictionary from name to action, and dependencies are a dictionary from a task to its prerequisites. A task that is missing from `dependencies` has no prerequisites.
- **Failure rule:** The source gives none. The base problem stops after the first failure, and Variant 2 isolates it. "First" means the first failure that the scheduler learns about.
- **Running actions:** A failure does not interrupt an action that is already running. Its result counts in `completed` if it succeeds.
- **Any exception is a failure:** This includes `SystemExit` raised inside an action. Variant 2 retries only subclasses of `Exception`.
- **Retries:** A retry starts at once, on the same worker, with a fresh copy of the input dictionary. The values inside the dictionary are shared, so actions must not change them.
- **Ties:** Ready tasks with equal priority start in the order of `tasks`. The default priority is 0. With several workers, the start order is defined but the finish order is not.
- **Result order:** Returned dictionaries, the skipped tuple and the names inside a wave follow the input order.
- **Repeated prerequisite:** It counts once. A repeated name in `parallel_waves` raises `ValueError`.
- **Self dependency:** It is a cycle of length one.
- **Malformed input:** `ValueError` is raised before any action runs. This covers unknown names, names that are not strings, a plain string or a non-iterable value in place of a list of prerequisites, actions that cannot be called, worker or attempt counts that are not positive integers, and priorities that are not finite numbers.
- **Cycle error type:** `CycleError` is a kind of `ValueError`.
- **Durations:** They are finite and at least 0. A zero duration is allowed.
- **Empty input:** No tasks give an empty result.
