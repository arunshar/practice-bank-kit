# w010 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `min_runtime_any_order`, line 79, ignores `measured_from_start`.

- **What is wrong:** The function accepts the flag but never reads it. It always uses `cooldown + 1` as the frame length. When the cooldown runs from the start, two starts of the same type need a distance of only `max(cooldown, 1)`.
- **Minimal input:** `min_runtime_any_order("AA", 1, measured_from_start=True)` returns 3. The right output is 2, because the tasks can start at 0 and 1.
- **Caught by:** `AnyOrderTests.test_measured_from_start` and `AnyOrderTests.test_random_against_all_orders` catch it directly. `AnyOrderTests.test_best_order_on_longer_inputs` also catches it, because it compares this value with a simulated order. That test keeps failing after this fix until Bug 2 is fixed too.
- **Fix:**

```diff
-    frame_length = cooldown + 1
+    frame_length = max(cooldown, 1) if measured_from_start else cooldown + 1
```

- **Why an LLM makes this mistake:** The formula with `cooldown + 1` is the well-known answer to a popular practice problem. The model recalls it as a whole and does not adapt it to the extra flag. The flag stays in the signature, so the function looks complete.

The function `best_order` does not read the flag either, and that is correct. The right construction is optimal for both time models. A reviewer who reports that as a bug should be asked for a failing input.

**Bug 2:** `best_order`, line 107, deals the remaining tasks over the frames in the wrong direction.

- **What is wrong:** The code deals from the first frame forward. When a type wraps from the last frame to the first one, the next type can start in the middle. A later copy can then sit one column further left than the earlier copy, so their distance is one too small.
- **Minimal input:** `best_order("AAABCCD", 2)` returns `"ABCACDA"`. The two C tasks are only 2 apart, but they need a distance of 3. That order takes 8 seconds, and the smallest total is 7. With the fix, the function returns `"ACDABCA"`, which takes 7 seconds. Other orders that take 7 seconds are also right.
- **Caught by:** `AnyOrderTests.test_every_small_mix_of_counts_reaches_the_bound` and `AnyOrderTests.test_best_order_on_longer_inputs`.
- **Fix:** Deal from the last frame back to the first. A type that wraps around then moves one column to the right, which is safe.

```diff
-            frames[slot % len(frames)].append(kind)
+            frames[-1 - slot % len(frames)].append(kind)
```

- **Why an LLM makes this mistake:** Forward round-robin is the default pattern, and it works on every small example in the statement. The direction matters only when a type wraps around, and the model states that the order is optimal without checking that case.

**Bug 3:** `fixed_order_starts`, line 40, has a hidden quadratic step.

- **What is wrong:** The code rebuilds the whole `ready_at` dictionary for every task. The rebuild costs one step per type that is still cooling down. With many types and a long cooldown, the total work is $O(nk)$ for $k$ types, and that is $O(n^2)$ when all types differ. The module docstring promises linear time, and the statement asks for about one million tasks. The returned values are correct.
- **Minimal input:** Use a string of 20,000 different characters with a cooldown of 1,000,000,000. The output 20,000 is right in both versions. The candidate took between 7 and 14 seconds in our runs, and the fixed version took about 0.004 seconds. Doubling the length made the candidate about four times slower.
- **Caught by:** This bug is silent: no existing test catches it. The large test uses at most four types, so each rebuild is very small.
- **Fix:** Remove the rebuild. An expired entry can then stay in the dictionary, so the start time needs a `max`. Removing only the first line would create a new bug, because an old entry could give a start time in the past.

```diff
-        # Keep only the types that are still cooling down, to bound the memory.
-        ready_at = {k: ready for k, ready in ready_at.items() if ready > worker_free}
-        start = ready_at.get(kind, worker_free)
+        start = max(worker_free, ready_at.get(kind, worker_free))
```

If memory must stay bounded for a stream, keep a queue of (ready time, type) pairs and remove expired entries from its front. Each entry then enters and leaves the queue once.

- **Why an LLM makes this mistake:** A dictionary comprehension is one short line, so its cost is easy to miss. The model adds it to answer the question about memory and keeps the claim of linear time from the simple version.

This test method catches the bug. Add it to `FixedOrderTests`, where `time` is already imported:

```python
    def test_many_types_with_a_long_cooldown_stay_fast(self):
        count = 20_000
        tasks = "".join(chr(0x10000 + i) for i in range(count))
        begin = time.perf_counter()
        self.assertEqual(fixed_order_runtime(tasks, 10**9), count)
        self.assertLess(time.perf_counter() - begin, 2)
```

**Missing tests:** The suite needs a speed test with many types and a long cooldown. A small fixed example for `best_order`, such as `"AAABCCD"` with cooldown 2, would also make a failure easier to read than the random tests do.

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for a proof with an input, the wrong output and the right output. For Bug 3, a timing that grows about four times when the length doubles counts as proof.
- Give 1 point for a correct fix that adds no new bug.

A score of 8 or 9 is strong, and it requires finding the silent bug. A score of 5 to 7 is a pass, and it usually means that both failing-test bugs were found and fixed. A score below 5 means that the review needs more practice. Subtract 1 point for each correct line that is reported as a bug without a failing input.
