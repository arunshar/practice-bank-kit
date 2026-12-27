# m006 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_select`, lines 118 to 121, ignores extra copies of the pivot. `kth_largest_guaranteed` depends on this function.

- **What is wrong:** The code splits the values into larger and smaller lists, and both comparisons are strict. Every copy of the pivot is therefore left out of both lists. The code then assumes that exactly one value was left out. When the pivot appears more than once, the target index moves too far down the smaller list.
- **Minimal input:** `kth_largest_guaranteed([5] * 11, 2)` raises `IndexError`. The right output is 5. The list needs at least 11 values, because shorter lists are sorted directly.
- **Input with a wrong value:** `kth_largest_guaranteed([3, 6, 6, 3, 4, 6, 3, 4, 4, 1, 1], 5)` returns 3. The right output is 4, because the order is 6, 6, 6, 4, 4, 4, 3, 3, 3, 1, 1.
- **Caught by:** `BaseContract.test_random_against_brute_force`, `BaseContract.test_medium_sizes_against_sorting`, `SmallAndExtremeCases.test_every_position_at_sizes_nine_to_sixteen` and `AmountOfWork.test_hard_input_orders`.
- **Fix:**

```diff
+        equal_count = len(values) - len(larger) - len(smaller)
         if target < len(larger):
             values = larger
-        elif target == len(larger):
+        elif target < len(larger) + equal_count:
             return pivot
         else:
-            target -= len(larger) + 1
+            target -= len(larger) + equal_count
             values = smaller
```

- **Why an LLM makes this mistake:** Many textbook versions of selection assume that all values are different, and there the pivot takes exactly one position. A model can copy that arithmetic next to a strict three-way split, and the two pieces do not fit together.

**Bug 2:** `KthLargestStream.__init__`, line 146, stores a list that is not a min-heap.

- **What is wrong:** `heapq.nlargest` returns a list ordered from largest to smallest. `add` treats `self._heap[0]` as the smallest kept value, but at the start it is the largest one. The code keeps the right values in the wrong order.
- **Minimal input:** `KthLargestStream(2, [1, 2]).add(0)` returns 2. The right output is 1.
- **Input from the statement:** `KthLargestStream(3, [5, 1]).add(4)` returns 4. The right output is 1.
- **Caught by:** `Stream.test_example`, `Stream.test_initial_longer_than_k_and_unchanged` and `Stream.test_random_against_brute_force`.
- **Fix:**

```diff
         self._heap: List[int] = heapq.nlargest(k, initial)
+        heapq.heapify(self._heap)
```

- **Why an LLM makes this mistake:** The function lives in the `heapq` module and selects the right values, so its result looks like a heap. The code also reads well, and it is correct when `initial` is empty or `k` is 1.

**Bug 3:** `kth_largest_distinct`, line 96, takes quadratic time.

- **What is wrong:** `value not in unique` scans a list, and the scan happens once per input value. The function takes $O(n \cdot d)$ time for $d$ different values, which is $O(n^2)$ when all values differ. The docstring promises $O(n)$ expected time. The returned values are correct.
- **Minimal input:** `kth_largest_distinct(list(range(40000)), 1)` returns the right value, 39999, but it took about 7.3 seconds in one local run. The fixed version took about 0.01 seconds. At 20,000 values the candidate took about 1.8 seconds, so doubling the input made it about four times slower. The wrong output here is the running time, and the right output is the same value in linear expected time.
- **Caught by:** silent: no existing test catches it. `AmountOfWork.test_hard_input_orders` counts comparisons, but it checks only the four functions in `SAME_CONTRACT`. The tests for the distinct version use at most 25 values.
- **Fix:**

```diff
-    unique: List[int] = []
-    for value in nums:
-        if value not in unique:
-            unique.append(value)
-    return kth_largest_in_place(unique, k)
+    return kth_largest_in_place(list(set(nums)), k)
```

- **Why an LLM makes this mistake:** The loop is a common way to remove duplicates while keeping the first-seen order. That order has no use here. The membership test is one short expression, so its cost is easy to miss.
- **Missing test:** Add this method to `SmallestAndDistinct` in `test_solution.py`. It uses the `CountedInt` helper that the file already has. It fails on the candidate and passes after the fix.

```python
    def test_distinct_work_is_linear(self):
        size = 3000
        nums = [CountedInt(value) for value in range(size)]
        CountedInt.count = 0
        CountedInt.budget = 100 * size
        self.assertEqual(int(kth_largest_distinct(nums, 1)), size - 1)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the function and the cause.
- Give 1 point for proof, which means a concrete input with the actual and the expected result. For Bug 3, a timing at two sizes or a count of comparisons is enough.
- Give 1 point for a correct small fix that keeps the other tests green.
- A score of 8 or 9 is strong, and it must include the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug without a failing input. The quickselect partition, the one-pass heap and the `k` check are correct.
