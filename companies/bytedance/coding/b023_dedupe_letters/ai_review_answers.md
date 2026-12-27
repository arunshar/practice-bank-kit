# b023 AI review answers

Do not open this file until you have finished the review. The candidate file holds three planted bugs. The test file catches two of them, and one is silent. The other functions agree with the reference solution.

**Bug 1:** The function is `smallest_with_k_copies`, at line 85 of `ai_candidate.py`.

- **What is wrong:** The check asks whether the top of the stack may be removed. The count `used[top]` still includes the copy that is about to leave, so the check counts one copy too many. The code removes a copy that cannot be replaced, and the result is too short.
- **Minimal input:** `smallest_with_k_copies("ba", 1)`
- **Wrong output:** `"a"`. When `a` arrives, `used["b"]` is 1, `remaining["b"]` is 0 and the target is 1. The check `1 + 0 < 1` is false, so the code removes the only `b`.
- **Right output:** `"ba"`, because each character must stay and the order is fixed.
- **Caught by:** `CopiesTests.test_examples`, `CopiesTests.test_limits_of_k`, `CopiesTests.test_random_against_brute_force` and `CopiesTests.test_random_longer_against_second_method` catch it.
- **Fix:**

```diff
-            if used[top] + remaining[top] < target[top]:
+            if used[top] - 1 + remaining[top] < target[top]:
```

- **Why an LLM makes this mistake:** The expression "copies kept plus copies to come" reads like a complete count. The base problem asks only whether a later copy exists, so it needs no such subtraction. The model extends the idea to counts and forgets that the check describes the state after the removal.

**Bug 2:** The function is `smallest_unique_positions`, at lines 58 to 63 of `ai_candidate.py`. The search itself is at line 61.

- **What is wrong:** The code matches the best string against `s` from right to left with `rindex`. The indices do spell the right string, but this gives the largest index list. Variant 3 asks for the smallest list when several lists spell the same string.
- **Minimal input:** `smallest_unique_positions("aa")`
- **Wrong output:** `[1]`
- **Right output:** `[0]`
- **Caught by:** `PositionTests.test_tie_takes_the_earliest_positions` and `PositionTests.test_every_short_string` catch it. `PositionTests.test_examples` still passes, because each best string in it can be spelled in only one way.
- **Fix:** Match from left to right and take the first copy that fits. Each index is then as small as it can be, and the scan is still linear.

```diff
     positions: List[int] = []
-    end = len(s)
-    for char in reversed(smallest_unique(s)):
-        end = s.rindex(char, 0, end)
-        positions.append(end)
-    positions.reverse()
+    start = 0
+    for char in smallest_unique(s):
+        index = s.index(char, start)
+        positions.append(index)
+        start = index + 1
     return positions
```

- **Why an LLM makes this mistake:** The stack often replaces an early copy with a later one, so a search from the right looks natural. Both source examples give the right indices, and the model does not test an input where two lists spell the same string.

**Bug 3:** The function is `smallest_unique_by_order`, at line 48 of `ai_candidate.py`.

- **What is wrong:** The check compares two sizes. An `order` that is long enough passes, even when it misses a character of `s`. The assumption on custom order in `question.md` says that a missing character raises `ValueError`.
- **Minimal input:** `smallest_unique_by_order("a", "b")`
- **Wrong output:** The call returns `"a"`, although `order` does not rank `a`. The input `smallest_unique_by_order("ab", "bc")` shows the same bug in another form, because it raises `KeyError`.
- **Right output:** Both calls raise `ValueError`.
- **Caught by:** silent: no existing test catches it. `CustomOrderTests.test_bad_order` uses `"abc"` with the order `"ab"`, which is also too short, so the size check rejects it. The random test always lists every character.
- **Fix:**

```diff
-    if len(rank) < len(set(s)):
+    if any(char not in rank for char in s):
```

- **Missing test:** Add this method to the class `CustomOrderTests`.

```python
    def test_order_of_enough_length_can_still_miss_a_character(self):
        for s, order in (("a", "b"), ("ab", "bc"), ("aab", "xyzb")):
            with self.subTest(s=s, order=order):
                with self.assertRaises(ValueError):
                    smallest_unique_by_order(s, order)
```

- **Why an LLM makes this mistake:** The line above compares lengths to find repeats, and that check is correct. The model copies the same pattern for the next rule. A length can prove that nothing repeats, but it cannot prove that one set contains another.

**Scoring:** The card has 3 bugs and 10 points.

- Give 1 point for each bug that you found by its function and line. This part is worth 3 points.
- Give 1 point for each bug that you proved with a failing input, the wrong output and the right output. This part is worth 3 points.
- Give 1 point for each correct fix that keeps the other tests green. This part is worth 3 points.
- Give 1 point for a test that catches the silent bug.
- Subtract 1 point for each correct line that you reported as a bug without a failing input.

| Points | Reading |
|---|---|
| 9 to 10 | You found all three bugs, and you compared the code with the contract as well as with the tests. |
| 6 to 8 | You probably fixed what the tests showed and missed the silent bug. Practice reading the assumptions against each function. |
| 0 to 5 | Practice tracing `ba` with `k = 1` by hand, and test every variant on an input with ties. |
