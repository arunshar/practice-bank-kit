# x005 AI review card: answers

Do not read this file before you finish the review. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `CommandSystem.undo`, line 59. The empty string is treated as "no tag".

- **What is wrong:** The code tests `if tag`, and the empty string is false in Python. The statement says that `""` is a legal tag, and that only `undo()` or `undo(None)` means "no tag".
- **Minimal input:** `execute("A", [""])`, `execute("B", ["x"])`, `undo("")`.
- **Wrong output:** `"B"`.
- **Right output:** `"A"`.
- **Caught by:** `BaseRules.test_empty_strings_are_ordinary_values`.
- **Why an LLM makes this mistake:** `if tag` is a very common Python habit for optional arguments. The other three classes use `is None`, so the code looks consistent at a glance.

```diff
-        stack = self._by_tag.get(tag, []) if tag else self._history
+        stack = self._history if tag is None else self._by_tag.get(tag, [])
```

**Bug 2:** `RedoCommandSystem._push`, lines 164 to 168, called from `redo`. A restored command becomes the newest one.

- **What is wrong:** `redo` appends the old id on top of each stack. The stacks are then no longer sorted by time, so the restored command looks newer than commands that ran after it. The statement says that it must return to its original place in time.
- **Minimal input:** `execute("A", ["x"])`, `execute("B", ["y"])`, `undo("x")`, `redo()`, `undo()`.
- **Wrong output:** The last call returns `"A"`.
- **Right output:** The last call returns `"B"`.
- **Caught by:** `Redo.test_example` and `Redo.test_random_against_brute_force`.
- **Why an LLM makes this mistake:** The usual undo and redo design has two stacks, and a push is correct there because undo always takes the top. An undo by tag can take a command from the middle, and the familiar pattern does not cover that case.

The fix replaces each stack with a max-heap of negated ids. Add `import heapq` at the top of the file. The first two hunks are in `RedoCommandSystem.undo`, and the last one is in `_push`.

```diff
-        while stack and self._undone[stack[-1]]:
-            stack.pop()
+        while stack and self._undone[-stack[0]]:
+            heapq.heappop(stack)

-        command_id = stack.pop()
+        command_id = -heapq.heappop(stack)

-        self._history.append(command_id)
+        heapq.heappush(self._history, -command_id)
         for tag in self._commands[command_id][1]:
-            self._by_tag.setdefault(tag, []).append(command_id)
+            heapq.heappush(self._by_tag.setdefault(tag, []), -command_id)
```

**Bug 3:** `BoundedCommandSystem.execute`, lines 96 to 98. A rejected call still deletes the oldest command.

- **What is wrong:** The code makes room in the full history before it validates the new command and its tags. If the validation raises `ValueError`, the oldest command is already gone. The statement says that a rejected call changes nothing.
- **Minimal input:** `BoundedCommandSystem(max_history=1)`, `execute("A", ["x"])`, `execute("B", "xy")` (this raises `ValueError`), `undo()`.
- **Wrong output:** The last call returns `None`.
- **Right output:** The last call returns `"A"`.
- **Caught by:** silent: no existing test catches it. `BoundedRules.test_bad_input_raises_and_changes_nothing` runs without a limit, so nothing is ever evicted there. The tests with a limit send only valid input.
- **Why an LLM makes this mistake:** "Make room, then insert" is the normal order in cache code, and it gives the right result for every valid call. The error path is easy to miss because the validation sits inside the line that builds the entry.

```diff
+        entry = (_validate_command(command), _validate_tags(tags))
         if self._max_history is not None and len(self._active) >= self._max_history:
             self._remove(next(iter(self._active)))
-        entry = (_validate_command(command), _validate_tags(tags))
```

This test method catches it. Add it to the `Bounded` class in `test_solution.py`.

```python
def test_rejected_call_does_not_evict(self):
    system = BoundedCommandSystem(max_history=1)
    system.execute("A", ["x"])
    for command, tags in ((7, []), ("B", "xy"), ("B", ["x", 3])):
        with self.assertRaises(ValueError):
            system.execute(command, tags)
    self.assertEqual(system.undo("x"), "A")
    self.assertIsNone(system.undo())
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find:** 1 point for the right function and a clear statement of the broken rule.
- **Prove:** 1 point for a small input with both the wrong and the right output.
- **Fix:** 1 point for a small and correct change that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug with a test. |
| 5 to 7 | This is a fair review. The usual gap is Bug 3, because the test run does not show it. |
| 0 to 4 | Repeat the card. Check each assumption in `question.md` against each class. |

Subtract 1 point for each reported "bug" that is correct behavior. For example, `CommandExecutor.undo` sets the flag after `revert` on purpose, so that a failed revert can be tried again.
