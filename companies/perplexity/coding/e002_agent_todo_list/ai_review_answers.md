# e002 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** A repeated success is counted twice. The place is `ToDoList._change_status`, lines 213 to 222, and the wrong condition is on line 217.

- **What is wrong:** `_unfinished` must hold the number of parents that are not SUCCEEDED right now. The code subtracts one from each child whenever the new status is SUCCEEDED, even when the task had already SUCCEEDED. A second success of the same parent therefore stands in for a parent that has not finished.
- **Minimal input:**

  ```python
  todo = ToDoList()
  todo.add_task("a", "")
  todo.add_task("b", "")
  todo.add_task("c", "", ["a", "b"])
  todo.update_status("a", TaskStatus.SUCCEEDED)
  todo.update_status("a", TaskStatus.SUCCEEDED)
  todo.get_task("c").status
  ```

- **Wrong output:** `TaskStatus.READY`, although b has not finished.
- **Right output:** `TaskStatus.BLOCKED`.
- **Caught by:** `Part2Dependencies.test_repeated_success_counts_once`. `RandomAgainstBruteForce.test_random_operations` also catches it.
- **Fix:**

  ```diff
           old_status = task.status
  +        if new_status is old_status:
  +            return
           task.status = new_status
  ```

  Adding only `and old_status is not TaskStatus.SUCCEEDED` to the first condition is a trap. A repeated success would then reach the `elif` branch and add one to every child.
- **Why an LLM makes this mistake:** The model writes the counter for the usual story, in which each parent succeeds once. It treats the call as an event and forgets that a caller may repeat it, for example after a network retry.

**Bug 2:** The failure cascade stops at a task that has already FAILED. The place is `ToDoList._cascade_failure`, lines 230 to 238, and the wrong condition is on line 236.

- **What is wrong:** The code uses the status FAILED as its "already visited" mark. A task can be FAILED from an earlier call and still have a BLOCKED child, because the child was added after that failure. The walk never goes below such a task. The specification says that every descendant becomes FAILED, even one below a task that had already FAILED.
- **Minimal input:**

  ```python
  todo = ToDoList()
  todo.add_task("a", "")
  todo.add_task("b", "", ["a"])
  todo.update_status("b", TaskStatus.FAILED)
  todo.add_task("c", "", ["b"])
  todo.update_status("a", TaskStatus.FAILED)
  todo.get_task("c").status
  ```

- **Wrong output:** `TaskStatus.BLOCKED`.
- **Right output:** `TaskStatus.FAILED`.
- **Caught by:** `Part2Dependencies.test_failure_passes_through_a_failed_child`. `RandomAgainstBruteForce.test_random_operations` also catches it.
- **Fix:** Keep a separate visited set.

  ```diff
  +        seen: set[str] = set()
           stack = [task_id]
           while stack:
               for child_id in self._children[stack.pop()]:
  -                child = self._tasks[child_id]
  -                if child.status is not TaskStatus.FAILED:
  -                    self._change_status(child, TaskStatus.FAILED)
  +                if child_id not in seen:
  +                    seen.add(child_id)
  +                    self._change_status(self._tasks[child_id], TaskStatus.FAILED)
                       stack.append(child_id)
  ```

- **Why an LLM makes this mistake:** Skipping FAILED tasks looks like a neat way to save a visited set. It rests on the belief that everything below a FAILED task is FAILED too, and `add_task` breaks that belief under the default settings.

**Bug 3:** READY tasks with equal priority come back in the wrong order. The place is `ToDoList.get_ready_tasks_sorted_by_priority`, line 172.

- **What is wrong:** The sort key uses the task ID to break ties. The specification says that tasks with equal priority keep the order in which they were added.
- **Minimal input:**

  ```python
  todo = ToDoList()
  todo.add_task("z", "")
  todo.add_task("a", "")
  [task.task_id for task in todo.get_ready_tasks_sorted_by_priority()]
  ```

- **Wrong output:** `["a", "z"]`.
- **Right output:** `["z", "a"]`.
- **Caught by:** silent: no existing test catches it. `test_priority_and_ties` does check a tie, but its tied tasks m1 and m2 were added in alphabetical order, so both rules give the same list.
- **Fix:** Python's sort is stable, so the priority alone is enough.

  ```diff
  -            key=lambda task: (-task.priority, task.task_id),
  +            key=lambda task: -task.priority,
  ```

- **Why an LLM makes this mistake:** A second sort key is a common habit for making output repeatable. The model adds it without checking that the statement already sets a rule for ties.
- **Missing test:** Add this method to `Part4TagsPriorityOrder`.

  ```python
  def test_priority_tie_keeps_insertion_order(self):
      todo = ToDoList()
      for name in ("zeta", "alpha", "mid"):
          todo.add_task(name, "", priority=5)
      self.assertEqual(ids(todo.get_ready_tasks_sorted_by_priority()),
                       ["zeta", "alpha", "mid"])
  ```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and its place in the code.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that keeps every other test green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug by comparing the code with the statement. |
| 5 to 7 | This is a passing result. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | This needs more practice. The candidate probably relied on the failing tests and did not read the code closely. |

Take away 1 point for each reported "bug" that is really correct behavior under `question.md`. One example is a claim that a failure must not override a SUCCEEDED child.
