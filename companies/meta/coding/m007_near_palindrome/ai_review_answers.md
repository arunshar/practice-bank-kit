# m007 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `can_be_palindrome_with_one_deletion`, lines 19 to 21. The code trusts a one-character peek at the first mismatch.

- **What is wrong:** When `s[left + 1] == s[right]`, the code commits to removing the left character and never tries the right one. Both peeks can match while only the right removal works. The peek sees one pair and cannot decide for the whole range.
- **Minimal input:** `can_be_palindrome_with_one_deletion("abbab")` returns `False`. The right output is `True`, because removing the last `b` leaves `"abba"`. No shorter string over the letters `a`, `b` and `c` fails.
- **Caught by:** `OneDeletionTest.test_only_one_side_works` catches it with `"cuppucu"`. Three tests in `RandomTest` also catch it: `test_small_against_all_subsets`, `test_every_short_string` and `test_near_palindromes`.
- **Fix:** Check both remaining ranges.

```diff
-            if s[left + 1] == s[right]:
-                return _is_palindrome(s, left + 1, right)
-            return _is_palindrome(s, left, right - 1)
+            return _is_palindrome(s, left + 1, right) or _is_palindrome(
+                s, left, right - 1
+            )
```

- **Why an LLM makes this mistake:** The peek looks like a neat way to avoid a second scan, and it passes the common examples such as `"abca"`. The model writes the greedy rule without an argument for why it is safe.

**Bug 2:** `can_be_palindrome_with_exactly_k_deletions`, line 54. The code drops the rule that `k` cannot be larger than the length.

- **What is wrong:** Spare deletions can be spent on middle characters only while characters remain. When `k > len(s)`, exactly `k` removals are impossible, but the at-most-k search still says yes.
- **Minimal input:** `can_be_palindrome_with_exactly_k_deletions("", 1)` returns `True`. The right output is `False`, because the string has no character to remove.
- **Caught by:** `ExactlyKDeletionsTest.test_k_near_length` catches it, and so does `RandomTest.test_small_against_all_subsets`.
- **Fix:** Test the length first.

```diff
-    return _fits_within(s, k)
+    return k <= len(s) and _fits_within(s, k)
```

- **Why an LLM makes this mistake:** The statement "exactly k is the same as at most k" is almost true, so the model reuses the earlier function. The docstring gives a correct reason for the usual case, and nobody asks where that reason stops.

**Bug 3:** `min_deletions_to_palindrome`, lines 41 to 43. The code restarts the whole search for every possible answer.

- **What is wrong:** `_fits_within(s, deletions)` already processes the totals 0, 1, 2 and so on up to its limit. The outer loop runs it again from zero for each new limit. The time grows to `O(n * (d + 1)^2)` in the worst case, where `d` is the answer. The docstring promises `O(n * (d + 1))`. The returned value is always correct, so only the cost is wrong.
- **Minimal input:** `min_deletions_to_palindrome("ab")` returns 1 in both versions. The candidate reads characters of `s` 4 times, and the fixed code reads them 2 times. The gap grows with the answer. For `"abcd"` the counts are 32 and 12. For 200 different characters the counts are 2,706,400 and 39,800.
- **Caught by:** silent: no existing test catches it. The existing tests call this function only on strings of at most 45 characters.
- **Fix:** Let the shared search return the total that worked, and call it once.

```diff
 def min_deletions_to_palindrome(s: str) -> int:
-    for deletions in range(len(s)):
-        if _fits_within(s, deletions):
-            return deletions
-    return len(s)
+    fewest = _fewest_within(s, len(s))
+    assert fewest is not None
+    return fewest

-def _fits_within(s: str, limit: int) -> bool:
+def _fewest_within(s: str, limit: int) -> int | None:
             if left >= right:
-                return True
+                return total
         reach = current
-    return False
+    return None
```

The two k functions then return `_fewest_within(s, k) is not None`. The exactly-k function also keeps the length check from Bug 2.

- **Why an LLM makes this mistake:** Reusing a yes-or-no helper in a loop is short and clearly correct. The model then states the running time of the known algorithm and does not derive the running time of the code it wrote.

This test method catches Bug 3. Add it to `MinDeletionsTest`. It counts character reads, so it does not depend on the speed of the machine.

```python
    def test_character_reads_stay_within_bound(self):
        class CountingStr(str):
            reads = 0

            def __getitem__(self, index):
                CountingStr.reads += 1
                return str.__getitem__(self, index)

        n = 200
        s = CountingStr("".join(chr(1000 + i) for i in range(n)))
        fewest = min_deletions_to_palindrome(s)
        self.assertEqual(fewest, n - 1)
        self.assertLessEqual(CountingStr.reads, 4 * n * (fewest + 1))
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs. For Bug 3, a read count or a timing comparison is the proof.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 3 without help. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
