# d008 AI review card, answer key

The candidate has three planted bugs. The existing tests catch two of them, and the third one is silent. With all three bugs in place, 21 of the 30 tests pass.

**Bug 1:** `delivery_heatmap_circle`, line 94, drops the last row of each circle.

- **What is wrong:** The row loop uses `min(n, i + r)` as the end of a `range`. The end of a `range` is not included, so row `i + r` is skipped whenever it is on the grid. The column marks on the next lines use `j + half + 1` correctly, so only the rows are wrong. With `r = 0`, the circle covers nothing at all.
- **Minimal input:** `delivery_heatmap_circle(3, [(1, 1, 1, 5)])`
- **Wrong output:** `[[0, 5, 0], [5, 5, 5], [0, 0, 0]]`
- **Right output:** `[[0, 5, 0], [5, 5, 5], [0, 5, 0]]`
- **Caught by:** `TestExamples.test_example_3_three_shapes` catches it. Five tests in `TestAllShapes` also catch it: `test_single_cell_grid`, `test_zero_range_covers_only_its_own_cell`, `test_cell_at_exactly_the_range_is_covered`, `test_same_location_adds_up` and `test_random_against_brute_force`. `TestAdversarial.test_huge_demand_stays_exact_off_the_diagonal` catches it too.
- **Why an LLM makes this mistake:** The statement uses a closed range, and Python uses a half-open one. The clip `min(n, ...)` already looks like an exclusive end, so the missing `+ 1` is easy to overlook.

```diff
-        for x in range(max(0, i - r), min(n, i + r)):
+        for x in range(max(0, i - r), min(n, i + r + 1)):
```

**Bug 2:** `busiest_cell`, line 106, breaks ties the wrong way.

- **What is wrong:** `max(cells)` compares the whole tuple `(value, x, y)`. When two values are equal, it picks the largest row and then the largest column. Assumption 11 asks for the smallest row and then the smallest column.
- **Minimal input:** `busiest_cell([[3, 3]])`
- **Wrong output:** `(0, 1)`
- **Right output:** `(0, 0)`
- **Caught by:** `TestBusiestCell.test_example_4` and `TestBusiestCell.test_tie_prefers_smaller_row_then_column` catch it.
- **Why an LLM makes this mistake:** Taking the maximum of a list of tuples is a common short idiom. It is correct when the values are distinct, and it settles ties without any visible code.

```diff
-    _, x, y = max(cells)
+    _, x, y = max(cells, key=lambda cell: cell[0])
```

The list is built in row order, and `max` keeps the first of several equal keys. The fixed line therefore returns the smallest row and then the smallest column.

**Bug 3:** `LiveHeatmap.remove`, lines 128 to 130, changes the state before it checks the request.

- **What is wrong:** The method lowers the open count first and raises `ValueError` afterwards. A rejected removal leaves a count of -1 behind. The next `add` of the same restaurant brings the count to 0, so the class then refuses to close a restaurant that is open. The restaurant's deliveries stay in the heatmap.
- **Minimal input:** Start with `live = LiveHeatmap(3)`. Call `live.remove(1, 1, 0, 4)` and catch the expected `ValueError`. Then call `live.add(1, 1, 0, 4)`, `live.remove(1, 1, 0, 4)` and `live.value_at(1, 1)`.
- **Wrong output:** The second `remove` raises `ValueError`, and `value_at(1, 1)` still returns 4.
- **Right output:** The second `remove` succeeds, and `value_at(1, 1)` returns 0.
- **Caught by:** silent: no existing test catches it. The tests check that a bad removal raises, but they never add the same restaurant again afterwards.
- **Why an LLM makes this mistake:** Updating a counter and then testing for a negative value is short, and it raises the right error. The damage appears only in a later call, and generated code is often checked one call at a time.

```diff
-        self._open[restaurant] -= 1
-        if self._open[restaurant] < 0:
+        if self._open[restaurant] == 0:
             raise ValueError(f"restaurant {restaurant} is not open")
+        self._open[restaurant] -= 1
         self._update_square(i, j, r, -d)
```

This test method catches the silent bug. Add it to `TestLiveHeatmap`.

```python
    def test_failed_remove_leaves_state_unchanged(self):
        live = LiveHeatmap(3)
        with self.assertRaises(ValueError):
            live.remove(1, 1, 0, 4)
        live.add(1, 1, 0, 4)
        self.assertEqual(live.value_at(1, 1), 4)
        live.remove(1, 1, 0, 4)
        self.assertEqual(live.value_at(1, 1), 0)
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that changes nothing else.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is borderline. It usually means that the review stopped when the tests turned green. A score of 4 or less means that more practice is needed. Take away 1 point for each correct line that is reported as a bug without a failing input.
