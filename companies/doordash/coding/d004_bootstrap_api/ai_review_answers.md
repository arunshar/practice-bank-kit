# d004 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. With the bugs in place, 4 of the 36 tests fail. After you fix Bug 1 and Bug 2, all 36 tests pass, and Bug 3 is still there.

**Bug 1:** `ServiceGate.may_call`, line 75. The gate refuses the trial call at the exact moment when the cooldown ends.

- **What is wrong:** Assumption 12 allows one trial call when the elapsed time is equal to or longer than the cooldown. The code uses `<=`, so an equal time is still refused.
- **Minimal input:** Use `ServiceGate(failure_threshold=1, cooldown=10, clock=...)`. Call `report(503)` at time 0, and then call `may_call()` at time 10.
- **Wrong output:** `False`
- **Right output:** `True`
- **Caught by:** `test_one_trial_after_the_cooldown`, `test_service_skips_a_blocked_dependency` and `test_a_crashing_trial_does_not_block_the_gate_forever`.
- **Fix:**

```diff
-            if elapsed <= self._cooldown:
+            if elapsed < self._cooldown:
```

- **Why an LLM makes this mistake:** The phrase "wait for the cooldown" does not say which side owns the boundary. Both operators look natural, and a real clock almost never lands on the exact value.

**Bug 2:** `_extract_consumer_id`, line 162. The code treats the valid id 0 as a missing id.

- **What is wrong:** Assumption 3 says that a missing, null or empty id is a failure and that the number 0 is valid. The expression `value or None` turns every falsy value into `None`, and 0 is falsy in Python.
- **Minimal input:** The consumer service returns status 200 with `{"consumer_id": 0}`, and the caller runs `bootstrap("u-1")`.
- **Wrong output:** All three blocks are null, `partial` is `True`, and `errors` is `{"consumer": "unavailable", "payments": "skipped", "address": "skipped"}`.
- **Right output:** All three blocks are present, `partial` is `False`, and `errors` is `{}`. Payments and address each receive the id 0.
- **Caught by:** `test_consumer_id_zero_is_valid`.
- **Fix:**

```diff
-    return consumer.get("consumer_id") or None
+    consumer_id = consumer.get("consumer_id")
+    return None if consumer_id == "" else consumer_id
```

- **Why an LLM makes this mistake:** `x or None` is a common short form that handles null and the empty string together. It is correct for strings, and the examples show only string ids.

**Bug 3:** `submit` inside `BootstrapService.bootstrap_within`, lines 227 and 228. The retry loop sees a time budget that never shrinks.

- **What is wrong:** Assumption 7 drops a retry when its wait is equal to or longer than the time left. The code computes `remaining` once, when the call is submitted, and the lambda returns that same number each time. Each wait is therefore compared with the starting budget. The retries can sleep past the deadline, and they keep calling a failing service after the caller has its answer.
- **Minimal input:** Use `RetryPolicy(10, 0.2, 0.2)`, `draw=lambda: 1.0` and the real `time.sleep`. Call `bootstrap_within("u-1", 0.5, fail_payments=True)`.
- **Wrong output:** `errors` is `{"payments": "timeout"}`, and the response comes only when the 0.5 seconds are used up.
- **Right output:** `errors` is `{"payments": "unavailable"}`. The attempts start at about 0.0, 0.2 and 0.4 seconds. The next wait of 0.2 seconds does not fit in the last 0.1 seconds, so the call stops at about 0.4 seconds.
- **Caught by:** silent: no existing test catches it. `test_a_failed_retry_schedule_never_passes_the_limit` comes close, but its first wait is already longer than the whole limit, so a fixed budget gives the same answer.
- **Fix:**

```diff
-            remaining = deadline - time.monotonic()
-            return self._pools[name].submit(self._fetch, name, supplier, lambda: remaining)
+            return self._pools[name].submit(
+                self._fetch, name, supplier, lambda: deadline - time.monotonic())
```

- **Why an LLM makes this mistake:** Naming a value before use looks cleaner, and the type of `time_left` is still correct. The model checks that a callable is passed, and it does not follow how the value should change between attempts.
- **Missing test:** Add this method to `TimeLimitTests`. It fails on the candidate and passes on the reference solution.

```python
    def test_retry_budget_shrinks_as_time_passes(self):
        # Attempts start at about 0.0, 0.2 and 0.4 seconds. The next wait of 0.2 seconds
        # does not fit in the 0.1 seconds that remain, so the call must stop there.
        def real_sleep(seconds):
            self.sleeps.append(seconds)
            time.sleep(seconds)
        service = self.make(policy=RetryPolicy(10, 0.2, 0.2), draw=lambda: 1.0, sleep=real_sleep)
        got = service.bootstrap_within("u-1", 0.5, fail_payments=True)
        self.assertEqual(got.data["errors"], {"payments": "unavailable"})
        self.assertLessEqual(sum(self.sleeps), 0.5)
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a concrete input with the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs most of the work on Bug 3. A score of 5 to 7 is a pass with a gap. A score of 4 or less means that you should repeat the card. Finding only Bug 1 and Bug 2 gives at most 6 points, because the test run already points at both. Take away 1 point for each correct line that you report as a bug without a failing input.
