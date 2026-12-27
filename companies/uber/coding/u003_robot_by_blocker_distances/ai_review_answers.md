# u003 AI review answers

The candidate has 3 planted bugs. The existing tests catch 2 of them, and 1 is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `matching_robots_sparse`, line 159. The blocker lists are never sorted.

- **What is wrong:** `_nearest_stops` runs a binary search, so each list must be in increasing order. The loop appends blockers in the order of the input, and the problem does not promise any order. The search can then return a blocker that is not the nearest one, or miss a side.
- **Minimal input:** `matching_robots_sparse(1, 4, [(0, 2)], [(0, 3), (0, 1)], [1, 1, 1, 1])`
- **Wrong output:** `[]`, because the code computes a right distance of 2.
- **Right output:** `[[0, 2]]`
- **Caught by:** `test_sparse_huge_board` and `test_against_walking`.
- **Fix:**

```diff
-    for r, c in blockers:
+    for r, c in sorted((r, c) for r, c in blockers):
         blocker_cols[r].append(c)
         blocker_rows[c].append(r)
```

- **Why an LLM makes this mistake:** Most examples list positions in reading order, so the code works on the inputs that the model imagines. The binary search sits in a helper, and the condition that it needs is not visible at the place where the lists are built.

**Bug 2:** `RobotLocator.find`, line 121. The returned list shares its inner lists with the index.

- **What is wrong:** `list(...)` copies only the outer list. Each `[row, col]` pair is still the object that the index stores. A caller that changes a pair also changes every later answer, which breaks assumption 9 in `question.md`.
- **Minimal input:**

```python
locator = RobotLocator(["O"])
locator.find([1, 1, 1, 1])[0][0] = 99
locator.find([1, 1, 1, 1])
```

- **Wrong output:** `[[99, 0]]` from the last call.
- **Right output:** `[[0, 0]]`
- **Caught by:** `test_locator_keeps_a_snapshot`.
- **Fix:**

```diff
-        return list(self._index.get(_validate_query(distance), []))
+        return [[r, c] for r, c in self._index.get(_validate_query(distance), [])]
```

- **Why an LLM makes this mistake:** `list(x)` is the usual way to make a defensive copy, and it is enough when the items are immutable. The model applies the habit without checking that the items here are lists.

**Bug 3:** `_distances_behind`, line 57. A blocking robot ignores `count_blocker=False`.

- **What is wrong:** An adjacent stop is at distance 1 when the stop is counted and at distance 0 when it is not. The code uses `adjacent` for the edge and for `X`, but it uses the constant 1 after a robot. The two variants work alone and fail together, because Variant 2 says that a robot stops the view exactly as an `X` does.
- **Minimal input:** `matching_robots(["EEEE", "OEOE", "EEEE"], [1, 1, 1, 1], count_blocker=False, robots_block=True)`
- **Wrong output:** `[]`, because the code computes a left distance of 2 for the robot at (1, 2).
- **Right output:** `[[1, 2]]`. One empty cell lies on each side of that robot before the view stops.
- **Caught by:** silent: no existing test catches it. The tests use each flag alone and never use both in one call.
- **Fix:**

```diff
         elif robots_block and cell == ROBOT:
-            current = 1
+            current = adjacent
```

- **Why an LLM makes this mistake:** The model adds one variant at a time and checks each one against its own example. The constant 1 is right for the default rule, so the second branch looks correct when it is read alone.

This test method catches Bug 3. Add it to `VariantTests`:

```python
def test_uncounted_blocker_with_blocking_robots(self):
    board = [list("EEEE"), list("OEOE"), list("EEEE")]
    found = matching_robots(board, [1, 1, 1, 1], count_blocker=False, robots_block=True)
    self.assertEqual(found, [[1, 2]])
    adjacent = matching_robots(["OO"], [0, 0, 0, 0], count_blocker=False, robots_block=True)
    self.assertEqual(sorted(adjacent), [[0, 0], [0, 1]])
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

A score of 8 or 9 is a strong pass. A score of 6 or 7 is a pass. A score of 5 or less means that you should repeat the card after a few days. A candidate who stops when the tests turn green has fixed only Bugs 1 and 2 and can score at most 6. Take away 1 point for each reported problem that is not real and that you could not support with a failing input.
