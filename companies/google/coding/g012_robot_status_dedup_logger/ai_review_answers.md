# g012 AI review answers

The candidate has three planted bugs. Two of them fail existing tests, and one of them is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `RobotStatusFilter.should_show`, line 37. The code writes `self._last_shown[message] = time` before it decides whether the event is shown. So a hidden duplicate restarts the 10-second window, which breaks the rule that only a displayed event counts. `BoundedRobotFilter` inherits the same mistake.

- **Failing input:** `filter_stream([(10, "s"), (13, "s"), (21, "s")])` returns `[True, False, False]`. The correct output is `[True, False, True]`, because the event at 21 must be compared with the display at 10, and that gap is 11 seconds.
- **Caught by:** `test_solar_panel_example`, `test_hidden_duplicate_does_not_reset`, `test_interleaved_and_boundary`, `test_inside_on_outside_boundary`, `test_large_values` and `test_robot_matches_brute`.
- **Fix:**

```diff
         last = self._last_shown.get(message)
-        self._last_shown[message] = time
-        if last is None:
-            return True
-        gap = time - last
-        if self.block_boundary:
-            return gap > self.window
-        return gap >= self.window
+        if last is not None:
+            gap = time - last
+            hidden = gap <= self.window if self.block_boundary else gap < self.window
+            if hidden:
+                return False
+        self._last_shown[message] = time
+        return True
```

- **Why an LLM makes it:** The "read, then write back the new value" shape is the standard pattern for a last-seen map, and the LeetCode logger problem the model has memorized uses it. The model writes the update early so that it is not forgotten on any return path, and it misses that this question changes the rule.

**Bug 2:** `OutOfOrderLogger.should_print_message`, line 142. The test is `s < timestamp`, so the code checks the half-open range $[t - 10, t)$. The contract adds that an equal timestamp also blocks, so the real range is the closed range $[t - 10, t]$. A second call with the same message and the same timestamp is wrongly allowed. The class docstring repeats the half-open range, so the mistake looks deliberate.

- **Failing input:** Calls `(7, "a")` and then `(7, "a")` return `True, True`. The correct output is `True, False`, because the first allowed call at a timestamp wins.
- **Caught by:** `test_equal_timestamp_first_wins`, `test_logger_matches_brute` and `test_logger_brute_one_message_many_records`.
- **Fix:**

```diff
-        if s is not None and s < timestamp:
+        if s is not None and s <= timestamp:
             return False
```

The docstring should also say $[t - window, t]$ and explain that the equal-timestamp rule closes the right end.

- **Why an LLM makes it:** The model copies the first range it reads in the prompt, $[t - 10, t)$, straight into the comparison. It does not merge that range with the later bullet about equal timestamps, because the two facts sit in different sentences.

**Bug 3:** `BoundedRobotFilter._evict`, lines 61 to 65. The code builds a list of stale messages by scanning the whole `_last_shown` map on every call. Each call therefore costs $O(a)$, where $a$ is the number of messages shown in the last window, so a stream of $n$ events costs $O(n \cdot a)$. The stated bound is $O(1)$ amortized per call. The answers are still correct, which is why no test notices.

- **Failing input:** Show 20,000 distinct messages, all at time 0. Every message stays inside the window, so every call scans a map that keeps growing, and the total work is about $2 \cdot 10^8$ dictionary steps. In review the candidate took about 3.2 seconds for this loop, and the fixed version took about 0.013 seconds. With $n = 2 \cdot 10^5$ events the candidate would take minutes.
- **Caught by:** silent: no existing test catches it. The randomized tests use at most 40 events, and no test times the bounded filter.
- **Fix:** Push each display onto a FIFO queue and pop only the expired front entries. Delete a map entry only when the popped time still equals that message's latest display.

```diff
+from collections import deque
+
 class BoundedRobotFilter(RobotStatusFilter):
+    def __init__(self, window: int = WINDOW, block_boundary: bool = False) -> None:
+        super().__init__(window, block_boundary)
+        self._queue: Deque[Tuple[int, str]] = deque()
+
     def _evict(self, now: int) -> None:
         limit = self.window if self.block_boundary else self.window - 1
-        stale = [msg for msg, s in self._last_shown.items() if now - s > limit]
-        for msg in stale:
-            del self._last_shown[msg]
+        while self._queue and now - self._queue[0][0] > limit:
+            s, msg = self._queue.popleft()
+            if self._last_shown.get(msg) == s:
+                del self._last_shown[msg]

     def should_show(self, time: int, message: str) -> bool:
         ...
         self._evict(time)
-        return super().should_show(time, message)
+        shown = super().should_show(time, message)
+        if shown:
+            self._queue.append((time, message))
+        return shown
```

Add `Deque` to the `typing` import.

- **Test that catches it:** Add this method to a test class in `test_solution.py`. It failed on the candidate at about 3.2 seconds and passed on the fixed code and on `solution.py` in about 0.013 seconds.

```python
    def test_bounded_filter_stays_linear(self):
        import time
        # 20,000 distinct messages shown at the same second, so all stay live.
        f = BoundedRobotFilter()
        t0 = time.perf_counter()
        for i in range(20_000):
            self.assertTrue(f.should_show(0, f"m{i}"))
        self.assertEqual(f.tracked_messages(), 20_000)
        self.assertLess(time.perf_counter() - t0, 1.0)
```

- **Why an LLM makes it:** A sweep over the map is the shortest correct way to "drop expired entries", and it reads cleanly. The model checks that the answers are right and does not count how many entries each call touches. The queue needs the extra rule about older displays of a message that was shown again, and the model avoids that extra state.

**Missing tests:** The suite has no timing test for `BoundedRobotFilter`, and its randomized tests are too small to expose a per-call scan. A strong answer also suggests a test that streams many distinct live messages through the bounded filter, and one that checks `tracked_messages()` right at the eviction boundary under both rules.

**Scoring:**

- **3 of 3 found, proved and fixed, with a timing test for Bug 3:** Strong hire signal. The candidate read past the green parts of the run and checked the complexity claim.
- **Bugs 1 and 2 fixed, Bug 3 named but not tested:** Hire signal. The candidate saw the scan and its cost but did not lock it down with a test.
- **Bugs 1 and 2 fixed only:** Borderline. The candidate trusted the test run and did not check the stated $O(1)$ amortized bound.
- **Only one bug fixed, or a fix that breaks another rule:** No hire signal for this round. A common slip is fixing Bug 2 by changing the search start instead of the comparison, or fixing Bug 1 so that the boundary flag flips.
