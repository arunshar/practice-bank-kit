# u131 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The candidate has three planted bugs, and the existing tests catch all three. The original candidate passes 18 of the 23 existing tests.

| Bug | Function | Line | Kind |
|---|---|---|---|
| 1 | `_depth_first` | 60 | the error report holds too much |
| 2 | `BuildPlanner.build_order` | 83 | state is kept between calls |
| 3 | `build_order_or_empty` | 104 | two tables count repeated pairs differently |

**Bug 1:** `_depth_first`, line 60. The reported cycle includes the path that leads into the cycle.

- **What is wrong:** The contract says that `cycle` lists the services around the cycle, with the first one repeated at the end. The stack holds the whole active path from the target. The code reports all of it, even when the cycle starts further down. The result is correct only when the target is itself on the cycle.
- **Minimal input:** Call `build_order(2, [(0, 1), (1, 1)], 0)`, where service 1 depends on itself.
- **Wrong output:** It raises `CycleError` with `cycle` equal to `[0, 1, 1]`.
- **Right output:** It raises `CycleError` with `cycle` equal to `[1, 1]`.
- **Caught by:** `CycleTests.test_cycle_that_the_target_reaches`, `CycleTests.test_report_leaves_out_the_path_into_the_cycle` and `RandomTests.test_against_brute_force`.
- **Fix:** Start the report at the place where the repeated service appears on the path.

```diff
             if need in active:
-                raise CycleError([entry[0] for entry in stack] + [need])
+                path = [entry[0] for entry in stack]
+                raise CycleError(path[path.index(need):] + [need])
```

- **Why an LLM makes this mistake:** The stack looks like the cycle, and the two are equal in the usual small examples, such as two services that depend on each other. The error is also raised at the right time, so a check that looks only at the error type passes.

**Bug 2:** `BuildPlanner.build_order`, line 83. The planner keeps its set of finished services between calls.

- **What is wrong:** `_depth_first` skips every service in `done`. The planner creates this set once, in `__init__` on line 78, and passes it to every call. Services from an earlier answer are then missing from a later one. The function `build_order` hides the bug, because it makes a new planner for each call.
- **Minimal input:** Make `BuildPlanner(2, [(0, 1)])` and call `build_order(0)` twice.
- **Wrong output:** The first call returns `[1, 0]`, and the second call returns `[]`.
- **Right output:** Both calls return `[1, 0]`.
- **Caught by:** only `PlannerTests.test_queries_do_not_affect_each_other`.
- **Fix:** Give each call its own set, and remove the line in `__init__` that nobody uses any more.

```diff
         self._needs = _adjacency(n, pairs)
-        self._done: set[int] = set()
@@
-        return _depth_first(self._needs, target, self._done)
+        return _depth_first(self._needs, target, set())
```

- **Why an LLM makes this mistake:** The same helper is right to share `done` inside `full_build_order`, where one answer covers all services. Keeping the set in the class looks like a way to save work, but each answer here must be complete on its own.

**Bug 3:** `build_order_or_empty`, line 104. The count of waiting needs ignores repeats, and the list of users does not.

- **What is wrong:** `waiting` counts each different need once, because of `set(...)`. The loop below it adds a service to `users[need]` once for every pair, so a repeated pair lowers the count twice. The count can then reach 0 while another need is still not built.
- **Minimal input:** Call `build_order_or_empty(3, [(0, 1), (0, 2), (0, 2), (1, 2)], 0)`.
- **Wrong output:** It returns `[2, 0, 1]`, which builds service 0 before service 1.
- **Right output:** It returns `[2, 1, 0]`.
- **Caught by:** `TargetTests.test_repeated_pairs_count_once` and `RandomTests.test_against_brute_force`.
- **Fix:** Count the pairs in the same way in both tables.

```diff
-    waiting = {service: len(set(needs[service])) for service in relevant}
+    waiting = {service: len(needs[service]) for service in relevant}
```

- **Why an LLM makes this mistake:** The assumptions say that a repeated pair means the same as one copy, so removing repeats looks right. The model does it in one place only. Removing repeats in both places also works.

**Correct code that can look wrong:** Do not count these as bugs.

- `_depth_first` leaves the loop over `remaining` and later continues it. That is right, because each stack entry keeps its own iterator.
- `build_order_or_empty` iterates over a set to fill `ready`. That is right, because any valid order is accepted.
- `build_rounds` uses `default=-1` and adds 1 outside the `max`. That is right, because a service without needs then gets round 0.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. |
| 5 to 7 | This is a passing result. Practice looking for state that survives a call and for two tables that must agree. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing.
