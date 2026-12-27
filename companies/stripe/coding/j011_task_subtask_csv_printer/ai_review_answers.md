# j011 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. With all three fixes in place, every existing test passes.

**Bug 1:** `_validate_record`, line 63, `if not all(cells[2:needed - 1])`.

- **What is wrong:** The slice stops one column too early. A slice already leaves out its end index, so the extra `- 1` skips the name column. An empty name is accepted, although assumption 12 says that it raises `ValueError`.
- **Minimal input:** `parse_rows("d,task,T1,")`
- **Wrong output:** `[TaskRow(date='d', row_id='T1', parent_id=None, name='')]`
- **Right output:** `ValueError`
- **Caught by:** `ParseTests.test_bad_rows`, in the three cases with an empty name (`d,task,T1,`, the same row with spaces as the name, and `d,subtask,S1,T1,`).
- **Fix:**

```diff
-    if not all(cells[2:needed - 1]):
+    if not all(cells[2:needed]):
```

- **Why an LLM makes this mistake:** The model mixes up a column count with the index of the last column. The error message sounds complete, and the check does work for empty IDs, so the code looks right at a glance.

**Bug 2:** `tree_lines`, lines 152 and 153, `if by_id and not roots`.

- **What is wrong:** The check finds a loop only when the whole file has no root. If a valid task sits beside the loop, the walk never reaches the looped rows. They disappear from the output without an error. Assumption 10 says that every loop raises `ValueError`.
- **Minimal input:** `tree_lines("d,task,T1,a\nd,subtask,S1,S1,x")`
- **Wrong output:** `['T1 - a']`
- **Right output:** `ValueError`
- **Caught by:** `TreeTests.test_loops`, in the three row sets that also contain a valid task, and `AdversarialTests.test_loop_beside_a_valid_tree`.
- **Fix:** Remove the early check and compare the counts after the walk. Every row has at most one parent, so a row that no root reaches is on a loop or below one.

```diff
-    if by_id and not roots:
-        raise ValueError("the parent links form a loop")
...
             stack.append((siblings[position], prefix + connector, prefix + continuation))
+    if len(lines) != len(by_id):
+        raise ValueError("the parent links form a loop")
     return lines
```

- **Why an LLM makes this mistake:** "A loop has no root" is true for one connected group of rows. The model applies it to the whole file, and it tests the idea only on an input that is nothing but a loop.

**Bug 3:** `_link`, line 137, `return tasks + detached, children`.

- **What is wrong:** The function collects tasks and orphans in two lists and joins them at the end. Under `orphans="root"`, every orphan therefore moves below all the tasks. Assumption 8 says that an orphan becomes a root at its input position.
- **Minimal input:** `tree_lines("d,subtask,S1,T9,x\nd,task,T1,a", orphans="root")`
- **Wrong output:** `['T1 - a', 'S1 - x']`
- **Right output:** `['S1 - x', 'T1 - a']`
- **Caught by:** silent: no existing test catches it. `TreeTests.test_missing_parent` does use `orphans="root"`, but its only orphan comes after its only task, so both orders give the same output.
- **Fix:** Use one list of roots and append to it in input order.

```diff
-    tasks: list[TaskRow] = []
-    detached: list[TaskRow] = []
+    roots: list[TaskRow] = []
...
         if row.parent_id is None:
-            tasks.append(row)
+            roots.append(row)
...
         elif orphans == "root":
-            detached.append(row)
+            roots.append(row)
...
-    return tasks + detached, children
+    return roots, children
```

- **Why an LLM makes this mistake:** Separate lists with clear names look tidy, and "tasks first, then the leftovers" feels natural. The ordering rule is one clause in a long list of assumptions, and the option is a late variant, so the model keeps the option and drops the rule.
- **Missing test:** Add this method to `TreeTests`.

```python
    def test_orphan_root_keeps_its_input_position(self):
        text = "d,subtask,S1,T9,x\nd,task,T1,a"
        self.assertEqual(tree_lines(text, orphans="root"), ["S1 - x", "T1 - a"])
```

**Scoring:** Give up to three points for each of the 3 bugs, for a total of 9.

- Give one point for naming the faulty line and the rule that it breaks.
- Give one point for a small failing input with the right expected output.
- Give one point for a correct fix that breaks no other test.

A score of 8 or 9 is strong, because it needs the silent bug. A score of 5 to 7 is a fair pass. A score of 4 or less means that you should practice reading the code against each assumption in `question.md`. Take away one point for each reported problem that is not a real bug. If you found Bug 3 only after you ran out of failing tests, note that, because the interview rewards reading the rules before trusting the tests.
