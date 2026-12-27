# b035 AI review answers

Do not read this file before you finish the review in `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `smallest_balanced_block_constant_space`, lines 92 to 94. The sliding step gives the wrong sign to the element that leaves the suffix.

- **What is wrong:** The code computes one sign from `start` and uses it for both `nums[start]` and `nums[start + k]`. The suffix was built with the sign of each original index, so `nums[start + k]` must leave with the sign of `start + k`. The two signs agree when `k` is even and differ when `k` is odd. The first start is always tested correctly, and every later start is unreliable for odd `k`.
- **Minimal input:** `smallest_balanced_block_constant_space([0, 5], 1)`
- **Wrong output:** -1. The suffix starts at -5 and becomes -10 when it should become 0.
- **Right output:** 1. Deleting the 5 leaves `[0]`, and both sums are 0.
- **Caught by:** `TestExamples.test_examples_all_solvers`, three tests in `TestEdges` (`test_one_element_left`, `test_negative_values` and `test_large_values_are_exact`), and all four tests in `TestRandomAgainstBruteForce`. `TestConstantSpaceReads` still passes, because it uses an even `k`.
- **Fix:**

```diff
-            sign = _sign(start)
-            left += sign * nums[start]
-            right -= sign * nums[start + k]
+            left += _sign(start) * nums[start]
+            right -= _sign(start + k) * nums[start + k]
```

- **Why an LLM makes this mistake:** Sliding-window code usually treats the entering and leaving elements alike, and sharing one variable looks like a tidy simplification. The result is right for every even `k`, so a quick trace with `k = 2` supports it.

**Bug 2:** `shortest_balanced_block`, line 122. Ties go to the largest start.

- **What is wrong:** The loop visits starts from right to left, and `<` replaces the best block only when the new one is strictly shorter. The first block found at a given length is the rightmost one, so it stays. The docstring and `question.md` both say that the smallest start wins.
- **Minimal input:** `shortest_balanced_block([0, 0])`
- **Wrong output:** `(1, 1)`
- **Right output:** `(0, 1)`. Both blocks of length 1 are valid, and start 0 is smaller.
- **Caught by:** `TestShortestBlock.test_tie_goes_to_smallest_start`, `TestShortestBlock.test_random` and `TestRandomAgainstBruteForce.test_every_small_array`. The last test also fails because of Bug 1, so it turns green only after both fixes. `TestShortestBlock.test_known` still passes, because its inputs have no ties.
- **Fix:**

```diff
-            if end is not None and (best is None or end - start < best[1]):
+            if end is not None and (best is None or end - start <= best[1]):
```

- **Why an LLM makes this mistake:** Strict `<` keeps the first winner, which is the smallest start in the usual left-to-right scan. This scan runs from right to left because the map must hold ends to the right of `start`. The model reverses the loop and keeps the familiar comparison.

**Bug 3:** `smallest_balanced_block`, line 69. The option `allow_full_deletion=False` drops the last legal start for every `k`.

- **What is wrong:** With the flag off, the code scans `range(n - k)` and never tests start `n - k`. For `k = n` this gives an empty scan and the right answer of -1. For `k < n` the last start is a normal block that touches the right end, and the flag must not affect it.
- **Minimal input:** `smallest_balanced_block([0, 5], 1, allow_full_deletion=False)`
- **Wrong output:** -1
- **Right output:** 1. The block at the right end leaves `[0]`, so this is not a full deletion. The call with the default flag returns 1.
- **Caught by:** silent: no existing test catches it. The two inputs with `k < n` in `TestEdges.test_flag_changes_only_full_deletion` have their answers before the last start, and every other test with the flag off uses `k = n` or an invalid `k`.
- **Fix:**

```diff
-    stop = n - k + 1 if allow_full_deletion else n - k
-    return next(_iter_balanced_starts(nums, k, stop), NOT_FOUND)
+    if k == n and not allow_full_deletion:
+        return NOT_FOUND
+    return next(_iter_balanced_starts(nums, k, n - k + 1), NOT_FOUND)
```

- **Test that catches it:** Add this method to `TestEdges`. The reference solution passes it.

```python
    def test_flag_off_still_checks_the_last_start(self):
        for nums, k in [([0, 5], 1), ([4, 4, 1], 1), ([2, 2, 5, 7], 2)]:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(
                    smallest_balanced_block(nums, k, allow_full_deletion=False),
                    len(nums) - k,
                )
```

- **Why an LLM makes this mistake:** The model thinks of the case `k = n`, where the only start is 0, and removes it by making the range one shorter. The one-line conditional works for that case and looks compact. The model does not ask what the shorter range does for all other values of `k`.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** The reviewer names the right line and says what is wrong.
- **1 point:** The reviewer proves it with a concrete input, the actual output and the expected output.
- **1 point:** The fix is small and correct, and the other tests stay green. For Bug 3, the reviewer must also add a test that fails before the fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a passing review. Usually the two failing functions were explained well, and the flag was missed. |
| 3 to 4 | The reviewer followed the red tests but did not read the code closely. |
| 0 to 2 | Repeat the card after you review the parity rule and the constant-space follow-up in `solution.md`. |

Subtract 1 point for each correct piece of code that the reviewer reports as a bug and changes without proof.
