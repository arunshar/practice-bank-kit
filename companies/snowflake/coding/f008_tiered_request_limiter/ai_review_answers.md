# f008 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 28 of the 32 tests. The four failing tests come from Bugs 1 and 2, and Bug 3 is silent. The randomized test fails for either of the first two bugs, so it turns green only after both are fixed.

In the inputs below, `clock` is the `FakeClock` from `test_solution.py`, and `tier(c, r)` builds a settings mapping with capacity `c` and refill rate `r`.

## The bugs

**Bug 1:** `TieredRateLimiter.set_client`, lines 131 to 134, moves the client to the new tier before it settles the bucket.

- **What is wrong:** `settle` must store what the client earned under the old limits. Line 131 has already replaced the tier, so `_limits_of` returns the new limits. The time before the move is then paid at the new rate and cut at the new capacity. A client can gain permits by moving to a faster tier.
- **Minimal input:** Build `limiter = TieredRateLimiter(clock)` at time 0. Run `set_tier("free", tier(1, 1))`, `set_tier("pro", tier(5, 5))`, `set_client("a", "free")` and `allow("a")`. Advance the clock by 1 second, run `set_client("a", "pro")`, and call `allow("a")` twice.
- **Wrong output:** `True, True`
- **Right output:** `True, False`, because one second in the free tier earns one permit.
- **Caught by:** `RuntimeUpdateTests.test_moved_client_keeps_its_permits` and `RandomizedTests.test_against_one_second_steps`
- **Fix:** Change the tier last.

```diff
-            self._tier_of[client_id] = tier
             bucket = self._buckets.get(client_id)
             if bucket is not None:
                 bucket.settle(self._limits_of(client_id), self._clock())
+            self._tier_of[client_id] = tier
```

- **Why an LLM makes this mistake:** The method is about assigning a tier, so the assignment comes first and the bucket work looks like a follow-up step. Every needed line is present, and only the order is wrong. `set_tier` in the same file settles first and assigns last, so comparing the two methods exposes the bug.

**Bug 2:** `_Bucket.settle`, lines 85 and 86, returns early when the old limits are `None` and leaves `updated` unchanged.

- **What is wrong:** The question says that a client's permits neither grow nor shrink while the default policy handles it. The early return keeps the tokens, which is correct, but it also keeps the old time. When the tier becomes usable again, the next request counts the whole time in the fallback as earning time.
- **Minimal input:** Build `limiter = TieredRateLimiter(clock)` at time 0. Run `set_tier("free", tier(1, 1))`, `set_client("a", "free")`, `allow("a")` and `set_tier("free", None)`. Advance the clock by 10 seconds, run `set_tier("free", tier(1, 1))`, and call `allow("a")`.
- **Wrong output:** `True`
- **Right output:** `False`, because the client held 0 permits when the settings broke.
- **Caught by:** `FallbackTests.test_permits_are_frozen_during_the_fallback`, `RuntimeUpdateTests.test_time_before_broken_settings_still_earns` and `RandomizedTests.test_against_one_second_steps`
- **Fix:** Skip only the token update, and always move the time forward.

```diff
-        if limits is None:
-            return
-        self.tokens = self.level(limits, now)
+        if limits is not None:
+            self.tokens = self.level(limits, now)
         self.updated = max(self.updated, now)
```

- **Why an LLM makes this mistake:** An early return on `None` is a common guard, and it reads as "there is nothing to do". The method has two effects, and the guard is right for only one of them.

**Bug 3:** `SlidingWindowLimiter.allow`, line 179, rebuilds the whole list of accepted timestamps on every call.

- **What is wrong:** The question says that `allow` should not get slower as the number of past requests grows. The list comprehension reads every timestamp in the window, so one call costs $O(\text{limit})$ time, and $n$ calls inside one window cost $O(n^2)$ when the limit is at least $n$. All answers stay correct, so only a cost check shows the problem.
- **Minimal input:** Build `SlidingWindowLimiter(2000, 2000)` and call `allow("u", t)` for `t` from 0 to 1999. Count the comparisons made on the timestamps.
- **Wrong output:** The candidate makes 2,003,000 comparisons.
- **Right output:** The fixed code makes 5,999 comparisons, which is about three per call.
- **Caught by:** silent: no existing test catches it. The sliding-window tests use limits of at most 4.
- **Fix:** Keep a deque for each key and remove only the expired timestamps from its front. Each timestamp then enters and leaves once, so the amortized time is $O(1)$.

```diff
+from collections import deque
 from collections.abc import Mapping
```

```diff
-        self._accepted: dict[str, list[int]] = {}
+        self._accepted: dict[str, deque[int]] = {}
```

```diff
-        recent = [t for t in self._accepted.get(key, []) if t > cutoff]
+        recent = self._accepted.setdefault(key, deque())
+        while recent and recent[0] <= cutoff:
+            recent.popleft()
         accepted = len(recent) < self._limit
         if accepted:
             recent.append(timestamp)
-        self._accepted[key] = recent
         return accepted
```

- **Why an LLM makes this mistake:** The comprehension is short, clear and correct, and it appears in many published sliding-window examples. The cost is hidden inside one line. Small test limits never make it visible.

This test catches Bug 3. Add it to `SlidingWindowTests` in `test_solution.py`. It counts comparisons and does not measure time, so it gives the same result on every machine.

```python
def test_cost_per_call_does_not_grow_with_past_requests(self):
    class CountingInt(int):
        comparisons = 0

        def _count(name):
            def compare(self, other):
                CountingInt.comparisons += 1
                return getattr(int, name)(self, other)
            return compare

        __lt__, __le__ = _count("__lt__"), _count("__le__")
        __gt__, __ge__ = _count("__gt__"), _count("__ge__")

    calls = 2000
    limiter = SlidingWindowLimiter(calls, calls)
    for second in range(calls):
        self.assertIs(limiter.allow("u", CountingInt(second)), True)
    self.assertLess(CountingInt.comparisons, 10 * calls)
```

## Code that looks suspicious but is correct

- `_Bucket.take` stores nothing when it rejects a request. The next call computes the level again from the same two numbers, so no time is lost and rounding errors do not add up.
- `max(self.updated, now)` ignores a clock that goes back. Storing the earlier time would let the client earn the same seconds twice.
- `set_tier` scans all buckets. The question allows this, because tier updates are rare.
- `_parse_limits` has no separate check for `nan`. Every comparison with `nan` is false, so the range check already rejects it.
- `_apply_fallback` uses the shared bucket without taking the lock itself. Its only caller already holds the lock.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, a count or a timing at two sizes is a proof.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found, and at most one point is missing. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
