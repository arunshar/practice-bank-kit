# c009 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `FixedWeightPicker.owner_of_ticket`, line 195 (with the import on line 11), uses the wrong side of the binary search.

- **What is wrong:** An item covers the tickets from the previous running total up to but not including its own running total. The owner is therefore the first item whose running total is strictly above the ticket. `bisect_left` finds the first running total that is at or above the ticket, so a ticket on a boundary goes to the item before it. The first item gains one ticket and the last item loses one.
- **Minimal input:** Build `FixedWeightPicker([("AAA", 2), ("BBB", 1), ("CCC", 1)])` and ask for the owners of tickets 0 to 3.
- **Wrong output:** The owners are `AAA, AAA, AAA, BBB`, and CCC can never be picked.
- **Right output:** The owners are `AAA, AAA, BBB, CCC`.
- **Caught by:** `test_example_4_fixed_tickers`, `FixedWeightPickerTests.test_random_sets` and `FixedWeightPickerTests.test_pick_frequencies`.
- **Fix:**

```diff
-from bisect import bisect_left
+from bisect import bisect_right
...
-        return self._items[bisect_left(self._running_totals, ticket)]
+        return self._items[bisect_right(self._running_totals, ticket)]
```

- **Why an LLM makes this mistake:** Many published versions draw from 1 to the total, and `bisect_left` is right for them. A model can mix that search with a draw that starts at 0. Each half looks correct alone.

**Bug 2:** `WeightedPicker.pick_distinct`, lines 124 to 129, loses items when a draw fails.

- **What is wrong:** The method deletes each drawn item and adds the items back only after the loop ends. If the random generator raises an exception partway through, the code never reaches the second loop. The items drawn so far are gone. The statement says that a call that raises `ValueError` leaves the set unchanged.
- **Minimal input:** Insert A with weight 1 and B with weight 2. Use a generator whose first `random()` call returns 0.0 and whose second call raises `ValueError`. Then call `pick_distinct(2)`.
- **Wrong output:** The `ValueError` reaches the caller, and the set holds only B. The length is 1 and the total weight is 2.
- **Right output:** The `ValueError` reaches the caller, and the set still holds A and B. The length is 2 and the total weight is 3.
- **Caught by:** `test_failed_draw_puts_the_items_back`.
- **Fix:**

```diff
-        for _ in range(count):
-            item = self.pick()
-            drawn.append((item, self.weight_of(item)))
-            self.delete(item)
-        for item, weight in drawn:
-            self.insert(item, weight)
+        try:
+            for _ in range(count):
+                item = self.pick()
+                drawn.append((item, self.weight_of(item)))
+                self.delete(item)
+        finally:
+            for item, weight in drawn:
+                if item not in self._slots:
+                    self.insert(item, weight)
```

The membership check covers a failure that happens after an item is recorded and before it is deleted.

- **Why an LLM makes this mistake:** The model writes the path in which every call succeeds. The docstring says that the items are added back, so the code looks complete. The code checks `count` before it changes anything, and that check can hide the other way to fail.

**Bug 3:** `_draw_ticket`, line 32, draws the ticket through a floating-point number.

- **What is wrong:** `rng.random()` returns a multiple of 2 to the power -53, so it has at most 2 to the power 53 different values. With a larger total, some tickets can never be drawn. With a total beyond the range of a float, the multiplication raises an exception. The statement says that weights have no upper limit and that the chances must be exact. Both classes use this helper, so both are affected.
- **Minimal input:** Insert A with weight `2**1100` and call `pick()`.
- **Wrong output:** The call raises `OverflowError: int too large to convert to float`.
- **Right output:** The call returns `"A"`.
- **A second input with no exception:** Insert A with weight 1, B with weight 1 and C with weight `2**54 - 2`. The total is `2**54`, so every drawn ticket is even. B owns only ticket 1, so B can never be picked. Its correct chance is 1 in `2**54`.
- **Caught by:** silent: no existing test catches it. `test_huge_weights_stay_exact` uses huge weights, but it calls only `owner_of_ticket` and never `pick`. The frequency tests use small totals, where the error is far too small to see.
- **Fix:**

```diff
-    return int(rng.random() * total)
+    return rng.randrange(total)
```

- **Test that catches it:** Add this method to `WeightedPickerTests`.

```python
    def test_pick_handles_a_total_too_large_for_a_float(self):
        big = 2**1100
        picker = WeightedPicker(random.Random(1))
        picker.insert("A", big)
        self.assertEqual(picker.pick(), "A")
        fixed = FixedWeightPicker([("A", big)], random.Random(1))
        self.assertEqual(fixed.pick(), "A")
```

A stronger review also adds the next test, because a fix that only avoids the exception could still skip tickets. It relies on `pick` calling `owner_of_ticket`, which is true in this file.

```python
    def test_pick_can_reach_every_ticket_of_a_large_total(self):
        class RecordingPicker(WeightedPicker):
            def owner_of_ticket(self, ticket):
                tickets.append(ticket)
                return super().owner_of_ticket(ticket)

        tickets = []
        picker = RecordingPicker(random.Random(1))
        picker.insert("A", 2**60)
        for _ in range(200):
            picker.pick()
        self.assertTrue(any(ticket % 2 for ticket in tickets))
```

- **Why an LLM makes this mistake:** Scaling `random()` by a total is a very common idiom, and it works well for small numbers. The Python integers in the rest of the file are exact, so the one step through a float is easy to miss.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct and small fix. For Bug 3, the third point also needs a new test, because no existing test covers it.

A score of 8 or 9 is a strong review. A score of 5 to 7 is a passing review, and it usually means that the silent bug was missed or not proved. A score below 5 means that you should repeat the card after a few days. Take away 1 point for each correct part of the code that you report as a bug and cannot support with a failing input. The Fenwick search and the swap in `delete` are correct, so they are the likely false alarms.
