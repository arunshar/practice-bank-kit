# l020 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. The original fails 13 of the 46 existing tests.

**Bug 1:** `_next_distinct`, line 30. The backward loop never visits index 0.

- **What is wrong:** `range(len(values) - 2, 0, -1)` stops at index 1, because the end of a range is not included. The entry for index 0 therefore keeps its starting value of 1, even when `values[1]` equals `values[0]`. After the search finishes with the first copy of the smallest value, it tries the second copy at the same depth and builds the same combinations again. The error appears only when the smallest value is repeated. It affects both `unique_combinations` and `unique_combinations_few_answers`.
- **Failing input:** `unique_combinations([1, 1], 1)` returns `[[1], [1]]`. The right answer is `[[1]]`. On the first example of `question.md`, the code lists `[1,2,5]` and `[1,7]` twice.
- **Caught by:** `test_source_example_one`, `test_equal_values_can_share_a_combination` and `test_random_against_brute_force`, each in both `TestUniqueCombinations` and `TestFewAnswers`. Four more tests catch it: `TestUniqueCombinations.test_largest_source_limits`, `TestAdversarial.test_every_short_list`, `TestAdversarial.test_all_partitions_of_thirty` and `TestAdversarial.test_many_equal_copies`.
- **Fix:**

```diff
-    for i in range(len(values) - 2, 0, -1):
+    for i in range(len(values) - 2, -1, -1):
```

- **Why an LLM makes this mistake:** A backward range that includes index 0 needs the odd-looking end value -1. The model often writes 0, because it reads as "go down to 0". The second example of `question.md` still passes, because its smallest value appears only once.

**Bug 2:** `min_largest_part_sum`, line 160. The binary search starts below the largest number.

- **What is wrong:** The lower bound is the average part sum. No answer can be below the average, but the answer also cannot be below the largest single number. When the limit is smaller than some number, `fits` still places that number in a part of its own and does not report a failure. The search then accepts a limit that no real split can meet.
- **Failing input:** `min_largest_part_sum([1, 5], 2)` returns 3. The right answer is 5, because the number 5 must sit in some part. The call `min_largest_part_sum([4, 1, 6, 3], 4)` returns 4, and the right answer is 6.
- **Caught by:** `TestMinLargestPartSum.test_examples`, `TestMinLargestPartSum.test_random_against_brute_force` and `TestAdversarial.test_split_with_large_numbers`.
- **Fix:** The docstring should name the new lower bound as well.

```diff
-    low, high = total // parts, total
+    low, high = max(numbers), total
```

- **Why an LLM makes this mistake:** The average is a true lower bound, and it looks tighter and smarter than the maximum. The model does not check the hidden condition of the greedy helper, which is only valid when every number fits within the limit. A fix inside `fits` that returns `False` when a value exceeds the limit is also correct.

**Bug 3:** `combinations_with_reuse`, line 107, with the cache on `_search_with_reuse`, line 85. Callers share one mutable result.

- **What is wrong:** `lru_cache` stores a reference to the list of lists, and every call with the same values and target returns that same object. If one caller changes its result, all later callers get the changed data.
- **Failing input:** Run `first = combinations_with_reuse([2, 3], 6)` and then `first[0].append(99)`. The next call `combinations_with_reuse([2, 3], 6)` returns `[[2, 2, 2, 99], [3, 3]]`. The right answer is `[[2, 2, 2], [3, 3]]`.
- **Caught by:** silent: no existing test catches it. `test_result_lists_are_independent` covers only the two functions without reuse, and it checks only the lists inside one result.
- **Fix:** Copy the outer list and the inner lists. Removing the cache is also a correct fix.

```diff
-    return _search_with_reuse(tuple(sorted(set(candidates))), target)
+    found = _search_with_reuse(tuple(sorted(set(candidates))), target)
+    return [list(combination) for combination in found]
```

- **Why an LLM makes this mistake:** Adding `lru_cache` is a common one-line speedup, and it is safe for numbers and strings. The model converts the arguments to a tuple because the cache demands hashable keys. Nothing demands that the return value be immutable, so the model does not think about it.
- **Missing test:** Add this method to `TestReuse` in `test_solution.py`.

```python
def test_results_are_independent_between_calls(self):
    first = combinations_with_reuse([2, 3], 6)
    first[0].append(99)
    first.append([6])
    self.assertEqual(combinations_with_reuse([2, 3], 6), [[2, 2, 2], [3, 3]])
```

The test changes both an inner list and the outer list, so a fix that copies only one level still fails.

**Code that is correct:** These parts look unusual, but they are not bugs.

- `_search` stops a depth when `values[i] > remaining`. The list is sorted, so every later value is too large as well.
- `count_unique_combinations` goes through the sums upward. This is safe, because it reads from `ways` and writes to the separate list `updated`.
- The search with `reach` tests `reach[i + 1]`, because the element at index `i` is spent once it is chosen.
- `combinations_with_reuse` is not affected by Bug 1, because `set` removes the repeated values first.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a concrete failing input with the wrong and right results.
- Give 1 point for a small fix that keeps all other tests green.
- Take away 1 point for each correct part that you reported as a bug.

| Score | Meaning |
| --- | --- |
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 5 to 7 | You found the bugs that the tests show. Practice asking what a second call or a second caller would see. |
| 0 to 4 | Repeat the card after a few days. Trace each helper by hand on a list of two elements. |
