# u127 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch all three, so this card has no silent bug. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_index_by_value`, seen through `balanced_prefix_string`, `balanced_prefix_windows` and `count_aligned_steps` | 26 | yes |
| 2 | `balanced_prefix_string_low_memory` | 86 | yes |
| 3 | `_scan`, seen through `balanced_prefix_string_with_repeats` | 101 | yes |

**Bug 1:** `_index_by_value`, line 26, checks only the upper end of the range.

- **What is wrong:** The code rejects a value above `n`, but it accepts zero and negative values. For the value 0, `index_of[value - 1]` is `index_of[-1]`, which is the last slot of the table. Python writes there without an error, so 0 takes the place of the value `n`.
- **Minimal input:** `balanced_prefix_string([0])` returns `"1"`, and it must raise `ValueError`. The tests use `[0, 1]`. For that list the function returns `"11"`, and `balanced_prefix_windows` returns `[(1, 1), (0, 1)]`. The input `[-5, 1]` raises `IndexError`, which is also the wrong result. The input `[-1, 1]` does raise `ValueError`, but only by luck, because -1 lands in the slot of the value 1 and the code reports a duplicate.
- **Caught by:** `PermutationTests.test_invalid_values`, for the input `[0, 1]` with both functions. `LightTests.test_invalid_values` catches it too, because `count_aligned_steps` uses the same check.
- **Fix:** Check both ends of the range before the table is used.

```diff
-        if value > n:
+        if not 1 <= value <= n:
             raise ValueError(f"value {value} is out of range for length {n}")
```

- **Why an LLM makes this mistake:** The model expects an index that is too large to fail, so it guards against that case. It forgets that a negative index is legal in Python.

**Bug 2:** `balanced_prefix_string_low_memory`, line 86, tests the value that was just absorbed. It should test the largest value in the window.

- **What is wrong:** The window of size `k` holds 1 to `k` exactly when its maximum is `k`. The maximum may have entered the window at an earlier step. The code compares only the newest value with `k`, so it can miss a valid block. It can also accept a window that already holds a value larger than `k`.
- **Minimal input:** `balanced_prefix_string_low_memory([1, 3, 2])` returns `"100"`, and the right output is `"101"`. The value 3 enters at size 2 and the value 2 enters at size 3. The input `[1, 4, 3, 2]` shows both errors. It returns `"1010"`, and the right output is `"1001"`.
- **Caught by:** `PermutationTests` catches it in `test_examples`, `test_one_at_either_edge`, `test_blocks_that_end_at_the_edges`, `test_every_small_permutation`, `test_random_permutations`, `test_a_swap_changes_only_the_characters_between_the_two_values` and `test_large`.
- **Fix:** Keep the running maximum of the window.

```diff
     left = right = start
+    largest = 1
     bits = ["1"]
     for k in range(2, n + 1):
@@
-        bits.append("1" if absorbed == k else "0")
+        largest = max(largest, absorbed)
+        bits.append("1" if largest == k else "0")
```

- **Why an LLM makes this mistake:** The model pictures a window that takes in the values in the order 1, 2, 3 and so on. In that picture the newest value is always the maximum. The picture holds for inputs such as `[5, 3, 1, 2, 4]`, where every character is `1`.

**Bug 3:** `_scan`, line 101, lets the left end of the duplicate-free window move backward.

- **What is wrong:** `unique_from` must never decrease. When a value repeats, the code sets `unique_from` from the last index of that value alone. If a more recent pair of equal values already pushed the limit further right, the new limit is too small. The later sum test does not always save the result, because a block with repeats can have the same sum as 1 to `m`.
- **Minimal input:** `balanced_prefix_string_with_repeats([1, 4, 2, 2, 2, 4])` returns `"100100"`, and the right output is `"100000"`. At the last entry the limit is 4, because of the repeated 2. The repeated 4 then moves it back to 2. The block `[2, 2, 2, 4]` passes, because its sum is 10, the same as 1 + 2 + 3 + 4. No list of five or fewer entries fails.
- **Caught by:** `RepeatTests.test_every_small_list` and `RepeatTests.test_random_lists`. The hand-written examples in `RepeatTests` all pass.
- **Fix:** Keep the larger of the old limit and the new one.

```diff
         if value in last_index:
-            unique_from = last_index[value] + 1
+            unique_from = max(unique_from, last_index[value] + 1)
         last_index[value] = right
```

- **Why an LLM makes this mistake:** This is the well-known sliding-window code for a substring without repeated characters, and the `max` is the part that people most often drop. The short version reads naturally, and it works on most small inputs.
- **Useful extra test:** The random tests catch this bug, but a named test explains it better. Add this method to `RepeatTests`. It fails on the original candidate and passes on the reference solution.

```python
    def test_an_older_repeat_does_not_reopen_the_window(self):
        solve = balanced_prefix_string_with_repeats
        self.assertEqual(solve([1, 4, 2, 2, 2, 4]), "100000")
        self.assertEqual(solve([4, 2, 2, 2, 4, 1]), "100000")
```

**Correct code that can look wrong:** Do not count these as bugs.

- `lo` starts at `len(p)` and `hi` starts at -1. That is right, because the first index replaces both of them.
- `balanced_prefix_string_low_memory` does not look for repeated values. That is right, because the caller promises distinct values.
- The low memory function takes the right neighbor when the two neighbors compare equal. That is right, because distinct values can never tie. Both sides equal `beyond` only when the window already covers the whole array, and the loop has ended by then.
- `_scan` resets `peak` to 1 at every 1. That is right, because a valid block holds exactly one 1.
- `left` can be negative in `_scan`. That is right, because `unique_from` is at least 0, so the next check skips that case.
- `count_aligned_steps` adds a comparison to an integer. That is right, because Python counts `True` as 1 and `False` as 0.
- `balanced_prefix_string_with_repeats` scans the reversed list too. That is right, because one scan finds only the blocks whose maximum is not to the left of their 1.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate explained why each fix is right and did not stop at a green test run.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because its smallest failing input has six entries.
- **0 to 4 points:** This is not a pass yet. Practice stating what must stay true in each loop before you run the tests.
- **Bonus:** Add 1 point for a named test that isolates Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
