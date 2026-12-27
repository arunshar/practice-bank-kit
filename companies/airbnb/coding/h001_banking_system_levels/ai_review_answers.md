# h001 AI review answers

This file is the answer key for `ai_candidate.py`. Read it only after your own review. The line numbers refer to the original candidate.

**Bug 1:** `Bank.schedule_payment`, line 220 (the id is built on line 218, and `_settle` pops the entry on line 157).

- **What is wrong:** The heap entry is `(due time, payment id)`, so payments with the same due time run in the string order of their ids. The string `"payment10"` sorts before `"payment2"`. Assumption 4 says that events with the same due time run in the order of their creation.
- **Minimal input:** The account holds 10. Eight payments of 1 are followed by two payments of 2, and all ten are due at time 6.

```python
b = Bank()
b.create_account(0, "a")
b.deposit(0, "a", 10)
for amount in [1] * 8 + [2, 2]:
    b.schedule_payment(1, "a", amount, 5)
[b.get_payment_status(6, "a", p) for p in ("payment9", "payment10")]
```

- **Wrong output:** `["FAILED", "PROCESSED"]`
- **Right output:** `["PROCESSED", "FAILED"]`
- **Caught by:** `BankTests.test_same_due_time_runs_in_creation_order`.
- **Fix:** Put the integer creation number between the due time and the id.

```diff
-        self._due: list[tuple[int, str]] = []
+        self._due: list[tuple[int, int, str]] = []
...
-            due, payment_id = heapq.heappop(self._due)
+            due, _, payment_id = heapq.heappop(self._due)
...
-        payment_id = f"payment{len(self._payments) + 1}"
+        number = len(self._payments) + 1
+        payment_id = f"payment{number}"
...
-        heapq.heappush(self._due, (timestamp + delay, payment_id))
+        heapq.heappush(self._due, (timestamp + delay, number, payment_id))
```

- **Why an LLM makes this mistake:** The pair `(time, id)` is a very common heap entry. The ids look numbered, and every example with fewer than ten payments gives the right order.

**Bug 2:** `ScheduledWorkspaces._alive`, line 382.

- **What is wrong:** The check looks only at the source of a planned transfer. Assumption 18 says that a merge cancels every waiting transfer that has the retired workspace as its source or its target. Here a transfer into the retired workspace still runs. It takes credits from the sender and adds them to an account object that nobody can reach, so the credits disappear. The same check makes `cancel_transfer` return `True` for a transfer that the merge has already cancelled.
- **Minimal input:** `c` plans a transfer into `b`, and then `b` is merged into `a`.

```python
w = ScheduledWorkspaces()
for name in ("a", "b", "c"):
    w.create_workspace(0, name)
w.add_credits(0, "c", 9)
w.schedule_transfer(1, "c", "b", 4, 8)
w.merge_workspaces(5, "a", "b")
w.balance_history(9, "c")
```

- **Wrong output:** `[(0, 9), (8, 5)]`. The history of `a` is `[(0, 0)]`, so the 4 credits are lost.
- **Right output:** `[(0, 9)]`
- **Caught by:** `ScheduledWorkspaceTests.test_merge_cancels_transfers_into_the_retired_workspace` and `RandomizedTests.test_scheduled_workspaces_against_brute_force`.
- **Fix:** Check both sides.

```diff
-        return plan.source.merged_into is None
+        return plan.source.merged_into is None and plan.target.merged_into is None
```

- **Why an LLM makes this mistake:** The Level 4 text says that the merge cancels "its scheduled transfers". The easy reading is the transfers that the workspace sends. The rule for the target appears only in the assumptions, far from the method description.

**Bug 3:** `ActivityBank.accept_transfer`, line 334.

- **What is wrong:** The method calls `_settle` before it checks the ids. Assumption 2 says that a call with a bad argument changes nothing and does not move the clock. Here the call raises `ValueError` as it should, but the clock has already moved and expired transfers have already been refunded. Every other method checks its arguments first.
- **Minimal input:** A call with an empty transfer id arrives at time 50, and then the real acceptance arrives at time 2.

```python
b = ActivityBank(window=10)
b.create_account(0, "a")
b.create_account(0, "b")
b.deposit(0, "a", 5)
b.transfer(1, "a", "b", 5)
try:
    b.accept_transfer(50, "b", "")
except ValueError:
    pass
b.accept_transfer(2, "b", "transfer1")
```

- **Wrong output:** The last call raises `ValueError: timestamp must be an integer of at least 50, got 2`.
- **Right output:** The last call returns `True`.
- **Caught by:** silent: no existing test catches it. `ValidationTests.test_version_specific_arguments` checks that the bad call raises, but it never checks the state of the `ActivityBank` afterwards.
- **Fix:** Move the settling step below the checks.

```diff
-        self._settle(timestamp)
         _check_id("account_id", account_id)
         _check_id("transfer_id", transfer_id)
+        self._settle(timestamp)
```

- **Why an LLM makes this mistake:** The design says that every method settles first, and a refused call must settle too. A model easily applies that rule to invalid calls as well. The exception still appears, so the method looks correct in a quick test.

This test method catches the bug. Add it to `ActivityTests`:

```python
    def test_rejected_accept_does_not_move_the_clock(self):
        b = funded(ActivityBank(10), a=5, b=0)
        b.transfer(1, "a", "b", 5)
        with self.assertRaises(ValueError):
            b.accept_transfer(50, "b", "")
        self.assertIs(b.accept_transfer(2, "b", "transfer1"), True)
        self.assertEqual(b.get_balance(2, "b", 2), 5)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.
- One point is for naming the function and the rule that it breaks.
- One point is for a failing input with the right expected output.
- One point is for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You probably fixed what the tests showed and missed the silent bug, or skipped a proof. |
| 0 to 4 | Practice again. Read the assumptions one by one, and look for the line of code that enforces each one. |

Take away one point for each reported bug that is not real, unless you withdrew it after testing it. Fixing only the failing tests gives at most 6 points, because the suite is green while Bug 3 is still there.
