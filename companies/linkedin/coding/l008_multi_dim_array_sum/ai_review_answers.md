# l008 AI review answers

The candidate has 3 planted bugs. Existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `sum_kd_array`, line 79, treats an empty dimension list as an empty array.

- **What is wrong:** An array with zero dimensions holds one element, because the product of no sizes is 1. The guard `not sizes` returns 0 and never calls `get([])`. The function `arraySum` has the same fault because it calls `sum_kd_array`. The other three functions handle this case correctly, so the candidate also disagrees with itself.
- **Minimal input:** `dimensions = []`, and `get([])` returns 42.
- **Wrong output:** `sum_kd_array` returns 0.
- **Right output:** It returns 42.
- **Caught by:** `FullSumTest.test_no_dimensions_means_one_element` catches it. `RandomTest.test_against_brute_force` also catches it, because some random cases have no dimensions.
- **Fix:**

```diff
-    if not sizes or 0 in sizes:
+    if 0 in sizes:
         return 0
```

- **Why an LLM makes this mistake:** A guard such as `if not items: return 0` opens a large share of array code, and it is usually right. The model adds it from habit and does not check what an empty size list means in this problem.

**Bug 2:** `_indices_at`, line 63, multiplies by the wrong axis when it builds the strides.

- **What is wrong:** The stride of an axis is the number of elements that one step on that axis skips. It equals the product of the sizes of all later axes. The code multiplies by the size of the axis itself, so each factor is off by one axis. Position 0 always decodes correctly, and so does every position when all sizes are equal. A quick check on a 2 by 2 array therefore passes. The function `sum_positions` uses this helper, and `sum_with_workers` calls `sum_positions`.
- **Minimal input:** `dimensions = [2, 3]`, `values = [1, 2, 3, 4, 5, 6]`, `start = 2`, `stop = 3`.
- **Wrong output:** The strides are `[2, 1]`, so position 2 becomes the indices `[1, 2]`, and `sum_positions` returns 6. On the same array, `sum_with_workers` with 3 workers returns 15.
- **Right output:** The strides are `[3, 1]`, so position 2 becomes `[0, 2]`, and `sum_positions` returns 3. The sum with 3 workers is 21.
- **Caught by:** `PositionsTest.test_every_range_of_small_arrays` catches it directly. Eight more tests fail through the two functions: `test_source_example`, `test_two_by_two_by_three`, `test_size_one_in_each_place`, `test_worker_counts`, `test_against_brute_force`, `test_threads_do_not_share_an_index_list`, `test_range_that_starts_inside_with_thousands_of_axes` and `test_large_first_axis_then_sizes_of_one`.
- **Fix:**

```diff
-        strides[axis] = strides[axis + 1] * sizes[axis]
+        strides[axis] = strides[axis + 1] * sizes[axis + 1]
```

- **Why an LLM makes this mistake:** The correct line looks uneven, because the left side uses `axis` and both factors on the right use `axis + 1`. The wrong line resembles the common suffix product pattern, where each entry includes its own element.

**Bug 3:** `sum_with_workers`, line 152, can run more reads at once than `workers` allows.

- **What is wrong:** The chunk size is rounded down, so a remainder creates extra ranges. The pool then gets one thread per range, and the limit is lost. The sum is still right, so the fault does not show in the return value. For example, 6 elements and 4 workers give 6 ranges and up to 6 reads at once. The number of threads can reach `2 * workers - 1`. This matters because the limit protects a slow remote service.
- **Minimal input:** `dimensions = [3]`, every element is 1, `workers = 2`, and each `get` takes 50 milliseconds.
- **Wrong output:** The sum is 3, but 3 reads are in progress at the same time.
- **Right output:** The sum is 3, and at most 2 reads are in progress at any time.
- **Caught by:** silent: no existing test catches it. The test `test_reads_overlap_in_time` checks only that two reads can overlap. No test checks the upper limit.
- **Fix:**

```diff
-    with ThreadPoolExecutor(max_workers=len(ranges)) as pool:
+    with ThreadPoolExecutor(max_workers=min(workers, len(ranges))) as pool:
```

- **A better balanced fix:** The reference solution makes `parts = min(workers, count)` ranges with the cuts `count * part // parts`. The number of ranges then never exceeds `workers`, and their lengths differ by at most 1.
- **Why an LLM makes this mistake:** Cutting a range with `range(0, count, chunk)` is a common pattern, and "one thread per chunk" reads naturally beside it. The model assumes that the number of chunks equals `workers`, which holds only for some inputs.

This test catches the silent bug. Add it to `WorkersTest` in `test_solution.py`, which already imports `threading` and `time`.

```python
    def test_reads_never_exceed_the_worker_limit(self):
        lock = threading.Lock()
        active = peak = 0

        class CountingArray:
            def get(self, indices):
                nonlocal active, peak
                with lock:
                    active += 1
                    peak = max(peak, active)
                time.sleep(0.05)
                with lock:
                    active -= 1
                return 1

        self.assertEqual(sum_with_workers(CountingArray(), [3], 2), 3)
        self.assertLessEqual(peak, 2)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a concrete failing input with the wrong and the right result.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it with a test of the read limit. |
| 6 to 7 | This is a passing result. You fixed both bugs that the tests show, and you may have missed the worker limit. |
| 3 to 5 | This result is borderline. You probably followed the failing tests and did not check the code against the statement. |
| 0 to 2 | Practice this card again after you review strides and the zero-dimension case. |

Take away 1 point for each false claim that you did not withdraw after testing it. The recursive function documents its call depth, and that is a limit you may mention, but it is not a planted bug.
