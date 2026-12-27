# c014 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_run_kahn`, line 114, counts repeated prerequisites in two different ways.

- **What is wrong:** The count uses `set(prerequisites)`, so a repeated name counts once. The `dependents` lists keep every repeat, so finishing that name lowers the count more than once. The extra decrement stands in for a different prerequisite that is still unmet, and the task is released too early. `solution`, `can_complete_all` and `find_blocking_loop` all use this helper.
- **Minimal input:** `{"c": ["a", "a", "b"], "b": ["x"]}` passed to `solution`.
- **Wrong output:** `["a", "x", "c", "b"]`, which places `c` before its prerequisite `b`.
- **Right output:** `["a", "x", "b", "c"]`, or any other order that places `a` and `b` before `c` and `x` before `b`.
- **A second input that hides a circle:** For `{"c": ["a", "a", "c"]}`, the candidate returns `["a", "c"]`, `can_complete_all` returns `True` and `find_blocking_loop` returns `None`. The right results are `UnfinishableTasksError`, `False` and `["c"]`.
- **Caught by:** `test_repeated_prerequisite`. The random test does not catch it, because its lists have at most two entries.
- **Fix:**

```diff
-        unmet[task] = len(set(prerequisites))
+        unmet[task] = len(prerequisites)
```

Removing repeats on both sides is also correct.

- **Why an LLM makes this mistake:** The statement says that repeats change nothing, and wrapping the list in `set` looks like the direct way to handle that. The line looks careful, so neither the model nor a reader goes on to check the loop below it.

**Bug 2:** `solution_second_method`, lines 51 to 61, recurses once for each step of a dependency chain.

- **What is wrong:** The inner function `visit` calls itself for each prerequisite. Python stops at about 1,000 nested calls by default. The statement says that the tests go up to about 50,000 tasks, so a long chain makes the function fail. The method is correct on shallow inputs.
- **Minimal input:** `{f"t{i}": [f"t{i - 1}"] for i in range(2000, 0, -1)}`. The key order matters, because the search must start at the deep end of the chain.
- **Wrong output:** The call raises `RecursionError`.
- **Right output:** The call returns the 2,001 names from `t0` to `t2000` in order.
- **Caught by:** `test_long_chain_and_long_loop`.
- **Fix:** Keep an explicit stack that stores each task with an iterator over its unread prerequisites. This block replaces `visit` and the loop that calls it.

```diff
-    def visit(task: str) -> None:
-        ...
-    for name in names:
-        visit(name)
+    for root in names:
+        if root in finished:
+            continue
+        in_progress.add(root)
+        stack = [(root, iter(tasks.get(root, ())))]
+        while stack:
+            task, unread = stack[-1]
+            for prerequisite in unread:
+                if prerequisite in in_progress:
+                    raise UnfinishableTasksError("the tasks contain a circular dependency")
+                if prerequisite not in finished:
+                    in_progress.add(prerequisite)
+                    stack.append((prerequisite, iter(tasks.get(prerequisite, ()))))
+                    break
+            else:
+                stack.pop()
+                in_progress.remove(task)
+                finished.add(task)
+                order.append(task)
```

Raising the recursion limit is a weaker fix, because the right limit depends on the input and the change affects the whole process.

- **Why an LLM makes this mistake:** Most published versions of this search are recursive, and they are short and easy to read. The model checks the logic and the big-O cost, and neither of them mentions the depth of the call stack.

**Bug 3:** `find_blocking_loop`, line 76, treats the empty string as "no task found".

- **What is wrong:** `next(..., None)` returns `None` when no task is blocked. The check `if not current` is also true for `""`, and the statement says that the empty string is a legal name. When the first blocked name is `""`, the function reports that no circle exists.
- **Minimal input:** `{"": [""]}`.
- **Wrong output:** `None`, although `can_complete_all` returns `False` for the same map.
- **Right output:** `[""]`.
- **A second input that shows the dependence on key order:** `{"": ["a"], "a": [""]}` gives `None`, and the right answer is `["", "a"]` or `["a", ""]`. The same circle with the keys in the other order gives `["a", ""]`, which is correct.
- **Caught by:** silent: no existing test catches it. `test_names_are_compared_exactly` uses the empty name, but that map has a valid order.
- **Fix:**

```diff
-    if not current:
+    if current is None:
```

- **Test that catches it:** Add this method to `TaskOrderTest`.

```python
    def test_loop_that_starts_at_the_empty_name(self):
        self.assert_infeasible({"": [""]})
        self.assert_infeasible({"": ["a"], "a": [""]})
```

- **Why an LLM makes this mistake:** `if not value` is a common Python idiom for a missing result, and it works for almost every real task name. The rule about the empty string is one short clause in the assumptions, far from the code that breaks it.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct and small fix. For Bug 3, the third point also needs a new test, because no existing test covers it.

A score of 8 or 9 is a strong review. A score of 5 to 7 is a passing review, and it usually means that the silent bug was missed or not proved. A score below 5 means that you should repeat the card after a few days. Take away 1 point for each correct part of the code that you report as a bug and cannot support with a failing input. The likely false alarms are the comparison with `len(unmet)`, which counts every distinct name, and the walk in `find_blocking_loop`, which always finds a blocked prerequisite.
