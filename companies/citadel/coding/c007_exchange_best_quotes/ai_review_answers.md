# c007 AI review answers

The line numbers refer to the original `ai_candidate.py`. That file fails three tests: `test_tie_survives_until_last_exchange_leaves`, `test_zero_removes_level` and `test_against_brute_force`.

**Bug 1:** `MultiExchangeBook._store`, lines 152 to 155. A shared price leaves the market too early.

- **What is wrong:** The market ladder holds the sum over all exchanges. When one exchange empties a price, the code sets the market total at that price to 0. It ignores the shares that other exchanges still have there.
- **Failing input:**

```python
book = MultiExchangeBook([("A", 10, 5, "ask"), ("B", 10, 7, "ask")])
book.add("A", 10, -5, "ask")
book.get_nbbo()
```

- **Wrong output:** `(None, None)`
- **Right output:** `(None, 10)`, because exchange B still offers 7 shares at 10.
- **Caught by:** `test_tie_survives_until_last_exchange_leaves` and `test_against_brute_force`. After Bug 2 is fixed, `test_other_exchange_keeps_shared_price` also catches it. Bug 2 hides that failure at first, because `set_level` with 0 then does nothing at all.
- **Fix:** Always carry the difference into the market ladder. The market total reaches 0 only when the last exchange leaves.

```diff
-        if total == 0:
-            market.set(price, 0)
-        else:
-            market.set(price, market.quantity(price) + total - previous)
+        market.set(price, market.quantity(price) + total - previous)
```

- **Why an LLM makes this mistake:** The rule "a price with zero quantity is not a quote" is stated strongly in the prompt. The model applies it to both ladders at once and forgets that the zero belongs to one exchange only. The special case also looks like careful handling of an edge case.

**Bug 2:** `MultiExchangeBook.set_level`, lines 118 and 119. A replacement with zero does nothing.

- **What is wrong:** The method returns early when `quantity` is 0. In a replacement feed, 0 is the message that removes the price, so the old quote stays in the book.
- **Failing input:**

```python
book = MultiExchangeBook([("A", 10, 5, "bid")])
book.set_level("A", 10, 0, "bid")
book.get_nbbo(), book.get_quantity("A", 10, "bid")
```

- **Wrong output:** `((10, None), 5)`
- **Right output:** `((None, None), 0)`
- **Caught by:** `test_zero_removes_level` and `test_against_brute_force`.
- **Fix:** Delete the early return. If you want to skip useless work, compare the new quantity with the old total.

```diff
-        if quantity == 0:
-            return
         self._store(exchange, price, quantity, side)
```

- **Why an LLM makes this mistake:** The same guard is correct in `add`, where 0 means "no change". The model repeats the pattern in the variant method without checking that 0 has a different meaning there. The docstring also fails to mention the removal rule, which is a useful clue for the reviewer.

**Bug 3:** `PriceLadder._prune`, line 71. The heap is rebuilt too often, so removals take quadratic time in total.

- **What is wrong:** The heap is rebuilt whenever it has more than 16 entries beyond the live levels. The rebuild visits every live level. With $L$ live levels, about every 17 removals away from the best price cost $O(L)$ work. The module docstring claims amortized $O(\log n)$, and that claim is false. Every answer is still correct.
- **Failing input:** Add bids at prices 1 to 4000 on one exchange, then remove prices 1, 2, 3 and so on up to 3999. The best price stays at 4000, so stale entries never reach the top of the heap.
- **Wrong output:** The code does 470 rebuilds, which process 937,180 heap entries in total.
- **Right output:** The fixed code does 14 rebuilds, which process 7,728 entries in total. Both versions return `(4000, None)` from `get_nbbo()`.
- **Timing:** In one run with 80,000 levels, the removals took about 57 seconds before the fix and about 0.2 seconds after it. The times depend on the machine, but the growth does not.
- **Caught by:** silent: no existing test catches it. `test_large_ladder_drains_in_order` always removes the best price, so no stale entry builds up. The memory tests keep only a few live levels, so each rebuild is cheap.
- **Fix:** Let the allowed number of stale entries grow with the number of live levels. Each rebuild then removes more stale entries than the live entries it visits, and the earlier pushes pay for it.

```diff
-        if len(self._heap) - len(self._totals) > self._MAX_STALE:
+        if len(self._heap) > 2 * len(self._totals) + self._MAX_STALE:
```

- **Why an LLM makes this mistake:** The model knows that lazy deletion needs compaction, and a fixed limit looks tidy. It repeats the usual amortized claim without checking that the threshold supports it. Small tests cannot show the difference.

This test catches Bug 3. It counts heap work and does not measure time, so it gives the same result on every machine. It needs `import heapq` and `from unittest import mock` at the top of the test file.

```python
def test_removals_away_from_best_do_not_rebuild_too_often(self):
    count = 4000
    book = MultiExchangeBook([("A", p, 1, "bid") for p in range(1, count + 1)])
    rebuilt = []
    real_heapify = heapq.heapify

    def counting_heapify(heap):
        rebuilt.append(len(heap))
        real_heapify(heap)

    with mock.patch("heapq.heapify", counting_heapify):
        for price in range(1, count):
            book.add("A", price, -1, "bid")
    self.assertEqual(book.get_nbbo(), (count, None))
    self.assertLess(sum(rebuilt), 10 * count)
```

The test sees only rebuilds that call `heapq.heapify` through the module. A design that rebuilds in another way needs its own counter or a timing check at two sizes.

**Scoring:** There are 3 bugs. Give each bug up to 3 points: 1 for finding it, 1 for a failing input with the expected output, and 1 for a correct fix. Add 1 point for a new test that catches Bug 3. The maximum is 10.

- **9 to 10 points:** This is a strong result. You found the bug that the tests miss, and you proved it.
- **6 to 8 points:** This is a passing result. You handled the two bugs that the tests report, and you should practice checking complexity claims.
- **3 to 5 points:** This is a partial result. Practice turning a failing test into a small input and a clear cause.
- **0 to 2 points:** Study `solution.md` first, and then try the card again.

Take away 1 point for each correct piece of code that you reported as a bug without a failing input. The score cannot go below 0.
