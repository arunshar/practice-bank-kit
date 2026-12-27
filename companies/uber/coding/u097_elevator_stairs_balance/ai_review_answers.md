# u097 AI review answers

**Bug 1:** The problem is in `_is_valid`, line 22 (`return m == n or energy > 0 or c == 0`).

- **What is wrong:** The clause `or c == 0` accepts a split that climbs stair floors with zero energy. The statement forbids this even when `c = 0`. The clause only matters when `e2 = 0`.
- **Minimal input:** `min_time_gap(1, 0, 5, 0, 0)` returns `0`. The right output is `5`, because only `m = 1` is valid. Also `stair_time(1, 0, 0, 0, 0)` returns `0`, and it should return `None`.
- **Caught by:** `test_zero_energy_rules`, `test_split_tie_takes_smallest_m`, `test_random_stair_time`, `test_random_against_brute_force`, `test_split_random` and `test_round_down_random`.
- **Fix:**

```diff
-    return m == n or energy > 0 or c == 0
+    return m == n or energy > 0
```

- **Why an LLM does this:** It reasons that a floor with `c = 0` costs nothing, so no division is needed. It patches the division by zero and forgets that the rule is about energy.

**Bug 2:** The problem is in `_search`, line 80 (`if after <= before:`).

- **What is wrong:** When the two neighbors tie, the code returns the larger `m`. The first follow-up asks for the smallest `m`. The gap itself stays correct, so only `best_split` shows the error.
- **Minimal input:** `best_split(2, 4, 1, 4, 12)` returns `(2, 2)`. The right output is `(1, 2)`.
- **Caught by:** `test_split_tie_across_the_two_sides` and `test_split_random`.
- **Fix:**

```diff
-    if after <= before:
+    if after < before:
         return cross, after
```

- **Why an LLM does this:** It writes the comparison to favor the crossing point it just found. Most tests check only the gap, so `<=` and `<` look the same.

**Bug 3:** The problem is in `_climb_grouped`, line 58 (`... if e2 else 1`).

- **What is wrong:** When `e2 = 0`, the energy never changes, so every remaining floor has the same cost. The code still adds one floor per loop step. One probe then takes `O(n)` time, which breaks the large-input follow-up. The answers are correct on small inputs.
- **Minimal input:** `best_split(10**12, 3, 5, 0, 100)` does not finish in any practical time. The right output is `(166666666667, 2)`, and it should return at once. At `m = 166666666667` the energy is above `c`, so each stair floor costs 1. The elevator time is `833333333335` and the stair time is `833333333333`.
- **Caught by:** silent: no existing test catches it. The very tall building test only uses `e2 > 0`.
- **Fix:**

```diff
-        count = (energy - lowest) // e2 + 1 if e2 else 1
+        count = (energy - lowest) // e2 + 1 if e2 else remaining
```

- **Why an LLM does this:** It adds `if e2 else 1` only to avoid dividing by zero. A step of 1 looks like a safe default, and it gives correct values.
- **Test that catches it:** The alarm stops the slow version after two seconds. It needs macOS or Linux.

```python
    def test_very_tall_building_without_energy_loss(self):
        import signal

        def stop(signum, frame):
            raise TimeoutError("one probe is linear in n")

        previous = signal.signal(signal.SIGALRM, stop)
        signal.alarm(2)
        try:
            self.assertEqual(best_split(10 ** 12, 3, 5, 0, 100),
                             (166666666667, 2))
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
```

**Scoring:**

- **Per bug:** Give 1 point for finding it, 1 point for a failing input with the right expected output, and 1 point for a correct fix. The maximum is 9 points.
- **Strong:** You found all 3 bugs, including the silent one, and you wrote a test for it within 30 minutes.
- **Passing:** You found Bug 1 and Bug 2 with proofs and fixes.
- **Weak:** You found one bug or none, or you claimed a bug without a failing input.
