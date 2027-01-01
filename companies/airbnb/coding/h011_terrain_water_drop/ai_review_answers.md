# h011 AI review answers

This file is the answer key. Finish `ai_review.md` before you read it. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `render_terrain`, line 43, treats an empty water list as if no water list was given.

- **What is wrong:** The expression `water or [0] * len(heights)` replaces every falsy value, and an empty list is falsy. The default applies only to `None`. The replacement happens before the length check, so the check never sees the mismatch.
- **Minimal input:** `render_terrain([1], [])`
- **Wrong output:** `"+\n+"`
- **Right output:** The call raises `ValueError`, because the two lengths differ.
- **Caught by:** silent: no existing test catches it. `RenderTests.test_bad_input` tries `([1, 2], [0])` and `([], [1])`, but it never pairs an empty water list with a terrain that has columns.
- **Why an LLM makes this mistake:** The `x = x or default` form is short and very common in Python code. It works for every value except a falsy one that the caller passed on purpose.

The fix:

```diff
-    water = water or [0] * len(heights)
+    if water is None:
+        water = [0] * len(heights)
```

This test method catches it. Add it to `RenderTests`:

```python
def test_empty_water_list_is_a_length_mismatch(self):
    with self.assertRaises(ValueError):
        render_terrain([1, 2], [])
```

**Bug 2:** `drop_water_open_edges`, line 132, keeps a unit that should run off the end.

- **What is wrong:** `_flow` returns `escaped = True` when the path reaches an end without going up. That alone means that the unit is lost. The extra condition `target == column` counts the unit as lost only when the path is flat. When the ground goes down toward the end, the unit rests on the lowest column of the path.
- **Minimal input:** `drop_water_open_edges([0, 1], 1, 1)`
- **Wrong output:** `([1, 0], 0)`
- **Right output:** `([0, 0], 1)`. The unit goes down to column 0 and then leaves over the left end.
- **Caught by:** `OpenEdgeTests.test_against_brute_force`. The fixed examples in `OpenEdgeTests.test_cases` all pass, so a short hand-written example of this kind is missing.
- **Why an LLM makes this mistake:** The base problem says that a unit rests on the lowest place it can reach. The model carries that rule into the variant and adds the new rule only for the case where the old one finds nothing.

The fix:

```diff
-        if target == column and escaped:
+        if escaped:
```

**Bug 3:** `drop_water_bulk`, line 217, adds one full layer too many below a barrier.

- **What is wrong:** The pool may rise in whole layers only up to one level below the lower barrier. During the last layer, the left side fills first. Water can then cross a left barrier before the right side gets its share. The code adds that last layer to both sides at once, so units land on the right that should have crossed to the left.
- **Minimal input:** `drop_water_bulk([0, 1, 0, 0], 2, 2)`
- **Wrong output:** `[0, 0, 1, 1]`
- **Right output:** `[1, 0, 1, 0]`, which is also what `drop_water` returns. The first unit stays on column 2. The second unit then crosses the flat top of column 1 and falls to column 0.
- **Caught by:** `DropTests.test_cases` with `([3, 0, 1, 0, 0], 2, 3)`, `DropTests.test_against_brute_force` and `DropTests.test_deep_basins_and_end_columns`.
- **Why an LLM makes this mistake:** Filling up to the barrier is the natural formula, and it keeps the total amount of water right. The formula ignores the order in which the units settle. The error shows only when the drop ends before the water evens out again.

The fix:

```diff
-            layers = min(layers, min(barriers) - middle)
+            layers = min(layers, min(barriers) - middle - 1)
```

The `else` branch then places the units of the last layer in order. It gives one unit to the drop column, and the next pass of the loop serves the left side and then the right side.

**Missing tests:** The suite needs an empty water list on a terrain with columns. It also needs a short open-edge example where the ground goes down to the end, such as `([0, 1], 1, 1)`. The random test finds Bug 2, but a named example explains the failure faster.

**Scoring:** The card has 3 bugs. Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the wrong line and the broken rule.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug, so the candidate read the code and did not depend on the tests. |
| 5 to 7 | This is a passing review. The candidate most likely fixed the bugs that the tests show and missed part of the silent one. |
| 0 to 4 | This review needs more practice. Repeat the card and trace each rule in `question.md` through the code by hand. |

Take away 1 point for each false alarm that the candidate defends after seeing a passing example.
