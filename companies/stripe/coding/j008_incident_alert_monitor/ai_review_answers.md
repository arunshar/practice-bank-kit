# j008 AI review answers

The candidate has 3 bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_MerchantState.evict`, line 63. The window drops a row whose age is exactly `oldest_age`.

- **What is wrong:** The loop removes rows with `timestamp <= now - oldest_age`. The statement says that a row counts when its age is at most `oldest_age`, so age 30 must stay in the default window.
- **Minimal input:** `detect_incidents(["1,m,500,3", "31,m,500,2"])`
- **Wrong output:** `[]`
- **Right output:** `["31,TRIGGER,m,500"]`
- **Caught by:** `test_default_boundary_before_at_after`, `test_written_boundary_before_at_after`, `test_part3_is_the_default`, `test_observe_returns_events_of_one_log` and `test_against_brute_force`.
- **Fix:**

```diff
-        while self.rows and self.rows[0][0] <= cutoff:
+        while self.rows and self.rows[0][0] < cutoff:
```

- **Why an LLM makes this mistake:** The prompt writes the window as `[T-29, T]`, which holds 30 seconds. The usual sliding-window code for a 30-second window removes everything at or before `now - 30`. That pattern is common, but it ignores Example 3 and the stated meaning of `oldest_age`.

**Bug 2:** `IncidentMonitor._step`, line 138. Only the error code of the new log can trigger.

- **What is wrong:** The conditions of a pair can become true when old successes leave the window. The log that reveals this can be a `200` log or a log with another error code. The candidate checks every active code for `RESOLVE`, but it checks only the code of the new log for `TRIGGER`.
- **Minimal input:** `detect_incidents(["1,m,200,500", "5,m,500,5", "32,m,200,1"])`
- **Wrong output:** `[]`
- **Right output:** `["32,TRIGGER,m,500"]`. The 5 failures are exactly 1% of 500 at time 5, so nothing triggers then. At time 32 the 500 successes are 31 seconds old and have expired. The failures are 27 seconds old, so the pair qualifies. This input shows Bug 2 whether or not Bug 1 is fixed.
- **Caught by:** `test_expired_successes_trigger_an_older_code`, `test_one_log_resolves_one_code_and_triggers_another` and `test_against_brute_force`.
- **Fix:**

```diff
-        if status != SUCCESS_STATUS and status not in state.active:
-            if self._holds(state.failures[status], state.successes):
-                state.active.add(status)
-                events.append((timestamp, merchant, status, "TRIGGER"))
+        for code in sorted(state.failures):
+            if code not in state.active and self._holds(state.failures[code], state.successes):
+                state.active.add(code)
+                events.append((timestamp, merchant, code, "TRIGGER"))
```

- **Why an LLM makes this mistake:** It is natural to think that a failure causes an alert and that only a new failure can raise one. That is true for a plain count. It stops being true when the rule compares failures with a success total that can shrink.

**Bug 3:** `IncidentMonitor._step`, line 142, seen through `observe`. The events of one log come back in the wrong order.

- **What is wrong:** The statement says that `observe` returns the events of one log sorted by status code. The candidate appends every `RESOLVE` first and every `TRIGGER` second, and it never sorts the combined list. The batch function hides this because it sorts all events at the end.
- **Minimal input:** Call `observe("1,m,500,5")` and then `observe("32,m,404,5")` on a new `IncidentMonitor()`.
- **Wrong output of the second call:** `["32,RESOLVE,m,500", "32,TRIGGER,m,404"]`
- **Right output of the second call:** `["32,TRIGGER,m,404", "32,RESOLVE,m,500"]`
- **Caught by:** silent: no existing test catches it. The two streaming tests never see a `RESOLVE` and a `TRIGGER` from the same log, and the random test sorts the streamed events before it compares them.
- **Fix:** Sort inside `_step`. All events of one log share a timestamp and a merchant, so the tuple order sorts them by status code.

```diff
+        events.sort()
         return events
```

- **Why an LLM makes this mistake:** It splits the work into a clear pass and a raise pass, which reads well. Each pass is in order by itself, and the batch output is right, so the broken promise of the second interface is easy to miss.
- **Missing test:** Add this method to the `Streaming` class.

```python
    def test_observe_sorts_mixed_events_by_status_code(self):
        monitor = IncidentMonitor()
        monitor.observe("1,m,500,5")
        self.assertEqual(monitor.observe("32,m,404,5"),
                         ["32,TRIGGER,m,404", "32,RESOLVE,m,500"])
```

**Scoring:** Give one point for finding each bug, one point for a failing input with the right output, and one point for a correct fix. The maximum is 9 points.

- **8 to 9 points:** This is a strong pass. You found the silent bug by comparing `observe` with its contract.
- **5 to 7 points:** This is a pass on the bugs that the tests show. Practice checking each public method against its own promise.
- **0 to 4 points:** Repeat the card after you study the window boundary and the "Pitfalls" section of `solution.md`.

Take away one point for each reported bug that is not real. The integer form of the 1% test is correct. The candidate also keeps error codes whose count has fallen to 0, and `solution.py` deletes them. This does not change any output, and a merchant has at most 200 error codes, so count it as a cleanup note and not as a bug. Fixing only what the tests report gives at most 6 points.
