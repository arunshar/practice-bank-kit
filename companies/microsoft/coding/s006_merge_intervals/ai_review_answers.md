# s006 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `merge_intervals` | 31 | yes |
| 2 | `overlapping_intervals` | 54 to 59 | yes |
| 3 | `_overlap_groups`, seen through both variants | 41 | no |

**Bug 1:** `merge_intervals`, line 31, puts the caller's own interval into the result.

- **What is wrong:** `sorted` returns a new outer list, but the inner lists are still the caller's. `merged.append(interval)` stores one of them, and line 29 then writes a new end into it. The input changes, and the output shares inner lists with it. Assumption 8 in `question.md` forbids both. The same line also crashes when the intervals are tuples and a merge is needed.
- **Minimal input:** Take `x = [[1,4],[2,6]]` and call `merge_intervals(x)`. The returned value `[[1,6]]` is right, but `x` is now `[[1,6],[2,6]]`. The right result leaves `x` as `[[1,4],[2,6]]`. With tuples, `merge_intervals(((4,5),(1,4)))` raises `TypeError`, and the right output is `[[1,5]]`.
- **Caught by:** `test_input_is_not_changed_or_shared` and `test_tuples_are_accepted_and_lists_returned`. The tests that compare only the returned value on lists miss it.
- **Fix:**

```diff
         else:
-            merged.append(interval)
+            merged.append(list(interval))
     return merged
```

- **Why an LLM makes this mistake:** Many published answers to this problem append the interval itself, because an online judge checks only the returned value. The call to `sorted` also makes the code look safe, although it copies only the outer list.

**Bug 2:** `overlapping_intervals`, lines 54 to 59, returns the originals in the order of the scan.

- **What is wrong:** Assumption 5 says that this function keeps the input order, so that the caller can match the answer to the input. The groups hold indices in order of start, and the code never restores the input order. The set of reported intervals is right, and only their order is wrong.
- **Minimal input:** `overlapping_intervals([[2,6],[1,3]])` returns `[[1,3],[2,6]]`, and the right output is `[[2,6],[1,3]]`. An input that is already sorted by start hides the bug.
- **Caught by:** `test_listed_originals`, `test_random_against_brute_force` and `test_tuples_are_accepted_and_lists_returned`. The last one also fails because of Bug 1, so it stays red until both are fixed.
- **Fix:**

```diff
-    return [
-        list(intervals[index])
+    kept = [
+        index
         for group in _overlap_groups(intervals)
         if len(group) > 1
         for index in group
     ]
+    return [list(intervals[index]) for index in sorted(kept)]
```

- **Why an LLM makes this mistake:** The other two functions do return their results sorted by start. The model carries that order over to the variant and does not state the order in the docstring. The rule for this one function appears only in the assumptions.

**Bug 3:** `_overlap_groups`, line 41, computes the largest end of the current group again for every interval.

- **What is wrong:** The call `max(intervals[i][1] for i in groups[-1])` reads every member of the last group. When all $n$ intervals fall into one group, the total work is $1 + 2 + \dots + (n-1)$, which is $O(n^2)$. The scan should take $O(n)$ after an $O(n \log n)$ sort, and the module docstring promises a single scan. The returned values are correct, so only the running time shows the problem.
- **Minimal input:** Use one large nested group, `[[k - 10000, 10000 - k] for k in range(10000)]`, which has the largest $n$ that the statement allows. The output is right, but `overlapping_intervals` took about 3 to 5 seconds in the runs made for this card. The fixed code took about 0.01 seconds. A count of reads does not depend on the machine. For 2,000 nested intervals the original reads the outer list 2,005,000 times, and the fixed code reads it 6,000 times.
- **Caught by:** silent: no existing test catches it. `test_large_input` has many intervals, but each group holds at most two of them. The largest group in the other tests has 401 members, which is too small to notice.
- **Fix:** Carry the largest end along with the scan.

```diff
     for index in order:
-        start = intervals[index][0]
-        if groups and start <= max(intervals[i][1] for i in groups[-1]):
+        start, end = intervals[index]
+        if groups and start <= reach:
             groups[-1].append(index)
+            reach = max(reach, end)
         else:
             groups.append([index])
+            reach = end
     return groups
```

- **Why an LLM makes this mistake:** The model changes the merge scan to store indices, and the running end is no longer in the list. A one-line `max` over the group restores the right value and reads well. The loop inside it is easy to miss, because it is a generator expression and not a nested `for` statement.
- **Missing test:** Add this method to `OverlapReportTest` in `test_solution.py`. It fails on the original candidate and passes on the reference solution. It counts reads, so it does not depend on the speed of the machine.

```python
    def test_one_large_group_takes_a_linear_number_of_reads(self):
        class CountingList(list):
            reads = 0

            def __getitem__(self, key):
                self.reads += 1
                return super().__getitem__(key)

        count = 2_000
        for function in (overlapping_intervals, overlapping_ranges):
            with self.subTest(function=function.__name__):
                intervals = CountingList([k, 2 * count - k] for k in range(count))
                function(intervals)
                self.assertLessEqual(intervals.reads, 10 * count)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_validate` tests `not start <= end`, which looks like a clumsy `start > end`. It is right, because the negated form also refuses NaN.
- The sort key uses only the start. That is right, because intervals with equal starts always share a point and `max` picks the largest end.
- `overlapping_ranges` takes the start from the first member of the group. That is right, because the members are in order of start.
- `overlapping_ranges` calls `max` over each group. That is right, because it happens once per group, so the total is $O(n)$.
- `overlapping_intervals` compares no pairs. That is right, because every member of a group with two or more members overlaps some other member.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. For Bug 3, a timing or a count of reads is the proof. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate checked the running time as well as the returned values.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice checking each function against the assumptions before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
