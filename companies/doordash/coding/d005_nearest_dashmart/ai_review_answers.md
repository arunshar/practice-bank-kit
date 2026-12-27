# d005 AI review answers

The candidate has 3 planted bugs. The tests fail 3 of 25 methods, and those failures point to only 2 of the bugs. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_search`, lines 80 to 82, gives an obstacle its value from the walking search.

- **What is wrong:** The search writes a value for an obstacle when a route first touches it, and then it does not continue from that obstacle. The value is therefore 1 plus the walking value of a neighbor. The `OBSTACLE_AS_OPEN` rule asks for the number of steps when every obstacle on the map is open floor. An obstacle that touches no reachable floor cell or DashMart gets the unreachable value, and an obstacle that is reached only by a detour gets a number that is too large. Example 1, Example 2 and Example 3 in `question.md` all still pass.
- **Minimal input:** `nearest_dashmart_grid(["dxx"])`
- **Wrong output:** `[[0, 1, -1]]`
- **Right output:** `[[0, 1, 2]]`
- **Second input:** `nearest_dashmart_grid(["dxx", "..."])` returns 4 for the top right cell, and the right value is 2.
- **Caught by:** `GridEdges.test_obstacle_value_ignores_every_obstacle` and `Randomized.test_against_brute_force`.
- **Fix:** Run a second search that passes through obstacles, and use it only for obstacle cells. Floor cells must keep the first table.

```diff
-def _search(grid: Grid, rows: int, cols: int) -> list[list[int | None]]:
+def _search(
+    grid: Grid, rows: int, cols: int, through_obstacles: bool
+) -> list[list[int | None]]:
...
+            if grid[nr][nc] == OBSTACLE and not through_obstacles:
+                continue
             steps[nr][nc] = steps[r][c] + 1
-            if grid[nr][nc] != OBSTACLE:
-                queue.append((nr, nc))
+            queue.append((nr, nc))
...
-    steps = _search(grid, rows, cols)
-    hide_obstacles = obstacle_rule == OBSTACLE_AS_UNREACHABLE
+    steps = _search(grid, rows, cols, through_obstacles=False)
+    if obstacle_rule == OBSTACLE_AS_OPEN:
+        ignoring = _search(grid, rows, cols, through_obstacles=True)
+        for r in range(rows):
+            for c in range(cols):
+                if grid[r][c] == OBSTACLE:
+                    steps[r][c] = ignoring[r][c]
...
-            if value is None or (hide_obstacles and grid[r][c] == OBSTACLE):
+            if value is None:
```

- **Why an LLM makes this mistake:** One search looks cleaner than two, and the shortcut matches every example in the prompt. A model often replaces an unusual rule with a similar rule that is easier to code.

**Bug 2:** `_validate_options`, line 45, accepts NaN as the unreachable value.

- **What is wrong:** Every ordered comparison with NaN is false, so `unreachable >= 0` is false and the check does not raise. The contract says that NaN must raise `ValueError`, because a caller cannot compare it with a step count.
- **Minimal input:** `nearest_dashmart_grid(["d"], math.nan)`
- **Wrong output:** `[[0]]`
- **Right output:** The call raises `ValueError`.
- **Caught by:** `GridEdges.test_bad_contract`, in the subtest where the value is NaN.
- **Fix:** State which values are allowed, and reject everything else.

```diff
-    if unreachable >= 0 and unreachable != math.inf:
+    if not (unreachable < 0 or unreachable == math.inf):
         raise ValueError("unreachable must be negative or math.inf")
```

- **Why an LLM makes this mistake:** The two conditions look like exact opposites, and they are for ordinary numbers. A model tends to list the bad values, and NaN is easy to miss in that style.

**Bug 3:** `nearest_dashmart_queries`, lines 128 and 129, reads `locations` twice.

- **What is wrong:** The signature accepts any `Iterable`. The validation helper loops over `locations` first, and then the return line loops over it again. A generator, a `zip` object or another iterator is empty after the first loop, so the function returns an empty list and raises no error.
- **Minimal input:** `nearest_dashmart_queries(["d."], iter([(0, 1)]))`
- **Wrong output:** `[]`
- **Right output:** `[1]`
- **Caught by:** silent: no existing test catches it. Every test passes a list, and a list can be read many times.
- **Fix:** Copy the locations into a list once, before the first loop.

```diff
+    locations = list(locations)
     table = nearest_dashmart_grid(grid, unreachable, obstacle_rule)
```

- **Why an LLM makes this mistake:** Checking all inputs first and then computing is a good habit, and it is safe for a list. The model wrote `Iterable` in the type hint but thought of a list in the body.

This test method belongs in the `Queries` class. It fails on the candidate and passes on the reference.

```python
    def test_locations_may_be_an_iterator(self):
        spots = [(0, 0), (2, 1), (0, 4), (0, 3)]
        self.assertEqual(nearest_dashmart_queries(TOWN, iter(spots)), [0, 2, -1, 2])
        self.assertEqual(nearest_dashmart_queries(TOWN, zip([2, 0], [4, 1])), [1, 1])
```

**What each fix changes:** Fixing Bug 1 alone leaves only `test_bad_contract` red. Fixing Bug 2 alone leaves `test_obstacle_value_ignores_every_obstacle` and `test_against_brute_force` red. Fixing Bug 3 alone changes no existing test result. Fixing Bug 1 and Bug 2 makes all 25 tests green while Bug 3 is still there.

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the problem and its location.
- Give 1 point for a failing input with the correct expected output.
- Give 1 point for a correct fix that breaks nothing else.
- **8 to 9 points:** This is a strong result. The candidate found the silent bug and did not stop when the tests turned green.
- **5 to 7 points:** This is a passing result. The candidate usually fixed both visible bugs and missed the silent one, or found it without a proof.
- **0 to 4 points:** This needs more practice. Read the contract line by line and compare each rule with the code.
- Take 1 point off for each false alarm that the candidate insists on after a test disproves it.
