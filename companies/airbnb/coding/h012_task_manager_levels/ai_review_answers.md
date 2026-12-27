# h012 AI review answers

Do not read this file before you try the card in [ai_review.md](ai_review.md). Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `TaskManager.complete_task`, lines 193 to 197, ends the wrong assignment when a user holds the same task more than once.

- **What is wrong:** The loop ends the first match in `user.active`. That list is sorted by finish time, so the loop picks the assignment that finishes first. The rule asks for the assignment that started first.
- **Minimal input:**

```python
m = TaskManager()
m.add_task(1, "A", 1)
m.add_user(1, "u", 2)
m.assign_task(2, "task_id_1", "u", 50)
m.assign_task(3, "task_id_1", "u", 20)
m.complete_task(4, "task_id_1", "u")
m.get_user_tasks(20, "u")           # wrong: ["task_id_1"]   right: []
m.get_overdue_assignments(20, "u")  # wrong: []              right: ["task_id_1"]
```

- **Caught by:** `SourceExamples.test_level_3_then_level_4` and `Level3And4.test_complete_picks_earliest_start_not_earliest_finish` both fail. `Randomized.test_task_manager` does not catch this bug. With its fixed seed, no `complete_task` call meets two matches whose start order and finish order differ.
- **Fix:**

```diff
-        for index, assignment in enumerate(user.active):
-            if assignment.task_id == task_id:
-                del user.active[index]
-                return True
-        return False
+        matches = [a for a in user.active if a.task_id == task_id]
+        if not matches:
+            return False
+        user.active.remove(min(matches, key=lambda a: a.sequence))
+        return True
```

- **Why an LLM makes this mistake:** The list is already sorted, so "first match" looks like "first started". The sort order was chosen for `get_user_tasks`, and the model reuses it for a rule that needs a different order.

**Bug 2:** `TaskQuerySystem._advance`, lines 255 to 258, records an expiry at the wrong time.

- **What is wrong:** Expired tasks are removed on the next call. The code logs the freed slot at the time of that call, and it throws away the real `expires_at` from the heap. The current state is correct, but the history between the expiry and the next call is wrong.
- **Minimal input:**

```python
s = TaskQuerySystem()
s.add_user(1, "u", 1)
s.create_task(1, "a", "x", 0, 10)
s.assign_task(2, "a", "u")
s.assigned_count_at(50, "u", 20)  # wrong: 1   right: 0
```

- **Caught by:** `QuerySystem.test_history_uses_expiry_time_not_discovery_time` and `Randomized.test_query_system` both fail.
- **Fix:**

```diff
-            _, sequence, task_id = heapq.heappop(self._expiry_heap)
+            expires_at, sequence, task_id = heapq.heappop(self._expiry_heap)
             task = self._tasks.get(task_id)
             if task is not None and task.sequence == sequence:
-                self._remove(task_id, timestamp)
+                self._remove(task_id, expires_at)
```

- **Why an LLM makes this mistake:** Lazy cleanup is a common pattern, and in most problems only the current state matters. `delete_task` also calls `_remove(task_id, timestamp)` correctly, so the same call looks right here. The model does not check the pattern against the past-count query.

**Bug 3:** `TaskQuerySystem.assigned_count_at`, lines 373 to 375, moves the clock before it rejects a bad `past_time`.

- **What is wrong:** The call raises `ValueError` when `past_time` is later than `timestamp`, but `_advance` has already run. Assumption 6 in `question.md` says that a call with invalid values changes nothing and does not move the clock. After the rejected call, valid calls with earlier timestamps fail.
- **Minimal input:**

```python
s = TaskQuerySystem()
s.add_user(1, "u", 1)
s.assigned_count_at(10, "u", 20)  # raises ValueError, which is right
s.create_task(5, "a", "x")        # wrong: raises ValueError   right: True
```

- **Caught by:** This bug is silent: no existing test catches it. `QuerySystem.test_history_errors` checks that the error is raised, but it does not check the state afterwards. `Validation.test_bad_arguments` checks the clock only for `TaskManager`.
- **Fix:**

```diff
         _require_int(past_time, "past_time", 1)
-        self._advance(timestamp)
+        _require_int(timestamp, "timestamp", 1)
         if past_time > timestamp:
             raise ValueError("past_time must not be later than timestamp")
+        self._advance(timestamp)
```

- **Missing test:** Add this method to the `QuerySystem` class.

```python
def test_rejected_history_query_does_not_move_the_clock(self):
    s = TaskQuerySystem()
    s.add_user(1, "u", 1)
    with self.assertRaises(ValueError):
        s.assigned_count_at(10, "u", 20)
    self.assertTrue(s.create_task(5, "a", "x"))
```

- **Why an LLM makes this mistake:** Almost every method starts with the same `_advance(timestamp)` line, so the model writes that line by habit. This check compares two arguments, and it reads naturally after the line that accepts the timestamp. The error message is correct, so the side effect is easy to miss.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points: one for finding it, one for a failing input with the expected output, and one for a correct fix. Add 1 point for a new test that catches Bug 3, which makes 10 points in total.

- **9 to 10 points:** This is a strong result. You found the silent bug by checking the code against the written assumptions.
- **6 to 8 points:** This is a passing result. You explained the failing tests and fixed their causes, but you may have relied on the test suite.
- **3 to 5 points:** This is a borderline result. Practice tracing which rule each sort order and each timestamp serves.
- **0 to 2 points:** Read `solution.md` again, and repeat the card after a few days.

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
