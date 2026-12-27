# w011 AI review answers

Finish the review before you read this page. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `_count_hire`, line 94. The missed edge case is an employee whose eid is 0.

- **What is wrong:** The upward walk runs while `manager > 0`. The marker for "no manager" is -1, and 0 is a valid eid. The walk therefore stops before employee 0, and that employee and everyone above keep an old score. `OrgTree` and `FastAddOrgTree` both call this helper. `DeepOrgTree` does not use it.
- **Minimal input:** Run `tree = OrgTree([(0, -1)], 1)`, then `tree.add(1, 0)`, then `tree.score(0)`.
- **Wrong output:** The score is 1.
- **Right output:** The score is 2.
- **Caught by:** `test_long_chain_does_not_hit_the_recursion_limit` and `test_random_against_brute_force` fail for `OrgTree` and `FastAddOrgTree`. `CrossChecks.test_rejected_add_on_full_levels_changes_nothing` and `CrossChecks.test_three_types_agree_on_long_runs` also fail.
- **Fix:**

```diff
-    while manager > 0:
+    while manager != NO_MANAGER:
```

- **Why an LLM makes this mistake:** Most sample data numbers employees from 1, so "positive" looks like the same thing as "valid". The source example has no employee 0 and passes.

**Bug 2:** `DeepOrgTree._pull`, line 254. The tie-break is wrong.

- **What is wrong:** Each treap node must remember the leftmost token of smallest level. The code starts with the node itself and takes the left side only when its level is strictly smaller. On a tie, the node wins over an earlier token on its left. The hire then goes to a later employee on the correct level.
- **Minimal input:** Use `k = 3` and the pairs `(1,-1) (2,1) (3,1) (4,1) (5,2) (6,2) (7,2) (8,4)`, then call `DeepOrgTree(pairs, 3).add(9, 1)`. Employees 1 and 2 are full. Employees 3 and 4 are on the same level with room, and 3 joined first. A search over every smaller starting tree found no failure for a single ADD.
- **Wrong output:** The chosen manager is 4.
- **Right output:** The chosen manager is 3.
- **Caught by:** `DeepOrgTreeTests.test_random_against_brute_force` and `CrossChecks.test_three_types_agree_on_long_runs` fail. The small tie-break test, `test_same_level_uses_insertion_order_and_not_eid_order`, passes. The mistake shows only when the treap places the tied tokens in a certain shape.
- **Fix:**

```diff
         pick = t
-        if level[best[left]] < level[pick]:
+        if level[best[left]] <= level[pick]:
             pick = best[left]
         if level[best[right]] < level[pick]:
             pick = best[right]
```

- **Why an LLM makes this mistake:** Starting from the node and comparing both sides with `<` is the usual pattern for a minimum. It gives the correct minimum value. The pattern does not say which position wins a tie, and this problem depends on that.

**Bug 3:** `FastAddOrgTree._best_report`, line 149. This is a hidden linear scan, and it breaks the purpose of follow-up 1.

- **What is wrong:** `min(...)` reads every direct report of the employee. One ADD can therefore cost $O(k)$ at each full level. With `k` near `2 * 10^5`, a CEO with `k` reports makes each ADD as slow as the search in `OrgTree`, and `q` operations cost $O(qk)$. The answers are correct, and only the running time is wrong.
- **Minimal input:** Use a CEO with eid 1, reports 2 to 20001, and `k = 20000`. Then call `add(new_eid, 1)` 300 times with new eids.
- **Wrong output:** Every call returns 2, which is correct, but the 300 calls read about 6 million reports. They took about 0.2 seconds in a local run. With 1000 reports they took about 0.01 seconds, so the time grows with the number of reports.
- **Right output:** Every call returns 2, and the time does not grow with the number of reports. The fixed code took about 0.0004 seconds at both sizes in the same run.
- **Caught by:** silent: no existing test catches it. The large test for this class uses `k = 2`, so a scan reads only two reports.
- **Fix:** Keep a heap of (gap, position) pairs for each employee and drop outdated pairs when they reach the top. Gaps never shrink, so a pair is outdated when its gap differs from the current gap.

```diff
+from heapq import heapify, heappop, heappush

     # in __init__
         self._gap: dict[int, int] = {}
+        self._position = {c: i for team in self._children.values() for i, c in enumerate(team)}
+        self._options: dict[int, list[tuple[int, int]]] = {}
         for eid in reversed(order):
+            self._options[eid] = [(self._gap[c], i) for i, c in enumerate(self._children[eid])]
+            heapify(self._options[eid])
             self._gap[eid] = self._compute_gap(eid)

     # in _best_report
-        return min(self._children[eid], key=self._gap.__getitem__)
+        options, reports = self._options[eid], self._children[eid]
+        while options[0][0] != self._gap[reports[options[0][1]]]:
+            heappop(options)
+        return reports[options[0][1]]

     # in add
         self._gap[new_eid] = 0
+        self._position[new_eid] = len(self._children[chosen]) - 1
+        self._options[new_eid] = []
+        heappush(self._options[chosen], (0, self._position[new_eid]))
         self._raise_gaps(chosen)

     # in _raise_gaps
             self._gap[eid] = gap
-            eid = self._parent[eid]
+            manager = self._parent[eid]
+            if manager != NO_MANAGER:
+                heappush(self._options[manager], (gap, self._position[eid]))
+            eid = manager
```

- **Why an LLM makes this mistake:** The stored gap is the main idea of the follow-up, so the class looks finished once the gap exists. The `min` call is one short line, and it hides a loop over up to `k` reports. The small tests also give correct answers.

**Test for the silent bug:** Add this method to `LargeInputs`, and add `import time` at the top of the test file. It compares two sizes on the same machine, so it does not depend on a fixed time limit. The CEO has eid 1, so Bug 1 does not affect it.

```python
    def test_fast_add_does_not_scan_every_report(self):
        def seconds(size):
            """Best of three timings of 300 hires under a CEO with `size` reports."""
            timings = []
            for _ in range(3):
                records = [(1, -1)] + [(i, 1) for i in range(2, size + 2)]
                tree = FastAddOrgTree(records, size)
                start = time.perf_counter()
                for new_eid in range(size + 2, size + 302):
                    self.assertEqual(tree.add(new_eid, 1), 2)
                timings.append(time.perf_counter() - start)
            return min(timings)

        # The organization is 20 times wider, but the work per hire should barely change.
        self.assertLess(seconds(20000), 6 * seconds(1000))
```

**Other missing tests:** A short test with a CEO whose eid is 0 would point straight at Bug 1. A fixed eight-person tree, such as the one under Bug 2, would show the tie-break without a random search.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a proof with an input, the wrong output and the right output. For Bug 3, the proof is a timing or a count that grows with the number of reports.
- Give 1 point for a correct small fix that passes the tests.

A score of 8 or 9 is a strong result. A score of 5 to 7 is a pass when Bug 1 and Bug 2 are both fixed. A score below 5 means that you should repeat the card. Take away 1 point for each reported problem that is not real. If you missed only Bug 3, practice checking each helper against the complexity that the follow-up asks for.
