# a029 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 42 of the 49 existing tests. The seven failures come from Bug 1 and Bug 2.

**Bug 1:** `_validate`, line 14. The check accepts the booleans `True` and `False` as ids.

- **What is wrong:** The contract says that a boolean raises `ValueError` and leaves the state unchanged. In Python, `bool` is a subclass of `int`, so `isinstance(True, int)` is true. Both classes use this helper, so both classes are wrong.
- **Minimal input:** Create a new receiver and call `receive_package(True)`.
- **Wrong output:** The call returns normally, and `query()` then returns `(-1, [0])`, as if id 1 had arrived.
- **Right output:** The call raises `ValueError`, and `query()` still returns `(-1, [])`.
- **Caught by:** `test_invalid_ids_raise_and_change_nothing`, in both `PackageReceiverTest` and `SparsePackageReceiverTest`.
- **Fix:** Reject booleans before the integer check.

```diff
-    if not isinstance(package_id, int) or package_id < 0:
+    if isinstance(package_id, bool) or not isinstance(package_id, int) or package_id < 0:
```

- **Why an LLM makes this mistake:** `isinstance(x, int)` is the usual integer check in example code, and it reads as complete. The rule about booleans appears only in the assumptions, and it needs a fact about Python that the check does not show.

**Bug 2:** `SparsePackageReceiver.receive_package`, lines 66 to 68. An id that fills a gap of size one does not join the two runs beside it.

- **What is wrong:** The first branch extends the left run and returns at once. It never checks whether the new end now touches the run on the right. The two runs stay separate, and `query()` reads the prefix end from the first run only.
- **Minimal input:** Receive ids 0, 2 and 1 in that order.
- **Wrong output:** `query()` returns `(1, [])`. The stored runs are 0 to 1 and 2 to 2.
- **Right output:** `query()` returns `(2, [])`. The only run is 0 to 2.
- **Caught by:** Five tests catch it.
  - `SparsePackageReceiverTest.test_mixed_calls_example`
  - `SparsePackageReceiverTest.test_filling_first_gap_jumps_over_waiting_ids`
  - `SparsePackageReceiverTest.test_random_against_brute_force`
  - `SparsePackageReceiverTest.test_large_shuffled_stream`
  - `AdversarialSparseReceiverTest.test_every_second_id_then_the_rest`
- **What the tests do not show:** `missing_ranges()` still gives the right answer, because it skips the empty gap between touching runs. All the tests of that method therefore pass. The extra runs also break the rule on the time of `query()`. That time must depend on how many ids are missing, and each unmerged run adds work even when no id is missing. The extra runs waste memory too.
- **Fix:** Merge the right run after the left run grows.

```diff
             self._ends[index - 1] = max(self._ends[index - 1], package_id)
+            if index < len(self._starts) and self._ends[index - 1] + 1 == self._starts[index]:
+                self._ends[index - 1] = self._ends[index]
+                del self._starts[index], self._ends[index]
             return
```

- **Why an LLM makes this mistake:** Early returns make each case look finished. The code covers "touches the left run" and "touches the right run" as separate cases, and the case where both are true is easy to leave out.

**Bug 3:** `PackageReceiver.receive_package`, line 29. A late duplicate of a prefix id is stored again and is never removed.

- **What is wrong:** The duplicate check looks only in `_pending`. Ids inside the prefix were already removed from that set, so the check does not recognize them. The repeated id enters the set, and the loop removes only `prefix_end + 1`, so the entry stays for good. The contract says that a duplicate has no effect. Here it leaks memory, and a sender that retries old packages makes the set grow to the size of the prefix.
- **Minimal input:** Receive id 0 twice.
- **Wrong output:** `_pending` holds `{0}`. The public answer is still `(0, [])`.
- **Right output:** `_pending` is empty, and the public answer is `(0, [])`.
- **Larger proof:** Send ids 0 to 49,999 in order, and then send them all again. In one run, `tracemalloc` reported about 3.7 MB still held by the original candidate and 0 bytes by the fixed one. The exact number depends on the Python version.
- **Caught by:** silent: no existing test catches it. `query()` looks only at ids above the prefix, so every returned value stays correct. The existing memory test covers only `SparsePackageReceiver`, and it sends no duplicates.
- **Fix:** Treat every id up to the prefix end as a duplicate.

```diff
-        if package_id in self._pending:
+        if package_id <= self._prefix_end or package_id in self._pending:
```

- **Why an LLM makes this mistake:** "Return if the id is already in the set" is the standard way to skip a duplicate, and it is correct when the set holds every id seen. This design drops the prefix ids to save memory, so the standard check covers only part of the history. All the outputs look right, so nothing points to the problem.

**Missing test:** This method goes in `PackageReceiverTest`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_repeated_prefix_ids_are_not_stored(self):
        receiver = self.make()
        tracemalloc.start()
        try:
            feed(receiver, range(50_000))
            feed(receiver, range(50_000))
            current, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(current, 100_000)
        self.assertEqual(receiver.query(), (49_999, []))
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong result and the right result. For Bug 3, the size of the set or a memory measurement counts as the result.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
