# s012 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `top_k_frequent_alternative` | 80, 82 and 83 | yes |
| 2 | `top_k_from_servers` | 177 | yes |
| 3 | `TopKStream.add` | 117 | no |

**Bug 1:** `top_k_frequent_alternative`, lines 80, 82 and 83, breaks ties in the wrong direction.

- **What is wrong:** The heap entry is `(count, value)`, and the heap removes its smallest entry. When two counts are equal, the entry with the smaller value is removed first, so the larger value stays. Assumption 2 says that the smaller value wins a tie for the last place. The bucket build follows that rule, so the two builds disagree.
- **Minimal input:** `top_k_frequent_alternative([7, 7, 4, 4], 1)` returns `[7]`, and the right output is `[4]`.
- **Caught by:** `test_own_examples`, `test_tie_for_last_place_prefers_smaller_value`, `test_zero_and_negative_values_in_a_large_tie` and the `test_random_against_brute_force` of `BaseProblemTest`.
- **Fix:** Store the negated value, so that a larger value counts as weaker.

```diff
         if len(heap) < k:
-            heapq.heappush(heap, (count, value))
+            heapq.heappush(heap, (count, -value))
         else:
-            heapq.heappushpop(heap, (count, value))
-    return sorted(value for _, value in heap)
+            heapq.heappushpop(heap, (count, -value))
+    return sorted(-negated for _, negated in heap)
```

- **Why an LLM makes this mistake:** The pair `(count, value)` is the common form of this heap, because the standard problem promises a unique answer and has no tie rule. The model writes the common form and does not check what the second field does in a tie.

**Bug 2:** `top_k_from_servers`, line 177, merges only the best `k` pairs of each server.

- **What is wrong:** A value can be just below the top `k` on every server and still have the highest total. Its partial counts are cut off before the merge, so the totals are too low. The statement asks for the exact answer over all parts together.
- **Minimal input:** `top_k_from_servers([[1, 1, 1, 9, 9], [2, 2, 2, 9, 9]], 1)` returns `[1]`, and the right output is `[9]`. The value 9 occurs four times in total, and the values 1 and 2 occur three times each.
- **Caught by:** `test_runner_up_on_every_server_wins` and the `test_random_against_brute_force` of `ServersTest`.
- **Fix:** Add every partial count, and rank only the totals. The docstring must change too, because it describes the wrong plan.

```diff
     for values in server_values:
-        for value, count in _rank(Counter(values).items(), k):
+        for value, count in Counter(values).items():
             totals[value] += count
```

  At a large scale, send all partial counts of a value to one owner, as `solution.py` does. Each owner may then cut its list to the top `k`, because its counts are final.

- **Why an LLM makes this mistake:** Merging local top lists is right for the largest numbers of a split data set, and that pattern is common. The model carries it over to counts, where one value has parts on many servers. The smaller network traffic also makes the plan sound like a good optimization.

**Bug 3:** `TopKStream.add`, line 117, applies the value range of the base problem to the stream.

- **What is wrong:** `_check_value` rejects every number outside -10000 to 10000. Assumption 5 gives that limit only to the base function and the second build. Assumption 9 says that variants 4 to 6 accept any integers, with no range limit. A valid stream therefore stops with an error.
- **Minimal input:** `TopKStream(1).add(10_001)` raises `ValueError`. The right behavior is to accept the number, and `top_k()` must then return `[10001]`.
- **Caught by:** silent: no existing test catches it. Every stream test uses numbers inside the range. The long stream test takes its numbers modulo 5,000.
- **Fix:** Remove the check.

```diff
     def add(self, num: int) -> None:
         """Add one number in amortized O(log k) time."""
-        _check_value(num)
         self._counts[num] = self._counts.get(num, 0) + 1
```

- **Why an LLM makes this mistake:** The helper already exists in the file, and more validation looks like more care. The model reuses it without going back to the assumption that lifts the limit for this variant.
- **Missing test:** Add this method to `StreamTest`. It fails on the candidate and passes after the fix.

```python
    def test_stream_accepts_integers_outside_the_base_range(self):
        stream = TopKStream(2)
        for num in [10_001, -50_000, 10_001]:
            stream.add(num)
        self.assertEqual(stream.top_k(), [10_001, -50_000])
```

  Similar tests for `SlidingTopK` and `top_k_from_servers` are also worth adding. The candidate passes those today.

**Correct code that can look wrong:** Do not count these as bugs.

- `top_k_frequent` creates `len(nums) + 1` buckets. That is right, because a value can occur `len(nums)` times. Its loop stops before index 0, and bucket 0 is always empty.
- `top_k_frequent` scans from the smallest chosen value to the largest one. That is right, because the range has at most 20,001 values.
- `TopKStream.add` returns early when `entry < self._heap[0]`. That is right, because the heap holds negated values, and the comparison therefore follows the tie rule.
- `TopKStream` keeps outdated heap entries for a while. That is right, because `add` removes them from the top and rebuilds the heap when it has more than `2 * k` entries.
- `SlidingTopK.add` removes a number only when the queue is longer than the window. That is right, because the new number is already in the queue.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
