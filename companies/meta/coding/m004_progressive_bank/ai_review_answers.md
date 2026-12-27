# m004 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `Bank._settle`, line 179. A late payment is logged at the wrong time.

- **What is wrong:** A payment can be due at time 5 and be processed by a call at time 100. The code writes the current clock `self._now` into the balance log, but the money left at the due time. Every question about a time between the two gets the old balance.
- **Minimal input:**

```python
b = Bank()
b.create_account(0, "a")
b.deposit(0, "a", 10)
b.schedule_payment(1, "a", 4, 4)   # due at 5
b.get_balance(100, "a", 5)
```

- **Wrong output:** `10`
- **Right output:** `6`
- **Caught by:** `test_late_processing_keeps_the_due_time_in_history` is the direct test. `test_example_3_level_4`, `test_many_events` and `test_scheduled_payments_against_brute_force` also fail.
- **Fix:**

```diff
-        self._change(payment.owner, -payment.amount, self._now)
+        self._change(payment.owner, -payment.amount, due)
```

- **Why an LLM makes this mistake:** Every other method logs the time of the current call, so the model repeats that pattern. The current balance stays correct, and only a question about the past shows the error. The parameter `due` is unused in this method, which is a useful sign for a reviewer.

**Bug 2:** `PendingTransferBank._reassign`, line 256. A merge moves only one side of a transfer when the deleted account holds both sides.

- **What is wrong:** After one merge, an account can be the source and the target of the same open transfer. A second merge must rewrite both fields. The `elif` skips the target, so the transfer still names a deleted account.
- **Minimal input:**

```python
b = PendingTransferBank(window=10)
for name in ("a", "b", "c"):
    b.create_account(0, name)
b.deposit(0, "b", 9)
b.transfer(1, "b", "c", 9)
b.merge_accounts(2, "b", "c")      # b is now the source and the target
b.merge_accounts(3, "a", "b")
b.accept_transfer(4, "a", "transfer1")
```

- **Wrong output:** `False`. If nobody accepts and you call `b.get_balance(11, "a", 11)` in place of the last line, the refund raises `KeyError: 'b'`.
- **Right output:** `True`. The refund case must return `9`.
- **Caught by:** `test_merge_of_an_account_that_holds_both_sides`. The randomized test for pending transfers does not catch it.
- **Fix:**

```diff
         if transfer.source == old:
             transfer.source = new
-        elif transfer.target == old:
+        if transfer.target == old:
             transfer.target = new
```

- **Why an LLM makes this mistake:** `transfer` refuses equal ids, so source and target look mutually exclusive, and `elif` looks tidy. The model does not check whether a later merge breaks that rule.

**Bug 3:** `PendingTransferBank.top_activity`, lines 289 and 290. A rejected call still moves the clock.

- **What is wrong:** Assumption 2 says that a call with a bad argument changes nothing and does not move the clock. This method runs `_advance` before it checks `n`. A call with a negative `n` raises `ValueError` as it should, but it has already refunded transfers and moved the clock.
- **Minimal input:**

```python
b = PendingTransferBank(window=10)
b.create_account(0, "a")
b.create_account(0, "b")
b.deposit(0, "a", 5)
b.transfer(1, "a", "b", 5)
try:
    b.top_activity(20, -1)         # rejected, as it should be
except ValueError:
    pass
b.accept_transfer(5, "b", "transfer1")
```

- **Wrong output:** The last call raises `ValueError: timestamp must be an integer of at least 20, got 5`.
- **Right output:** `True`
- **Caught by:** silent: no existing test catches it. `test_version_specific_arguments` checks that the error is raised, but it never checks the state of the pending bank afterwards.
- **Fix:**

```diff
-        self._advance(timestamp)
         _check_int("n", n, 0)
+        self._advance(timestamp)
         return self._rank(n)
```

- **Why an LLM makes this mistake:** The rule "settle due events first" is the main idea of the design, so the model puts that line first by habit. The two orders look the same when only the exception is checked. `Bank.top_spenders` has the right order, so comparing the two classes shows the difference.
- **Missing test:** Add this method to `ValidationTests`. It fails on the candidate and passes after the fix.

```python
def test_rejected_ranking_call_does_not_move_the_clock(self):
    b = funded(PendingTransferBank(10), a=5, b=0)
    b.transfer(1, "a", "b", 5)
    with self.assertRaises(ValueError):
        b.top_activity(20, -1)
    self.assertIs(b.accept_transfer(5, "b", "transfer1"), True)
    self.assertEqual(b.get_balance(5, "b", 5), 5)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
