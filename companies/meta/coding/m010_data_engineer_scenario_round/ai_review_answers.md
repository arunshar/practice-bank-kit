# m010 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_DAILY_TIP_SQL`, line 98, returned by `fixed_daily_tip_sql`. The seven-day total loses the days before the report starts.

- **What is wrong:** The `daily` step keeps only the days from `:start_day` to `:end_day`. The window function runs after that filter, so it cannot see the six days before `:start_day`. The frame of `6 PRECEDING` is right, but the rows that it needs are gone.
- **Minimal input:** Use one creator `(1, 'US', 0)`, one settled tip of 100 cents at `2026-08-31 12:00:00`, no refunds, and a report from 2026-09-01 to 2026-09-01.
- **Wrong output:** `net_7d_cents` is 0.
- **Right output:** `net_7d_cents` is 100.
- **Caught by:** `DailyTipSql.test_question_example`, `DailyTipSql.test_window_edge_is_seven_days` and `DailyTipSql.test_random_against_brute_force`.
- **Fix:** Keep the earlier days in `daily`, and filter on the start day after the window has run.

```diff
-    WHERE d.date_day BETWEEN :start_day AND :end_day
+    WHERE d.date_day <= :end_day
       AND COALESCE(c.is_test, 0) = 0
     GROUP BY d.date_day, c.creator_id, c.country
-)
+),
+rolling AS (
 SELECT
     date_day,
     ...
     )                                       AS net_7d_cents
 FROM daily
+)
+SELECT * FROM rolling
+WHERE date_day >= :start_day
 ORDER BY date_day, creator_id
```

- **Why an LLM makes this mistake:** The broken query already has this `BETWEEN` filter, and it looks like a direct copy of the date rule. A model that repairs the visible faults tends to keep the lines that look right. The fault only shows when one thinks about the order in which SQL runs the filter and the window.

**Bug 2:** `first_overspend_alerts`, line 202. The code decides on an alert before it has added every tip of the same second.

- **What is wrong:** The rule says that the running total at time t includes every tip at time t. The loop compares the total with the limit after each single tip. When several tips share a second, the alert can carry a partial total, and that total depends on the input order.
- **Minimal input:** Viewer 1 has settled tips of 60 and then 50 cents, both at `2026-09-01 05:00:00`, and `limit_cents` is 40.
- **Wrong output:** `[Alert(1, "2026-09-01 05:00:00", 60)]`. If the two tips are swapped, the total becomes 50.
- **Right output:** `[Alert(1, "2026-09-01 05:00:00", 110)]` in both orders.
- **Caught by:** `OverspendAlerts.test_same_second_counts_together_in_any_order` and `OverspendAlerts.test_random_against_brute_force`.
- **Fix:** Compare the total only after the last tip of each second.

```diff
-        for now, amount in events:
+        for i, (now, amount) in enumerate(events):
             total += amount
             while now - events[left][0] >= window:
                 total -= events[left][1]
                 left += 1
-            if total > limit_cents:
+            last_of_second = i + 1 == len(events) or events[i + 1][0] != now
+            if last_of_second and total > limit_cents:
```

- **A fix that is not enough:** Sorting by `(time, amount)` makes the result independent of the input order, but the alert can still carry a partial total.
- **Why an LLM makes this mistake:** The usual sliding window template checks the condition after each element. That template is correct when all times differ, and most examples have different times.

**Bug 3:** `_settled_tips_by_sender`, line 175. Unsettled tips skip two of the input checks.

- **What is wrong:** The `continue` for unsettled tips comes before the `tip_id` check and the time check. `question.md` says that a repeated `tip_id` or a badly formed time raises `ValueError`, even when the tip is not settled. Both symptoms come from this one misplaced line, so count them as one bug.
- **Minimal input:** `[Tip(1, 7, 1, "2026-02-30 00:00:00", 5, "failed")]` with `limit_cents=100`. A second input is a settled tip and a failed tip that share `tip_id` 1.
- **Wrong output:** The code returns `[]` for both inputs.
- **Right output:** The code raises `ValueError` for both inputs.
- **Caught by:** This bug is silent: no existing test catches it. `test_bad_input` uses only settled rows for the repeated id and for the bad times. Its one unsettled row has a bad amount, and the candidate checks the amount before the `continue`.
- **Fix:** Run every check first, and use the status only to decide whether to keep the row.

```diff
-        if tip.status != "settled":
-            continue
         if tip.tip_id in seen_ids:
             raise ValueError(f"duplicate tip_id: {tip.tip_id}")
         seen_ids.add(tip.tip_id)
-        by_sender[tip.sender_id].append((_parse_time(tip.sent_at), tip.amount_cents))
+        sent_at = _parse_time(tip.sent_at)
+        if tip.status == "settled":
+            by_sender[tip.sender_id].append((sent_at, tip.amount_cents))
```

- **Why an LLM makes this mistake:** An early `continue` is a common way to keep a loop short and to skip work. The rule about unsettled rows is one clause near the end of a long prompt, so it is easy to lose.

**Missing test:** Add this method to the `OverspendAlerts` class. It fails on the original candidate and passes on the reference solution.

```python
def test_unsettled_rows_are_still_validated(self):
    good = self.tip(1, "2026-09-01 00:00:00", 5)
    for status in ("failed", "pending"):
        bad_rows = [
            [good, self.tip(1, "2026-09-01 00:00:00", 5, status=status)],
            [self.tip(1, "2026-02-30 00:00:00", 5, status=status)],
        ]
        for rows in bad_rows:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                first_overspend_alerts(rows, 100)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points: one for finding the cause, one for a failing input with the expected output, and one for a correct fix.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one.
- **5 to 7 points:** This is a passing result. You probably fixed the two bugs that the tests show, and you should practice checking each written rule against the code.
- **0 to 4 points:** Repeat the card on another day. Start by tracing one small input by hand through each function.

Take away one point for each correct line that you report as a bug without a failing input.
