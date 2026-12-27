# j007 AI review answers

The candidate has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`. The short inputs below use the helpers `user(name, plan, start, duration)`, `renewal(name, day, extension)` and `plan_change(name, day, plan)` from `test_solution.py`.

**Bug 1:** `email_timeline`, line 158, sends end-based emails on the renewal day.

- **What is wrong:** After a renewal on day $d$, end-based emails may go out only on days strictly after $d$ (assumption 6). The code compares with `>=`, so a new email that lands exactly on day $d$ is also sent.
- **Input:** `email_timeline([user("A", "P", 0, 5)], {-3: "Soon", "end": "Expired"}, [renewal("A", 5, 3)])`. The new end date is day 8, so the new `Soon` day is day 5, which is the renewal day.
- **Wrong output:** `(2, Soon)`, `(5, Renewed)`, `(5, Soon)`, `(8, Expired)`.
- **Right output:** `(2, Soon)`, `(5, Renewed)`, `(8, Expired)`.
- **Caught by:** `RuleTests.test_renewal_on_end_date_cancels_expired` and `RandomTests.test_against_day_by_day_simulation`.
- **Why an LLM makes this mistake:** The natural phrase is "keep the emails that are not in the past", and that phrase becomes `>=`. The boundary rule is one word in the assumptions, and an ordinary example never reaches it.

```diff
-            if offset is not None and sub.end + offset >= day:
+            if offset is not None and sub.end + offset > day:
```

**Bug 2:** `email_timeline`, lines 28 and 122, puts plan changes and renewals of one day in list order.

- **What is wrong:** All `Changed` emails of a day must come before all `Renewed` emails, and the plan change must be applied first (assumptions 4 and 8). The code gives both kinds the same priority, so the position in `changes` decides. The `Renewed` email can then show the old plan.
- **Input:** `email_timeline([user("A", "P", 0, 5)], {"end": "Expired"}, [renewal("A", 2, 3), plan_change("A", 2, "Q")])`.
- **Wrong output:** `(2, Renewed, A, P)`, `(2, Changed, A, Q)`, `(8, Expired, A, Q)`.
- **Right output:** `(2, Changed, A, Q)`, `(2, Renewed, A, Q)`, `(8, Expired, A, Q)`.
- **Caught by:** `RuleTests.test_same_day_order_across_users_and_kinds` and `RandomTests.test_against_day_by_day_simulation`.
- **Why an LLM makes this mistake:** The prompt states one same-day rule, which puts changes and renewals before scheduled emails. The code follows that sentence and treats the two kinds as one group. The order inside the group appears only in the assumptions.

```diff
-_CHANGE, _SCHEDULED = 0, 1
+_PLAN_CHANGE, _RENEWAL, _SCHEDULED = 0, 1, 2
...
-        events.append((_check_change(change, subscriptions), _CHANGE, index, 0))
+        kind = _PLAN_CHANGE if "new_plan" in change else _RENEWAL
+        events.append((_check_change(change, subscriptions), kind, index, 0))
...
-            if event[1] == _CHANGE or event[2] != sub.index or rules[event[3]][0] is None
+            if event[1] != _SCHEDULED or event[2] != sub.index or rules[event[3]][0] is None
```

**Bug 3:** `email_timeline`, lines 153 to 160, rebuilds the whole heap at every renewal.

- **What is wrong:** Each renewal scans every pending event of every user and then calls `heapify` on all of them. With $R$ renewals and $N$ events this costs $O(R \cdot N)$, which is quadratic when most users renew. The module docstring claims $O(N \log N)$. The output is correct, so only the running time shows the problem.
- **Input:** $n$ users start on day 0 with 30 days, each user renews on day 5 for 10 days, and the schedule is `{"end": "Expired"}`.
- **Wrong result:** Four times as many users take about 16 times as long. One local run took 0.09 seconds for 1,000 users and 1.47 seconds for 4,000 users.
- **Right result:** Four times as many users should take a little more than four times as long. The fixed code took 0.002 seconds and 0.010 seconds on the same machine.
- **Caught by:** silent: no existing test catches it. `RandomTests.test_large_input` has 2,000 renewals, but it has no time limit, so it passes slowly.
- **Why an LLM makes this mistake:** "Remove the old emails and add the new ones" is the direct reading of the renewal rule, and a list comprehension does it in one line. The heap makes the code look efficient, and the docstring repeats the usual heap cost without counting the scan.

The fix leaves old events in the heap and drops them when they are popped. Each subscription has a version that goes up at each renewal, and each scheduled event stores the version from its creation.

```diff
 class _Subscription:
     ...
     end: int
+    version: int = 0
...
-    # Each event is (day, kind, change index or user index, rule index).
-    events: list[tuple[int, int, int, int]] = []
+    # Each event is (day, kind, change index or user index, rule index, version).
+    events: list[tuple[int, int, int, int, int]] = []
...
-        events.append((_check_change(change, subscriptions), _CHANGE, index, 0))
+        events.append((_check_change(change, subscriptions), _CHANGE, index, 0, 0))
...
-            events.append((day, _SCHEDULED, sub.index, rule_index))
+            events.append((day, _SCHEDULED, sub.index, rule_index, 0))
...
-        day, kind, index, rule_index = heapq.heappop(events)
+        day, kind, index, rule_index, version = heapq.heappop(events)
         if kind == _SCHEDULED:
             sub = by_index[index]
-            sent.append(Email(day, rules[rule_index][1], sub.name, sub.plan))
+            offset, title = rules[rule_index]
+            if offset is None or version == sub.version:
+                sent.append(Email(day, title, sub.name, sub.plan))
             continue
...
         sub.end += change["extension"]
+        sub.version += 1
...
-        events = [
-            event for event in events
-            if event[1] == _CHANGE or event[2] != sub.index or rules[event[3]][0] is None
-        ]
         for new_rule, (offset, _) in enumerate(rules):
             if offset is not None and sub.end + offset >= day:
-                events.append((sub.end + offset, _SCHEDULED, sub.index, new_rule))
-        heapq.heapify(events)
+                heapq.heappush(
+                    events, (sub.end + offset, _SCHEDULED, sub.index, new_rule, sub.version))
```

This diff shows Bug 3 alone. If you also fix Bug 2, keep `kind` in the change event. The filter line from Bug 2 disappears with the list comprehension.

This test catches the bug. Add it to `RandomTests` and add `import time` at the top of the file. It compares two sizes, so it does not depend on the speed of the machine. The fixed code gives a ratio near 4 and the candidate gives a ratio near 16.

```python
    def test_many_renewals_scale_almost_linearly(self):
        def best_time(n):
            users = [user(f"U{i}", "P", 0, 30) for i in range(n)]
            changes = [renewal(f"U{i}", 5, 10) for i in range(n)]
            times = []
            for _ in range(3):
                began = time.perf_counter()
                email_timeline(users, {"end": "Expired"}, changes)
                times.append(time.perf_counter() - began)
            return min(times)

        self.assertLess(best_time(4000) / best_time(1000), 9)
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- One point is for finding the bug and naming the line.
- One point is for proof. Bugs 1 and 2 need a small input with the wrong and the right output. Bug 3 needs a cost argument or a timing at two sizes.
- One point is for a correct fix that keeps the other tests green.

A score of 8 or 9 is a strong pass, because it needs the silent bug. A score of 6 or 7 is a pass. A score of 5 or less means that you should repeat the card and check each assumption against the code line by line. Take off one point for each false report that you did not test.
