# m031 AI review answers

The candidate has three planted bugs, and the tests catch all three. The third one shows up only as a slow test, so it is easy to misread as a slow machine. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `longest_run_bounds`, line 43, does not apply the tie rule.

- **What is wrong:** The code replaces the best run only when a new run is strictly longer. When two runs tie, the first one that the loop meets wins. The loop goes over a set, and set order is arbitrary, so the winner need not have the smallest first value. The docstring promises the smallest first value.
- **Minimal input:** `longest_run_bounds([8, 1])` returns `(8, 8)` in CPython. The right output is `(1, 1)`.
- **Input from the statement:** `longest_run_bounds([9, 1, 8, 2])` returns `(8, 9)`. The right output is `(1, 2)`.
- **Not every tie fails:** `longest_run_bounds([3, 1])` returns the right pair, `(1, 1)`, because CPython happens to visit 1 first. One passing tie does not clear the code.
- **Also affected:** `longest_run_members` builds its list from these bounds, so `longest_run_members([9, 1, 8, 2])` returns `[8, 9]`. The right output is `[1, 2]`.
- **Caught by:** `TestLongestRunBounds.test_examples`, `TestLongestRunBounds.test_tie_goes_to_smallest_first_value` and `TestLongestRunBounds.test_random_against_brute_force`. `TestLongestRunMembers.test_tie_and_single` and `TestLongestRunMembers.test_random_against_brute_force` catch it too. The tests for `longest_consecutive_run` still pass, because a tie does not change the length.
- **Fix:**

```diff
-        if length > best_length:
+        if best is None or length > best_length or (
+            length == best_length and first < best[0]
+        ):
             best = (first, last)
             best_length = length
```

- **Why an LLM makes this mistake:** The base problem returns only a length, and a strict comparison is correct there. A model extends that well-known loop to return bounds and keeps the comparison. Small sets of small integers often come out in sorted order, so a quick check can look right.

**Bug 2:** `longest_ordered_run`, lines 80 and 81, skips every repeated value.

- **What is wrong:** The code stores a result for the first copy of a value and ignores later copies. A later copy can end a longer run, because `value - 1` may have arrived since the first copy.
- **Minimal input:** `longest_ordered_run([2, 1, 2])` returns 1. The right output is 2, from the 1 and the second 2.
- **Input from the statement:** `longest_ordered_run([3, 1, 2, 4, 3])` returns 2. The right output is 3, from 1, 2, 3.
- **Caught by:** `TestLongestOrderedRun.test_examples` and `TestLongestOrderedRun.test_random_against_brute_force`. The test `test_repeated_early_value_does_not_shorten_run` passes on the bug, because the repeated 1 in that input adds nothing.
- **Fix:**

```diff
         _check_int(value)
-        if value in best_ending:
-            continue
         best_ending[value] = best_ending.get(value - 1, 0) + 1
```

- **Why the fix is safe:** The stored result for `value - 1` never decreases. The newest result for `value` is therefore at least as long as the old one, and it may replace it.
- **Why an LLM makes this mistake:** In the base problem and in `RunTracker`, a repeated value adds nothing. A model carries that rule into the variant where position matters, and the rule is false there.

**Bug 3:** `RunTracker.add`, line 69, scans every stored length on each call.

- **What is wrong:** `max(self._length_at.values())` takes time proportional to the number of distinct values so far. One `add` costs $O(n)$, and $n$ calls cost $O(n^2)$. The docstring promises $O(1)$ expected time for each call. A repeated value also pays for the full scan. The returned lengths are correct.
- **Minimal input:** Add the values 0 to 29,999 in order to one tracker. The last call returns the right length, 30,000, but the loop took about 5.2 seconds in one local run. The fixed version took about 0.01 seconds. At 10,000 values the candidate took about 0.6 seconds, so three times the input took about nine times as long. The wrong output here is the running time, and the right output is the same lengths in linear expected total time.
- **Caught by:** only `TestRunTracker.test_tracker_stays_fast_with_many_values` catches it. `TestAdversarial.test_tracker_joins_many_pairs` uses 1,999 distinct values and has no time limit, so it stays green. The other timed tests cover only `longest_consecutive_run`.
- **Fix:**

```diff
         self._length_at: Dict[int, int] = {}
+        self._best = 0
@@
             self._length_at[value + right] = length
-        return max(self._length_at.values())
+            self._best = max(self._best, length)
+        return self._best
```

- **Why an LLM makes this mistake:** The merge step is the well-known hard part, and the model gets it right. The last line is one short expression, so its cost is easy to miss. The model then describes the cost of the merge and forgets the return line.
- **The test that catches it:** This method of `TestRunTracker` fails on the candidate and passes after the fix. Every returned length is right, and only the time limit fails.

```python
    def test_tracker_stays_fast_with_many_values(self):
        size = 20000
        tracker = RunTracker()
        begin = time.perf_counter()
        for value in range(size):
            self.assertEqual(tracker.add(value), value + 1)
        self.assertLess(time.perf_counter() - begin, 1.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the function and the cause.
- Give 1 point for proof, which means a concrete input with the actual and the expected result. For Bug 3, a timing at two sizes or a count of scanned entries is enough.
- Give 1 point for a correct small fix that keeps the other tests green.
- A score of 8 or 9 is strong, and it must include the slow `add`, found by reading the code. A score of 5 to 7 is a pass with gaps. A score of 4 or less means you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug without a failing input. The nested loop in `longest_run_bounds` is linear, because it walks only from run starts. The out-of-date lengths inside a run in `RunTracker` are harmless, because the code reads lengths only at run ends and an old length is never too large.
