# h002 AI review answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them, and the third one is silent. The line numbers refer to the original file.

## The bugs

**Bug 1:** `is_payout_due`, line 91, measures wall-clock time where the contract asks for real elapsed hours.

- **What is wrong:** Python ignores the UTC offsets when it subtracts two datetimes that share the same `tzinfo` object. The result is then the difference between the two clock readings. The check for a UTC offset above it passes, so the code looks safe. The answer is wrong whenever the clocks change between check-in and now.
- **Minimal input:** Take `zone = ZoneInfo("America/New_York")`, where the clocks move forward on 8 March 2026. Call `is_payout_due(datetime(2026, 3, 7, 15, tzinfo=zone), datetime(2026, 3, 8, 15, tzinfo=zone))`.
- **Wrong output:** The candidate returns `True`, although only 23 hours have passed.
- **Right output:** The answer is `False`. The payout is due at 16:00 on 8 March.
- **Opposite case:** In autumn the payout is late. From 15:00 on 31 October to 14:00 on 1 November 2026 is exactly 24 real hours, but the candidate returns `False`.
- **Caught by:** `PayoutTests.test_due_counts_real_hours_over_a_clock_change`

```diff
-from datetime import date, datetime, timedelta
+from datetime import date, datetime, timedelta, timezone
...
-    return now - check_in >= PAYOUT_DELAY
+    elapsed = now.astimezone(timezone.utc) - check_in.astimezone(timezone.utc)
+    return elapsed >= PAYOUT_DELAY
```

**Why an LLM makes this mistake:** The usual advice is to use aware datetimes, and most code stops there. The subtraction is also correct when the two zones differ or when both values are in UTC, so common examples never show the problem.

**Bug 2:** `HoldService.place_hold`, lines 242 and 243, commits part of a hold when a later night is taken.

- **What is wrong:** `_transaction` rolls back only when an exception leaves the `with` block. A `return False` leaves the block normally, so the context manager runs `COMMIT`. The nights that were inserted before the clash stay in the table. The guest is told that the hold failed, but it blocks other guests until it expires. This breaks the rule that `place_hold` takes all the nights or none.
- **Minimal input:** Use one listing and the nights of 1, 2 and 3 August. Guest 10 holds the night of 3 August. Guest 11 asks for 1 to 4 August and gets `False`, which is correct. Guest 12 then asks for 1 to 3 August, which are two free nights.
- **Wrong output:** The third call returns `False`, because guest 11 still holds the nights of 1 and 2 August.
- **Right output:** The third call returns `True`.
- **Caught by:** `HoldTests.test_failed_hold_leaves_nothing_behind`. The tests `HoldTests.test_mixed_expired_live_and_free_nights` and `HoldTests.test_random_against_a_plain_dictionary` also fail because of this bug.

```diff
+class _NightTaken(Exception):
+    """Internal signal that rolls back a hold when one of its nights is taken."""
+
+
 class HoldService:
...
-        with self._transaction() as db:
-            now = self.clock()
-            ...
-                if cursor.rowcount != 1:
-                    return False
-        return True
+        try:
+            with self._transaction() as db:
+                now = self.clock()
+                ...
+                    if cursor.rowcount != 1:
+                        raise _NightTaken
+        except _NightTaken:
+            return False
+        return True
```

**Why an LLM makes this mistake:** An early `return False` is the normal way to report a refusal, and the `with` block looks as if it protects everything inside it. The helper and the early return are each reasonable alone. The bug appears only when you read them together.

**Bug 3:** `quote_total`, lines 312 to 315, checks the 64-bit limit before it adds the cleaning fee.

- **What is wrong:** The code compares only `nightly_minor * nights` with `MAX_LONG`. The later addition can pass the limit, and Python integers do not overflow, so the function returns a number that the Java `long` cannot hold. The contract says that `quote_total` raises `OverflowError` above the signed 64-bit limit.
- **Minimal input:** `quote_total(2**63 - 1, 1, 1)`
- **Wrong output:** The candidate returns `9223372036854775808`, which is $2^{63}$.
- **Right output:** The call raises `OverflowError`.
- **Caught by:** silent: no existing test catches it. The existing overflow test already passes the limit with the product alone, and the other limit test stays exactly at the largest allowed total.

```diff
-    subtotal = nightly_minor * nights
-    if subtotal > MAX_LONG:
+    total = nightly_minor * nights + cleaning_minor
+    if total > MAX_LONG:
         raise OverflowError("the total does not fit in a signed 64-bit integer")
-    return subtotal + cleaning_minor
+    return total
```

This test method belongs in `QuoteTests`, and it fails on the candidate:

```python
    def test_cleaning_fee_can_pass_the_64_bit_limit(self):
        self.assertEqual(quote_total(2 ** 63 - 2, 1, 1), 2 ** 63 - 1)
        with self.assertRaises(OverflowError):
            quote_total(2 ** 63 - 1, 1, 1)
```

**Why an LLM makes this mistake:** Multiplication is the step that people connect with overflow, so the guard goes right after it. The same slip in Java is `Math.multiplyExact` followed by a plain `+`.

## Tests to ask for

- A payout check needs one case for each direction of the clock change. The current test covers only the spring change.
- Every method that can refuse inside a transaction needs a test that looks at the state after the refusal.
- A limit needs a test for each term that can push the total past it.

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug as well as the two that the tests show. |
| 5 to 7 | This is a pass. You probably proved both visible bugs and missed the silent one or its test. |
| 3 to 4 | This is borderline. You relied on the failing tests and did not explain the causes. |
| 0 to 2 | Read the contract table again and repeat the card in a week. |

Take away 1 point for each false alarm that you call a blocker without a failing input. Style comments cost nothing, but they earn nothing here.
