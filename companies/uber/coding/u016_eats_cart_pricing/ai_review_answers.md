# u016 AI review answers

The candidate passes 32 of the 37 existing tests. It has 3 planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original ai_candidate.py.

**Bug 1:** `BuyOneGetOne.apply`, line 315. The offer makes the most expensive units free.

- **What is wrong:** The code sorts the unit credits from high to low and then gives the free units to the front of the list. The contract in question.md says that the free units are the cheapest ones. The result is right when all units have the same credit, so a simple cart hides the bug.
- **Minimal input:** Price one unit of item `x` at 1000 and one unit of item `x` at 600, on two lines, with `PricingEngine([BuyOneGetOne("x")])`.
- **Wrong output:** The total is 600.
- **Right output:** The total is 1000, because the unit at 600 is free.
- **Caught by:** `ExampleTests.test_example_4_buy_one_get_one` and `RandomPricingTests.test_against_reference`. The random test also fails because of bug 2, so it stays red until both are fixed.
- **Fix:** Sort from low to high.

```diff
                 if line.item.item_id == self.item_id
             ),
-            reverse=True,
         )
```

- **Why an LLM makes this mistake:** Many discount puzzles ask for the largest saving, and there a descending sort is right. The model reuses that greedy pattern. The rule about the cheapest units appears only in the Assumptions section.

**Bug 2:** `_expired`, line 46. An offer still works at its expiry time.

- **What is wrong:** The code uses `now > expires_at`, which treats the valid period as closed at the end. The contract says that an offer is valid while `now < expires_at`. Coupons and buy-one-get-one offers share this helper, so both are wrong for that one moment.
- **Minimal input:** Price one unit at 1000 with `CouponPromotions([Coupon("SOON", percent_bp=2000, expires_at=100)])`, `coupon_codes=["SOON"]` and `now=100`.
- **Wrong output:** The total is 800, and there are no notes.
- **Right output:** The total is 1000, and the notes are `("SOON: expired",)`.
- **Caught by:** `StrategyTests.test_coupon_limits_and_notes`, `StrategyTests.test_bogo_expiry_and_other_items`, `CartServiceTests.test_coupon_expires_between_view_and_checkout` and `RandomPricingTests.test_against_reference`.
- **Fix:** Include the boundary.

```diff
-    return expires_at is not None and now > expires_at
+    return expires_at is not None and now >= expires_at
```

- **Why an LLM makes this mistake:** The phrase "expired" reads like "past the expiry time", and `>` matches that reading. The half-open rule is stated once, and nothing in the code looks wrong without it.

**Bug 3:** `CartService.set_line_quantity`, line 678. A line edit ignores the cart status.

- **What is wrong:** Every other change goes through `_for_change`, which raises `CartNotOpen` unless the cart is open. This method calls `_find` and compares only the line version. A device can therefore edit a cart that is locked for payment or already checked out.
- **Minimal input:** Use a menu with fries at 400, an engine with no rules, and a `charge` that returns `True`. Open a cart, call `add_item(cart, "fries", [], 1, 1)`, and then `checkout(cart, 2, 400, 0)`. Then call `set_line_quantity(cart, 1, 5, 1)`.
- **Wrong output:** The call returns 3. The finished cart now holds 5 fries, but the customer paid for 1.
- **Right output:** The call raises `CartNotOpen`, and the cart stays at version 2.
- **A worse case:** Make the same edit while `charge` is running. The edit moves the cart to version 3, so checkout no longer recognizes its own attempt. The customer is charged, but the cart stays `LOCKED` for good. A retry at version 2 raises `VersionConflict`, and `open_cart` keeps returning the stuck cart.
- **Caught by:** silent: no existing test catches it. The tests that expect `CartNotOpen` call only `add_item`, and the tests for `set_line_quantity` use only an open cart.
- **Fix:** Check the status before the line version.

```diff
             cart = self._find(cart_id)
+            if cart.status is not CartStatus.OPEN:
+                raise CartNotOpen(cart_id)
             line = cart.lines.get(line_id)
```

- **Why an LLM makes this mistake:** The shared helper checks the status and the cart version together, and this variant must skip the cart version. The model replaces the whole helper to avoid one check, and it loses the other check too. The variant text names only the line version, so the missing rule is easy to overlook.

Add this test to the `CartServiceTests` class. It covers the locked state and the checked-out state:

```python
    def test_line_edit_is_refused_after_checkout_starts(self):
        quote = self.filled()
        line_id = next(iter(self.service.get(self.cart).lines))
        self.pay.fail_after_charge = True
        with self.assertRaises(TimeoutError):
            self.service.checkout(self.cart, 2, quote.receipt.total, 0)
        with self.assertRaises(CartNotOpen):
            self.service.set_line_quantity(self.cart, line_id, 5, 1)
        order = self.service.checkout(self.cart, 2, quote.receipt.total, 0)
        self.assertEqual(order.receipt, quote.receipt)
        with self.assertRaises(CartNotOpen):
            self.service.set_line_quantity(self.cart, line_id, 5, 1)
```

A stronger suite would also call `set_quantity`, `apply_coupon` and `remove_coupon` on a locked cart. The candidate handles those three calls correctly, but no existing test proves it.

**Scoring:** Give up to 3 points for each of the 3 bugs, for 9 points in total.

- **Find (1 point):** The candidate names the function and explains the cause. A failing test name alone earns nothing here.
- **Prove (1 point):** The candidate gives a small input with both the wrong output and the right output.
- **Fix (1 point):** The fix is small and correct, and the existing tests for that function pass. For bug 3, the candidate must also write a test that fails before the fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug by checking each cart change against the cart status. |
| 5 to 7 | This is a solid result. The candidate usually fixed both visible bugs and missed the silent one, or proved it only in part. |
| 0 to 4 | This needs more practice. Read the Assumptions section line by line against the code, and then try again. |

Take away 1 point for each false alarm that the candidate defends as a bug after a check with a real input. Rewriting the whole file also costs 1 point, because the round tests review skill.
