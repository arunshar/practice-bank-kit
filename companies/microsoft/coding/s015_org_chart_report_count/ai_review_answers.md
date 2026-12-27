# s015 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `_load`, lines 49 and 50.

- **What is wrong:** The code reports a cycle only when the chart has no top person at all. A cycle can also sit beside a valid tree. The top person of that tree makes the check pass, and the walk never reaches the people on the cycle. Both `OrgChart` and `BusyOrgChart` load their edges here, so both accept the bad input.
- **Minimal input:** `OrgChart([(1, 2), (3, 4), (4, 3)])`.
- **Wrong output:** The constructor succeeds. A later `count_reports(3)` raises `KeyError`, because person 3 never received a size.
- **Right output:** The constructor raises `ValueError`.
- **Caught by:** `TestCharts.test_bad_input_edges`.
- **Fix:**

```diff
-    if manager and not order:
-        raise ValueError("the edges contain a cycle")
     for person in order:  # breadth first: the list doubles as the queue
         order.extend(reports[person])
+    if len(order) != len(manager):
+        raise ValueError("the edges contain a cycle")
     return manager, reports, order
```

- **Why an LLM makes this mistake:** The usual picture of an org chart is one tree with one top person, and "no top person means a cycle" is true for a single connected chart. The statement allows several separate trees, and the shortcut does not hold there.

**Bug 2:** `OrgChart.add_edge`, lines 94 to 96.

- **What is wrong:** The code creates the unknown people first and checks for a cycle afterward. When the check fails, the new person stays in the chart. The statement says that a call that raises changes nothing and creates nobody. Only a self edge on an unknown id shows the fault, because every other cycle joins two people who already exist.
- **Minimal input:** Use `chart = OrgChart([])`. Call `chart.add_edge(50, 50)`, which correctly raises `ValueError`. Then call `chart.top_people()` and `chart.count_reports(50)`.
- **Wrong output:** `top_people()` returns `[50]`, and `count_reports(50)` returns 0.
- **Right output:** `top_people()` returns `[]`, and `count_reports(50)` raises `ValueError`.
- **Caught by:** `TestCharts.test_bad_calls_change_nothing` and `TestCharts.test_random_against_brute_force`.
- **Fix:** The upward walk must also accept a manager who is not in the chart yet, so the second change is needed too.

```diff
+        self._reject_cycle(employee_id, manager_id)
         self._ensure_person(manager_id)
         self._ensure_person(employee_id)
-        self._reject_cycle(employee_id, manager_id)
         self._link(manager_id, employee_id)
```

```diff
-            above = self._manager[above]
+            above = self._manager.get(above)
```

- **Why an LLM makes this mistake:** Creating both people first makes the rest of the method simple, because every later lookup is safe. The model checks that the error is raised, and it does not check the state that the failed call leaves behind. `BusyOrgChart.add_edge` has the right order, so a comparison of the two classes also reveals the bug.

**Bug 3:** `UserClient.put`, lines 342 to 345.

- **What is wrong:** The code always removes the user from the old manager's reports and adds the user to the new manager's reports. When the manager stays the same, the user loses their place and joins again at the end. The statement orders reports by when they joined the manager, and it says that a move to the current manager changes nothing. A `put` that only renames a user must therefore keep the order.
- **Minimal input:** Create users 1, 2 and 3 with managers `None`, 1 and 1. Call `put("/user/2", json={"name": "Bob", "manager_id": 1})`. Then read the ids from `get("/user/1/reports").json()`.
- **Wrong output:** The ids are `[3, 2]`.
- **Right output:** The ids are `[2, 3]`.
- **Caught by:** silent: no existing test catches it. The existing `put` test always changes the manager, and the test for a move to the same manager covers only the chart classes.
- **Fix:**

```diff
-        if old is not None:
-            del self._reports[old][user_id]
-        if new is not None:
-            self._reports[new][user_id] = None
+        if old != new:
+            if old is not None:
+                del self._reports[old][user_id]
+            if new is not None:
+                self._reports[new][user_id] = None
```

- **Why an LLM makes this mistake:** "Detach, then attach" is a short pattern that leaves the right set of reports in every case. The model treats the reports as a set and forgets that their order is part of the answer. `OrgChart.move` has the early return for the same manager, but the rule is not carried over to the REST variant.
- **Test that catches it:** Add the method to `TestUserClient`, which already has the `setUp` and the `ids` helper that it needs.

```python
def test_rename_keeps_the_place_among_the_reports(self):
    r = self.client.put("/user/2", json={"name": "Bob", "manager_id": 1})
    self.assertEqual((r.status_code, r.json()["name"]), (200, "Bob"))
    self.assertEqual(self.ids(1), [2, 3, 4])
```

**Reading the test output:** The chart tests loop over both classes inside a shared generator. When the loop stops on a failure, the output also shows `RuntimeError: generator ignored GeneratorExit` for `OrgChart` and `BusyOrgChart`. Those errors are noise from the test helper. Read the `FAIL` entry with the `AssertionError`, and do not conclude from the noise that both classes are wrong. For Bug 2, `BusyOrgChart` is correct.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty lines and gives a concrete input with the wrong and the right result.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 2, a fix that only rejects `manager_id == employee_id` before the people are created is also correct.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is the loop in `list_reports` that extends the list while it reads it. That is a valid breadth-first queue in Python.
