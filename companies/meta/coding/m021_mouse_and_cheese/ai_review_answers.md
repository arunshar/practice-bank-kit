# m021 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `best_moves`, line 104, applies the tie rule in the wrong direction.

- **What is wrong:** The statement compares tied paths at the first step where they differ, and the path that goes down there wins. This code walks back from the cheese, so it meets the last step first. It takes "D" on a tie, which puts the down moves at the end of the string. The path still has the best total, but it is the wrong one of the tied paths.
- **Minimal input:** `best_moves([[0, 1], [1, 0]])`
- **Wrong output:** `"RD"`
- **Right output:** `"DR"`
- **Caught by:** `VisibleGrid.test_moves_examples_and_ties` and `VisibleGrid.test_random_against_all_paths`.
- **Fix:** Take "R" on a tie during the backward walk. The other correct fix is to compute totals from each cell to the goal and walk forward, as `solution.py` does.

```diff
-        if above >= left:
+        if above > left:
```

- **Why the fix is enough:** On a tie, the backward walk now follows the lowest of the tied paths. When two best paths cross, their parts can be swapped at the crossing without losing reward. So a single best path lies on or below all the others, and it is the one that goes down at the first difference.
- **Why an LLM makes this mistake:** The rule says "prefer down", and the model copies those words into the comparison. It does not notice that the walk runs backward, which reverses the effect of the choice.

**Bug 2:** `max_reward_hidden`, line 148, uses a known neighbor without asking whether the mouse can step there.

- **What is wrong:** The code calls `can_move` only for a cell that it has not seen. The statement says that a wall may stand between two neighboring open cells. The mouse can reach the neighbor by one side while the other side is closed. The code then counts a path that goes through that wall.
- **Minimal input:** The hidden grid is `[[0, 0], [9, 1]]`, with a wall between (1, 0) and (1, 1). With the fake mouse from the tests, the call is `max_reward_hidden(FakeMouse([[0, 0], [9, 1]], [((1, 0), (1, 1))]), 2, 2)`.
- **Wrong output:** 10
- **Right output:** 1
- **Caught by:** `HiddenGrid.test_thin_wall_between_open_cells` and `HiddenGrid.test_random_against_brute_force`.
- **Fix:**

```diff
         if nxt in best:
-            onward[cell] = max(onward[cell], best[nxt])
+            if mouse.can_move(direction):
+                onward[cell] = max(onward[cell], best[nxt])
         elif mouse.can_move(direction):
```

- **Why an LLM makes this mistake:** In most grid problems a wall fills a whole cell, so a visited cell is open from every side. Checking the cache first is also the usual memoization idiom, and it looks like a saving of one call. The rule about walls between cells appears only in the assumptions.

**Bug 3:** `_UNREACHABLE`, line 19, is a number that a real total can equal or fall below.

- **What is wrong:** The constant `-10**9` stands for "no path". The statement sets no limit on the size of a reward. A real total of exactly `-10**9` looks like a blocked cell. A lower total loses every `max` against the constant. In both cases the function reports that no path exists. The constant is shared, so `max_reward`, `best_moves`, `max_reward_hidden` and `max_reward_any_direction` all have this problem.
- **Minimal input:** `max_reward([[-10**9]])`
- **Wrong output:** `None`
- **Right output:** -1000000000
- **Second input:** `max_reward([[-2 * 10**9, 5]])` gives `None`, and the right output is -1999999995.
- **Caught by:** silent: no existing test catches it. The rewards in the tests are small, so no total comes near the constant.
- **Fix:** Use a value that is below every integer. The code never adds a reward to it, so real totals stay integers.

```diff
-_UNREACHABLE = -10**9
+_UNREACHABLE = float("-inf")
```

The type hints that say `int` for these totals should then say `float`. Using `None` for "no path", as `solution.py` does, is also correct.

- **Missing test:** Add this method to `HiddenGrid` in `test_solution.py`. It fails on the original candidate and passes after the fix.

```python
    def test_very_negative_totals_are_not_no_path(self):
        low = -10**9
        self.assertEqual(max_reward([[low]]), low)
        self.assertEqual(max_reward([[2 * low, 5]]), 2 * low + 5)
        self.assertEqual(best_moves([[2 * low, 5]]), "R")
        self.assertEqual(max_reward_any_direction([[2 * low, 5]]), 2 * low + 5)
        self.assertEqual(max_reward_hidden(FakeMouse([[0, 2 * low]]), 1, 2), 2 * low)
```

- **Why an LLM makes this mistake:** Much contest code uses a constant such as `-10**9`, because the statement there limits the values. The model copies the constant and does not check that this statement has no such limit.

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, and you may have seen the third. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
