# j005 AI review card, answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `exact_distance_km`, line 55. The Haversine term `a` is never capped at 1.

- **What is wrong:** For some pairs of opposite points, float rounding makes `a` slightly larger than 1. Then `math.sqrt(1 - a)` raises `ValueError`. `distance` and `execute` treat every `ValueError` as bad input, so the crash appears as a normal `ERROR` line for valid coordinates.
- **Minimal input:** `DISTANCE 78.6 -104 -78.6 76`
- **Wrong output:** `ERROR`
- **Right output:** `20015`
- **Caught by:** `Part2.test_opposite_points_do_not_crash`. It reports an error, because it calls `haversine_km` directly. No other test catches this bug.
- **Fix:**

```diff
+    a = min(1.0, a)
     return 2 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1 - a))
```

- **Why an LLM makes this mistake:** The code copies the textbook formula exactly, and the formula is correct for real numbers. The failure needs a rare pair of points, and the broad `except ValueError` hides its cause.

**Bug 2:** `Router.route`, line 117. The sort ignores the name.

- **What is wrong:** The sort key is only the distance. Python's sort is stable, so data centers at equal distances stay in registration order. The rule says that the name decides a tie. Both the printed list and the chosen data center can be wrong.
- **Minimal input:** `REGISTER b 0 0 1`, then `REGISTER a 0 0 1`, then `ROUTE 0 0`
- **Wrong output:** the last line is `b 0 b,a`
- **Right output:** the last line is `a 0 a,b`
- **Caught by:** `Part1.test_names_are_case_sensitive`, `Part3.test_names_sort_as_text`, `Part3.test_equal_rounded_distance_is_a_tie`, `Part3.test_exact_ranking_variant` and `Randomized.test_against_brute_force`. The second example in the statement does not catch it, because `node-A` is registered before `node-B`.
- **Fix:**

```diff
-        ranked.sort(key=lambda pair: pair[0])
+        ranked.sort(key=lambda pair: (pair[0], pair[1].name))
```

- **Why an LLM makes this mistake:** The pairs hold `Datacenter` objects, which Python cannot compare, so a key on the distance is the quick way to avoid a `TypeError`. The secondary rule is lost in that step, and the given example still passes.

**Bug 3:** `ReleasingRouter.__init__`, line 155. The `exact_ranking` argument is accepted and then dropped.

- **What is wrong:** The constructor calls `super().__init__()` without the argument. A `ReleasingRouter(exact_ranking=True)` therefore ranks by the rounded distance, and it gives no warning.
- **Minimal input:** on `ReleasingRouter(exact_ranking=True)`, run `REGISTER a 0 0.003 1`, then `REGISTER b 0 0 1`, then `ROUTE 0 0`
- **Wrong output:** the last line is `a 0 a,b`
- **Right output:** the last line is `b 0 b,a`, because `a` is about 0.33 km away and `b` is at the client
- **Caught by:** silent: no existing test catches it. The tests use exact ranking only on `Router`, and they build `ReleasingRouter` only with its default. The order of registration matters in this input. If `b` comes first, Bug 2 happens to give the right line and hides this bug.
- **Fix:**

```diff
-        super().__init__()
+        super().__init__(exact_ranking)
```

- **Why an LLM makes this mistake:** It writes each follow-up as a separate feature and copies the signature so that the API looks complete. It does not check that the two variants work together.
- **Missing test:** This method can go into the `Release` class of `test_solution.py`.

```python
    def test_release_router_keeps_exact_ranking(self):
        setup = ["REGISTER a 0 0.003 1", "REGISTER b 0 0 1", "ROUTE 0 0"]
        out = run_commands(setup, ReleasingRouter(exact_ranking=True))
        self.assertEqual(out[-1], "b 0 b,a")
```

**Scoring:**

Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a small, correct fix that breaks nothing else.

| Points | Meaning |
|---|---|
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 6 to 7 | You handled the bugs that the tests show. Next time, check every constructor argument and every pair of variants. |
| 3 to 5 | You fixed part of the problem. Practice turning a failing test into a one-line cause. |
| 0 to 2 | Read the statement again, and check the code against it one rule at a time. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. As a bonus, say aloud that the broad `except ValueError` hid Bug 1, and that a green test run would still have left Bug 3 in the code.
