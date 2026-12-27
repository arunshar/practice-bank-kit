# u015 AI review answers

Read this file only after your 30 minutes. The card has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## Bug 1

**Bug 1:** `HighRateCounter.put`, lines 127 and 128, moves the time before `copies` is checked. The check sits too deep, in `_SecondBuckets.add` on line 98.

**What is wrong:** The assumptions say that a rejected call changes nothing and does not move the time forward. Here a call with a bad `copies` value does raise `ValueError`, but the latest second has already moved and old buckets have already expired. Later calls with valid timestamps then fail.

**Minimal input:**

```python
c = HighRateCounter(10)
try:
    c.put(50, "a", 0)
except ValueError:
    pass
c.getTotalCount(1)
```

| Wrong output | Right output |
|---|---|
| `ValueError`, because second 1 is before second 50 | `0` |

**Caught by:** `HighRateCounterTest.test_bad_copies_change_nothing`. No other test fails because of this bug.

**Fix:** Check every argument before any state changes.

```diff
     def put(self, timestamp: int, element: str, copies: int = 1) -> None:
         """Add `copies` copies of `element` at `timestamp`."""
         _require_element(element)
+        _require_positive_int("copies", copies)
         self._timeline.advance(timestamp)
         self._buckets.add(timestamp, element, copies)
```

```diff
     def add(self, now: int, element: str, copies: int = 1) -> None:
         """Add `copies` copies of `element` to the bucket for second `now`."""
         self._expire(now)
-        _require_positive_int("copies", copies)
```

**Why an LLM makes this mistake:** The model adds `copies` late, as an extension of a finished class, and puts the check next to the line that uses the value. The error is raised as asked, so the code looks complete. The order of the check and the state change is easy to miss, because the two are in different classes.

## Bug 2

**Bug 2:** `_Shard._current_second`, line 153, rounds the clock toward zero. It should round down.

**What is wrong:** `int(x)` cuts off the fraction, so -0.5 becomes 0. The assumptions say that the clock is rounded down to a whole second, so -0.5 belongs to second -1. With `int`, every reading above -1 and below 1 lands in second 0, and that second lasts almost two seconds. All other negative readings that have a fraction are also one second too late.

**Minimal input:**

```python
now = [-0.5]
c = ConcurrentCounter(1, lambda: now[0], 2)
c.put("a")
now[0] = 0.0
c.get_count("a")
```

| Wrong output | Right output |
|---|---|
| `1` | `0` |

The copy was added in second -1. Its age in second 0 is 1, which equals the window, so it is no longer live.

**Caught by:** `ConcurrentCounterTest.test_clock_below_zero_is_rounded_down`. No other test fails because of this bug, since the other clocks never go below zero.

**Fix:**

```diff
+import math
 import threading
```

```diff
-        second = int(self._clock())
+        second = math.floor(self._clock())
```

**Why an LLM makes this mistake:** `int(time.time())` is a very common way to get whole seconds, and it is correct for positive values. The constructor accepts any clock, and the model does not ask whether a clock may start below zero.

## Bug 3

**Bug 3:** `_SecondBuckets.total`, line 113, adds up the count of every live element on each call.

**What is wrong:** `sum(self._live.values())` takes time proportional to the number of different live elements. The module docstring promises amortized constant time, and this class exists for the very high input rate. With $n$ different live elements and $n$ total queries, the work is $O(n^2)$. The returned numbers are correct, so only the running time shows the bug. `ConcurrentCounter.get_total_count` uses the same method, and there each shard also holds its lock during the scan, which blocks the writers of that shard.

**Minimal input:**

```python
c = HighRateCounter(300)
for i in range(50000):
    c.put(1, "item" + str(i))
    c.getTotalCount(1)
```

This input has 100,000 calls, which is the limit in the constraints. The times come from one run on one laptop, so expect different values on your machine.

| Measure | Wrong output | Right output |
|---|---|---|
| Counts added up inside `total` | about 1.25 billion | none |
| Time for the loop | 10.64 s | 0.18 s |

**Caught by:** silent: no existing test catches it. `test_many_calls_with_a_huge_window` makes many calls, but it uses only one element, so the sum has one term.

**Fix:** Keep a running total, and change it wherever a count changes.

```diff
         self._buckets: deque[tuple[int, dict[str, int]]] = deque()
         self._live: dict[str, int] = {}
+        self._total = 0
```

```diff
             for element, copies in bucket.items():
                 self._live[element] -= copies
+                self._total -= copies
```

```diff
         self._live[element] = self._live.get(element, 0) + copies
+        self._total += copies
```

```diff
         self._expire(now)
-        return sum(self._live.values())
+        return self._total
```

**Why an LLM makes this mistake:** The base class can return the length of its queue. That shortcut is gone once copies are grouped, and the one-line sum is the shortest replacement. It is short and correct, and it runs fast on small examples. The model then repeats the usual complexity claim without checking this line.

**Missing test:** Add this method to `HighRateCounterTest`, and add `import timeit` at the top of the file. It compares two sizes on the same machine, so it does not depend on the speed of the computer. The time for 20,000 elements was about 140 to 190 times the time for 20 elements with the bug, and about the same with the fix.

```python
    def test_total_does_not_scan_the_live_elements(self):
        def seconds(live):
            c = HighRateCounter(300)
            for i in range(live):
                c.put(1, "item" + str(i))
            self.assertEqual(c.getTotalCount(1), live)
            return min(timeit.repeat(lambda: c.getTotalCount(1), number=300, repeat=5))

        self.assertLess(seconds(20000), 20 * seconds(20))
```

## Scoring

**Scoring:** Give one point for each part, for each bug. The maximum is 12 points.

| Part | One point when |
|---|---|
| Find | You name the function and the rule that it breaks. |
| Prove | You give a failing input with the wrong output and the right output. For Bug 3, a running time or a step count is the output. |
| Fix | Your change is small and correct, and it breaks no other test. |
| Test | You name the test that catches the bug, or you write one for the silent bug. |

| Points | Reading |
|---|---|
| 11 to 12 | This is a strong result. You found the silent bug by checking the cost of each method. |
| 8 to 10 | This is a good result. You probably fixed the two failing tests and missed part of the silent bug. |
| 5 to 7 | You followed the failing tests but did not review the code beyond them. |
| 0 to 4 | Repeat the card after you read `solution.md`. |

Take away one point for each reported problem that is not a real one, unless you withdraw it after a check. If all existing tests pass and you stop there, you have found only two of the three bugs.
