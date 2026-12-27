# f009 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 38 of the 42 tests. The four failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `EventCounter.receive`, lines 42 to 44, checks the time order for each type separately.

- **What is wrong:** The question says that timestamps never decrease over the whole stream, across all types. The code compares the new timestamp only with the last event of the same type. An event that goes back in time is therefore accepted when the newer event has a different type.
- **Minimal input:** Build `c = EventCounter()`, run `c.receive("a", 10)` and `c.receive("b", 20)`, and then call `c.receive("a", 15)`.
- **Wrong output:** The last call is accepted, and `c.count("a", 0, 30)` returns `2`.
- **Right output:** The last call raises `ValueError`, and `c.count("a", 0, 30)` returns `1`.
- **Caught by:** `EventCounterTests.test_order_rule_compares_with_the_newest_event` and `EventCounterTests.test_decreasing_time_is_rejected_and_changes_nothing`
- **Fix:** Keep the newest timestamp over all types.

```diff
         self._times: Dict[str, List[int]] = {}
+        self._latest: Optional[int] = None
@@ receive
-        times = self._times.setdefault(event_type, [])
-        if times and timestamp < times[-1]:
+        if self._latest is not None and timestamp < self._latest:
             raise ValueError("timestamps must not decrease")
-        times.append(timestamp)
+        self._latest = timestamp
+        self._times.setdefault(event_type, []).append(timestamp)
```

- **Why an LLM makes this mistake:** Binary search needs only each separate list to be sorted, so the check for one type is enough for correct counts. The model checks what its own algorithm needs and misses the wider rule in the statement.

**Bug 2:** `RecentKeyWindow.most_frequent_before`, line 155, breaks frequency ties by arrival order.

- **What is wrong:** `Counter.most_common` returns tied keys in the order in which the counter first saw them. The question says that the smallest key in string order wins a tie.
- **Minimal input:** Build `w = RecentKeyWindow(2)`, run `w.record(1, "b")` and `w.record(2, "a")`, and then call `w.most_frequent_before(3)`.
- **Wrong output:** `"b"`
- **Right output:** `"a"`
- **Caught by:** `RecentKeyWindowTests.test_tie_takes_smallest_key` and `RecentKeyWindowTests.test_random_against_brute_force`
- **Fix:**

```diff
-        return counts.most_common(1)[0][0]
+        return min(counts, key=lambda key: (-counts[key], key))
```

- **Why an LLM makes this mistake:** `most_common(1)` is the usual Python idiom for the most frequent item. It gives the right answer whenever one key is clearly ahead, and the call shows nothing about ties.

**Bug 3:** `RecentKeyWindow.record`, lines 137 and 138, moves the clock before it checks the key.

- **What is wrong:** `_advance_clock` stores the new timestamp, and only then does `_require_text` reject a bad key. The call raises `ValueError` as it should, but `_latest` has already changed. The question says that a rejected event leaves the object unchanged. One bad record with a late timestamp makes the window refuse valid records until the stream reaches that time.
- **Minimal input:** Build `w = RecentKeyWindow(3)`, run `w.record(1, "a")`, call `w.record(9, None)` and catch its `ValueError`, and then call `w.record(5, "b")`.
- **Wrong output:** The last call raises `ValueError`, and `w.count_unique_before(10)` returns `1`.
- **Right output:** The last call stores the record, and `w.count_unique_before(10)` returns `2`.
- **Caught by:** silent: no existing test catches it. `RecentKeyWindowTests.test_bad_arguments` sends a bad key with a later timestamp, but it never sends a valid record afterwards. The matching test for `EventCounter` does so, and that class is correct on this point.
- **Fix:** Check every argument before any state changes.

```diff
+        _require_text(key, "key")
         self._advance_clock(timestamp)
-        self._records.append((timestamp, _require_text(key, "key")))
+        self._records.append((timestamp, key))
```

- **Why an LLM makes this mistake:** Small helpers that check a value and also store it make the code look tidy. The bad call still raises the right error, so the change that it leaves behind is easy to miss.

This test catches Bug 3. Add it to `RecentKeyWindowTests` in `test_solution.py`.

```python
def test_rejected_key_does_not_move_the_clock(self):
    window = self.build(3, [(1, "a")])
    with self.assertRaises(ValueError):
        window.record(9, None)
    window.record(5, "b")
    self.assertEqual(window.count_unique_before(10), 2)
```

## Code that looks suspicious but is correct

- `EventCounter.count` uses `bisect_right` for the end and `bisect_left` for the start. The two different functions make both ends count.
- `OutOfOrderEventCounter.count` subtracts `count_at_most(start_time - 1)`. This is exact because every timestamp is an integer.
- `RecentKeyWindow._counts_before` uses `query_time + 1` as the inclusive cutoff. This is also exact for integers.
- `deque(maxlen=capacity)` drops the oldest record only when the window is already full, so it keeps exactly `capacity` records.
- The same `deque(maxlen=capacity)` raises `OverflowError` for a capacity above `sys.maxsize`, and the reference solution accepts that value. No machine can hold that many records, so this is a harmless limit. Do not add or take away points for it.
- `_SortedBlocks` is slower than a balanced tree in theory, because a query adds up the block lengths. A split leaves at least 256 values in each block, so $10^5$ events give at most 390 blocks. The question sets no bound for this variant. It is fair to mention the trade-off, but it is not a bug.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
