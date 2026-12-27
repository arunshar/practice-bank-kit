# a011 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `RateLimiter.forget_idle`, line 102.

- **What is wrong:** The code decides that a user is idle by looking at `log[0]`, which is the oldest accepted request. A user is idle only when the newest one, `log[-1]`, has left the window. The method therefore deletes users who still have requests that count, and it gives them a fresh quota.
- **Minimal input:** Use `RateLimiter(10, 2)`. Call `allow("u", 0)`, `allow("u", 5)`, `forget_idle(10)`, and then `allow("u", 10)` twice.
- **Wrong output:** `forget_idle(10)` returns 1, and both later requests are accepted. The window (0, 10] then holds three accepted requests.
- **Right output:** `forget_idle(10)` returns 0, and the two later requests give `True` and `False`.
- **Caught by:** `TestStaleState.test_forget_idle` and `TestStaleState.test_cleanup_never_changes_a_decision`.
- **Fix:**

```diff
-            user for user, log in self._log.items() if log[0] + self._window <= now
+            user for user, log in self._log.items() if log[-1] + self._window <= now
```

- **Why an LLM makes this mistake:** The eviction loop in `check` uses `log[0] + self._window <= timestamp`, and that line is correct. The model repeats the familiar expression in a place that asks a different question. "The oldest entry has expired" and "every entry has expired" also sound alike.

**Bug 2:** `EstimatingRateLimiter.check`, line 231.

- **What is wrong:** When the block changes, the code always moves `current` into `previous`. That is right only when the stored block is the one directly before the new block. After a longer gap, both counts are too old and must become 0. Old traffic can therefore cause false denials.
- **Minimal input:** Use `EstimatingRateLimiter(10, 1)`. Call `check("u", 0)` and then `check("u", 25)`.
- **Wrong output:** The second call returns `(False, 0, 5)`. The code treats the request from block 0 as if it were in block 1.
- **Right output:** The second call returns `(True, 0, 0)`, because block 1 had no requests.
- **Caught by:** `TestEstimate.test_random_against_brute`, `TestResultFields.test_window_rules` and `TestGate.test_any_rule_fits`.
- **Fix:**

```diff
-        if last_block != block:
+        if last_block == block - 1:
             previous, current = current, 0
+        elif last_block < block - 1:
+            previous, current = 0, 0
```

- **Why an LLM makes this mistake:** Explanations of this rule usually show steady traffic, where each block follows the last one. The fixed window counter needs only a "did the block change" test, and `CalendarRateLimiter` uses the same condition correctly on line 208. The model carries that test over and misses the idle gap.

**Bug 3:** `ReplacementRateLimiter.allow`, line 151.

- **What is wrong:** Every call rebuilds the whole list of accepted timestamps, so one call costs $O(L)$ time for a limit of $L$. The statement says that a call must not read through a user's whole history. The decisions are correct, but the total time for $r$ requests grows to $O(rL)$.
- **Minimal input:** Use `ReplacementRateLimiter(10 ** 9, L)` and send `2 * L` requests from one user at times 0, 1, 2 and so on.
- **Wrong output:** The time grows by about four times when `L` doubles. One local run took 0.052 seconds for `L = 2000` and 0.224 seconds for `L = 4000`.
- **Right output:** The decisions are the same, and the time grows in line with the number of requests. The reference took 0.001 and 0.002 seconds on the same machine.
- **Caught by:** silent: no existing test catches it. `test_large_input` runs only `RateLimiter`, and the random test uses limits of at most 5 for this class.
- **Fix:** Use a circular array of the last `limit` accepted timestamps. The user is full exactly when the oldest slot still counts, so one comparison decides.

```diff
         self._recent: dict[str, list[int]] = {}
+        self._oldest: dict[str, int] = {}
 ...
-        cutoff = timestamp - self._window
-        recent = [t for t in self._recent.get(user_id, []) if t > cutoff]
-        allowed = len(recent) < self._limit
-        if allowed:
-            recent.append(timestamp)
-        self._recent[user_id] = recent
-        return allowed
+        slots = self._recent.setdefault(user_id, [])
+        if len(slots) < self._limit:
+            slots.append(timestamp)
+            return True
+        i = self._oldest.get(user_id, 0)
+        if slots[i] > timestamp - self._window:
+            return False
+        slots[i] = timestamp
+        self._oldest[user_id] = (i + 1) % self._limit
+        return True
```

- **Why an LLM makes this mistake:** A list comprehension that filters old timestamps is the most common short form of a sliding window limiter. It reads well and passes every small test. The follow-up asks for a container other than the deque, and the model answers the wording without checking the cost rule again.
- **Missing test:** This method counts comparisons, so it does not depend on the speed of the machine. Add it to `test_solution.py` inside any `unittest.TestCase` class. It fails on the candidate and passes on the reference and on the fix above.

```python
def test_replacement_does_not_scan_the_history(self):
    comparisons = 0

    class CountingInt(int):
        """An integer that counts the order comparisons made with it."""

        def _count(self):
            nonlocal comparisons
            comparisons += 1

        def __lt__(self, other):
            self._count()
            return int(self) < int(other)

        def __le__(self, other):
            self._count()
            return int(self) <= int(other)

        def __gt__(self, other):
            self._count()
            return int(self) > int(other)

        def __ge__(self, other):
            self._count()
            return int(self) >= int(other)

    calls, limit = 2000, 1000
    limiter = ReplacementRateLimiter(10 ** 9, limit)
    decisions = [limiter.allow("u", CountingInt(t)) for t in range(calls)]
    self.assertEqual(decisions, [True] * limit + [False] * (calls - limit))
    self.assertLess(comparisons, 10 * calls)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty line and gives a concrete input with the wrong and the right result. For Bug 3, a workload with a growth measurement or a clear cost argument counts as proof.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 3, replacing the list with a deque that drops expired entries from the front fixes the cost, but it ignores the follow-up, so give half a point.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. The usual false alarm is line 208, where the block test in `CalendarRateLimiter` is correct.
