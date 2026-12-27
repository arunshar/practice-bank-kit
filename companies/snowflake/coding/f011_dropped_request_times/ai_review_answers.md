# f011 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 36 of the 42 tests. The six failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `RuleLimiter.allow`, lines 80 to 86, charges one rule before it has checked the others.

- **What is wrong:** The loop checks a rule and appends to its log in the same pass. If a later rule rejects the request, the earlier rules have already recorded it. The dropped request then uses quota, but the question says that only accepted requests count. The result also depends on the order of the rules.
- **Minimal input:** `dropped_requests([0, 1, 2], [Rule(2, 4), Rule(1, 2)])`
- **Wrong output:** `[1, 2]`. With the two rules swapped, the candidate returns the right answer.
- **Right output:** `[1]`
- **Example with the default rules:** Send three requests at each of the seconds 0 to 5, two at 6, three at 9.5 and three at 10. The candidate returns `[9.5, 9.5, 9.5, 10, 10, 10]`, and the right output is `[9.5, 9.5, 9.5]`.
- **Caught by:** `BaseTests.test_ten_second_edge`, `BaseTests.test_random_against_brute_force` and `ReorderingTests.test_random_against_sorting`. The test `BaseTests.test_a_drop_by_one_rule_does_not_charge_the_other` targets this mistake by name, but its input does not expose this form of it. The wrong charge has already expired when the next request arrives.
- **Fix:** Evict from every log, check every rule, and only then append.

```diff
-        for limit, window, log in self._logs:
+        for _, window, log in self._logs:
             while log and log[0] <= now - window:
                 log.popleft()
-            if len(log) >= limit:
-                return False
-            log.append(now)
+        if any(len(log) >= limit for limit, _, log in self._logs):
+            return False
+        for _, _, log in self._logs:
+            log.append(now)
         return True
```

- **Why an LLM makes this mistake:** The usual rate limiter has one rule, and there "evict, check, append" is correct. The model wraps that known body in a loop over the rules. The code looks shorter and still passes the source example.

**Bug 2:** `dropped_counting_all`, line 107, uses a closed window where the question uses a half-open one.

- **What is wrong:** The window at time $t$ is $(t - w, t]$, so a request exactly $w$ seconds old no longer counts. The `>=` still counts it. `RuleLimiter.allow` in the same file uses the right edge, so the two functions disagree.
- **Minimal input:** `dropped_counting_all([0, 1], [Rule(1, 1)])`
- **Wrong output:** `[1]`
- **Right output:** `[]`
- **Caught by:** `CountAllTests.test_edges`, `CountAllTests.test_the_two_readings_differ` and `CountAllTests.test_random_against_brute_force`
- **Fix:**

```diff
-            if i >= limit and exact[i - limit] >= now - window:
+            if i >= limit and exact[i - limit] > now - window:
```

- **Why an LLM makes this mistake:** The eviction test asks "is it outside?" and uses `<=`. This test asks the opposite question, "is it inside?", so the operator must become a strict `>`. A model often flips the direction and keeps the equality.

**Bug 3:** `OnlineLimiter.run_until_idle`, line 177, can pass a negative duration to `sleep`.

- **What is wrong:** `next_wakeup` reads the clock once, and `run_until_idle` reads it again. If the waiting request may already start, `next_wakeup` returns its own reading of the clock. A real clock has moved on by the second read, so the difference is a tiny negative number. `time.sleep` raises `ValueError` for a negative number, and the waiting handler never runs. The same thing happens when the wakeup time passes between the two reads.
- **Minimal input:** This code uses the real clock.

```python
limiter = OnlineLimiter([Rule(1, 0.05)])
limiter.submit(int)
waiting = limiter.submit(int)
time.sleep(0.06)
limiter.run_until_idle()
```

- **Wrong output:** The last line raises `ValueError: sleep length must be non-negative`.
- **Right output:** The last line returns, and `waiting.done()` is `True`.
- **Caught by:** silent: no existing test catches it. The only test that calls `run_until_idle` uses a fake clock that stands still between two reads.
- **Fix:**

```diff
-            sleep(wakeup - self._clock())
+            sleep(max(0, wakeup - self._clock()))
```

- **Why an LLM makes this mistake:** The formula "wakeup minus now" is right on paper, where time stands still while the code runs. The model does not consider that the clock moves between two lines. A test with a frozen clock confirms the wrong belief.

This test catches Bug 3. Add it to `OnlineTests` in `test_solution.py`. Its clock moves by 1 at every read, so the test does not depend on real time.

```python
def test_drain_when_the_clock_moves_between_reads(self):
    ticks = iter(range(100))
    limiter = OnlineLimiter([Rule(1, 2)], lambda: next(ticks))
    limiter.submit(int)
    waiting = limiter.submit(int)

    def sleep(seconds):
        if seconds < 0:
            raise ValueError("sleep length must be non-negative")

    limiter.run_until_idle(sleep)
    self.assertTrue(waiting.done())
```

## Code that looks suspicious but is correct

- `_exact` builds a `Fraction` from `repr` of a float. The question says that a float means the decimal number that it prints, so this is the required reading.
- `run_ready` runs the handler outside the lock. The reservation was already made under the lock, so the limit still holds, and a slow handler blocks nobody.
- `_refund` uses `pop(ticket, None)`. The reservation may already have expired, so a missing ticket is normal.
- `next_wakeup` takes the maximum of the release times. The waiting request needs room in every rule, so the minimum would be too early.

## Missing tests

- The suite needs a drain test whose clock moves between two reads, as shown above.
- The suite needs a small direct test for Bug 1, such as `dropped_requests([0, 1, 2], [Rule(2, 4), Rule(1, 2)])`, in both rule orders.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
