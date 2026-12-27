# m016 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `longest_subarray_with_sum`, line 41. The code keeps the latest cut for each prefix sum, and it needs the earliest one.

- **What is wrong:** The assignment `cut_at[prefix] = end` overwrites the stored position whenever a prefix sum repeats. For a fixed end, the longest subarray starts at the earliest matching cut. The overwritten map gives the shortest one.
- **Minimal input:** `longest_subarray_with_sum([0, 0], 0)` returns 1. The right output is 2, because the whole list adds up to 0.
- **Caught by:** `LongestTests.test_examples` and `LongestTests.test_zeros_extend_the_answer` catch it. `AdversarialTests.test_many_repeated_prefix_sums` and `RandomizedTests.test_signed_values_against_brute_force` catch it too.
- **Fix:** Store a position only the first time that a prefix sum appears.

```diff
-        cut_at[prefix] = end
+        cut_at.setdefault(prefix, end)
```

- **Why an LLM makes this mistake:** The counting version updates its map on every step, and the model copies that shape. A plain assignment is also the most common way to write to a dictionary. The error stays hidden when all values are positive, because no prefix sum repeats then.

**Bug 2:** `count_subarrays_divisible_by`, line 54. The code leaves out the cut before the first element.

- **What is wrong:** `accumulate(nums)` starts at the first value, so the prefix sum 0 for zero elements is missing. The function then misses every divisible subarray that starts at index 0. The formula `c * (c - 1) / 2` is correct, but it receives a group that is one too small.
- **Minimal input:** `count_subarrays_divisible_by([0], 7)` returns 0. The right output is 1, because 0 is a multiple of 7.
- **Caught by:** `DivisibleTests.test_example`, `DivisibleTests.test_zero_and_negative_multiples_count` and `DivisibleTests.test_one_divides_everything` catch it. `AdversarialTests.test_values_beyond_64_bits`, `AdversarialTests.test_divisor_larger_than_every_sum` and `RandomizedTests.test_signed_values_against_brute_force` catch it too.
- **Fix:** Start the prefix sums at 0.

```diff
-    remainders = Counter(prefix % k for prefix in accumulate(nums))
+    remainders = Counter(prefix % k for prefix in accumulate(nums, initial=0))
```

- **Why an LLM makes this mistake:** The loop version shows the first cut as the visible entry `{0: 1}`. The model rewrites the loop as a short expression with `Counter` and `accumulate`, and that entry has no place in the new form. The docstring still explains the pairs correctly, so the code looks finished.

**Bug 3:** `count_subarrays_with_sum_nonnegative`, lines 80 to 83. The early return for a negative `k` runs before the check of the values.

- **What is wrong:** `question.md` says that a negative value in `nums` raises `ValueError`, and it makes no exception for a negative `k`. The candidate returns 0 for a negative `k` before it looks at the values. The caller gets a wrong count for an input that the function must reject.
- **Minimal input:** `count_subarrays_with_sum_nonnegative([-1], -1)` returns 0. The right behavior is a `ValueError`. The returned count is also false as a number, because `[-1]` does add up to -1.
- **Caught by:** silent: no existing test catches it. `NonnegativeTests.test_negative_value_is_rejected` always uses `k = 1`, and `NonnegativeTests.test_negative_target_gives_zero` uses a list without negative values. No test combines the two rules.
- **Fix:** Remove the early return. `_count_at_most` already returns 0 for a negative limit, so a negative `k` still gives 0 for a valid list.

```diff
     _require_int(k)
-    if k < 0:
-        return 0
     if any(value < 0 for value in nums):
         raise ValueError("every value must be zero or positive")
```

- **Why an LLM makes this mistake:** An early return for an easy case looks like a safe speedup, and models often put such returns at the top of a function. Each rule is present in the code, so a quick check against the list of rules passes. Only the order of the two rules is wrong.

This test method catches Bug 3. Add it to `NonnegativeTests`.

```python
    def test_negative_value_is_rejected_for_a_negative_target(self):
        for nums, k in (([-1], -1), ([2, -3], -1), ([1, -1, 1], -5)):
            with self.subTest(nums=nums, k=k), self.assertRaises(ValueError):
                count_subarrays_with_sum_nonnegative(nums, k)
```

**Code that is correct:** `count_subarrays_with_sum` has no bug. It looks up before it inserts, and it starts with the entry `{0: 1}`. The helper `_count_at_most` is also correct for values that are zero or positive.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 3 without help. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
