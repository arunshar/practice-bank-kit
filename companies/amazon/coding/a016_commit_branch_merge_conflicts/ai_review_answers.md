# a016 AI review answers

`ai_candidate.py` has three planted bugs. Two of them make existing tests fail, and one is silent. The line numbers refer to the original candidate.

**Bug 1:** The counter of greater primary commits is updated one step too late (`minimum_cross_conflicts`, lines 74 and 75).

- **What is wrong:** `secondary_last` is the cost when `other` is the last commit of the merged prefix. The current primary `commit` is already placed in that case, so it must be included in `greater_primary[j]`. The code reads the counter first and adds `commit` afterwards. The option therefore misses one conflict whenever `commit > other`, and the answer can be too small. `get_minimum_conflicts` calls this function, so the base problem is wrong too.
- **Minimal input:** `get_minimum_conflicts("ab", "ca")`
- **Wrong output:** `1`. The call `minimum_cross_conflicts("ab", "ca")` returns `0`.
- **Right output:** `2`. The merge `"abca"` has 2 conflicts, and one of them is the cross-branch pair `b`, `a`. The cross-branch answer is `1`.
- **Caught by:** `MinimumConflictsTest.test_random_against_all_merges`, `CrossConflictsTest.test_random` and `BestMergeTest.test_long_input_agrees_with_the_count`. It also adds failures to `RunsTest.test_random_against_expanded_strings`, because that test uses `get_minimum_conflicts` as its reference. All the worked examples in `question.md` still pass.
- **Fix:**

```diff
             if other > commit:
                 greater_secondary += 1
+            elif commit > other:
+                greater_primary[j] += 1
             primary_last = best[j + 1] + greater_secondary
             secondary_last = current + greater_primary[j]
             current = min(primary_last, secondary_last)
             best[j + 1] = current
-            if commit > other:
-                greater_primary[j] += 1
```

- **Why an LLM makes this mistake:** Many loops read a running total and then add the current item, so the order looks natural. The two counters also look symmetric, but one runs along the row and the other runs down the column. The small examples give the right answer, so nothing looks wrong.

**Bug 2:** A repeated priority replaces its earlier count (`_conflicts_inside_runs`, line 133).

- **What is wrong:** `placed` must hold the total number of commits seen for each priority. The assignment keeps only the size of the latest run, so earlier runs of the same priority are forgotten. The rule in `question.md` says that neighboring runs may repeat a priority, and runs that are far apart may repeat one too.
- **Minimal input:** `minimum_conflicts_of_runs([("b", 1), ("b", 2), ("a", 1)], [])`
- **Wrong output:** `2`
- **Right output:** `3`, because all three `b` commits come before `a`.
- **Caught by:** `RunsTest.test_repeated_priority_in_neighboring_runs` and `RunsTest.test_random_against_expanded_strings`.
- **Fix:**

```diff
-        placed[priority] = count
+        placed[priority] = placed.get(priority, 0) + count
```

- **Why an LLM makes this mistake:** Run-length examples usually show each letter once, and a plain assignment is correct there. The name `count` also sounds like a total, but it is the size of one run.

**Bug 3:** The merge is rebuilt with one recursive call per commit (`best_merge`, inner function `build`, lines 103 to 114).

- **What is wrong:** `build` calls itself once for each commit until one branch is used up. The depth can reach almost 2000 calls when each branch has 1000 commits. Python's default recursion limit is 1000, so valid inputs within the stated constraints crash. The table and the tie rule are correct.
- **Failing input:** `best_merge("a" * 1000, "b")`
- **Wrong output:** The call raises `RecursionError` under the default recursion limit.
- **Right output:** `"a" * 1000 + "b"`
- **Caught by:** silent: no existing test catches it. The long random test uses 300 and 200 commits, so its depth is at most 500. The test with 1200 `b` commits uses up `primary` after one step, so its recursion stops at once.
- **Fix:** Replace `build` and its call with a loop. Raising the recursion limit is a weaker fix, because it changes a global setting and still ties the input size to the stack.

```diff
-    def build(i: int, j: int) -> None:
-        """Append the best merge of primary[i:] and secondary[j:]."""
-        if i == n or j == m:
-            merged.append(primary[i:] + secondary[j:])
-        elif take_primary[i][j]:
+    i = j = 0
+    while i < n and j < m:
+        if take_primary[i][j]:
             merged.append(primary[i])
-            build(i + 1, j)
+            i += 1
         else:
             merged.append(secondary[j])
-            build(i, j + 1)
-
-    build(0, 0)
+            j += 1
+    merged.append(primary[i:] + secondary[j:])
     return "".join(merged)
```

- **Why an LLM makes this mistake:** Recursion is the shortest way to describe a walk through a choice table, and it works on every small example. The recursion limit is a property of the runtime, so it does not show up when the logic is checked on paper.
- **Missing test:** Add this method to the `BestMergeTest` class.

```python
def test_full_size_merge(self):
    self.assertEqual(best_merge("a" * 1000, "b"), "a" * 1000 + "b")
    p = s = "ab" * 500
    self.assertEqual(
        count_conflicts(best_merge(p, s)), get_minimum_conflicts(p, s)
    )
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a failing input with both the wrong output and the right output.
- Give 1 point for a correct small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 5 to 7 | This is a passing review. You probably fixed what the tests showed and missed or did not prove the silent bug. |
| 0 to 4 | Repeat the card after a week. Check the code against the Constraints and Assumptions sections of `question.md`, one rule at a time. |

Subtract 1 point for each reported bug that is not real, because false alarms cost a reviewer trust. Fixing bugs 1 and 2 turns the whole suite green, so a candidate who stops there has missed bug 3.
