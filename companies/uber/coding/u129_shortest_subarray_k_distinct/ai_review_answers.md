# u129 AI review answers

Do not read this file before your timed attempt at [ai_review.md](ai_review.md).

The candidate has 3 planted bugs, and the existing tests catch all of them. The line numbers refer to the original file.

| Bug | Function | Line | Kind |
|---|---|---|---|
| 1 | `shortest_good_bounds`, seen through `shortest_good_subarray` | 23 | the window shrinks only once per step |
| 2 | `count_good_subarrays`, seen through `count_exactly_k` | 59 | stale entry in a map |
| 3 | `ShortestGoodStream.push` | 82 | wrong order of the stored values |

**Bug 1:** `shortest_good_bounds`, line 23 (`if len(counts) >= k:`).

- **What is wrong:** One new value can make several starts good at once. The code records one window, drops one element and moves on. The shorter windows that end at the same place are never recorded.
- **Minimal input:** `shortest_good_subarray([1, 1, 2], 2)`.
- **Wrong output:** `3`. The function `shortest_good_bounds` returns `(0, 2)`.
- **Right output:** `2`, because `[1, 2]` at the end is good. The bounds are `(1, 2)`.
- **Caught by:** `BaseTests.test_examples`, `BaseTests.test_one_right_end_must_drop_several_elements`, `VariantTests.test_bounds`, `VariantTests.test_shorter_block_hides_behind_an_early_one`, `RandomTests.test_against_brute_force` and three more methods of `BaseTests`.
- **Fix:**

```diff
-        if len(counts) >= k:
+        while len(counts) >= k:
```

- **Why an LLM makes this mistake:** A known shortcut for the longest valid window uses `if`, because that window never needs to get smaller. The model carries the shortcut over to a shortest window, where every smaller window matters.

**Bug 2:** `count_good_subarrays`, line 59 (`distinct -= 1`).

- **What is wrong:** The code keeps its own counter `distinct`, and it raises the counter only when a value is missing from `counts`. When a value leaves the window, its entry stays in `counts` with the count 0. If the value comes back, the code thinks that it is already in the window, so `distinct` stays too small.
- **Minimal input:** `count_good_subarrays([1, 1], 1)`.
- **Wrong output:** `2`.
- **Right output:** `3`, because both single elements and the whole array are good.
- **Caught by:** `VariantTests.test_counts`, `VariantTests.test_a_value_that_returns_after_it_left_the_window`, `BaseTests.test_large_inputs` and `RandomTests.test_against_brute_force`.
- **Fix:** Delete the entry when the count reaches 0.

```diff
             if counts[outgoing] == 0:
+                del counts[outgoing]
                 distinct -= 1
```

- **Why an LLM makes this mistake:** Two correct designs exist. One uses the size of the map, and the other uses a counter that changes when a count moves between 0 and 1. The code mixes a membership test from the first design with the counter of the second one.

**Bug 3:** `ShortestGoodStream.push`, line 82 (`self._last_seen[value] = self._position`).

- **What is wrong:** The code treats the first entry of the dictionary as the value whose latest use is oldest. A Python dictionary keeps the order of first insertion, and a new index for an existing value does not move that value. A repeated value therefore stays at the front. The code then measures from the wrong start, or it throws out the wrong value.
- **Minimal input:** Push 1, 2 and 1 with `k = 2`.
- **Wrong output:** The results are `[-1, 2, 1]`. A block of length 1 cannot hold two different values.
- **Right output:** The results are `[-1, 2, 2]`.
- **Caught by:** `VariantTests.test_stream`, `VariantTests.test_stream_refreshes_a_repeated_value`, the two adversarial tests next to it, `BaseTests.test_large_inputs` and `RandomTests.test_against_brute_force`.
- **Fix:** Remove the old entry first, so that the value goes back in at the end.

```diff
+        self._last_seen.pop(value, None)
         self._last_seen[value] = self._position
```

- **Why an LLM makes this mistake:** Reference code for this method often uses `OrderedDict` with `move_to_end`. A plain dictionary looks like a safe shortcut, because dictionaries keep their order in modern Python. The shorter form loses the `move_to_end` step.

**Correct code that can look wrong:** Do not count these as bugs.

- `shortest_good_bounds` records the window before it removes `arr[left]`. That is right, because the removal can make the window bad.
- The comparison of lengths is strict. That is right, because the contract asks for the leftmost block on a tie.
- `count_good_subarrays` adds `left` and not `left + 1`. That is right, because after the loop the good starts are `0` to `left - 1`.
- `count_exactly_k` has no check of its own. That is right, because `count_good_subarrays` rejects a bad `k` first.
- The stream raises `_position` before it measures the length. That is right, because the length is then `_position` minus the start, with no extra 1.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **1 point:** You found the bug and named the function and the line.
- **1 point:** You proved it with a concrete input, the wrong output and the right output.
- **1 point:** Your fix is correct and small, and it breaks no other test.

Read the total this way:

- **8 to 9 points:** This is a strong review.
- **5 to 7 points:** This is a passing review. You probably needed the test output to find one of the bugs.
- **0 to 4 points:** Repeat the card after a few days. Trace each function by hand on an array with a repeated value.

Subtract 1 point for each correct line that you reported as a bug without a failing input.
