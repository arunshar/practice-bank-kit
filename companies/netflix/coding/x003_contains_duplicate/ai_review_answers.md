# x003 AI review answers

This is the answer key for [ai_candidate.py](ai_candidate.py). Do not read it before you finish the review. The candidate has three planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `has_nearby_duplicate`, lines 63 to 68. The window drops its oldest item too late.

- **What is wrong:** The code looks for a match first and removes the expired item afterwards. When it checks position `j`, the window still holds the item at `j - index_diff - 1`, which is one position too far away. The function therefore behaves as if the limit were `index_diff + 1`.
- **Minimal input:** `has_nearby_duplicate([4, 4], 0)` returns `True`. The right answer is `False`, because two different positions are at least 1 apart. The example in the statement also fails: `has_nearby_duplicate([1, 2, 3, 1], 2)` returns `True`, and the right answer is `False`.
- **Caught by:** `DistanceTests.test_limit_is_inclusive`, `DistanceTests.test_zero_limit_matches_nothing`, `DistanceTests.test_random_against_brute_force`, `DistanceTests.test_agrees_with_zero_value_limit` and `BaseTests.test_largest_input`.
- **Fix:** Remove the expired item before the check.

```diff
     for j, item in enumerate(items):
+        if j > index_diff:
+            window.remove(items[j - index_diff - 1])
         if item in window:
             return True
         window.add(item)
-        if j > index_diff:
-            window.remove(items[j - index_diff - 1])
```

- **Why an LLM makes this mistake:** Two correct templates exist. One removes `items[j - index_diff - 1]` before the check, and the other removes `items[j - index_diff]` after the insert. A model can easily join the index from the first template to the order from the second. Each line looks familiar, so the mixture reads well.

**Bug 2:** `find_nearby_similar_pair`, lines 133 to 138. The function returns the first match that it meets and ignores the tie rule.

- **What is wrong:** The statement asks for the smallest `j` and then the largest `i`. The code returns at once when the same bucket holds a value, and otherwise it returns the first neighbor that matches. An older position in the same bucket can hide a newer position in a neighboring bucket. The yes or no answer stays right, so `has_nearby_similar_pair` hides the bug.
- **Minimal input:** `find_nearby_similar_pair([0, 4, 2], 2, 2)` returns `(0, 2)`. The right answer is `(1, 2)`.
- **Caught by:** `IntegerTests.test_pair_tie_prefers_largest_first_position`, `AdversarialTests.test_nearest_match_is_in_the_upper_bucket` and `IntegerTests.test_random_against_brute_force`.
- **Fix:** Look at all three buckets, and keep the largest position that matches.

```diff
-        if bucket in buckets:
-            return buckets[bucket], j
-        for neighbor in (bucket - 1, bucket + 1):
-            i = buckets.get(neighbor)
+        best = -1
+        for candidate in (bucket - 1, bucket, bucket + 1):
+            i = buckets.get(candidate)
             if i is not None and abs(nums[i] - value) <= value_diff:
-                return i, j
+                best = max(best, i)
+        if best >= 0:
+            return best, j
```

- **Partial fix to watch for:** Checking the neighbors before the same bucket is not enough, because both neighbors can match. For `[-1, 3, 1]` with limits 2 and 2, the lower neighbor holds position 0 and the upper neighbor holds position 1. The right answer is `(1, 2)`.
- **Why an LLM makes this mistake:** The well-known bucket solution returns only `True` or `False`, so it can stop at any match. A model that extends it to return positions often keeps the same early returns and drops the tie rule.

**Bug 3:** `has_similar_pair`, line 149. The function accepts booleans as integers.

- **What is wrong:** Assumption 8 says that this function raises `ValueError` for any value that is not an `int`, and that booleans are rejected too. In Python, `bool` is a subclass of `int`, so `isinstance(True, int)` is `True`. The other functions use the helper `_is_int`, which excludes booleans, but this one uses a plain `isinstance` check.
- **Minimal input:** `has_similar_pair([1, True], 0)` returns `True`. The right result is a `ValueError`.
- **Caught by:** silent: no existing test catches it. `ValidationTests.test_bad_input_without_index_limit` tries a float value and two bad limits, but it never tries a boolean value.
- **Fix:** Use the shared helper.

```diff
-    if not all(isinstance(value, int) for value in nums):
+    if not all(_is_int(value) for value in nums):
```

- **Why an LLM makes this mistake:** `isinstance(value, int)` is the usual way to write this check. A model often writes the last variant as a separate piece of code, so it forgets the helper and the rule that the helper enforces.

This test method catches the silent bug. Add it to `ValidationTests`:

```python
    def test_booleans_are_rejected_without_index_limit(self):
        for nums in ([1, True], [False, 5], [True]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                has_similar_pair(nums, 0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a small failing input with the expected output.
- Give 1 point for a correct fix that breaks nothing else. For Bug 3, the fix also needs a new test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug by reading the statement, and did not stop when the tests passed. |
| 5 to 7 | This is a solid review. The candidate fixed the bugs that the tests show, but may have missed the silent one. |
| 0 to 4 | More practice is needed. Read each function against the assumptions, one rule at a time. |

Take away 1 point for each correct piece of code that the candidate reports as a bug and changes without a failing input. For example, the bucket width `value_diff + 1` and the rounding of `//` for negative numbers are both correct.
