# b010 AI review answers

Do not read this file before you try `ai_review.md`. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The functions `search_rotated_with_duplicates` and `search_rotated_two_step` have no planted bug of their own.

**Bug 1:** `search_rotated`, line 23, uses a strict comparison to decide which half is sorted.

- **What is wrong:** `mid` rounds down, so `mid == left` whenever the range has one or two elements. Then `nums[left] < nums[mid]` is false, and the code treats the right half as sorted. For a range such as `[3, 1]` that is not true, so the code can throw away the half that holds the target.
- **Minimal input:** `search_rotated([3, 1], 1)` returns `-1`. The right output is `1`.
- **Caught by:** `TestDistinct.test_two_elements`. The tests `test_pivot_at_either_end`, `test_negative_and_large_values`, `test_every_rotation_and_target_up_to_length_9` and `test_random_against_brute_force` in the same class also fail.
- **Fix:**

```diff
-        if nums[left] < nums[mid]:
+        if nums[left] <= nums[mid]:
```

- **Why an LLM makes this mistake:** The values are distinct, so a strict comparison looks natural. The equal case comes from two equal indexes, and it is easy to forget that. The prompt's own example `[4,5,6,7,0,1,2]` with target `0` still returns `4`, so a quick check does not show the bug. The next function in the same file has the correct `<=`, and comparing the two functions is a fast way to find this bug.

**Bug 2:** `find_rotation_start`, line 81, removes the last element without checking whether the drop is there.

- **What is wrong:** When `nums[mid] == nums[right]`, the code always reduces `right` by one. This is safe when you want the minimum value, because an equal copy stays in the range. The task asks for the index where the original list starts. If `nums[right - 1] > nums[right]`, then `right` is that index and the code discards it.
- **Minimal input:** `find_rotation_start([1, 1, 3, 1])` returns `0`. The right output is `3`, because the original list is `[1, 1, 1, 3]` and its first element is now at index 3.
- **Knock-on effect:** `first_index_with_duplicates` trusts this start index and searches a slice that is not sorted. For example, `first_index_with_duplicates([0, 0, 0, 1, 0, 0], 1)` returns `-1`, and the right output is `3`.
- **Caught by:** `TestRotationStart.test_examples`. The tests `TestRotationStart.test_every_small_list`, `TestAdversarial.test_target_run_wraps_around_both_ends` and `TestDuplicates.test_every_small_list` also fail.
- **Fix:**

```diff
         elif nums[mid] < nums[right]:
             right = mid
+        elif nums[right - 1] > nums[right]:
+            return right
         else:
             # Equal values give no direction, so drop the last element.
             right -= 1
```

- **Why an LLM makes this mistake:** The well-known problem "find the minimum in a rotated array with duplicates" uses exactly this loop. The model recalls that loop and returns the index in place of the value. These two indexes can differ when the minimum value sits at both ends of the list, as it does in `[1,1,3,1]`.

**Bug 3:** `_search_sorted_slice`, line 112, walks left one step at a time from the first match that it finds. The function `first_index_with_duplicates` calls it.

- **What is wrong:** The index is right, but the running time is not. A long run of the target makes the walk $O(n)$. The docstring of `first_index_with_duplicates` promises that the slice searches are $O(\log n)$. The rotation point can cost $O(n)$ with repeats, but this input shows that the walk is slow even when the rotation point is found quickly.
- **Minimal input:** Take `nums = [2] * n + [0, 1]` and target `2`. The output is `0`, which is correct, so count the element reads. The right column shows the reads after the fix. For small `n` the two versions read about the same number of elements, so the proof needs a large `n`.

  | n | reads by the candidate | reads after the fix |
  |---|---|---|
  | 8 | 12 | 13 |
  | 1024 | 534 | 34 |
  | 65536 | 32802 | 52 |

- **Caught by:** silent: no existing test catches it. `test_reads_grow_with_log_n` counts reads only for distinct values, so the walk never takes a step there. The tests with duplicates check only the index.
- **Fix:** Search for the first value that is at least the target, and check it once at the end.

```diff
-    low, high = left, right - 1
-    while low <= high:
+    low, high = left, right
+    while low < high:
         mid = low + (high - low) // 2
-        if nums[mid] == target:
-            while mid > left and nums[mid - 1] == target:
-                mid -= 1
-            return mid
         if nums[mid] < target:
             low = mid + 1
         else:
-            high = mid - 1
+            high = mid
+    if low < right and nums[low] == target:
+        return low
     return NOT_FOUND
```

- **Missing test:** Add this method to `TestAdversarial` in `test_solution.py`. It fails on the candidate and passes after the fix.

```python
    def test_first_index_stays_logarithmic_on_a_long_run(self):
        n = 1 << 16
        nums = CountingList([2] * n + [0, 1])
        self.assertEqual(first_index_with_duplicates(nums, 2), 0)
        self.assertLessEqual(nums.reads, 8 * 18)
```

- **Why an LLM makes this mistake:** The model writes the familiar exact-match search and then adds a short loop to reach the first copy. The result is right on every small example. The binary search around the loop makes the function look logarithmic, so the docstring repeats that claim.

**How the bugs interact:** Fix all three. If you fix only Bug 3, `TestDuplicates.test_random_against_brute_force` starts to fail as well. The lower-bound search needs a sorted slice, and Bug 2 gives it an unsorted one. For example, `first_index_with_duplicates([0, 0, 0, 1, 0], 1)` then returns `-1`, and the right output is `3`. The new failure comes from Bug 2, so the change for Bug 3 is still correct.

| Version | Failing test methods, out of 25 | Missing test above |
|---|---|---|
| Candidate as given | 9 | fails |
| Only Bug 1 fixed | 4 | fails |
| Only Bug 2 fixed | 5 | fails |
| Only Bug 3 fixed | 10 | passes |
| Bugs 1 and 2 fixed | 0 | fails |
| All three fixed | 0 | passes |

The table counts test methods. The runner's summary line counts every failing subtest, so its numbers are different.

**Scoring:** Give each bug up to 3 points, for a total of 9. Give one point for finding it and naming the line, one point for a failing input with the expected and actual output, and one point for a correct fix with a reason. For Bug 3, a read count or a clear timing argument is the failing evidence.

- **8 to 9 points:** This is a strong result. You found the silent bug and proved it, which means that you checked the promises in the docstrings and did not stop when the tests passed.
- **5 to 7 points:** This is a passing result. You probably fixed both bugs that the tests catch. Practice checking the running time of each helper function.
- **3 to 4 points:** This is a borderline result. You probably fixed what the test output pointed to, but you gave no small input or no reason.
- **0 to 2 points:** Repeat the question from `question.md` first, and then try this card again.

Take away one point for each change that breaks correct code, such as rewriting `search_rotated_with_duplicates` without a failing input.
