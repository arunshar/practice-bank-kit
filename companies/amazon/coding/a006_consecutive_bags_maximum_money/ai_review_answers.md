# a006 AI review answers

Finish the review before you read this file. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The overlap check accepts two segments that share one end position.

- **Where:** `_parse_disjoint`, line 39.
- **What is wrong:** Both ends of a segment are included, so `[1, 4]` and `[4, 6]` share position 4. The check uses `<`, which is right only for half-open intervals. The base functions then return a number for input that they must reject.
- **Failing input:** `max_window_total(2, [[1, 4, 2], [4, 6, 3]])`
- **Wrong output:** `8`
- **Right output:** `ValueError`
- **Caught by:** `test_shared_position_is_rejected_by_the_base_functions`
- **Fix:**

```diff
-        if next_start < previous_end:
+        if next_start <= previous_end:
```

- **Why an LLM makes this mistake:** Much interval code uses half-open ranges, where equal endpoints only touch. The model repeats that common comparison and does not check it against the closed intervals in this prompt.

**Bug 2:** The modulus is applied before the comparison, so the code returns the largest remainder.

- **Where:** `calculate_maximum_consecutive_sum`, line 77, passes `MODULUS` into `_best_window`. Lines 54 and 67 then reduce the prefix totals and each window total before `max` compares them.
- **What is wrong:** Remainders do not keep the order of the true totals. The best window can wrap around to a small remainder and lose to a worse window.
- **Failing input:** `calculate_maximum_consecutive_sum(1001, [[1, 1001, 1000000], [5000, 6000, 999000]])`
- **Wrong output:** `999999000`
- **Right output:** `999993`, because the largest true total is 1,001,000,000.
- **Caught by:** `test_example_three_modulus_is_applied_last`, `test_large_best_window_that_finishes_with_a_segment` and `test_total_equal_to_the_modulus`
- **Fix:**

```diff
-    return _best_window(k, _parse_disjoint(k, segments), MODULUS)
+    return _best_window(k, _parse_disjoint(k, segments)) % MODULUS
```

The `modulus` parameter of `_best_window` is then unused, so remove it as a cleanup.

- **Why an LLM makes this mistake:** Many contest solutions reduce at every step, and that is correct when the task only adds and multiplies. The model copies the habit into a task that also takes a maximum.

**Bug 3:** The overlap variant does quadratic work.

- **Where:** `max_window_total_with_overlaps`, line 95.
- **What is wrong:** The code scans every segment again for each piece between two cuts. There can be almost `2n` pieces, so this step takes O(n^2) time. The module docstring claims O(n log n), and `n` can be 200,000. The returned values are correct, so only the running time shows the problem.
- **Failing input:** `max_window_total_with_overlaps(4, [[2 * i + 1, 2 * i + 4, 1] for i in range(200_000)])`
- **Wrong output:** No answer arrives in a reasonable time. In one local run, 5,000 segments took 0.34 seconds and 10,000 took 1.4 seconds. Time grows about four times when `n` doubles, so 200,000 segments would need roughly nine minutes. That last figure is an estimate.
- **Right output:** `8`. The fixed code returned it in about 0.3 seconds for 200,000 segments in the same local run.
- **Caught by:** silent: no existing test catches it. The full-size test calls only `max_window_total`.
- **Fix:** Record how the amount changes at each cut, and keep a running amount during the sweep.

```diff
-    cuts = sorted({start for start, _, _ in ordered} | {end + 1 for _, end, _ in ordered})
+    change: dict[int, int] = {}
+    for start, end, money in ordered:
+        change[start] = change.get(start, 0) + money
+        change[end + 1] = change.get(end + 1, 0) - money
+    cuts = sorted(change)
+    amount = 0
     pieces: list[Piece] = []
     for left, right in zip(cuts, cuts[1:]):
-        amount = sum(money for start, end, money in ordered if start <= left <= end)
+        amount += change[left]
```

- **Why an LLM makes this mistake:** A one-line `sum` with a filter reads clearly and passes every small test. The loop inside it is easy to overlook, and the model states the complexity of the main routine without counting this step.

Add this method to `OverlapTests`, and add `import time` at the top of the test file:

```python
    def test_overlaps_scale_to_many_segments(self):
        # Each segment covers 4 bags and shares 2 of them with the next segment.
        segments = [[2 * i + 1, 2 * i + 4, 1] for i in range(20_000)]
        began = time.perf_counter()
        self.assertEqual(max_window_total_with_overlaps(4, segments), 8)
        self.assertLess(time.perf_counter() - began, 1.0)
```

The original candidate takes several seconds on this input, and the fixed code takes a few hundredths of a second. The limit of one second leaves room for a slow machine.

**Scoring:** There are 3 bugs. Give up to 3 points for each one, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a proof, which is a failing input with the expected output. For Bug 3, accept a timing at two sizes or a clear count of the steps.
- Give 1 point for a correct fix that keeps the other tests green.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass, and the missed bug shows what to practice. A score of 4 or less means that you should repeat the card after a few days. Take away 1 point for each correct line that you report as a bug and change without proof. The existing tests point to Bugs 1 and 2, so finding Bug 3 is the best sign of careful reading.
