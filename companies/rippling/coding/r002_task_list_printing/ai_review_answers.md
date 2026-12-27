# r002 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The inputs below use the helpers `task`, `record` and `ids` from `test_solution.py`. In both helpers the due date is the same for every task unless it is given.

**Bug 1:** `_drop_orphans`, line 190, walks the tasks in input order.

- **What is wrong:** The function keeps a task only if its parent is already in `live`. That check is correct only when every parent is visited before its children. The input may list a child first, and then the child is dropped although its parent runs. `execution_order`, `execution_lines` and `print_execution_order` are all affected.
- **Minimal input:** `ids(execution_order([task(1, "Child", parent=2), task(2, "Parent")]))`
- **Wrong output:** `[2]`
- **Right output:** `[2, 1]`
- **Caught by:** `PartTwoTest.test_child_listed_before_parent`, `PartTwoTest.test_deep_chain` and `RandomListTest.test_against_brute_force`.
- **Fix:**

  ```diff
  -    for task in task_set.tasks:
  +    for task in task_set.parents_first:
           if task.task_id in kept and (task.parent_id == NO_PARENT or task.parent_id in live):
  ```

- **Why an LLM makes this mistake:** The examples in the statement list every parent before its children, so the short loop gives the right answer on them. The rule that a child may come first appears only in the constraints.

**Bug 2:** `scheduler_order`, line 263, uses `>=` where the rule needs `>`.

- **What is wrong:** A child of a done parent is skipped only if it is due after that parent. The candidate also skips a child that is due on the same day. An undated child of an undated done parent disappears for the same reason.
- **Minimal input:** `ids(scheduler_order([task(1, "Parent", done=True), task(2, "Child", parent=1)]))`
- **Wrong output:** `[]`
- **Right output:** `[2]`
- **Caught by:** `SchedulerTest.test_done_parent` and `RandomListTest.test_against_brute_force`.
- **Fix:**

  ```diff
  -                if due[task_id] >= due[parent]:
  +                if due[task_id] > due[parent]:
                       continue
  ```

- **Why an LLM makes this mistake:** The variant says "due after", and the case of equal dates is settled only in the assumptions. A model often picks one comparison at such a boundary and does not say that it made a choice.

**Bug 3:** `TaskBoard.add_task`, lines 304 to 312, changes the state before it has checked the parent.

- **What is wrong:** With `drop_duplicates=True`, line 308 records the description and due date in `_seen`. The unknown parent is found only at line 312. The call raises `ValueError`, but the pair stays in `_seen`, so a later valid task with the same pair is dropped. The statement says that a rejected call changes nothing. The late check has a second effect: a duplicate with an unknown parent returns `False`, although bad input must raise `ValueError`.
- **Minimal input:**

  ```python
  board = TaskBoard(drop_duplicates=True)
  try:
      board.add_task(record(1, "Fix bug", parent=9))
  except ValueError:
      pass
  print(board.add_task(record(2, "Fix bug")), board.task_lines())
  ```

- **Wrong output:** `False []`
- **Right output:** `True ['2: Fix bug']`
- **Caught by:** silent: no existing test catches it. `test_bad_records_change_nothing` uses a board without `drop_duplicates`, and `test_duplicates` adds nothing after its rejected call.
- **Fix:** Check the parent before the duplicate check.

  ```diff
           task = self._validated(task)
  +        parent_id = task.parent_task_id
  +        if parent_id != NO_PARENT:
  +            self._require(parent_id)
           if self._drop_duplicates:
               identity = (task.description, task.due_date)
               if identity in self._seen:
                   return False
               self._seen.add(identity)

  -        parent_id = task.parent_task_id
           if parent_id != NO_PARENT:
  -            self._require(parent_id)
               self._child_ids[parent_id].append(task.task_id)
  ```

- **Why an LLM makes this mistake:** A model tends to put a check next to the code that needs it. The parent lookup sits beside the line that uses the parent, which reads well. The order matters only after an error, and generated code is rarely tested after an error.
- **Missing test:** Add this method to `BoardTest`.

  ```python
  def test_rejected_add_does_not_block_a_later_task(self):
      board = TaskBoard(drop_duplicates=True)
      with self.assertRaises(ValueError):
          board.add_task(record(1, "Fix bug", parent=9))
      self.assertTrue(board.add_task(record(2, "Fix bug")))
      self.assertEqual(board.task_lines(), ["2: Fix bug"])
  ```

**Scoring:** Each bug is worth 3 points, for a total of 9.

- Give 1 point for naming the line and the broken rule.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The candidate found the silent bug and proved it. |
| 6 to 7 | Good. Both bugs that the tests catch are fixed and explained. |
| 3 to 5 | Partial. The candidate repaired failing tests but did not explain the rules or look further. |
| 0 to 2 | Weak. Review the constraints and assumptions in `question.md`, and then try again. |

Take off 1 point for each reported "bug" that is really correct behavior. One example is the claim that part 1 must hide a task whose parent is filtered.
