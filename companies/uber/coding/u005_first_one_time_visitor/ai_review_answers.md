# u005 AI review card, answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. The timings below come from one run on Python 3.14.6, so yours will differ.

**Bug 1:** `ConcurrentVisitorTracker.delete_customer`, line 134, keeps the old arrival number.

- **What is wrong:** The method erases the customer from the shard's tracker, but it leaves the customer's entry in `shard.arrival`. The next visit finds that entry, so `visit` does not draw a new number. The returning customer competes with the arrival number of the erased visit. The question says that a later visit counts as a first visit and joins at the end of the order. The old entries also use memory forever.
- **Minimal input:** On a new `ConcurrentVisitorTracker`, call `visit(1)`, `visit(2)`, `delete_customer(1)`, `visit(1)` and then `firstUniqueVisitor()`.
- **Wrong output:** 1
- **Right output:** 2
- **Caught by:** `test_deleted_one_time_customer_returns_at_the_end`, `test_deleted_repeat_customer_starts_again` and `test_random_calls_match_brute_force`. Only the `ConcurrentVisitorTracker` subtests fail.
- **Fix:**

```diff
         with shard.lock:
+            shard.arrival.pop(customer_id, None)
             return shard.tracker.delete_customer(customer_id)
```

- **Why an LLM makes this mistake:** The base class already has a correct delete, so the wrapper looks like a simple forward call. The arrival map was added for a different method, and the model does not go back to ask which other methods must update it.

**Bug 2:** `DurableVisitorTracker._replay_log`, line 233, applies one event twice after a crash.

- **What is wrong:** The snapshot already contains the event whose number equals `last_event`. The test `>=` lets the replay apply that event again. This matters when a crash comes after the new snapshot is in place and before the log is emptied. A one-time customer whose visit was the last event then becomes a repeat customer.
- **Minimal input:** On an empty folder, call `visit(8, 0)`. Then call `compact()` and let it crash after `os.replace` and before `self._log.truncate(0)`. The test does this by making the second `os.fsync` call raise `OSError`. Open a new object on the folder and call `firstUniqueVisitor()`.
- **Wrong output:** `None`
- **Right output:** 8
- **Caught by:** `test_crash_at_each_step_of_compact`, in the subtest `fail_at=2`.
- **Fix:**

```diff
-            if event_number >= self._last_event:
+            if event_number > self._last_event:
                 self._apply(kind, customer_id, event_number)
```

- **Why an LLM makes this mistake:** "Replay from the last event" sounds right in words, and the words do not say whether that event is included. The normal path hides the error, because a finished `compact()` leaves an empty log.

**Bug 3:** `VisitorTracker.firstUniqueVisitor`, line 48, scans the slots of customers who already left.

- **What is wrong:** `_once` is a plain `dict` (line 32). A deleted key leaves an empty slot, and `next(iter(...))` starts from the first slot every time. The query must therefore pass over every slot that was emptied before the current head. The answer is right, but the query takes linear time in the worst case, and a stream that removes the heads one by one takes quadratic time. The question demands $O(1)$ amortized time and forbids a scan. The module docstring claims a bound that the code does not meet. All the other classes use this tracker, so they inherit the problem.
- **Minimal input:** Visit customers 0 to 199,999 once, and then visit 0 to 199,998 again. Call `firstUniqueVisitor()` 200 times.
- **Wrong output:** The answer 199,999 is right, but the 200 calls took 0.0227 seconds. With a single customer in the tracker, they took 0.000035 seconds.
- **Right output:** The answer is the same, and the time does not depend on the customers who left. With the fix, the 200 calls took 0.000046 seconds.
- **Growth:** In a second run, each step queried the head and then gave it a second visit. The candidate took 0.561 seconds for 40,000 customers and 1.860 seconds for 80,000. The fixed version took 0.018 and 0.040 seconds.
- **Caught by:** silent: no existing test catches it. `test_long_stream_stays_fast` has the right shape, but it uses only 30,000 customers and never checks the time.
- **Fix:**

```diff
+from collections import OrderedDict
...
-        self._once: dict[int, None] = {}
+        self._once: OrderedDict[int, None] = OrderedDict()
```

`OrderedDict` keeps a linked list inside, so its first key is always one step away. A doubly linked list written by hand, as in `solution.py`, is also right, and the second variant asks for that form.

- **Why an LLM makes this mistake:** Python guarantees the insertion order of a `dict`, and `next(iter(d))` is a common idiom for its first key. The idiom looks like constant time, and small tests never show the cost.

This test method catches the bug. Add it to a `unittest.TestCase` class in `test_solution.py`, which already imports `time` and `VisitorTracker`. It compares two timings from the same machine, so it needs no fixed time limit.

```python
def test_query_cost_does_not_depend_on_customers_who_left(self):
    def query_time(customers):
        t = VisitorTracker()
        for cid in range(customers):
            t.visit(cid)
        for cid in range(customers - 1):
            t.visit(cid)
        best = float("inf")
        for _ in range(5):
            start = time.perf_counter()
            for _ in range(200):
                head = t.firstUniqueVisitor()
            best = min(best, time.perf_counter() - start)
        self.assertEqual(head, customers - 1)
        return best

    self.assertLess(query_time(200_000), 50 * query_time(1))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong and the right result. For bug 3, a timing that grows with the number of departed customers counts as the proof.
- Give 1 point for a correct small fix that keeps every other test green.
- Take away 1 point for each false alarm that the candidate insists on after a check. Taking all 16 locks in a fixed order for one read is correct, and so is truncating the log before each write.
- A score of 8 or 9 is strong, 5 to 7 is a pass, and 4 or less means that you should repeat the card.
- Finding only the two bugs that the tests show gives at most 6 points. A strong reviewer also checks the complexity claim without help from a failing test.
