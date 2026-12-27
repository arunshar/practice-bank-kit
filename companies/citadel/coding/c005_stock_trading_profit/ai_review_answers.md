# c005 AI review answers

Do not read this page before you finish the card. `ai_candidate.py` contains three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original file.

**Bug 1:** `max_profit_at_most_k`, line 60. The shortcut for a large `k` starts one step too early.

- **What is wrong:** The code drops the limit when `k >= (n - 1) // 2`. A list of `n` days has room for `n // 2` separate trades, so the limit can still bind at `k = n // 2 - 1` when `n` is even. For odd `n` the two expressions are equal, so the bug appears only on lists of even length.
- **Minimal input:** `max_profit_at_most_k([1, 2, 1, 2], 1)` returns 2. The right output is 1.
- **Caught by:** `test_limit_boundary_at_half_the_days`, `test_huge_prices_stay_exact` and `test_against_brute_force`.
- **Fix:**

```diff
-    if k >= (n - 1) // 2:
+    if k >= n // 2:
```

- **Why an LLM makes this mistake:** It has seen both `n // 2` and `n - 1` near this problem, because `n` days have `n - 1` daily moves. The mixed expression looks careful, and it passes the main example, which has seven days.

**Bug 2:** `max_profit_with_rules`, lines 131 to 133. The branch without a binding limit does not enforce the cooldown.

- **What is wrong:** `prev_cash = cash` runs before the purchase is priced. At that point `prev_cash` holds the cash from yesterday, and it includes a sale made yesterday. The cooldown needs the cash from two days ago. The code therefore blocks only a purchase on the day of the sale, and it allows one on the next day. The branch with a binding limit reads the older value correctly.
- **Minimal input:** `max_profit_with_rules([1, 5, 1, 5], cooldown=True)` returns 8. The right output is 4, because a sale on day 1 blocks a purchase on day 2.
- **Caught by:** `test_cooldown_boundary`, `test_rules` and `test_against_brute_force`.
- **Fix:**

```diff
-            prev_cash = cash
-            cash = max(cash, hold + price - fee)
-            hold = max(hold, (prev_cash if cooldown else cash) - price)
+            available = prev_cash if cooldown else cash
+            prev_cash, cash, hold = (
+                cash,
+                max(cash, hold + price - fee),
+                max(hold, available - price),
+            )
```

- **Why an LLM makes this mistake:** The save-then-update pattern is common in rolling dynamic programs, and the name `prev_cash` sounds right. The order of the three lines decides whether it means one day ago or two days ago.

**Bug 3:** `max_profit_with_rules`, line 138. The starting value of `hold_row` is a fixed number that real input can pass.

- **What is wrong:** `-10**9` stands for "no share is held yet". When a price is above `10**9`, a real purchase costs more than the placeholder, so `max` keeps the placeholder. The code then acts as if it had bought a share for `10**9`. The question sets no limit on the size of a price. Only the branch with a binding trade limit has this problem.
- **Minimal input:** With `b = 2 * 10**9`, `max_profit_with_rules([b, b + 5, b, b + 5], 1)` returns 1000000005. The right output is 5.
- **Caught by:** silent: no existing test catches it. `test_huge_prices_stay_exact` uses huge prices, but it calls this function without a limit.
- **Fix:**

```diff
-    hold_row = [-10**9] * (max_trades + 1)
+    hold_row = [-prices[0]] * (max_trades + 1)
```

- **Why an LLM makes this mistake:** Many published solutions use a large constant as minus infinity, because their problem statements limit the prices. The assistant copies the constant and does not check that this question has no such limit.

This test method catches Bug 3. Add it to `AdversarialTests`:

```python
    def test_limited_rules_with_prices_above_a_billion(self):
        big = 2 * 10**9
        prices = [big, big + 5, big, big + 5]
        self.assertEqual(max_profit_with_rules(prices, 1), 5)
        self.assertEqual(max_profit_with_rules(prices, 1, fee=2), 3)
        self.assertEqual(max_profit_with_rules([p + big for p in EXAMPLE], 2), 13)
```

A more general test also works. Adding the same constant to every price must never change the answer, so you can compare each function on `prices` and on a shifted copy.

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with both the wrong and the right output.
- Give 1 point for a correct fix that breaks nothing else. For Bug 3, this point also needs a new test that fails before the fix.
- Take away 1 point for each correct piece of code that you reported as a bug without a failing input. The downward loop over `t` is correct, for example.

A score of 8 or 9 is strong. A score of 6 or 7 usually means that you fixed what the tests showed and missed the silent bug. A score of 5 or less means that you should repeat the card after you review `solution.md`.
