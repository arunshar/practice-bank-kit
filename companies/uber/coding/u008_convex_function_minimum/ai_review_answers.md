# u008 AI review answers

Line numbers refer to the original `ai_candidate.py`. With no fixes, 40 of the 45 existing tests pass. Fixing bugs 1 and 2 makes all 45 pass, although bug 3 is still there.

**Bug 1:** The call budget is exceeded by one (`_golden_section`, line 73).

- **What is wrong:** The loop stops only when `calls > max_calls`. When `calls` equals `max_calls`, the budget is already spent, but the loop makes one more call. The function `minimize_convex_with_budget` therefore uses `max_evaluations + 1` calls for a normal interval and any budget of 2 or more. The function `minimize_convex` passes an infinite limit, so it is not affected.
- **Minimal input:** `minimize_convex_with_budget(f, 0, 1, 2)` with `f(x) = abs(x - 0.123)` and a call counter.
- **Wrong output:** `f` is called 3 times.
- **Right output:** `f` is called at most 2 times.
- **Caught by:** `TestBudget.test_every_budget_is_respected` and `TestBudget.test_thirty_calls`.
- **Fix:**

```diff
-        if hi - lo <= target_width or calls > max_calls or not lo < x1 < x2 < hi:
+        if hi - lo <= target_width or calls >= max_calls or not lo < x1 < x2 < hi:
```

- **Why an LLM makes this mistake:** The phrase "at most `max_calls`" suggests the test `calls > max_calls`. That test is right after a call, but this one runs just before the next call. The returned point is still accurate, so the output alone looks fine.

**Bug 2:** Ties follow the scan order when the rectangle is wider than it is tall (`minimize_convex_rectangle`, line 232).

- **What is wrong:** The rule asks for the smallest `x` and then the smallest `y`. The second branch scans rows, so `y` is the outer loop. The strict test `value < best_value` keeps the first tied row, which gives the smallest `y` instead. The same comparison on line 226 is correct, because that branch scans `x` in increasing order.
- **Minimal input:** `minimize_convex_rectangle(lambda x, y: (x + y - 1) ** 2, 0, 2, 0, 1)`.
- **Wrong output:** `(1, 0)`.
- **Right output:** `(0, 1)`. Both points have value 0, and `(0, 1)` has the smaller `x`.
- **Caught by:** `TestRectangle.test_tie_order`, `TestRectangle.test_random_general_convex` and `TestAdversarial.test_rectangle_tie_across_rows_and_columns`.
- **Fix:** Change only the second branch.

```diff
             x = minimize_convex_integer(lambda t: f(t, y), xlb, xub)
             value = _checked(f(x, y))
-            if value < best_value:
+            if (value, (x, y)) < (best_value, best_point):
                 best_value, best_point = value, (x, y)
```

- **Why an LLM makes this mistake:** It writes the first branch correctly and then mirrors it for the other side. The mirrored code swaps the loops, but the tie rule is not symmetric in `x` and `y`. The docstring still states the right rule, which makes the branch look checked.

**Bug 3:** The gradient step mixes old and new coordinates (`descend_in_box`, lines 291 to 295).

- **What is wrong:** The code updates `x[i]` in place and calls `gradient(x)` again for the next coordinate. Later coordinates therefore see a point that is already partly moved. That is cyclic coordinate descent. Projected gradient descent, which the docstring names, takes one gradient per step at the current point and moves all coordinates at once. The code also makes `d` gradient calls per step in `d` dimensions, where one is enough.
- **Minimal input:** Take `f(x, y) = (x + y - 4)^2`, so the gradient is `[2 * (x + y - 4), 2 * (x + y - 4)]`. Call `descend_in_box(gradient, [0, 0], [-10, -10], [10, 10], 0.25, 1)`.
- **Wrong output:** `[2.0, 1.0]`.
- **Right output:** `[2.0, 2.0]`. The gradient at `(0, 0)` is `[-8, -8]`, so both coordinates move by 2.
- **Caught by:** silent: no existing test catches it. The existing tests use one dimension or a gradient whose coordinates do not depend on each other, and both methods agree there.
- **Fix:**

```diff
     for _ in range(steps):
-        for i, (low, high) in enumerate(zip(lower, upper)):
-            g = gradient(x)
-            if len(g) != len(x):
-                raise ValueError("the gradient has the wrong length")
-            x[i] = min(max(x[i] - step_size * _checked(g[i]), low), high)
+        g = gradient(x)
+        if len(g) != len(x):
+            raise ValueError("the gradient has the wrong length")
+        x = [
+            min(max(v - step_size * _checked(d), low), high)
+            for v, d, low, high in zip(x, g, lower, upper)
+        ]
     return x
```

- **Why an LLM makes this mistake:** An in-place loop over coordinates is a common pattern, and it often reaches the same minimum in the end. The error shows only when the coordinates interact and someone checks a single step.
- **Missing test:** Add this method to `TestQuadraticAndBox`. It fails on the original candidate and passes on `solution.py`.

```python
    def test_box_updates_all_coordinates_together(self):
        points = []

        def gradient(p):  # f = (x + y - 4)^2, so the coordinates interact.
            points.append(list(p))
            shared = 2 * (p[0] + p[1] - 4)
            return [shared, shared]
        result = descend_in_box(gradient, [0, 0], [-10, -10], [10, 10], 0.25, 1)
        self.assertEqual(result, [2, 2])
        self.assertEqual(points, [[0, 0]])
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the right line and saying what is wrong.
- Give 1 point for a concrete failing input with both the actual and the expected output.
- Give 1 point for a correct small fix that leaves the other tests green.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You probably fixed what the tests showed and missed part of bug 3. |
| 0 to 4 | Repeat the card. Read each function against its rule in `question.md` before you run any test. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. Line 226 is the likely false alarm.
