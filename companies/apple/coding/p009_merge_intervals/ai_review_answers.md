# p009 AI review answer key

Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `merge_intervals_in_range`, line 49, loses data when two intervals have the same start.

- **What is wrong:** The array keeps one end for each start, and the code overwrites that end each time. The last interval with a given start wins, even when an earlier one was longer.
- **Minimal input:** `merge_intervals_in_range([[1, 5], [1, 3]], 5)`
- **Wrong output:** `[[1, 3]]`
- **Right output:** `[[1, 5]]`
- **Caught by:** `MergeIntervalsInRangeTest.test_cases` (the case "same start, longest first") and `MergeIntervalsInRangeTest.test_random_against_brute_force`. Source example 1 does not show the bug, because its longer interval comes last.
- **Fix:**

  ```diff
  -        end_by_start[start] = end
  +        end_by_start[start] = max(end_by_start[start], end)
  ```

- **Why an LLM makes this mistake:** Plain assignment is the usual way to fill a lookup table, and it looks complete. The sorted version needs no special care for equal starts, so the model does not notice that the array version does.

**Bug 2:** `merge_half_open`, lines 87 to 91, returns intervals that hold no point.

- **What is wrong:** When the end is not included, `[5, 5]` is empty and must be dropped. The loop has no check for `start == end`, so an empty interval that lies outside the open block starts a block of its own.
- **Minimal input:** `merge_half_open([[5, 5]])`
- **Wrong output:** `[[5, 5]]`
- **Right output:** `[]`
- **Caught by:** `MergeHalfOpenTest.test_empty_intervals_are_dropped` and `MergeHalfOpenTest.test_random_against_brute_force`.
- **Fix:**

  ```diff
       for start, end in sorted(_validate(interval) for interval in intervals):
  +        if start == end:
  +            continue
           if merged and start < merged[-1][1]:
  ```

- **Why an LLM makes this mistake:** The model treats the variant as a change from `<=` to `<` in the base function. That edit handles touching intervals, which is the rule that the example shows. The rule about empty intervals appears only in the assumptions section, and the model drops it without saying so.

**Bug 3:** `merge_sorted_stream`, lines 110 and 115, changes the caller's data.

- **What is wrong:** The open block is the caller's own list, because the code stores `interval` itself. When a later interval extends the block, `current[1] = ...` writes into the input. The yielded pair is also the caller's list, so a later edit of the result changes the input too. The statement says that the functions do not change the caller's list or its pairs.
- **Minimal input:** `intervals = [[1, 2], [2, 5]]`, followed by `list(merge_sorted_stream(intervals))`
- **Wrong output:** The return value `[[1, 5]]` is correct, but `intervals` is now `[[1, 5], [2, 5]]`.
- **Right output:** The return value is `[[1, 5]]`, and `intervals` is still `[[1, 2], [2, 5]]`.
- **Second symptom:** `list(merge_sorted_stream([(1, 2), (2, 5)]))` raises `TypeError`, because a tuple does not allow item assignment. The type hint accepts any sequence, so the right output is `[[1, 5]]`.
- **Caught by:** silent: no existing test catches it. The only input-safety test covers `merge_intervals`. The stream tests check the yielded pairs, and none of them looks at the input afterward or passes tuples that must merge.
- **Fix:** Build a new list in both places.

  ```diff
           if current is None:
  -            current = interval
  +            current = [start, end]
           elif start <= current[1]:
               current[1] = max(current[1], end)
           else:
               yield current
  -            current = interval
  +            current = [start, end]
  ```

- **Why an LLM makes this mistake:** The name `interval` is already in scope and has the right shape, so reusing it reads well. The returned values are correct, and the aliasing shows up only when someone looks at the input again.

This test method catches Bug 3. Add it to `MergeSortedStreamTest`.

```python
def test_stream_does_not_change_the_input(self):
    intervals = [[1, 2], [2, 5], [9, 9]]
    result = list(merge_sorted_stream(intervals))
    self.assertEqual(result, [[1, 5], [9, 9]])
    self.assertEqual(intervals, [[1, 2], [2, 5], [9, 9]])
    result[1][1] = 99
    self.assertEqual(intervals[2], [9, 9])
```

**Missing tests:** The suite needs an input-safety test for every function, and it needs a stream test that merges tuples. The functions `merge_intervals`, `merge_intervals_in_range`, `merge_with_gap` and `merge_half_open` already build new lists, so they would pass such tests.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with both the wrong and the right output.
- Give 1 point for a correct and minimal fix.

Take away 1 point for each correct piece of code that the candidate reports as a bug and changes.

- **8 to 9 points:** This is a strong result. The candidate found the silent bug and did not rely on the test run alone.
- **5 to 7 points:** This is a passing result. The candidate usually fixed both bugs that the tests show and missed the silent one, or found it without a proof.
- **0 to 4 points:** This result needs more practice. Read the assumptions section again and check each function against every line of it.
