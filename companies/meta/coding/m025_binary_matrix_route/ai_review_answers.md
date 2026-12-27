# m025 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `shortest_path_length`, line 90, subtracts 1 from the failure value.

- **What is wrong:** The helper returns the number of cells, or -1 when no route exists. The moves mode subtracts 1 from both kinds of result, so a missing route gives -2. Assumption 2 says that a missing route gives -1 in both modes.
- **Minimal input:** `shortest_path_length([[1]], count="moves")`
- **Wrong output:** -2
- **Right output:** -1
- **Caught by:** `ExampleTests.test_cases_in_both_direction_modes`, `RandomTests.test_small_grids_against_every_simple_path` and `RandomTests.test_medium_grids_against_repeated_updates`.
- **Fix:**

```diff
-    return cells if count == "cells" else cells - 1
+    if cells == -1 or count == "cells":
+        return cells
+    return cells - 1
```

- **Why an LLM makes this mistake:** "Moves equal cells minus one" is a true sentence, and the model turns it directly into code. It adds the variant on top of a finished helper and forgets that -1 is a signal and not a length.

**Bug 2:** `shortest_route`, lines 106 to 111, marks a cell when it leaves the queue and overwrites its parent until then.

- **What is wrong:** A waiting cell is not in `visited`, so every later neighbor replaces its parent. With eight directions, that later neighbor can be at the same distance from the start as the waiting cell. The rebuilt route then takes extra steps and is no longer shortest. Cells also enter the queue several times.
- **Minimal input:** `shortest_route([[0, 0], [0, 0]])`
- **Wrong output:** `[(0, 0), (1, 0), (0, 1), (1, 1)]`
- **Right output:** `[(0, 0), (1, 1)]`
- **Trace:** The start gives (1,1) the right parent. Then (1,0) and (0,1) are processed before (1,1). First (1,0) becomes the parent of (0,1) and of (1,1), and then (0,1) becomes the parent of (1,1).
- **Caught by:** `ExampleTests.test_cases_in_both_direction_modes`, `ShapeTests.test_tall_and_wide_grids_with_a_detour`, `LargeTests.test_snake`, `LargeTests.test_open_square`, `RandomTests.test_small_grids_against_every_simple_path` and `RandomTests.test_medium_grids_against_repeated_updates`.
- **Fix:** Keep the first parent. The parent map then also shows which cells were already queued, so `visited` is no longer needed and can be removed.

```diff
-            if neighbor not in visited:
+            if neighbor not in parent:
                 parent[neighbor] = cell
                 queue.append(neighbor)
```

- **Why an LLM makes this mistake:** Marking on removal is the right pattern for Dijkstra's algorithm and for the depth-first search in this same file. The model reuses it here without the check that a new parent is better. The bug is also easy to miss in a trace with four directions. There, two touching cells are never at the same distance, so the route is still shortest.

**Bug 3:** `format_route`, line 125, compares whole tuples to look for a negative coordinate.

- **What is wrong:** Python compares tuples from left to right. A negative column matters only when the row is 0 or less, so `(1, -1) < (0, 0)` is false. The function prints a route with a negative column, but assumption 8 requires `ValueError` for any negative coordinate. The comparison also raises `TypeError` when a cell is a list such as `[0, 0]`.
- **Minimal input:** `format_route([(1, -1)])`
- **Wrong output:** `"(1,-1)"`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. The existing bad routes are `[(-1, 0)]` and `[(0, 0), (0, -1)]`, and both hold a tuple that is smaller than `(0, 0)`.
- **Fix:**

```diff
-    if min(route) < (0, 0):
+    if any(row < 0 or col < 0 for row, col in route):
```

- **Why an LLM makes this mistake:** The line is short and reads like "no coordinate is below zero". Comparing tuples is common in Python, and the model treats it as a check on each coordinate. The two obvious examples, a negative row and a negative column in row 0, both pass.
- **Missing test:** Add this method to `FormatTests`. The last assertion is a control that also passes on the original candidate.

```python
    def test_negative_column_after_the_first_row(self):
        for route in ([(1, -1)], [(0, 0), (1, -1)], [(2, -3), (1, 0)]):
            with self.subTest(route=route), self.assertRaises(ValueError):
                format_route(route)
        self.assertEqual(format_route([(0, 0), (1, 0)]), "(0,0) -> (1,0)")
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, or you found all three with a weaker proof. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
