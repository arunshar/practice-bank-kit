# b131 AI review card: answer key

**Bug 1:** `relays_used`, the line `if relay <= position:`.

- **What is wrong:** A relay point exactly at your current position is usable, but `<=` treats it as already passed. This affects position 0 and every exact landing spot. `walking_distance` inherits the error because it calls `relays_used`.
- **Minimal input:** `walking_distance([0], 10)` returns 10. The right answer is 0. `relays_used([0], 10)` returns `[]` and should return `[0]`.
- **Caught by:** `test_examples` (`[0, 10]`, target 20), `test_landing_exactly_on_a_relay_uses_it` and the random brute-force test, among others.
- **Fix:**

```diff
-        if relay <= position:  # skip points we have already passed
+        if relay < position:  # skip points we have already passed
```

- **Repeats:** The fix still skips a repeated point. After a ride, the position is past the point because `jump` is at least 1.
- **Why an LLM does this:** "Already passed" reads naturally as "at or behind me". The model writes the comparison from that phrase and does not check the touching case.

**Bug 2:** `walking_distance`, the line `return walked + (target - position)`.

- **What is wrong:** The last ride can carry you past the target. The remaining distance is then negative, and it is subtracted from the total.
- **Minimal input:** `walking_distance([4], 9)` returns -1. The right answer is 4.
- **Caught by:** `test_examples` (`[4]`, target 9) and the random brute-force test.
- **Fix:**

```diff
-    return walked + (target - position)
+    return walked + max(0, target - position)
```

- **Why an LLM does this:** The formula is correct whenever the walk ends short of the target or exactly on it. The statement says "reach or pass", and the model handles only "reach".

**Bug 3:** `fewest_steps`, the line `reachable = [s for s in stops if position < s <= position + reach]`.

- **What is wrong:** Every step scans the whole list of stops. With $n$ stops and $k$ steps the time is $O(nk)$, which is $O(n^2)$ when $k$ grows with $n$. The intended bound is $O(n \log n)$. The answers are still correct.
- **Minimal input:** No small input gives a wrong value. Use `spots = list(range(10, 1000000, 10))` and `target = 1000000`. The right answer is 100000. The candidate needs about $10^{10}$ element checks to return it, while one pass needs about $10^5$.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Walk one index forward through the sorted stops.

```diff
+    index = 0
     while position < target:
-        # Greedy choice: jump to the furthest stop within reach.
-        reachable = [s for s in stops if position < s <= position + reach]
-        if not reachable:
+        furthest = position
+        while index < len(stops) and stops[index] <= position + reach:
+            furthest = max(furthest, stops[index])
+            index += 1
+        if furthest == position:
             return -1
-        position = reachable[-1]
+        position = furthest
         steps += 1
```

- **Why an LLM does this:** The list comprehension states the greedy rule almost word for word. It looks like one cheap line, although it sits inside a loop.
- **Test that catches it:** The test counts comparisons, so it does not depend on the speed of the machine. Add it to `FewestStepsTest`.

```python
    def test_work_grows_linearly_with_the_number_of_spots(self):
        class Counted(int):
            calls = 0

            def __lt__(self, other):
                Counted.calls += 1
                return int.__lt__(self, other)

            def __le__(self, other):
                Counted.calls += 1
                return int.__le__(self, other)

            def __gt__(self, other):
                Counted.calls += 1
                return int.__gt__(self, other)

            def __ge__(self, other):
                Counted.calls += 1
                return int.__ge__(self, other)

        n = 2000
        spots = [Counted(10 * i) for i in range(1, n)]
        self.assertEqual(fewest_steps(spots, 10 * n), n)
        self.assertLess(Counted.calls, 100 * n)
```

**Scoring:**

- Give 1 point for each bug that you prove with an input, an expected output and the observed behavior. For Bug 3, a timing run or an operation count is the proof.
- Give 1 point for each correct fix that keeps all existing tests passing.
- Give 1 point for naming the missing test for Bug 3, and 1 point for saying that the existing tests check values but never check the amount of work.
- The maximum is 8 points. A score of 6 or more is strong. Finding Bugs 1 and 2 by running the tests is the minimum expected.
