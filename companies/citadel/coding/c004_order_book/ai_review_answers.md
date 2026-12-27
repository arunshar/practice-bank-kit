# c004 AI review card: answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** A partial fill sends the resting order to the back of its queue. The bug is in `_PriceLevel.reduce`, line 58.

- **What is wrong:** The method pops the order and then inserts it again with the smaller quantity. An `OrderedDict` puts a new key at the end, so the order loses its time priority. The rule says that a partly filled resting order keeps its place.
- **Minimal input:** Use `MatchingEngine()`. The last call shows the bug.

  ```python
  add_order("buy", 10, 5, 1)
  add_order("buy", 10, 5, 2)
  add_order("sell", 10, 3, 3)
  add_order("sell", 10, 4, 4)
  ```

- **Wrong output:** `[Trade(2, 4, 10, 4)]`
- **Right output:** `[Trade(1, 4, 10, 2), Trade(2, 4, 10, 2)]`
- **Caught by:** `test_partial_fill_keeps_its_place` and `MatchingTests.test_random_against_flat_list`.
- **Fix:** Write to the existing key, which keeps its position, and delete the key only when nothing is left.

  ```diff
  -        remaining = self.orders.pop(order_id) - quantity
  +        remaining = self.orders[order_id] - quantity
           self.volume -= quantity
           if remaining > 0:
               self.orders[order_id] = remaining
  +        else:
  +            del self.orders[order_id]
  ```

- **Why an LLM makes this mistake:** Pop and reinsert is a common short idiom for updating a dictionary entry. It is correct when order does not matter. Here the insertion order is the queue, and nothing on that line says so.

**Bug 2:** The lots lost to rounding are shared one at a time. The bug is in `_allocate`, lines 260 to 262.

- **What is wrong:** After the pro-rata split, the code gives one leftover lot to each order in turn. The rule in `question.md` gives the leftover lots to the oldest order first, up to what it still has open, and only then moves to the next order. The totals are still right, so only the split between makers is wrong.
- **Minimal input:** Use `MatchingEngine(fifo_percent=0)`. Each exact share in the last call is 2 * 2 / 6, which rounds down to 0, so both lots are leftover lots.

  ```python
  add_order("sell", 10, 2, 1)
  add_order("sell", 10, 2, 2)
  add_order("sell", 10, 2, 3)
  add_order("buy", 10, 2, 4)
  ```

- **Wrong output:** `[Trade(1, 4, 10, 1), Trade(2, 4, 10, 1)]`
- **Right output:** `[Trade(1, 4, 10, 2)]`
- **Caught by:** `test_example_3_three_policies` and `MatchingTests.test_random_against_flat_list`. In Example 3 with `fifo_percent = 40`, the candidate gives 37, 15 and 8, and the right answer is 38, 14 and 8.
- **Fix:** Give each order as much of the leftover as it can take.

  ```diff
  -        if fills[order_id] < open_qty:
  -            fills[order_id] += 1
  -            leftover -= 1
  +        extra = min(open_qty - fills[order_id], leftover)
  +        fills[order_id] += extra
  +        leftover -= extra
  ```

- **Why an LLM makes this mistake:** One extra lot per order is a common way to share a remainder, so the model writes the familiar rule. The phrase "to the oldest orders in turn" also sounds like it, and the model does not check the code against the numbers in Example 3.

**Bug 3:** A fully filled order never leaves the id index. The bug is in `OrderBook._fill`, lines 145 to 148.

- **What is wrong:** The method reduces the level but leaves the id in `_index` when the order is gone. A later order that uses the same id is refused as a duplicate. The rule says that an id may be used again after its order has left the book. The index also grows by one entry for each filled maker, so memory use grows for as long as the engine runs.
- **Minimal input:** Use `MatchingEngine()`. The last call shows the bug.

  ```python
  add_order("sell", 10, 5, 1)
  add_order("buy", 10, 5, 2)
  add_order("sell", 11, 3, 1)
  ```

- **Wrong output:** The last call raises `ValueError: duplicate order id: 1`.
- **Right output:** The last call returns `[]`, and `best_ask()` is then `11`.
- **Caught by:** silent: no existing test catches it. The existing tests reuse an id only after a cancel, and the random matching test gives every order a new id. `cancel_order` checks the level as well as the index, so it still returns `False` for a filled order and hides the stale entry.
- **Fix:** Forget the id when the order has left its level.

  ```diff
           side, price = self._index[order_id]
           self._sides[side].reduce(price, order_id, quantity)
  +        level = self._sides[side].levels.get(price)
  +        if level is None or order_id not in level.orders:
  +            del self._index[order_id]
  ```

  A cleaner version makes both `reduce` methods return whether the order is gone, as `solution.py` does. The extra check in `cancel_order` is then no longer needed.
- **Why an LLM makes this mistake:** An order can leave the book by a cancel or by a fill. The model cleans up the index in the cancel path, where the id is the argument, and forgets the fill path. It then adds a defensive check to `cancel_order`, which removes the symptom that a test would most likely see.
- **Test that catches it:** Add this method to `MatchingTests`.

  ```python
  def test_filled_id_can_be_used_again(self):
      book = MatchingEngine()
      book.add_order("sell", 10, 5, 1)
      self.assertEqual(book.add_order("buy", 10, 5, 2), [Trade(1, 2, 10, 5)])
      self.assertEqual(book.add_order("sell", 11, 3, 1), [])
      self.assertEqual(book.best_ask(), 11)
      self.assertIs(book.cancel_order(1), True)
  ```

**Effect of each fix:** The random matching test fails while either Bug 1 or Bug 2 remains. A fix for Bug 1 alone turns only `test_partial_fill_keeps_its_place` green. A fix for Bug 2 alone turns only `test_example_3_three_policies` green. When both are fixed, every existing test passes and Bug 3 is still there.

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct, small fix that breaks nothing else.
- A score of 8 or 9 is strong, and it means that you found the silent bug.
- A score of 5 to 7 is a pass. It usually means that you fixed both failing tests and stopped when the suite turned green.
- A score of 4 or less means that you should practice this card again.
- Take off 1 point for each reported bug that is not real, because a false alarm costs the team time.
