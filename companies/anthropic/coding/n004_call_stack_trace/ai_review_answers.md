# n004 AI review answers

Do not read this file before you finish the review in [ai_review.md](ai_review.md). Line numbers refer to the original `ai_candidate.py`.

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The candidate passes 37 of 41 tests.

## Bugs

**Bug 1:** `_timed_gaps`, line 184, loses ids that have an exclusive time of 0.

- **What is wrong:** The generator yields a gap only when time has passed, and it yields nothing after the last line. This suits `stack_durations`, which must skip states of length 0. It breaks `exclusive_times` (line 202), which learns about an id only from the gaps. The statement says that each id in the log appears in the result, even with 0.
- **Minimal input:** `exclusive_times(["x:start:4"])`
- **Wrong output:** `{}`
- **Right output:** `{"x": 0}`
- **Caught by:** `TimedTest.test_example_3` and `TimedTest.test_open_call_and_colons`.
- **Fix:** Yield every gap, add a final gap of 0, and skip the empty gaps only in `stack_durations`.

```diff
 # _timed_gaps
-            if stamp > last:
-                yield stamp - last, stack
+            yield stamp - last, stack
         _apply(stack, is_start, name)
         last = stamp
+    yield 0, stack

 # stack_durations
     for gap, open_calls in _timed_gaps(logs):
+        if gap == 0:
+            continue
         stack = tuple(open_calls)
```

- **Why an LLM makes this mistake:** It moves a filter into a shared helper because the code looks cleaner. The filter is right for one caller, and the model does not check the rule of the other caller again.

**Bug 2:** `merge_visible_frames`, line 324, compares each part with the previous sample only.

- **What is wrong:** All parts in a group must fit one full stack together. The relation "could be the same stack" does not carry over from pair to pair. A short part such as `g` fits both `a,g` and `b,g`, so it links two stacks that cannot be equal. The new part must be compared with the longest part of the group.
- **Minimal input:** `merge_visible_frames([["a", "g"], ["g"], ["b", "g"]])`
- **Wrong output:** `[(("a", "g"), 3)]`
- **Right output:** `[(("a", "g"), 2), (("b", "g"), 1)]`
- **Caught by:** `LeafTest.test_short_capture_does_not_link_two_stacks` and `LeafTest.test_random_fewest_groups`. Example 11 from the statement still passes.
- **Fix:** Compare with the longest part, and drop the variable `previous`.

```diff
-    previous: Stack = ()
     for raw_stack in visible:
         stack = _check_stack(raw_stack)
-        if groups and _may_be_same_stack(previous, stack):
+        if groups and _may_be_same_stack(groups[-1][0], stack):
             longest, count = groups[-1]
             groups[-1] = (max(longest, stack, key=len), count + 1)
         else:
             groups.append((stack, 1))
-        previous = stack
```

- **Why an LLM makes this mistake:** The statement says "join consecutive samples", and the usual pattern for that compares neighbors. The pattern is correct for equality, because equality is transitive. The model reuses it for a relation that is not transitive.

**Bug 3:** `_checked_samples`, line 72, skips the order check after a sample at time 0.

- **What is wrong:** The test `if last_ts and ...` treats the number 0 as "no earlier sample". A repeated or smaller timestamp directly after time 0 is accepted. The statement says that sample times strictly increase and that equal times raise `ValueError`. Every function that takes samples uses this helper, so all of them are affected.
- **Minimal input:** `samples_to_events([Sample(0, ["a"]), Sample(0, ["b"])])`
- **Wrong output:** `[Event("start", 0, "a"), Event("end", 0, "a"), Event("start", 0, "b")]`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. `SamplesTest.test_bad_samples` checks the order only after the times 1 and 2.
- **Fix:** Compare with `None`.

```diff
-        if last_ts and ts <= last_ts:
+        if last_ts is not None and ts <= last_ts:
```

- **Why an LLM makes this mistake:** `if value and ...` is a common short form for optional values, and it works for objects and non-empty strings. The model does not stop to ask whether 0 is a valid value here.
- **Missing test:** Add this method to `SamplesTest`.

```python
def test_timestamps_must_increase_after_time_zero(self):
    for second in (0, -1):
        samples = [Sample(0, ["a"]), Sample(second, ["b"])]
        with self.subTest(second=second):
            with self.assertRaises(ValueError):
                samples_to_events(samples)
            with self.assertRaises(ValueError):
                collapse_samples(samples, 5, 5)
```

## Scoring

**Scoring:** Give each of the 3 bugs up to 3 points, for 9 points in total.

- Give 1 point for naming the line that holds the bug and the rule that it breaks.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

Read the total like this:

- **8 to 9 points:** This is a strong result. You found the silent bug by reading, and you proved it.
- **5 to 7 points:** This is a fair result. You probably fixed what the tests showed and stopped there. Practice checking each assumption in the statement against the code.
- **0 to 4 points:** Do the card again after you review solution.md.

Take away 1 point for each correct piece of code that you report as a bug without a failing input. A full answer also names the missing test for time 0.
