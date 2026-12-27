# p014 AI review answers

This is the answer key. Do not read it before you finish the card. Line numbers refer to the original `ai_candidate.py`. The original candidate passes 20 of the 23 tests.

## Bugs

**Bug 1:** `infection_days`, lines 71 to 73, has no case for `k = 0`.

- **What is wrong:** With `k = 0`, every healthy plant must fall sick on day 1. The search looks at a plant only after one of its neighbors becomes infected, so a plant far from the infection falls sick too late, and a field with no infection never changes. `days_until_stable` reads its answer from this table, so it is wrong too. The sparse function handles `k = 0` correctly, so the two versions disagree.
- **Minimal input:** `days_until_stable([[0]], 0)` returns `0`. The right answer is `1`. A second input shows the late infection: `infection_days([[1,0,0]], 0)` returns `[[0,1,2]]`, and the right table is `[[0,1,1]]`.
- **Caught by:** `DaysUntilStableTests.test_zero_threshold` and `RandomizedTests.test_against_daily_rescan`. Example 6 and `InfectionDaysTests.test_zero_threshold` still pass, because every healthy plant in those grids touches the infected one.
- **Fix:**

```diff
     _validate_threshold(k)
+    if k == 0:
+        return [[0 if cell == INFECTED else 1 for cell in row] for row in grid]
 
     day_of = [[0 if cell == INFECTED else NEVER for cell in row] for row in grid]
```

- **Why an LLM makes this mistake:** The test `>= k` looks as if it covers 0, and the published example for `k = 0` gives the right answer. The model checks the comparison and does not ask whether the loop ever reaches the plant.

**Bug 2:** `days_until_stable_from_cells`, lines 121 and 122, puts a repeated cell in the frontier twice.

- **What is wrong:** The set `infected` removes duplicates, but the list `frontier` does not. A pair that appears twice announces itself twice, so one infected plant adds 2 to the counter of each neighbor. The statement says that a repeated pair counts once.
- **Minimal input:** `days_until_stable_from_cells(1, 2, [(0, 0), (0, 0)], 2)` returns `1`. The right answer is `0`, because the healthy plant has only one infected neighbor.
- **Caught by:** `FromCellsTests.test_repeated_cell_counts_once`. The randomized test does not catch it, because its cell lists hold no repeats.
- **Fix:**

```diff
-        infected.add((row, col))
-        frontier.append((row, col))
+        if (row, col) not in infected:
+            infected.add((row, col))
+            frontier.append((row, col))
```

- **Why an LLM makes this mistake:** The model fills both containers in one pass because it looks tidy. The set gives the feeling that duplicates are handled, and the model does not check the list beside it.

**Bug 3:** `infection_days`, line 88, searches a list for every announcement, which makes a wide frontier quadratic.

- **What is wrong:** The test `(r, c) not in newly_infected` scans a list. If `w` plants fall sick on one day, that day costs $O(w^2)$ and not $O(w)$. The module docstring promises $O(m \cdot n)$ time, and the code breaks that promise. The returned values are correct, so only the running time shows the bug.
- **Minimal input:** Use two rows, `infection_days([[1] * n, [0] * n], 1)`. The table is right, but the time grows about 4 times when `n` doubles. One run took 0.29 seconds for `n = 4000` and 1.11 seconds for `n = 8000`. Linear code should take about 2 times as long, and the fixed code took about 0.013 seconds for `n = 10000`.
- **Caught by:** silent: no existing test catches it. `DaysUntilStableTests.test_long_row` runs for 3000 days, but only one plant falls sick on each day, so the list stays short.
- **Fix:** A counter goes up by 1 each time, so it equals `k` exactly once. The equality test adds each plant once and needs no search.

```diff
-                if infected_near[r][c] >= k and (r, c) not in newly_infected:
+                if infected_near[r][c] == k:
                     newly_infected.append((r, c))
```

- **Order of the fixes:** The equality test never fires for `k = 0`, because every counter is at least 1 when the code checks it. If you fix this bug and leave bug 1, more tests fail than before: `test_examples` and `InfectionDaysTests.test_zero_threshold` turn red too. A set beside the list is another correct fix, and it does not have this effect.
- **Why an LLM makes this mistake:** The phrase `not in` reads the same for a list and for a set. The model adds it as a safe guard against duplicates, and small tests never show the cost.
- **Missing test:** Add this method to `InfectionDaysTests`, and add `import time` at the top of the file. The limit is generous: the fixed code needs a few hundredths of a second, and the original needs several seconds.

```python
    def test_wide_frontier_stays_linear(self):
        cols = 20_000
        grid = [[1] * cols, [0] * cols]
        start = time.perf_counter()
        table = infection_days(grid, 1)
        elapsed = time.perf_counter() - start
        self.assertEqual(table, [[0] * cols, [1] * cols])
        self.assertLess(elapsed, 2.0)
```

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong and the right result. For bug 3, the result is the growth of the running time.
- Give 1 point for a correct fix that breaks nothing else.

**Bands:**

- **8 or 9 points:** This is a strong result. The candidate found the silent bug and proved it.
- **5 to 7 points:** This is a passing result. The candidate fixed both bugs that the tests expose, and the review of the silent one was missing or incomplete.
- **4 points or fewer:** Practice again. Ask of each loop which inputs it never visits, and ask of each `not in` what container it searches.

**Deductions:** Take away 1 point for each false bug report that the candidate cannot prove with an input or a timing. Take away 1 point if the candidate rewrites a whole function when a small change is enough.
