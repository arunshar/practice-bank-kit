# h009 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `fewest_experiences_plan`, line 75, returns a plan that is exact but not always the smallest.

- **What is wrong:** The walk back takes the longest experience whenever the time left after it can still be filled. It checks that the rest is reachable, but it never checks that the step keeps the plan smallest. The table already holds the right count, and the walk ignores it.
- **Minimal input:** `fewest_experiences_plan([4.0, 3.0, 1.0], 6.0)` returns `[4.0, 1.0, 1.0]`. The right output is `[3.0, 3.0]`.
- **Caught by:** `PlanTests.test_examples` catches it. `RandomTests.test_against_brute_force` also fails because of it, but Bug 2 makes that test fail too.
- **Fix:** Take a duration only when it lowers the best count by exactly one.

```diff
-        while duration <= remaining and best[remaining - duration] < _UNREACHABLE:
+        while duration <= remaining and best[remaining - duration] == best[remaining] - 1:
```

- **Why an LLM makes this mistake:** Longest first matches the required output order, and it gives the right answer on the example with 3.0 and 2.0. The plan always adds up to the layover, so it looks right unless someone compares its length with the count.

**Bug 2:** `fewest_experiences_long_total`, line 111, swaps the two durations in the bound, so it books too many copies of the longest experience.

- **What is wrong:** Let the longest duration be M and the second longest be S, in tenths. A smallest plan holds at most M - 1 bookings other than M, so those bookings last at most (M - 1) * S. The code uses M * (S - 1), which is smaller than the right bound whenever S is less than M. The code can then force one copy too many and leave a rest that cannot be filled.
- **Minimal input:** `fewest_experiences_long_total([0.3, 0.2], 0.4)` returns 0. The right output is 2, from two bookings of 0.2. The code uses a bound of 3 tenths where the right one is 4, so it forces one 0.3 and cannot fill the 0.1 that is left.
- **Caught by:** `LongTotalTests.test_many_short_experiences_are_needed_beside_the_longest` and `LongTotalTests.test_matches_the_base_function_around_its_threshold` catch it. `RandomTests.test_against_brute_force` also fails because of it.
- **Fix:** Put the minus one on the longest duration.

```diff
-    others_limit = longest * (second - 1)
+    others_limit = (longest - 1) * second
```

- **Why an LLM makes this mistake:** It remembers the shape of the pigeonhole argument but not which number plays which role. Both formulas look alike, and the docstring describes the argument without stating the bound. Most huge totals still give the right answer.

**Bug 3:** `_UNREACHABLE`, line 14, is a fixed number that a real count can reach.

- **What is wrong:** The marker for "no exact fill" is 100,000. A plan with 100,000 or more bookings is valid, but the table can never store its count, so the code reports it as impossible. The constant is shared, so the base function, the plan and the fullest booking are all wrong. The long-total function shares the problem when its own table gets that large.
- **Minimal input:** `fewest_experiences([0.1], 10000.0)` returns 0, and the right output is 100000. For the same input, `fewest_experiences_plan` returns an empty list, and the right output has 100,000 entries. `fullest_booking` returns `(9999.9, 99999)`, and the right output is `(10000.0, 100000)`. At 9999.9 hours the base function is still right. `fewest_experiences_long_total` is right for this input because its table stays small, but it also returns 0 instead of 100000 for `([0.1, 10000.1], 10000.0)`.
- **Caught by:** silent: no existing test catches it. The largest count that the tests ask the table to hold is 10,000, from the plan test with 1000 hours.
- **Fix:** Use a marker that no count can reach.

```diff
-_UNREACHABLE = 10 ** 5
+_UNREACHABLE = math.inf
```

The table then holds `float` markers beside `int` counts, so its type hint should become `List[float]`. A marker of `target + 1` for each call also works and keeps every entry an integer, because each booking lasts at least one tenth.

- **Why an LLM makes this mistake:** Coin change code often uses a large constant as infinity, and the constant is copied without a check against the input limits. The question calls about 1000 hours an easy size, so the number looks safe. The question sets no upper limit on the layover.

This test method catches Bug 3. Add it to `CountTests` in `test_solution.py`.

```python
def test_more_bookings_than_a_fixed_marker(self):
    self.assertEqual(fewest_experiences([0.1], 10_000.0), 100_000)
    self.assertEqual(len(fewest_experiences_plan([0.1], 10_000.0)), 100_000)
    self.assertEqual(fullest_booking([0.1], 10_000.0), (10_000.0, 100_000))
```

**Order of the failures:** Fixing Bug 1 alone turns `PlanTests.test_examples` green. Fixing Bug 2 alone turns both `LongTotalTests` failures green. The random test turns green only after both fixes, and at that point all existing tests pass while Bug 3 is still there.

**Scoring:** Give one point for finding each bug, one for a failing input with the right expected output, and one for a correct fix. The total is 9 points.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one, and missed at most one proof or fix.
- **5 to 7 points:** This is a passing result. You most likely fixed what the tests showed and stopped when they turned green.
- **0 to 4 points:** Practice this card again. Start by writing down what each function promises, and check each line against that promise.

Take away one point for each correct line that you report as a bug or break with a fix. For example, the rounding in `_to_tenths` and the early `break` in the table loop are both correct.
