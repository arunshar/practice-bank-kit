# f013 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 17 of the 22 tests. The five failing tests come from Bugs 1 and 2, and Bug 3 is silent. Three of the five tests catch both bugs, so they stay red until both are fixed.

## The bugs

**Bug 1:** `BlacklistUpdateStream.process_input`, lines 96 to 98, forgets an arrival that was blocked.

- **What is wrong:** The method returns before it adds the value to `_seen`. A value counts as arrived even when it was blocked at that moment. When the block ends later, the class finds nothing in `_seen` and does not report that the value is now visible.
- **Minimal input:** On a `BlacklistUpdateStream`, call `process_filter(True, 1)`, `process_input(1)` and `process_filter(False, 1)`.
- **Wrong output:** The class sends nothing.
- **Right output:** The last call sends `(True, 1)`.
- **Caught by:** `UpdateTests.test_example_3_source_trace`, `ModelTests.test_reader_can_rebuild_the_visible_values`, `ModelTests.test_every_short_sequence`, `ModelTests.test_random_against_brute_force` and `AdversarialTests.test_block_before_the_first_arrival_then_unblock`
- **Fix:** Record the arrival before the blacklist check.

```diff
+        self._seen.add(value)
         if value in self._blocked:
             return
-        self._seen.add(value)
         self._emit(True, value)
```

- **Why an LLM makes this mistake:** An early return for a blocked value is the natural shape of a filter, and it is correct in the base class. The model carries that shape into the variant, where a blocked arrival still matters.

**Bug 2:** `BlacklistCountStream.process_filter`, lines 123 to 128, reports a second add of a value that is already blocked.

- **What is wrong:** Only the remove branch checks whether the edit changes anything. The add branch always continues to the report. The question says that adding a value that is already on the blacklist sends nothing. A reader that subtracts the reported copies would subtract them twice.
- **Minimal input:** On a `BlacklistCountStream`, call `process_input(7)`, `process_filter(True, 7)` and `process_filter(True, 7)`.
- **Wrong output:** `(True, 7, 1)`, `(False, 7, 1)`, `(False, 7, 1)`
- **Right output:** `(True, 7, 1)`, `(False, 7, 1)`
- **Caught by:** `ModelTests.test_every_short_sequence`, `ModelTests.test_random_against_brute_force` and `AdversarialTests.test_block_before_the_first_arrival_then_unblock`. `CountTests.test_silent_edits` misses it, because that test repeats only a remove.
- **Fix:** Check for an edit with no effect before both branches.

```diff
+        if update_flag == (value in self._blocked):
+            return
         if update_flag:
             self._blocked.add(value)
-        elif value in self._blocked:
-            self._blocked.remove(value)
         else:
-            return
+            self._blocked.remove(value)
```

- **Why an LLM makes this mistake:** `set.remove` raises `KeyError` for a missing value, so the remove branch clearly needs a guard. `set.add` accepts a repeated value without an error, so nothing reminds the model that the report also needs a guard.

**Bug 3:** `BlacklistCountStream.process_filter`, line 129, scans the whole input history on each edit that reaches it.

- **What is wrong:** The class stores every arrival in a list (lines 110 and 139) and calls `list.count` to find the number of copies. One edit then costs time in proportion to all arrivals so far. The question says that one call must not get slower as the history grows. The list also uses memory for every arrival, while a dictionary needs one entry for each distinct value.
- **Minimal input:** On a `BlacklistCountStream`, send the values 0 to `n - 1` and then call `process_filter(True, v)` for each of them. The reports are correct, so the proof is the running time.
- **Wrong output:** The time for the edits grows about four times when `n` doubles. One local run took 0.14, 0.57 and 2.30 seconds for `n` equal to 5,000, 10,000 and 20,000.
- **Right output:** The reports are the same, and the time grows about in line with `n`. The fixed code took about 0.003 seconds for `n` equal to 20,000 in the same run.
- **Caught by:** silent: no existing test catches it. `ModelTests.test_long_history` runs only `BlacklistUpdateStream`.
- **Fix:** Keep one counter for each value, and import `Dict` in place of `List`.

```diff
-        self._arrivals: List[int] = []
+        self._copies: Dict[int, int] = {}
```

```diff
-        copies = self._arrivals.count(value)
+        copies = self._copies.get(value, 0)
```

```diff
-        self._arrivals.append(value)
+        self._copies[value] = self._copies.get(value, 0) + 1
```

- **Why an LLM makes this mistake:** `list.count` is one short call and it returns the right number. The loop is hidden inside the library call, so the method looks as if it takes constant time.

This test catches Bug 3 without a clock. It counts how often the edited value is compared with a stored value. The candidate makes about 10,000 comparisons, and the fixed code stays far below the limit. Add it to `AdversarialTests` in `test_solution.py`.

```python
def test_filter_edit_does_not_scan_the_history(self):
    class CountingInt(int):
        comparisons = 0

        def __eq__(self, other):
            CountingInt.comparisons += 1
            return int.__eq__(self, other)

        __hash__ = int.__hash__

    sent = []
    stream = BlacklistCountStream(lambda *args: sent.append(args))
    for value in range(10_000):
        stream.process_input(value)
    sent.clear()
    stream.process_filter(True, CountingInt(5))
    self.assertEqual(sent, [(False, 5, 1)])
    self.assertLess(CountingInt.comparisons, 100)
```

## Code that looks suspicious but is correct

- `BlacklistStream.process_filter` never calls `emit`. In the base problem, only an input sends a value.
- The filter methods send `not update_flag`. The two flags have opposite meanings, because adding a value to the blacklist hides it.
- `BlacklistCountStream.process_input` records the arrival before it checks the blacklist. Blocked arrivals count as copies.
- `_check_value` rejects `True` and `False`. The question asks for this, and Python would otherwise treat `True` as the integer 1.
- Each method changes its state before it calls `emit`. The question requires this order, and an error inside `emit` leaves the change in place.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, a timing table or a comparison count is the proof.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
