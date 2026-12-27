# c014: Order tasks so that prerequisites come first

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Citadel interview (Aug 2026). A page with requirements, one example and notes was available.

## Problem

You receive a map. Each key is the name of a task, and its value is the list of tasks that must be finished before that task can start. All names are strings.

Return a list that holds every task once, in an order where each task comes after everything it depends on. Many orders can be correct, and you may return any of them.

The interviewer supplies a Java-style function, and you may not change its signature:

```java
public static List solution(Map<String, List<String>> tasks)
```

You also may not modify the map that you receive. In the practice file, the Python function is `solution(tasks)`.

The report says that input handling counts toward the result. Test cases may be typed in live, which takes time from the round. Agree on the exact map contents and the exact call before you write code.

## Examples

**Example 1:** this example comes from the source.

```text
tasks = {
  "Task1": ["Task0"],
  "Task3": ["Task0", "Task1", "Task2"],
  "Task2": ["Task0"]
}

correct answer:  ["Task0", "Task2", "Task1", "Task3"]
wrong answer:    ["Task0", "Task1", "Task3", "Task2"]
```

The second list is wrong because `Task3` needs `Task2`, and `Task2` comes later. `["Task0", "Task1", "Task2", "Task3"]` is also correct.

**Example 2:** this example is mine.

```text
tasks = {"d": ["c"], "b": ["a"], "c": ["b"]}
only correct answer: ["a", "b", "c", "d"]
```

**Example 3:** this example is mine.

```text
tasks = {"a": ["b"], "b": ["a"]}
No order works, because each task waits for the other one.
```

## Constraints

- Task names are strings.
- The function signature is fixed, and the input map must stay unchanged.
- The source gives no size limits. The practice tests go up to about 50,000 tasks.
- The source suggests checking an empty map, tasks with no links between them, several separate groups of tasks, and tasks that wait for each other in a circle.

## Variants

1. **Second method:** Write the function again with a clearly different method. The source recommends that you practice two methods. The practice file calls this `solution_second_method(tasks)`.
2. **Explain the failure (mine):** When no order works, return one group of tasks that wait for each other in a circle. The practice file calls this `find_blocking_loop(tasks)`.

## Follow-ups

1. Can every task be completed? The practice file calls this `can_complete_all(tasks)`, and it returns a boolean.
2. What is the running time? Derive it from how often your code handles each task and each dependency entry.

## Assumptions

The source leaves these points open. Each choice below is mine, and the tests check it.

- **Names that appear only in a list:** Such a name is also a task. It has no prerequisites of its own, and it must appear in the output.
- **No valid order:** `solution` raises `UnfinishableTasksError`, which is a kind of `ValueError`. The source does not say what the function should return here.
- **Self-dependency:** A task that lists itself can never start, so no order works.
- **Repeated entries:** A list may name the same prerequisite twice. The repeat changes nothing.
- **Ties:** When several tasks could come next, any choice is correct. The tests check that the order is valid and do not expect one fixed list.
- **Empty map:** The answer is an empty list, and `can_complete_all` returns `True`.
- **Name comparison:** Names are compared exactly. Case and spaces matter, and the empty string is a legal name.
- **Invalid input:** A value must be a list or a tuple, and every name must be a string. Anything else, such as `None` or a plain string as a value, raises `ValueError`.
- **Loop output:** In `find_blocking_loop`, each task depends directly on the next one, and the last task depends on the first. No name repeats, and any loop is accepted. The function returns `None` when an order exists.
