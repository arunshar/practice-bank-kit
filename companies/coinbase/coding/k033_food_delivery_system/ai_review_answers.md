# k033 AI review answers

**Bug 1:** `top_k_items`, the line that sets `hi`.

**What is wrong:** The code uses `bisect_left` for the upper end, so it drops every row stamped exactly `end`. The range $[start, end]$ includes both ends. The other two order queries get this right.

**Minimal input:**

```python
s = FoodDeliverySystem(0, 0)
s.load_orders([(1, 101, 2.0, 5)])
s.top_k_items(5, 5, 9)   # wrong: []   right: [(101, 2.0)]
```

**Caught by:** `test_levels_3_and_4`, `test_range_ends_are_included`, `test_ties_go_to_the_smaller_id`, `test_registration_by_calls` and `test_against_plain_scans`.

**Fix:**

```diff
-        hi = bisect_left(self._line_times, end)
+        hi = bisect_right(self._line_times, end)
```

**Why an LLM does this:** Half-open ranges are very common in Python code, and `bisect_left` for both ends is a familiar pattern. The model copies the pattern in one method and forgets the rule that this problem states.

**Bug 2:** `best_basket`, the inner loop over `cost`.

**What is wrong:** The loop visits costs from low to high and writes into the same table. It reads an entry that it wrote for the current item, so it can buy one item many times. The rule says each item is bought at most once. The docstring says "0/1 knapsack", but the loop order makes it an unbounded knapsack.

**Minimal input:**

```python
s = FoodDeliverySystem(0, 0, [(1, 0, 0)], [(1, "a", 5)])
s.best_basket(10, {"a": 3})   # wrong: (6, 10.0, ["a", "a"])   right: (3, 5.0, ["a"])
```

**Caught by:** `test_basket` and `test_against_plain_scans`.

**Fix:**

```diff
-            for cost in range(limit - cents + 1):
+            for cost in range(limit - cents, -1, -1):
```

**Why an LLM does this:** The 0/1 and unbounded knapsacks can differ only in the loop direction. The model writes the natural ascending loop.

**A further point to raise:** The loop walks every cent up to the budget, even when few costs are reachable. A large budget makes this slow. Iterating over a snapshot of the reachable costs (`list(dp.items())`) also fixes the bug and avoids the walk. This is a design comment, and it does not count as a bug.

**Bug 3:** `ratio_basket`, the sort key.

**What is wrong:** Items with the same value per price are ordered by name only. The rule says ties go to the lower price first and then to the smaller name.

**Minimal input:**

```python
s = FoodDeliverySystem(0, 0, [(1, 0, 0)], [(1, "a", 3), (1, "b", 2), (1, "c", 2)])
s.ratio_basket(5, {"a": 3, "b": 2, "c": 2})
# wrong: (5, 5.0, ["a", "b"])   right: (4, 4.0, ["b", "c"])
```

The wrong answer has a higher total value here. It is still wrong, because this method is defined by its buying order.

**Caught by:** silent: no existing test catches it.

**Fix:**

```diff
-            key=lambda r: (-(r[1] / r[2]) if r[2] else -math.inf, r[0]),
+            key=lambda r: (-(r[1] / r[2]) if r[2] else -math.inf, r[2], r[0]),
```

**Missing test:**

```python
    def test_ratio_tie_goes_to_the_lower_price(self):
        s = FoodDeliverySystem(0, 0, [(1, 0, 0)], [(1, "a", 3), (1, "b", 2), (1, "c", 2)])
        self.assertEqual(s.ratio_basket(5, {"a": 3, "b": 2, "c": 2}), (4, 4.0, ["b", "c"]))
```

**Why an LLM does this:** A two-part key of ratio and name looks complete and deterministic. The middle tie rule is easy to drop, and the examples never exercise it.

**Scoring:**

Each bug is worth 3 points: 1 for finding it, 1 for a failing input with the right expected output, and 1 for a correct fix. Add 1 point for writing a test that catches the silent bug. The total is 10.

- **9 to 10 points:** You found all three bugs and proved them. This is a strong result.
- **6 to 8 points:** You probably found the two bugs that the tests show. Practice checking each written rule against the code.
- **5 points or fewer:** Run the tests first, then read each failing method next to its rule in the question.

Take away 1 point for each claimed bug that you could not reproduce.
