# u006 AI review answers

Do not read this file before you try `ai_review.md`. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. All line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_fits_budget`, line 34. The check rejects a target whose bill is exactly equal to the budget.

- **What is wrong:** The comparison is `price >= remaining`, so a service cannot spend the last of the money. Assumption 4 in `question.md` allows an exact spend. The error reaches `max_pipeline_throughput`, `scaling_plan` and the limits variant, because all of them use this check.
- **Minimal input:** `max_pipeline_throughput([1], [1], 1)` returns 1, and the right output is 2. The fourth example in `question.md` also shows it. `max_pipeline_throughput([5, 5], [4, 4], 8)` returns 5, and the right output is 10.
- **Caught by:** `test_examples`, `test_exact_budget_boundary`, `test_equal_services_need_one_step_each`, `test_against_brute_force` and several others.
- **Fix:** A price of zero never exceeds the remaining budget, so the `price and` part is no longer needed.

```diff
-        if price and price >= remaining:
+        if price > remaining:
             return False
```

- **Why an LLM makes this mistake:** It rewrites a running total as a remaining balance, and the direction of the comparison is easy to get wrong in that change. The extra `price and` guard is a clue. It hides the failure for a budget of zero and leaves the real boundary broken.

**Bug 2:** `max_pipeline_throughput_with_limits`, line 122. The step limit of a free service is ignored when another service has a positive cost.

- **What is wrong:** The filter `if cost > 0` leaves free services out of the upper limit of the search. This is right in the main problem, where a free service can grow without end. Here a free service still stops at `limits[i]` steps. The search never looks at the limits again, so it accepts targets that the free service cannot reach. The special case for all-free input is correct, and it makes the function look complete.
- **Minimal input:** `max_pipeline_throughput_with_limits([1, 2], [0, 1], 2, [0, 2])` returns 4, and the right output is 1. The first service has a limit of 0 steps, so it stays at 1. If you fix Bug 1 first, the wrong output becomes 6.
- **Caught by:** `test_free_service_with_a_limit_still_binds` and `test_limits_against_brute_force`. The second test also fails because of Bug 1, so it passes only after both fixes.
- **Fix:** Every service now gives a cap, so the all-free special case is no longer needed. It is harmless if you keep it.

```diff
     high = min(
-        start * (1 + min(limit, budget // cost))
+        start * (1 + (min(limit, budget // cost) if cost > 0 else limit))
         for start, cost, limit in zip(throughputs, costs, limits)
-        if cost > 0
     )
```

- **Why an LLM makes this mistake:** It copies the cap from the main function, where the filter also prevents a division by zero. It adds the new `limit` term but does not ask whether the old filter still makes sense under the new rule.

**Bug 3:** `scaling_plan`, lines 83 and 84. The shortcut for a budget of zero forgets that some steps are free.

- **What is wrong:** The code returns all zeros when `budget == 0`. A service with cost 0 can still be scaled, and `max_pipeline_throughput` counts on that. The plan then does not reach the throughput that the main function reports.
- **Minimal input:** `scaling_plan([1, 5], [0, 2], 0)` returns `[0, 0]`, and the right output is `[4, 0]`. The best throughput is 5, but the returned plan only gives 1.
- **Caught by:** This bug is silent: no existing test catches it. `test_free_service_never_binds` checks the throughput for a budget of 0, but it checks the plan only for a budget of 4. The random plan test uses only positive costs.
- **Fix:** Delete the shortcut. The general formula already gives all zeros when no step is needed.

```diff
     best = max_pipeline_throughput(throughputs, costs, budget)
-    if budget == 0:
-        return [0] * len(throughputs)
     return [_steps_for(start, best) for start in throughputs]
```

- **Why an LLM makes this mistake:** It likes to add early returns for edge cases that look trivial. "No money means no steps" sounds obvious, and it is true only when every cost is positive.

This test method catches the silent bug. Add it to `BaseTests`:

```python
def test_free_steps_with_zero_budget(self):
    throughputs, costs = [1, 5], [0, 2]
    plan = scaling_plan(throughputs, costs, 0)
    self.assertEqual(plan, [4, 0])
    self.assertEqual(
        pipeline_value(throughputs, plan),
        max_pipeline_throughput(throughputs, costs, 0),
    )
```

A wider test is also useful. Let the random plan test draw costs from 0 to 5, skip the cases where every cost is 0, and check that the plan reaches the reported throughput. The `reach` list in that test would need a change, because it divides the budget by the cost.

**Scoring:** Give each bug up to 3 points, for a total of 9. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found the silent bug and proved it with an input.
- **5 to 7 points:** This is a passing result. You probably fixed what the tests showed and missed part of the silent bug.
- **0 to 4 points:** Practice again. Compare each function with the assumptions in `question.md`, one rule at a time.

Take away 1 point for each correct line that you reported as a bug without a failing input. Add 1 point if you named the missing test for a zero budget with a free service before you opened this file.
