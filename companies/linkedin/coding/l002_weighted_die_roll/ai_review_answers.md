# l002 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `Sampler.__init__`, line 97, forces the last boundary to 1.0 and does not rescale the others.

- **What is wrong:** The code stores raw prefix sums and overwrites only the last one with 1.0. The true sum may be slightly below 1, because of float rounding or because the input uses the `1e-9` tolerance. The last entry then receives the whole missing piece, even when its probability is 0. The statement says that an accepted list is rescaled and that a category with probability 0 is never returned. `WeightedDie`, `faces_for_draws` and `draw_counts` use `Sampler`, so they have the same bug.
- **Minimal input:** `Sampler([0.5, 0.5 - 8e-10, 0.0]).pick(1 - 1e-10)` returns 2, and the right output is 1. The input `Sampler([0.1] * 10 + [0.0]).pick(math.nextafter(1.0, 0.0))` returns 10, and the right output is 9.
- **Caught by:** `test_last_draw_stays_in_range_when_the_float_sum_is_below_one` and `test_accepted_sum_is_rescaled`.
- **Fix:** Divide every prefix sum by the last one.

```diff
-        self._cdf = list(accumulate(_checked_probabilities(probs)))
-        self._cdf[-1] = 1.0
+        running = list(accumulate(_checked_probabilities(probs)))
+        self._cdf = [r / running[-1] for r in running]
```

- **Why an LLM makes this mistake:** Setting the last boundary to 1.0 is a common trick that prevents an index past the end of the list. It works when the last entry is positive and the error is tiny. The model repeats the trick and does not check it against a zero at the end.

**Bug 2:** `AdjustableSampler.pick`, line 355, uses `<=` where the interval rule needs `<`.

- **What is wrong:** Each interval includes its left end and excludes its right end. A target equal to the sum of the left subtree belongs to the right subtree, but the code goes left. A draw on a boundary therefore returns the wrong index. When the left subtree has weight 0 and `u` is 0, the code returns a category that has weight 0.
- **Minimal input:** `AdjustableSampler([1, 1]).pick(0.5)` returns 0, and the right output is 1. The input `AdjustableSampler([0, 5]).pick(0.0)` returns 0, and the right output is 1.
- **Caught by:** `test_negative_zero_draw_skips_a_leading_zero_entry`, `test_random_against_scan`, `test_adjustable_against_scan`, `test_adjustable_keeps_small_weights_after_a_huge_one` and `test_adjustable_errors_leave_the_state`.
- **Fix:** Use the strict comparison. Keep the check on the right subtree, because it stops rounding from leading into a zero subtree.

```diff
-            if remaining <= self._sums[left] or self._sums[right] == 0:
+            if remaining < self._sums[left] or self._sums[right] == 0:
```

- **Why an LLM makes this mistake:** Many published sum trees number their targets from 1 and correctly use `<=`. The model copies that comparison into code whose targets start at 0. The other classes get the rule right through `bisect_right`, so the mismatch is easy to miss.

**Bug 3:** `IntegerWeightSampler.sample`, line 198, draws the ticket through a float.

- **What is wrong:** The statement allows no rounding in the exact integer version. The expression `int(random() * total)` rounds, because `random()` returns only multiples of $2^{-53}$. When the total is above $2^{53}$, some tickets can never come up. For the weights `[2**53 + 1, 1, 2**53 - 2]` the total is $2^{54}$, so every ticket from this expression is even. Index 1 owns only the odd ticket $2^{53} + 1$, so `sample()` never returns it. When the total is too large for a float, `sample()` crashes. The method `pick(ticket)` is still exact.
- **Minimal input:** `IntegerWeightSampler([10**400]).sample()` raises `OverflowError`, and the right output is 0.
- **Caught by:** silent: no existing test catches it. The exact test calls only `pick`, and the rate test uses the small weights `[1, 0, 3]`.
- **Fix:** Let the random source draw an integer directly.

```diff
-        return self.pick(int(self._rng.random() * self._total))
+        return self.pick(self._rng.randrange(self._total))
```

- **Why an LLM makes this mistake:** The expression `int(random() * n)` is a very common idiom in many languages, and it looks right for small totals. The model makes the prefix sums exact and forgets that the draw must be exact too.

This test method catches the silent bug. Add it to `TestInputVariants`:

```python
    def test_integer_sample_works_beyond_float_range(self):
        big = 10**400
        s = IntegerWeightSampler([big, 0, big], random.Random(17))
        counts = [0, 0, 0]
        for _ in range(2000):
            counts[s.sample()] += 1
        self.assertEqual(counts[1], 0)
        self.assertGreater(counts[0], 800)
        self.assertGreater(counts[2], 800)
```

**Missing tests:** The suite never calls `IntegerWeightSampler.sample()` with a total above $2^{53}$. A good reviewer asks for the test above and explains why a rate test with small weights cannot show the problem.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.
- A score of 8 or 9 is strong. It requires the silent bug.
- A score of 5 to 7 is a pass. It usually means that both bugs with failing tests were found, proved and fixed.
- A score of 4 or less means that you should repeat the card after you review the interval rule and float rounding.
- Take away 1 point for each reported problem that is not a real bug, because false alarms cost time in a real review.
