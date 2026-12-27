# x006 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_nearest_rank`, line 39, computes the position in floating point.

- **What is wrong:** `percentile / 100 * count` can land just above a whole number, and `ceil` then moves up one position. For example, `7 / 100 * 100` is `7.000000000000001`. The P99 position is right for every count below 300,000, so the error shows for other percentiles. All three trackers share this helper.
- **Minimal input:** Record the latencies 1, 2, ..., 100 at timestamp 5 in `LatencyTracker(10)`, then call `get_percentile_latency(10, 7)`.
- **Wrong output:** 8
- **Right output:** 7
- **Caught by:** `PercentilePositionTests.test_no_floating_point_drift`
- **Fix:** Use exact fractions, and read a float as the decimal that it prints as.

```diff
+from fractions import Fraction
...
-    return math.ceil(percentile / 100 * count)
+    return math.ceil(Fraction(str(percentile)) * count / 100)
```

- **Why an LLM makes this mistake:** The line is a direct copy of the formula in the statement. It also passes the usual checks with P99 and counts such as 100 and 101, so nothing prompts a second look.

**Bug 2:** `WriteHeavyLatencyTracker.get_percentile_latency`, lines 172 to 177, gives each stripe its own `now`.

- **What is wrong:** The window must end at the largest timestamp recorded by any thread. When no clock is given, the code cuts each stripe at the largest timestamp of that stripe. If the threads of a stripe stop writing, its old samples stay in memory and in the answers until one of those threads writes again. A clock hides the error while it moves forward, because every stripe then gets the same time. Holding all the locks does not help, because the error is in the cutoff.
- **Minimal input:** Create `WriteHeavyLatencyTracker(10, writers=2)`. Call `set_latency(0, 99.0)` on one thread and `set_latency(50, 1.0)` on another thread, then call `get_p99_latency(10)`.
- **Wrong output:** 99.0, and `sample_count()` returns 2
- **Right output:** 1.0, and `sample_count()` returns 1
- **Caught by:** `WriteHeavyLatencyTrackerTests.test_idle_thread_leaves_no_stale_sample_in_the_window`. The test `WriteHeavyLatencyTrackerTests.test_concurrent_writes_lose_nothing` fails on most runs but not on all, because it depends on how the threads share the stripes.
- **Fix:** Find the global `now` in a first pass over the stripes, and use it for every stripe in a second pass.

```diff
-            clock_now = self._clock() if self._clock else None
+            now = self._clock() if self._clock else None
+            for stripe in self._stripes:
+                now = _later(now, stripe.now)
+            if now is None:
+                return self._empty_value
             values: list[float] = []
             for stripe in self._stripes:
-                stripe.now = _later(stripe.now, clock_now)
-                if stripe.now is None:
-                    continue
-                stripe.log.evict_before(stripe.now - self._retention)
-                values += stripe.log.copy_window(stripe.now - window_size, stripe.now)
+                stripe.now = now
+                stripe.log.evict_before(now - self._retention)
+                values += stripe.log.copy_window(now - window_size, now)
```

- **Why an LLM makes this mistake:** It turns the single-lock class into a striped one by applying the old logic to each stripe. The definition of `now` covers the whole object, and that rule is lost in the copy. A test on one thread uses one stripe, so it cannot show the error.

**Bug 3:** `_select`, line 365, always takes the first value as the quickselect pivot.

- **What is wrong:** The answer is correct, but the time is not $O(n)$ as the docstring claims. The values arrive in time order. When latencies rise steadily, as they do in a growing overload, the first value is always the smallest. Each round then removes one value, so a query costs $O(n^2)$ comparisons.
- **Minimal input:** Record latency `i` at timestamp `i` for `i` from 0 to 1999 in `LatencyTracker(2000)`, then call `get_p99_latency(2000)`.
- **Wrong output:** The call returns 1979.0 after 4,001,580 comparisons. The count grows about four times when the input doubles.
- **Right output:** The call returns 1979.0 after a number of comparisons that is a small multiple of 2,000. In 2,000 runs with a random pivot, the count stayed between about 4,000 and 26,000.
- **Caught by:** silent: no existing test catches it. The tests check values and memory, and their windows are too small for the extra time to show.
- **Fix:** Choose the pivot at random.

```diff
+import random
...
-        pivot = values[0]
+        pivot = values[random.randrange(len(values))]
```

- **Why an LLM makes this mistake:** Many short teaching versions of quickselect use the first element. The phrase "expected linear time" is then attached to the algorithm by name, although it holds only for a random pivot or a random input order.

This test catches the silent bug. It counts comparisons, so it does not depend on the speed of the machine. Put the helper class at the top level of `test_solution.py` and the method in `LatencyTrackerTests`.

```python
class CountingFloat(float):
    comparisons = 0

    def __lt__(self, other):
        CountingFloat.comparisons += 1
        return float.__lt__(self, other)

    def __gt__(self, other):
        CountingFloat.comparisons += 1
        return float.__gt__(self, other)

def test_selection_is_linear_when_latencies_rise(self):
    count = 2000
    tracker = LatencyTracker(count)
    for step in range(count):
        tracker.set_latency(step, CountingFloat(step))
    CountingFloat.comparisons = 0
    self.assertEqual(tracker.get_p99_latency(count), 1979.0)
    self.assertLess(CountingFloat.comparisons, 100 * count)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right line and the broken rule.
- Give 1 point for a concrete failing input with the actual and expected results. For Bug 3, a comparison count or a timing at two input sizes is enough.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | The candidate found all three bugs, including the one that the tests miss. This is a strong result. |
| 5 to 7 | The candidate probably relied on the failing tests. Practice checking each complexity claim against a worst-case input. |
| 0 to 4 | Read the code again without a time limit, and state the rule behind each helper before you test it. |

Take away 1 point for each reported bug that is not real, because a false alarm costs a team time. Do not take away points for style remarks that are labeled as style.
