# t003 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and 10 of the 44 tests fail. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `KeyValueStore._rate`, lines 136 and 137.

- **What is wrong:** The code counts the hits of the full window and then divides by the effective window. The question asks for one span that does both jobs. While the store is younger than its window, old requests stay in the count but the divisor is small, so the QPS is too high.
- **Minimal input:** The store receives one put at time 0, and the clock moves to 1. The effective window is 1 second and covers only second 1. `put_qps()` returns 1.0, and the right answer is 0.0.
- **Caught by:** Four tests in `TestKeyValueStore` catch it. They are `test_startup_at_0_1_and_600`, `test_reads_and_writes_are_separate_but_share_the_start`, `test_whole_seconds_and_clock_step_back` and `test_random_against_brute_force`.
- **Fix:**

```diff
-        load = counter.get_load(self._window, now)
-        return load / effective_window(now, self._start, self._window)
+        span = effective_window(now, self._start, self._window)
+        return counter.get_load(span, now) / span
```

- **Why an LLM makes this mistake:** "Count the last five minutes, then divide by the elapsed time" is a common pattern for rates during startup. The model writes that pattern and misses that this question uses the span for the count as well. The two versions agree once the store is 300 seconds old, so a quick check late in the run looks fine.

**Bug 2:** `_RingBuffer._advance`, line 209.

- **What is wrong:** The loop stops before `second`, so the slot of the new second is never cleared. That slot still holds the count of `second - window`, which has just expired. Old hits stay in the total. If the clock moves one second at a time, the loop never runs at all. `RecentHitCounterAlternative` and `ConcurrentHitCounter` both use this ring, so both are wrong.
- **Minimal input:** Create `RecentHitCounterAlternative(2)` and call `hit(0)`, `hit(1)` and `getHits(2)`. The result is 2. The right answer is 1, because the hit at 0 is exactly 2 seconds old.
- **Caught by:** Six tests catch it. Four are in `TestRecentHitCounterAlternative`: `test_window_edges`, `test_empty_and_long_gap`, `test_hits_one_window_apart` and `test_random_against_brute_force`. The other two are `TestAgreement.test_general_and_bare_counters_agree_at_every_second` and `TestConcurrentHitCounter.test_window_edges_and_step_back`.
- **Fix:**

```diff
-            for passed in range(self._latest + 1, second):
+            for passed in range(self._latest + 1, second + 1):
```

- **Why an LLM makes this mistake:** The model thinks of clearing the seconds that were skipped between two events, and `range` leaves out its end by default. The new second feels like a slot that is about to be filled, so it is easy to forget that it still holds an old count.

**Bug 3:** `KeyValueStore.delete`, lines 152 and 153.

- **What is wrong:** The code uses None to mean "the key was missing". A key can also be stored with the value None. The key is removed in that case, but `delete` reports that it was not there.
- **Minimal input:** Call `put("k", None)` and then `delete("k")`. The result is False, and the right answer is True.
- **Caught by:** silent: no existing test catches it. Every value in the tests is an integer.
- **Fix:**

```diff
-        removed = self._data.pop(key, None)
-        return removed is not None
+        if key not in self._data:
+            return False
+        del self._data[key]
+        return True
```

- **Why an LLM makes this mistake:** `pop(key, None)` followed by a None check is a very common short form in Python code. It is right for most dictionaries, so the model does not ask whether None is a legal value here.
- **Test that catches it:** Add this method to `TestKeyValueStore`.

```python
    def test_delete_a_key_that_holds_none(self):
        store = KeyValueStore(FakeClock())
        store.put("k", None)
        self.assertTrue(store.delete("k"))
        self.assertFalse(store.delete("k"))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a failing input with both the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a new test for it. |
| 5 to 7 | This is a solid review. It usually fixes both bugs that the tests show and misses the silent one. |
| 0 to 4 | Practice again. Trace one small input through each class before you read the test output. |

Take away 1 point for each reported bug that is not real. For example, the result of 0 QPS one second after the first put follows from the formula in the question, so it is not a bug.
