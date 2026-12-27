# g013 AI review card: answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## Bug 1: the run-array method never extends the run on the right

**Bug 1:** `longest_with_one_change_bounds`, lines 47 to 52. The loop considers two edits at each index `i`. It can extend the run that ends at `i-1`, and it can bridge both runs when `nums[i-1] <= nums[i+1]`. It never considers setting `nums[i]` to `nums[i+1]` so that the run starting at `i+1` grows by one. When the bridge is blocked, the best block often starts at the edited element itself, and the code misses it. The bug also reaches `longest_with_one_change` and `longest_strict_one_change_int`, because both call this function.

**Failing input:** `longest_with_one_change([2, 0, 1])` returns `2`, and `longest_with_one_change_bounds([2, 0, 1])` returns `(0, 2)`. The right answer is `3` with bounds `(0, 3)`, because overwriting the `2` with `0` gives `[0, 0, 1]`. The test input `[9, 1, 2, 3]` returns `3` and should return `4`.

**Caught by:** `TestEdgeCases.test_edit_at_ends`, `TestEdgeCases.test_bridge_blocked`, `TestRandomized.test_base_against_brute`, and `TestRandomized.test_variants_against_brute` (through the strict integer reduction).

**Fix:**

```diff
         if i > 0:
             # Overwrite nums[i] with nums[i-1] to extend the run ending at i-1.
             candidates.append((i - left[i - 1], i + 1))
+        if i < n - 1:
+            candidates.append((i, i + 1 + right[i + 1]))
         if 0 < i < n - 1 and nums[i - 1] <= nums[i + 1]:
```

**Why an LLM makes this mistake:** The model thinks of the edit as "fixing the dip" and scans left to right, so it reaches for the run behind the current index first. The bridge case looks like it already covers the right side, and the cases at the left edge of the array are easy to forget. The reported example `[1, 0, 3, 4, 5, 2, 3]` still passes, because its best block uses the bridge.

## Bug 2: the constant-space scan checks the edited element's old value

**Bug 2:** `longest_with_one_change_o1`, line 83. To extend a block whose edit sits at `i-1`, the scan must compare `nums[i]` with the value that `i-1` now holds. The `edit1` state sets that value to `nums[i-2]`, so the right test is `nums[i-2] <= nums[i]`. The candidate reuses `fits`, which compares `nums[i]` with the old value `nums[i-1]`. That old value was overwritten, so the test can accept an element that is smaller than the edited value.

**Failing input:** `longest_with_one_change_o1([1, 2, 0, 0])` returns `4`. The right answer is `3`. The scan edits index 2 from `0` to `2`, which gives `[1, 2, 2]`, and then it accepts the last `0` because the old value `0` is not greater than it. The block `[1, 2, 2, 0]` is not non-decreasing. On the reported example `[1, 0, 3, 4, 5, 2, 3]` the scan returns `6` where the answer is `5`.

**Caught by:** `TestExamples.test_reported_example`, `TestEdgeCases.test_bridge_blocked`, `TestRandomized.test_base_against_brute`, and `TestRandomized.test_large_input_runs_fast`.

**Fix:**

```diff
-        if i >= 2 and fits:
+        if i >= 2 and nums[i - 2] <= nums[i]:
             extend_edit1 = edit1 + 1
         else:
             extend_edit1 = 2
```

**Why an LLM makes this mistake:** The model reasons about states but reads values straight from the input array. The input array never changes, so the model forgets that the state `edit1` stands for a different value at `i-1`. The variable `fits` is already computed one line above, and reusing it looks like a tidy simplification.

## Bug 3: the strict k-edit follow-up ignores the integer rule

**Bug 3:** `longest_with_k_changes`, lines 158 to 160. With `strict=True` the candidate keeps the raw values and switches to `bisect_left`, which computes the longest strictly increasing subsequence. That count is right only when the new values may be real numbers. The problem says the edits are integers, so an edited element needs an integer strictly between its kept neighbors. Neighbors such as 2 and 3 leave no room. The reference shifts each value by its index (`nums[i] - i`) and then solves the non-decreasing case with `bisect_right`.

**Failing input:** `longest_with_k_changes([1, 2, 2, 3], 1, strict=True)` returns `4`. The right answer is `3`, because one integer edit cannot fit strictly between 1 and 2 or between 2 and 3. The input `[1, 9, 2, 3]` with `k = 1` also returns `4` where the answer is `3`. That array is the one that `test_strict_int` pins at `3` for the single-edit strict function.

**Caught by:** silent: no existing test catches it. `TestVariants.test_k_changes` and `TestRandomized.test_k_changes_against_brute` call the function only with the default `strict=False`.

**Fix:**

```diff
-    arr = list(nums)
+    arr = _shift_by_index(nums) if strict else list(nums)
     n = len(arr)
-    place = bisect_left if strict else bisect_right
+    place = bisect_right
```

After this fix `bisect_left` is unused, so drop it from the import line.

**Missing test:** Add this method to `TestVariants` in `test_solution.py`. It fails on the candidate and passes on the reference solution. It needs `import random` and the `brute_one_change` helper, which the test file already has.

```python
    def test_k_changes_strict(self):
        # One integer edit cannot fit strictly between 1 and 2 or between 2 and 3.
        self.assertEqual(longest_with_k_changes([1, 2, 2, 3], 1, strict=True), 3)
        self.assertEqual(longest_with_k_changes([1, 9, 2, 3], 1, strict=True), 3)
        self.assertEqual(longest_with_k_changes([1, 9, 3, 4], 1, strict=True), 4)
        rng = random.Random(31)
        for _ in range(300):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(0, 8))]
            self.assertEqual(
                longest_with_k_changes(nums, 1, strict=True),
                brute_one_change(nums, strict=True),
                nums,
            )
```

**Why an LLM makes this mistake:** "Use `bisect_left` for strictly increasing" is the standard rule for the longest increasing subsequence, and the model applies it out of habit. That rule assumes the kept elements are compared with each other only. Here the edited elements must also take integer values between their neighbors, and the model drops that rule. The default `strict=False` path is correct, so every test that the model or the suite writes for the common case passes.

## Scoring

**Scoring:** Count one point for each bug that you found, proved with a concrete input and the right expected output, and fixed. Add half a point for each correct "what test was missing" answer, including the new test for Bug 3.

1. **3 bugs:** strong hire signal. You read the code against the specification and did not stop when the tests went green.
2. **2 bugs:** lean hire. Most people who stop at two find Bugs 1 and 2 because the tests point at them, and they miss Bug 3 because the suite passes once those two are fixed.
3. **1 bug:** lean no hire. You probably fixed whichever test failed first and did not review the rest.
4. **0 bugs:** no hire for this round.

A bug that you name without a failing input, or fix without explaining the cause, earns half credit at most. Bug 3 is the one that separates a careful reviewer from someone who relies on the test suite.
