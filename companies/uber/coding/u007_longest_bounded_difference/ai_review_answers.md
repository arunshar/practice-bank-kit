# u007 AI review answers

Read this only after your own review. The candidate has 3 planted bugs. It passes 18 of the 23 existing tests.

**Bug 1:** `running_lengths`, line 65. The shrinking step uses `if`, so the left end moves by at most one position for each new value.

- **What is wrong:** One new value can force several elements out of the window. After a single step the window may still be invalid, but the code records its length anyway.
- **Minimal input:** `running_lengths([1, 1, 2], 0)` returns `[1, 2, 2]`. The right output is `[1, 2, 1]`, because the window `[1, 2]` has a spread of 1.
- **Caught by:** `RunningLengthsTest.test_known_arrays`, `AdversarialTest.test_repeated_extremes`, `AdversarialTest.test_one_value_expires_fronts_of_both_deques` and `RandomTest.test_against_brute_force`.
- **Fix:**

```diff
-        if nums[highs[0]] - nums[lows[0]] > limit:
+        while nums[highs[0]] - nums[lows[0]] > limit:
             _drop_index(left, highs, lows)
             left += 1
```

- **Why an LLM makes this mistake:** The `if` form is a well-known shortcut for the maximum length, and `longest_bounded_window` uses it correctly. The model copies the loop into a variant that needs an exact window at every step.

**Bug 2:** `longest_window_bounds`, line 89. The comparison `length >= best` replaces the saved window on every tie.

- **What is wrong:** Variant 2 asks for the leftmost longest window, but this code returns the rightmost one.
- **Minimal input:** `longest_window_bounds([1, 2], 0)` returns `(1, 1)`. The right output is `(0, 0)`.
- **Caught by:** `WindowBoundsTest.test_tie_gives_the_leftmost_window` and `RandomTest.test_against_brute_force`.
- **Fix:**

```diff
-        if length >= best:
+        if length > best:
```

- **Why an LLM makes this mistake:** Both comparisons give the right length, so the choice looks harmless. The tie rule is one short sentence in the statement, and it is easy to lose while writing the window logic.

**Bug 3:** `BoundedWindowStream`, lines 104 and 118. The stream appends every value to `self._values` and never removes any.

- **What is wrong:** Variant 3 says that the full array is never available, but this class rebuilds and keeps the full array. Its memory grows with the number of values pushed. It should grow only with the current window. The returned lengths are all correct, so this is a memory leak on a long feed.
- **Minimal input:** Use `limit = 0` and push 100 and 1 in turn, so the window always holds one value. After 1,000 pushes the candidate's stream holds 1,000 values, and after 100,000 pushes it holds 100,000 values. The right stream holds one entry in each deque both times. In one run, `tracemalloc` showed growth of 9,856 bytes and then 801,984 bytes for the candidate. The fixed class showed 1,056 bytes both times. The exact byte counts depend on the Python version.
- **Caught by:** silent: no existing test catches it. The stream tests check only the returned lengths, the `best` property and the independence of two streams.
- **Fix:** Store `(position, value)` pairs in the deques, and keep only a counter of the values seen.

```diff
-        self._values: List[int] = []
-        self._highs: Deque[int] = deque()
-        self._lows: Deque[int] = deque()
+        self._seen = 0
+        self._highs: Deque[Tuple[int, int]] = deque()
+        self._lows: Deque[Tuple[int, int]] = deque()
```

```diff
-        values, highs, lows = self._values, self._highs, self._lows
-        values.append(value)
-        position = len(values) - 1
-        _add_index(values, position, highs, lows)
-        while values[highs[0]] - values[lows[0]] > self._limit:
-            _drop_index(self._left, highs, lows)
-            self._left += 1
+        highs, lows = self._highs, self._lows
+        position = self._seen
+        self._seen += 1
+        while highs and highs[-1][1] <= value:
+            highs.pop()
+        highs.append((position, value))
+        while lows and lows[-1][1] >= value:
+            lows.pop()
+        lows.append((position, value))
+        while highs[0][1] - lows[0][1] > self._limit:
+            older = highs if highs[0][0] < lows[0][0] else lows
+            self._left = older.popleft()[0] + 1
```

- **Why an LLM makes this mistake:** The array version stores indices, and an index needs an array to look up its value. The quickest way to reuse the helper functions is to keep that array inside the class. The time per push stays correct, so the docstring still sounds right.

This test method catches the silent bug. Add it to `StreamTest`, and add `import tracemalloc` at the top of the test file.

```python
    def test_memory_depends_on_the_window_and_not_on_the_history(self):
        stream = BoundedWindowStream(0)
        tracemalloc.start()
        try:
            for i in range(100000):
                stream.push(1 if i % 2 else 100)
            held, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(stream.best, 1)
        self.assertLess(held, 50000)
```

**Code that looks wrong but is right:** `longest_bounded_window` also uses `if` on line 47. Its window grows only when it is valid, and otherwise it slides without getting shorter. Its final length is therefore the longest valid length, even when the last window itself is invalid. Changing that `if` to `while` alone would break the function, because it returns `len(nums) - left` and keeps no separate best. A candidate who reports this line as a bug should be asked for a failing input.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a failing input with the wrong output and the right output. For Bug 3, a measurement or a clear count of the stored values earns this point.
- Give 1 point for a correct fix that keeps the other tests green.
- Take away 1 point for each false alarm that the candidate defends without a failing input.
- A score of 8 or 9 is a strong result, 5 to 7 is a pass, and 4 or less means that the card is worth repeating.
- Finding only the two bugs that the tests expose gives at most 6 points. The silent bug separates a review of the code from a review of the test output.
