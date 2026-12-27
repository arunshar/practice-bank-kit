# q006 AI review answers

`ai_candidate.py` has three planted bugs. The tests fail on two of them, and the third is silent. As shipped, 4 of the 26 existing tests fail. With all three fixes, every existing test passes.

**Bug 1:** `assignments_and_best`, line 83, treats a best score of 0 as "no valid assignment".

- **What is wrong:** The final check reads `best[full] == 0`. A best score of 0 is legal, because hats may be worth 0. Only the count says whether an assignment exists.
- **Minimal input:** `assignments_and_best([[1]], [0])` returns `(0, 0)`. The right output is `(1, 0)`. This is Example 4 in `question.md`.
- **Caught by:** `test_own_examples` in `ScoreForm`, `test_worthless_hats_still_count`, and `test_against_brute_force`.
- **Fix:**

```diff
-    if best[full] == 0:
+    if ways[full] == 0:
         return 0, 0
```

- **Why an LLM makes this mistake:** The required output for the impossible case is `0 0`, so testing the score for 0 looks natural. Most sample inputs have positive values, and the shortcut works on all of them.

**Bug 2:** `one_best_assignment`, line 225, breaks ties by the order of the input list.

- **What is wrong:** The loop `for hat in hats` tries hats in the order that the person listed them, and it keeps the first one that reaches the target. The docstring and assumption 8 promise the lexicographically smallest list, so the hats must be tried in ascending order.
- **Minimal input:** `one_best_assignment([[2, 1]], [4, 4])` returns `[2]`. The right output is `[1]`.
- **Caught by:** `test_equal_totals_give_the_smallest_list` and `test_against_brute_force`.
- **Fix:**

```diff
     for person, hats in enumerate(preferences):
-        for hat in hats:
+        for hat in sorted(hats):
```

- **Why an LLM makes this mistake:** Handwritten examples usually list hats in ascending order, so the greedy loop looks correct. The model repeats the tie rule in the docstring but does not check that the loop order provides it.

**Bug 3:** `assignments_and_best`, lines 59 and 60, returns before it checks the input.

- **What is wrong:** The shortcut `if n > len(points): return 0, 0` runs before `_validate_hats` and `_validate_points`. When there are more people than hats, a bad hat number or a negative value is accepted without an error. Assumption 7 and the function's own docstring require `ValueError`. The answer `(0, 0)` hides a broken input behind a normal result. `best_total` raises the error on the same input, so the two functions also disagree.
- **Minimal input:** `assignments_and_best([[1], [7]], [5])` returns `(0, 0)`. The right behavior is `ValueError`, because hat 7 does not exist.
- **Caught by:** silent: no existing test catches it. The bad-input tests use one person and two hats, so they never reach the shortcut.
- **Fix:** Validate first, and then use the shortcut.

```diff
+    accepted = _validate_hats(preferences, len(points))
+    _validate_points(points)
     n = len(preferences)
     if n == 0:
-        _validate_points(points)
         return 1, 0
     if n > len(points):
         return 0, 0  # not enough hats for everyone
-
-    accepted = _validate_hats(preferences, len(points))
-    _validate_points(points)
```

- **Why an LLM makes this mistake:** Models like to put cheap early returns at the top of a function. The shortcut is correct for valid input, so the changed error behavior is easy to miss.
- **Missing test:** Add this method to the `BadInput` class.

```python
    def test_bad_input_is_rejected_when_people_outnumber_hats(self):
        for preferences, points in (
            ([[1], [7]], [5]),
            ([[0], [1]], [5]),
            ([[1], [1]], [-5]),
        ):
            with self.subTest(preferences=preferences, points=points):
                with self.assertRaises(ValueError):
                    assignments_and_best(preferences, points)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. You found the silent bug and proved it. |
| 5 to 7 | Good. You handled the failing tests, and you should now compare the code with each assumption. |
| 3 to 4 | Partial. Practice turning a failing test into a minimal input. |
| 0 to 2 | Repeat the card after you reread `solution.md`. |

Subtract 1 point for each correct piece of code that you report as a bug without a failing input. Two parts often draw false alarms. The masks go from high to low on purpose, so that one hat is never used twice. The greedy choice in `_max_total` is also correct, because the value depends only on the hat and earlier hats can move to other people.

**Not a planted bug:** Both table functions build a table of `2^n` entries even when the lists name fewer different hats than people. The reference solution returns early in that case. The results are the same, and the cost is small within the limit of 10 people. Give no points and no penalty to a reader who suggests that early return as a speed improvement.
