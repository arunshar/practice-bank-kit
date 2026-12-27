# b004 AI review answers

Do not read this file before your timed attempt at [ai_review.md](ai_review.md).

The candidate has 3 planted bugs. Five existing test methods fail at the start. The summary line reports 8/21 because the runner counts each failing subtest separately.

| Bug | Function | Kind | Existing tests |
|---|---|---|---|
| 1 | `_coalesce`, reached from `merge_sorted_ranges` | shared state | caught |
| 2 | `_validate_sorted` | wrong ordering for ties | caught |
| 3 | `merge_sorted_ranges_in_place` | hidden quadratic step | silent |

`merge_ranges` is correct. It copies every interval before the scan, and it never calls `_validate_sorted`.

**Bug 1:** `_coalesce`, line 43 (`merged.append(interval)`), is reached from `merge_sorted_ranges`, line 57.

- **What is wrong:** The helper stores the interval object that it receives and later changes its end. `merge_ranges` passes fresh copies, so it is safe. `merge_sorted_ranges` passes the caller's own intervals, so the merge changes the caller's data. The result also shares inner lists with the input, which assumption 2 forbids for the base function and the tests forbid for this one.
- **Minimal input:** `data = [[1, 3], [2, 6]]`, then `merge_sorted_ranges(data)`.
- **Wrong output:** The return value `[[1, 6]]` is right, but `data` is now `[[1, 6], [2, 6]]`.
- **Right output:** The return value is `[[1, 6]]`, and `data` is still `[[1, 3], [2, 6]]`.
- **Second symptom:** `merge_sorted_ranges([(1, 3), (2, 6)])` raises `TypeError`, because a tuple does not allow item assignment. The right output is `[[1, 6]]`.
- **Caught by:** `MergeSortedRangesTest.test_listed_cases` (8 subtests) and `MergeSortedRangesTest.test_result_does_not_share_the_input`.
- **Fix:**

```diff
-            merged.append(interval)
+            merged.append(list(interval))
```

- **Why an LLM makes this mistake:** It writes the main function first, where the copies hide the problem. Then it reuses the helper for the variant and does not check again who owns the lists. The type hint `Iterable[list[int]]` on the helper is a clue, because the variant passes a `Sequence[Sequence[int]]`.

**Bug 2:** `_validate_sorted`, line 32 (`current < previous`).

- **What is wrong:** Python compares two lists item by item, so a tie on the start is decided by the end. The contract in assumption 8 says that only the starts must not decrease, and that the ends of equal starts may be in any order. The check therefore rejects valid input. Both sorted functions call it.
- **Minimal input:** `merge_sorted_ranges([[1, 9], [1, 2]])`. The in-place function fails on the same list.
- **Wrong output:** `ValueError: intervals must be sorted by start`.
- **Right output:** `[[1, 9]]`.
- **Caught by:** `test_listed_cases` (the subtest "equal starts, long end first") and `test_random_against_brute_force`, in both `MergeSortedRangesTest` and `MergeSortedRangesInPlaceTest`.
- **Fix:**

```diff
-    if any(current < previous for previous, current in pairwise(intervals)):
+    if any(current[0] < previous[0] for previous, current in pairwise(intervals)):
```

- **Why an LLM makes this mistake:** The short form `current < previous` reads like the sentence "the list is sorted". The usual examples have different starts, so the short form passes all of them. The error message says "sorted by start", which makes the line look correct.

**Bug 3:** `merge_sorted_ranges_in_place`, line 72 (`del intervals[index]`).

- **What is wrong:** Deleting one item from the middle of a list moves every later item one place to the left. When most intervals merge, the loop does this about n times, so the function takes O(n²) time. Its own module docstring promises O(n). The returned values are always correct.
- **Minimal input:** `[[k, k + 1] for k in range(n)]`, where every interval touches the next one. For n = 4 the input is `[[0, 1], [1, 2], [2, 3], [3, 4]]`.
- **Wrong output:** The list becomes `[[0, 4]]`, which is right, but the three deletions move 2 + 1 + 0 = 3 items. In general they move (n - 1)(n - 2)/2 items, which is 1,997,001 for n = 2,000.
- **Right output:** The list becomes `[[0, n]]` after O(n) work, with one slice deletion at the end.
- **Measured time:** One run on one laptop gave 0.36, 1.45 and 5.70 seconds for n = 50,000, 100,000 and 200,000. The time grows by about four when n doubles. The reference in `solution.py`, which also uses a write index, took about 0.03 seconds for n = 200,000.
- **Caught by:** silent: no existing test catches it. The only large test, `test_large_input`, calls `merge_ranges`.
- **Fix:** Use a write index and cut the tail once.

```diff
-    index = 0
-    while index < len(intervals):
-        start, end = intervals[index]
-        if index > 0 and start <= intervals[index - 1][1]:
-            previous = intervals[index - 1]
-            intervals[index - 1] = [previous[0], max(previous[1], end)]
-            del intervals[index]
-        else:
-            intervals[index] = [start, end]
-            index += 1
+    write = 0  # intervals[:write] holds the merged answer so far
+    for read in range(len(intervals)):
+        start, end = intervals[read]
+        if write > 0 and start <= intervals[write - 1][1]:
+            previous = intervals[write - 1]
+            intervals[write - 1] = [previous[0], max(previous[1], end)]
+        else:
+            intervals[write] = [start, end]
+            write += 1
+    del intervals[write:]
```

- **Why an LLM makes this mistake:** "In place" suggests deleting items from the list, and `del` looks like a constant-time step. The move happens inside the list type in fast C code, so small tests show no delay.
- **Test that catches it:** This method counts the moved items, so it does not depend on the speed of the machine. Add it to `MergeSortedRangesInPlaceTest`.

```python
    def test_in_place_work_is_linear(self):
        class ShiftCountingList(list):
            """A list that counts the items moved by each single-item removal."""

            shifted = 0

            def __delitem__(self, key):
                if isinstance(key, int):
                    self.shifted += len(self) - 1 - key % len(self)
                super().__delitem__(key)

            def pop(self, index=-1):
                self.shifted += len(self) - 1 - index % len(self)
                return super().pop(index)

        count = 2_000
        intervals = ShiftCountingList([k, k + 1] for k in range(count))
        merge_sorted_ranges_in_place(intervals)
        self.assertEqual(list(intervals), [[0, count]])
        self.assertLessEqual(intervals.shifted, 2 * count)
```

**Other tests worth adding:** Pass tuples to `merge_sorted_ranges`, because the existing tuple tests cover only the other two functions.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** You found the bug and named the function and the line.
- **1 point:** You proved it with a concrete input, the wrong output and the right output. For bug 3, a count of moved items or a timing at two sizes is a proof.
- **1 point:** Your fix is correct and small, and it breaks no other test.

Read the total this way:

- **8 to 9 points:** This is a strong review. You found the silent bug and proved it.
- **5 to 7 points:** This is a passing review. You probably fixed both bugs that the tests catch, and you missed the cost of `del` or did not prove it.
- **0 to 4 points:** Repeat the card after a few days. Check the code against each assumption in question.md, one at a time.

Subtract 1 point for each correct line that you reported as a bug without a failing input. Bugs 1 and 2 are easier because the test output points to them, so finding bug 3 shows the most about your review skill.
