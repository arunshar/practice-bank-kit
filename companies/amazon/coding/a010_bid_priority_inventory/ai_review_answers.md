# a010 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `customers_without_items`, line 69. The stock can go below zero.

- **What is wrong:** The code subtracts the full demand of a group even when the stock cannot cover it. The next group then uses `group[:stock]` with a negative number. Python reads a negative end as a position counted from the end of the list, so the slice can return customers although no units are left.
- **Minimal input:** `customers_without_items([[1, 2, 2, 0], [2, 1, 1, 0], [3, 1, 1, 1]], 1)`
- **Wrong output:** `[3]`. The stock becomes -1 after customer 1, and `group[:-1]` marks customer 2 as served.
- **Right output:** `[2, 3]`
- **Caught by:** `RandomizedAgainstSimulation.test_random`. No hand-written example catches it, because the later groups in those examples are too small for the negative slice to return anybody.
- **Fix:**

```diff
-        stock -= sum(quantity for _, quantity in group)
+        stock = max(0, stock - sum(quantity for _, quantity in group))
```

- **Why an LLM makes this mistake:** The subtraction looks like the usual running total, and a negative slice raises no error in Python. The source example also gives the right answer, so a quick check finds nothing.

**Bug 2:** `minimum_inventory_to_reach_everyone`, lines 123 to 125. The lowest bid is taken over all requests, including requests for zero units.

- **What is wrong:** The variant only has to reach customers who asked for at least one unit. If the lowest bid belongs only to customers who asked for zero, the code treats the real lowest group as a higher group. It then demands that this group is filled completely, when one round is enough.
- **Minimal input:** `minimum_inventory_to_reach_everyone([[1, 5, 9, 0], [2, 0, 1, 0]])`
- **Wrong output:** `5`
- **Right output:** `1`
- **Caught by:** `MinimumInventory.test_zero_quantity_in_lowest_group_is_ignored` and `RandomizedAgainstSimulation.test_random_minimum`.
- **Fix:**

```diff
-    if not requests:
+    buyers = [row for row in requests if row[1] > 0]
+    if not buyers:
         return 0
-    lowest_bid = min(row[2] for row in requests)
+    lowest_bid = min(row[2] for row in buyers)
```

- **Why an LLM makes this mistake:** The model writes the variant from scratch and does not reuse the helper that already removes zero requests. It remembers the zero rule in the final count, so the function looks as if it handles the rule everywhere.

**Bug 3:** `customers_without_items`, line 70. The membership check searches a list, so the function is quadratic.

- **What is wrong:** `served` is a list, and `row[0] not in served` scans it once for every request. When most customers are served, the time is $O(n^2)$. The module docstring promises $O(n \log n)$, and the limit is $2 \times 10^5$ requests.
- **Minimal input:** `customers_without_items([[i, 1, 1, i] for i in range(n)], n)` with a large `n`. The returned list is correct, so the wrong result here is the running time.
- **Wrong behavior:** One run on a laptop took 0.32 s for `n = 10000`, 1.22 s for `n = 20000` and 4.94 s for `n = 40000`. The time grows about four times when `n` doubles.
- **Right behavior:** The fixed code took 0.007 s, 0.013 s and 0.025 s for the same sizes. The output is `[]` in every case.
- **Caught by:** silent: no existing test catches it. `test_many_customers` has 50,000 requests, but its stock is only 10, so the served list stays very short.
- **Fix:**

```diff
-    return sorted(row[0] for row in requests if row[0] not in served)
+    served_ids = set(served)
+    return sorted(row[0] for row in requests if row[0] not in served_ids)
```

- **Why an LLM makes this mistake:** `x not in served` reads the same for a list and for a set. The list comes from the natural use of `extend` in the loop, and small examples never show the cost.

This test method catches Bug 3. It counts equality checks on the ids, so it does not depend on the speed of the machine. Add it to the `CustomersWithoutItems` class.

```python
    def test_membership_work_is_not_quadratic(self):
        class CountingId(int):
            comparisons = 0

            def __eq__(self, other):
                CountingId.comparisons += 1
                return int.__eq__(self, other)

            __hash__ = int.__hash__

        n = 2000
        requests = [[CountingId(i), 1, 1, i] for i in range(n)]
        self.assertEqual(customers_without_items(requests, n), [])
        self.assertLess(CountingId.comparisons, 20 * n)
```

The original candidate makes 1,999,000 equality checks on this input, and the fixed code makes none.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for proving it with an input, the wrong result and the right result. For Bug 3, a timing table or an operation count is the proof.
- Give 1 point for a correct and small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is a pass with gaps. A score below 5 means you should repeat the card after a few days. Take away 1 point for each correct piece of code that you report as a bug without proof. `_split_group` is the likely place for such a false report, because its final `divmod` is safe: the group's demand is always larger than the stock, so at least one customer is still waiting.
