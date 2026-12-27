# k005 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `OrderConsumer._fill`, line 206. The sum of the fills is rounded to 28 digits.

- **What is wrong:** `Decimal` addition uses the default context, which keeps 28 significant digits. The constraints allow 18 digits before the decimal point and 18 after it, so a sum can need more than 28. The rounded sum can then lose a small fill. The assumptions say that sums are exact and that a fill past the total is refused.
- **Minimal input:**

```python
c = OrderConsumer()
c.consume_messages([
    "1, BUY, BTC, 10000000000, NEW",
    "1, BUY, BTC, 10000000000, FILLED",
    "1, BUY, BTC, 0.000000000000000001, FILLED",
])
```

- **Wrong output:** `["APPLIED", "APPLIED", "APPLIED"]`
- **Right output:** `["APPLIED", "APPLIED", "OVERFILL"]`
- **Second symptom:** When the total is `10000000000.000000000000000001`, the same two fills should complete the order. The candidate leaves it at `IN_PROGRESS`, and every further fill of that tiny size is accepted without any progress.
- **Caught by:** `test_long_quantities_are_exact`. The test named `test_fractions_are_exact` passes, because its sums are short.
- **Fix:**

```diff
-from decimal import Decimal
+from decimal import Context, Decimal
...
+_EXACT = Context(prec=60)
...
-        new_filled = order.filled + quantity
+        new_filled = _EXACT.add(order.filled, quantity)
```

- **Why an LLM makes this mistake:** "Use `Decimal` for money" is common advice, and it does fix `0.1 + 0.2`. The model treats `Decimal` as exact in general. The constructor is exact, but the `+` operator rounds to the context precision.

**Bug 2:** `OrderConsumer.list_orders`, line 181. A full last page returns a cursor when no older order remains.

- **What is wrong:** The code takes a full page as a sign that more orders exist. That is false when the last page holds exactly `limit` orders. The assumptions say that the next cursor is `None` when no older order remains.
- **Minimal input:**

```python
c = OrderConsumer()
c.consume("1, BUY, BTC, 1, NEW")
c.list_orders(1)[1]
```

- **Wrong output:** `1`
- **Right output:** `None`
- **Caught by:** `test_exact_last_page`. The test named `test_walk` passes, because its last page is only partly full.
- **Fix:**

```diff
-        next_cursor = start + 1 if len(page) == limit else None
+        next_cursor = start + 1 if start > 0 else None
```

- **Why an LLM makes this mistake:** Many API clients guess that there is another page when the current page is full, because they cannot see the rest of the data. The model repeats that habit in code that already knows the answer from `start`. The only visible effect is one extra empty page, so a quick manual check looks right.

**Bug 3:** `KeyedOrderConsumer.consume`, line 240. The comparison for a repeated key leaves out the order type.

- **What is wrong:** The fingerprint holds the order id, the operation, the symbol and the quantity. It omits `order_type`. The assumptions say that a repeated key with different order fields returns `KEY_CONFLICT`. Here a fill or a cancel that reuses the key of its `NEW` line is reported as a harmless `DUPLICATE`. The producer's bug stays hidden, and the event is lost without a warning.
- **Minimal input:**

```python
c = KeyedOrderConsumer()
c.consume_messages([
    "1, BUY, BTC, 10, NEW, a",
    "1, BUY, BTC, 10, FILLED, a",
])
```

- **Wrong output:** `["APPLIED", "DUPLICATE"]`
- **Right output:** `["APPLIED", "KEY_CONFLICT"]`
- **Caught by:** This bug is silent: no existing test catches it. `test_conflict` changes only the quantity or the order id under a repeated key.
- **Fix:** Store and compare the whole `Message`, so that no field can be forgotten.

```diff
-        self._applied: dict[str, tuple[str, str, str, Decimal]] = {}
+        self._applied: dict[str, Message] = {}
...
-        fingerprint = (message.order_id, message.operation, message.symbol, message.quantity)
         if key in self._applied:
-            return DUPLICATE if self._applied[key] == fingerprint else KEY_CONFLICT
+            return DUPLICATE if self._applied[key] == message else KEY_CONFLICT
         outcome = self._apply(message)
         if outcome == APPLIED:
-            self._applied[key] = fingerprint
+            self._applied[key] = message
```

- **Why an LLM makes this mistake:** The model builds a fingerprint by hand from the fields that describe the order, and it treats the order type as routing information. The tuple looks complete, and nothing in the code points to the missing field.
- **Missing test:** Add this method to the `IdempotencyKey` class in `test_solution.py`.

```python
    def test_same_key_with_another_order_type_conflicts(self):
        consumer, outcomes = fed([
            "1, BUY, BTC, 10, NEW, a", "1, BUY, BTC, 10, FILLED, a",
            "1, BUY, BTC, 10, CANCEL, a"], KeyedOrderConsumer)
        self.assertEqual(outcomes, [APPLIED, KEY_CONFLICT, KEY_CONFLICT])
        self.assertEqual(consumer.get_order_status("1"), NEW)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for the right location and a correct explanation.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct and small fix. For Bug 3, the fix also needs a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug by reading the specification. |
| 5 to 7 | This is a fair review. You probably relied on the failing tests and missed the silent bug. |
| 0 to 4 | Practice again. Check each assumption in `question.md` against the code, one at a time. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
