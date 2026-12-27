# d013 AI review answers

This is the answer key. Finish the review in `ai_review.md` before you read it. The candidate has 3 planted bugs. The tests catch two of them, and the third is silent.

The examples use the payment from `question.md`. It captured 2000, item `i_1` cost 500 and item `i_2` cost 1200.

**Bug 1:** `RefundPolicyService._find_risk`, line 356, `while times and times[0] < window_start`.

- **What is wrong:** Assumption 14 says that a request exactly `window_seconds` old no longer counts. The strict comparison keeps that request in the window, so an honest customer can go to manual review.
- **Minimal input:** Use `RiskLimits(max_requests=1, window_seconds=100)`. Request an amount of 1 at time 0, and request an amount of 1 with a new key at time 100.
- **Wrong output:** The second refund is `RISK_REVIEW` with decision `RISK_TOO_MANY_REQUESTS`.
- **Right output:** The second refund is `PENDING_EXECUTION` with decision `AUTO_APPROVED`.
- **Caught by:** `Risk.test_request_count_window`.
- **Fix:**

```diff
-        while times and times[0] < window_start:
+        while times and times[0] <= window_start:
```

- **Why an LLM makes this mistake:** "Remove everything before the window starts" sounds like a strict comparison. Both forms are common in rate limiter code, and only one sentence in the assumptions decides between them.

**Bug 2:** `RefundExecutionService._apply`, line 523, the `UNAVAILABLE` branch.

- **What is wrong:** `UNAVAILABLE` proves only that this one call did nothing. An earlier attempt may have timed out after the money moved. Assumption 11 allows `FAILED_FINAL` only if no attempt of the refund was ever unclear. The candidate looks only at the number of attempts, so it frees money that may already be gone.
- **Minimal input:** Use `max_attempts=2` and a refund of 600. Attempt 1 moves the money and then times out. The lookup returns `None`, because the provider's record is not visible yet. Attempt 2 returns `UNAVAILABLE`.
- **Wrong output:** The status is `FAILED_FINAL` and the balance is `(2000, 0, 2000)`. A full refund is then approved for 2000, and the provider pays 2600 in total for a payment of 2000.
- **Right output:** The status is `UNKNOWN_PROVIDER_RESULT` and the balance is `(2000, 0, 1400)`.
- **Caught by:** `Failures.test_unclear_refund_never_frees_the_money`. The randomized test does not catch it, because its provider shows each record at once.
- **Fix:** Remember on the job that an attempt was unclear.

```diff
 class RefundJob:
     seq: int = 0
+    unclear: bool = False
@@ def _apply
+            if outcome in ("TIMEOUT", "NO_RECORD"):
+                job.unclear = True
             if attempt != job.attempts:
                 return False
@@
             elif outcome == "UNAVAILABLE":
-                status = "FAILED_RETRYABLE" if can_retry else "FAILED_FINAL"
+                if can_retry:
+                    status = "FAILED_RETRYABLE"
+                else:
+                    status = "UNKNOWN_PROVIDER_RESULT" if job.unclear else "FAILED_FINAL"
```

- **Why an LLM makes this mistake:** "Retry until the limit, then fail" is the standard retry pattern. The state machine decides from the latest answer alone, and it looks complete because every answer has a branch. The rule needs memory of the earlier attempts, and no branch shows that this memory is missing.

**Bug 3:** `RefundPolicyService.review_refund`, line 257, the branch for a denied review.

- **What is wrong:** A denied review must give the money back, and an item refund holds money in two places. The branch lowers `account.reserved`, but it does not lower `account.item_used`. The payment balance looks right, while the item stays used up forever. The `FAILED_FINAL` branch in `on_execution_event` handles both places.
- **Minimal input:** Use `RiskLimits(review_amount=100)`. Request item `i_1` for 500, deny the review, and request item `i_1` for 500 with a new key.
- **Wrong output:** The second refund is `REJECTED` with decision `EXCEEDS_BALANCE`, although `get_balance` shows 2000 available.
- **Right output:** The second refund is `RISK_REVIEW` with decision `RISK_HIGH_AMOUNT` and approved amount 500.
- **Caught by:** silent: no existing test catches it. `Risk.test_review` denies an item refund, but it checks only the payment balance afterwards. The randomized test uses no risk limits, so it never reaches a review.
- **Fix:**

```diff
                 account.reserved -= refund.approved
+                for item_id, part in refund.allocations.items():
+                    account.item_used[item_id] -= part
                 refund.decision = f"DENIED_BY {reviewer}"
```

A shared `_release` helper for both branches is a better final form, because the two copies can then never differ.

- **Why an LLM makes this mistake:** The same release step is written twice, in two methods that are far apart. The model wrote the full version for a failed refund and a short version for a denied one. The visible balance is correct in both cases, so the short version looks finished.

This test catches Bug 3. Put it inside the `Risk` class in `test_solution.py`.

```python
    def test_denied_review_frees_the_item(self):
        self.risky(review_amount=100)
        self.create("k1", items=items(("i_1", 500)))
        self.policy.review_refund("r_1", False, "ana")
        view = self.create("k2", items=items(("i_1", 500)))
        self.assertEqual((view["status"], view["approved_amount"]), ("RISK_REVIEW", 500))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right place and saying what is wrong.
- Give 1 point for a proof, which is a failing input with the expected output.
- Give 1 point for a correct fix that changes nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug and proved it. |
| 5 to 7 | This is a fair review. The candidate probably fixed the failing tests and missed the item totals or a proof. |
| 0 to 4 | This review needs more practice. Compare each place that reserves money with each place that releases it. |

Take away 1 point for each false report that the candidate insists on after checking it. A strong candidate also explains why Bug 2 is the most serious one, because it can pay out more than the customer paid.
