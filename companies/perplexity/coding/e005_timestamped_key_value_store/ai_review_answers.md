# e005 AI review answers

Read this file only after you finish the card. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `TimestampedStore.restore`, line 96, keeps keys that were created after the target time.

- **What is wrong:** The loop writes the old value only when `restored is not None`. The value `None` means that the key was absent at `restore_to`, so the restore must write an absence. The candidate skips the key, and its current value stays alive.
- **Minimal input:** `set("b", "9", 6)`, then `restore(10, 5)`, then `get("b", 10)`.
- **Wrong output:** `"9"`
- **Right output:** `None`
- **Caught by:** Four tests in `TimestampedStoreTests` fail: `test_examples`, `test_restore_before_first_write_empties_the_store`, `test_restore_brings_back_an_absence` and `test_random_in_order`.
- **Fix:**

```diff
-            if restored is not None and restored != values[-1]:
+            if restored != values[-1]:
```

- **Why an LLM makes this mistake:** A `None` check before a write looks like careful code. The word "restore" also suggests bringing values back, so the model forgets that a restore must remove keys too.

**Bug 2:** `BackfillStore.get`, line 149, breaks ties between a write and a restore in the wrong way.

- **What is wrong:** The code compares only the timestamps and uses `<=`, so a write always beats a restore at the same time. The rule says that calls with the same timestamp take effect in the order in which they were made. The sequence number is stored for this purpose, but this comparison ignores it.
- **Minimal input:** `set("k", "old", 1)`, `set("k", "new", 5)`, `restore(5, 1)`, then `get("k", 5)`.
- **Wrong output:** `"new"`
- **Right output:** `"old"`
- **Caught by:** Three tests in `BackfillStoreTests` fail: `test_set_and_restore_at_the_same_time`, `test_random_in_order` and `test_random_any_order`.
- **Fix:** Compare the time and the sequence number together. Changing `<=` to `<` is not enough, because a write made after the restore at the same time would then lose.

```diff
-            if restore_index < 0 or self._restores[restore_index][0] <= event_time:
+            if restore_index < 0 or self._restores[restore_index][:2] < events[event_index][:2]:
```

After this change `event_time` is unused, so you can also simplify the line that unpacks the event.

- **Why an LLM makes this mistake:** The events and the restores live in two lists, and each list is sorted correctly on its own. The model handles ties inside each list and then compares the two lists by the most visible field, which is the time.

**Bug 3:** `BackfillStore.get`, line 141, copies the whole history of the key on every read.

- **What is wrong:** The list `event_times` is rebuilt for each call, so a read costs $O(n)$ for a key with $n$ events. The binary search after it does not help. The constraints say that one key may receive almost all of the writes and that a read should stay fast on a long history. With $10^5$ writes and $10^5$ reads on one key, the reads copy about $10^{10}$ entries.
- **Minimal input:** Call `set("k", str(t), t)` for every `t` from 0 to 19999, and then call `get("k", t)` for the same times.
- **Wrong output:** Every value is right, but the calls took about 2.8 seconds on the machine that checked this card. The time grows with the square of the number of calls.
- **Right output:** The same values come back in about 0.02 seconds with the fix.
- **Caught by:** silent: no existing test catches it. `test_long_history_is_fast` covers only `TimestampedStore`, and the speed test for `BackfillStore` uses many keys with one event each.
- **Fix:** Search the sorted event tuples directly.

```diff
-        event_times = [event[0] for event in events]
         current = timestamp
         while True:
-            event_index = bisect_right(event_times, current) - 1
+            event_index = bisect_right(events, (current, _LAST)) - 1
```

- **Missing test:** Add this method to `BackfillStoreTests`.

```python
    def test_long_history_of_one_key_is_fast(self):
        s = BackfillStore()
        n = 40000
        start = time.perf_counter()
        for t in range(n):
            s.set("k", str(t), t)
        for t in range(n):
            self.assertEqual(s.get("k", t), str(t))
        self.assertLess(time.perf_counter() - start, 3)
```

- **Why an LLM makes this mistake:** Pulling the times into their own list is a common way to use `bisect` on tuples. It looks like a small setup step, and the visible `bisect_right` call makes the method seem logarithmic.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule or limit that it breaks.
- Give 1 point for a proof. Bugs 1 and 2 need a failing input with both outputs. Bug 3 needs a timing or a clear cost argument.
- Give 1 point for a correct fix that keeps the other tests green. For bug 3, the point also needs a test that fails before the fix.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should study the card again. A candidate who only makes the existing tests pass will miss bug 3, so the top band needs a check of the stated limits. Take away 1 point for each false claim of a bug that the candidate insists on after a check.
