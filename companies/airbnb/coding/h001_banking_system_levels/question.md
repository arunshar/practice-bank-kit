# h001: Four-level banking system with scheduled payments and account merge

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** hard | **Roles:** SWE | **Level:** untagged | **Round:** online assessment, 90 minutes, four levels | **Reported:** Oct 2026 (last asked 31 Oct 2026), also Aug 2026 | **Mentions:** 10

**Source:** a reported Airbnb interview (Oct 2026). The page gives the Level 1 and Level 2 signatures and one-line rules for Levels 3 and 4. It shows no examples, no size limits and few return values.

## Problem

You write one in-memory `Bank` class in four levels. The levels open one at a time, and each level keeps the earlier behavior. Every method takes an integer `timestamp` as its first argument. The signatures of Levels 3 and 4, and all return values, are our choices.

**Level 1:** Basic operations.
- `create_account(timestamp, account_id)` opens an account with balance 0 and returns `True`. It returns `False` when the id is already in use.
- `deposit(timestamp, account_id, amount)` adds money and returns the new balance. It returns `None` when the account is missing.
- `transfer(timestamp, source_account_id, target_account_id, amount)` moves money at once and returns the new balance of the source. It returns `None` and moves nothing when an account is missing, when both ids are the same, or when the source has too little money.

**Level 2:** Ranking.
- `top_spenders(timestamp, n)` returns the `n` accounts with the most outgoing money, largest first. A transfer counts for the sender only, and deposits do not count. Equal totals are ordered by account id, ascending. Each entry is a string such as `"ana(30)"`, which is the id followed by the total.

**Level 3:** Scheduled payments.
- `schedule_payment(timestamp, account_id, amount, delay)` plans a withdrawal that runs at time `timestamp + delay`. It returns an id from one counter for the whole bank: `"payment1"`, `"payment2"`, and so on. It returns `None` when the account is missing.
- `cancel_payment(timestamp, account_id, payment_id)` returns `True` when it stops a payment of that account that is still waiting, and `False` otherwise.
- `get_payment_status(timestamp, account_id, payment_id)` returns `"SCHEDULED"`, `"PROCESSED"`, `"CANCELLED"` or `"FAILED"`. A payment fails when the account has too little money at the due time. The method returns `None` when the account is missing or has no such payment.
- Every payment that is due must run before any later call reads or changes the state. A payment due at time `t` therefore runs before a call made at time `t`.
- A payment that succeeds also adds to the outgoing total of Level 2.

**Level 4:** Merging and past balances.
- `merge_accounts(timestamp, id1, id2)` moves the balance, the outgoing total and all payments of `id2` into `id1`, and then deletes `id2`. It returns `True` on success. It returns `False` when an account is missing or both ids are the same.
- `get_balance(timestamp, account_id, time_at)` returns the balance that the account had at time `time_at`. It returns `None` when the account was not open at that time.

## Examples

The source gives no examples. All examples in this file are ours, and they follow the choices in the Assumptions section.

**Example 1:** Levels 1 and 2.

| Call | Result |
|---|---|
| `create_account(1, "ana")` | `True` |
| `create_account(2, "ana")` | `False` |
| `create_account(3, "bo")` | `True` |
| `deposit(4, "ana", 100)` | `100` |
| `deposit(5, "cy", 10)` | `None` |
| `transfer(6, "ana", "bo", 30)` | `70` |
| `transfer(7, "ana", "ana", 5)` | `None` |
| `transfer(8, "bo", "ana", 31)` | `None` |
| `transfer(9, "bo", "ana", 30)` | `0` |
| `top_spenders(10, 5)` | `["ana(30)", "bo(30)"]` |
| `top_spenders(11, 1)` | `["ana(30)"]` |

**Example 2:** Level 3, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `deposit(2, "ana", 100)` | `100` | |
| `schedule_payment(3, "ana", 40, 10)` | `"payment1"` | It is due at 13. |
| `schedule_payment(4, "ana", 25, 20)` | `"payment2"` | It is due at 24. |
| `schedule_payment(5, "ana", 500, 10)` | `"payment3"` | It is due at 15. |
| `schedule_payment(6, "cy", 1, 1)` | `None` | The account is missing. |
| `get_payment_status(12, "ana", "payment1")` | `"SCHEDULED"` | |
| `deposit(12, "ana", 1)` | `101` | Nothing is due yet. |
| `deposit(13, "ana", 1)` | `62` | The payment of 40 ran first. |
| `get_payment_status(13, "ana", "payment1")` | `"PROCESSED"` | |
| `cancel_payment(14, "ana", "payment1")` | `False` | It already ran. |
| `cancel_payment(15, "ana", "payment2")` | `True` | |
| `get_payment_status(15, "ana", "payment2")` | `"CANCELLED"` | |
| `get_payment_status(15, "ana", "payment3")` | `"FAILED"` | The account held only 62. |
| `deposit(30, "ana", 1)` | `63` | The cancelled payment did not run. |
| `top_spenders(31, 1)` | `["ana(40)"]` | The payment that ran counts. |

**Example 3:** Level 4, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `deposit(4, "bo", 50)` | `50` | |
| `schedule_payment(5, "bo", 20, 10)` | `"payment1"` | It is due at 15. |
| `merge_accounts(8, "ana", "bo")` | `True` | |
| `get_payment_status(9, "ana", "payment1")` | `"SCHEDULED"` | The payment moved to `ana`. |
| `get_payment_status(9, "bo", "payment1")` | `None` | `bo` was deleted. |
| `get_balance(20, "ana", 7)` | `100` | The merge had not happened. |
| `get_balance(21, "ana", 8)` | `150` | The merge counts at its own time. |
| `get_balance(22, "ana", 15)` | `130` | The moved payment charged `ana`. |
| `get_balance(23, "bo", 7)` | `50` | `bo` still existed at 7. |
| `get_balance(24, "bo", 8)` | `None` | `bo` was deleted at 8. |
| `get_balance(25, "bo", 1)` | `None` | `bo` was not open yet. |
| `top_spenders(26, 5)` | `["ana(20)"]` | |

## Constraints

- The source states no limits on the number of calls, accounts or payments.
- The source gives 90 minutes for all four levels.
- Timestamps never decrease from one call to the next. Amounts are positive integers, and delays are integers of at least 0. These limits are ours.

## Variants

The assessment rotates between versions of the same problem. The source describes the three below by level. The method names are ours, except for `transfer` and `accept_transfer` in Variant 1. The examples are also ours.

**Variant 1, pay and accept-transfer with expiry (coded as `ActivityBank`):**
- **Level 1:** `create_account` and `deposit` work as before. `pay(timestamp, account_id, amount)` takes money out with no receiver and returns the new balance, or `None` when it is refused.
- **Level 2:** `top_activity(timestamp, n)` ranks by incoming plus outgoing money, highest first and then by account id, ascending.
- **Level 3:** `transfer(...)` takes the amount from the source at once and holds it. It returns an id such as `"transfer1"`, or `None` when it is refused. `accept_transfer(timestamp, account_id, transfer_id)` completes the transfer when the receiver calls it, and it returns `True` or `False`. If the receiver does not accept in 24 hours, the hold ends and the money returns to the source.
- **Level 4:** `merge_accounts` combines balances and activity, and it carries over waiting transfers in both directions. `get_balance` answers for a past time.

| Call on `ActivityBank(window=10)` | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `pay(4, "ana", 10)` | `90` | |
| `pay(4, "ana", 91)` | `None` | |
| `top_activity(5, 2)` | `["ana(110)", "bo(0)"]` | 100 came in and 10 went out. |
| `transfer(6, "ana", "bo", 60)` | `"transfer1"` | |
| `get_balance(6, "ana", 6)` | `30` | The money is held at once. |
| `top_activity(6, 2)` | `["ana(110)", "bo(0)"]` | The transfer is not complete. |
| `accept_transfer(7, "ana", "transfer1")` | `False` | Only the receiver can accept. |
| `accept_transfer(7, "bo", "transfer1")` | `True` | |
| `accept_transfer(7, "bo", "transfer1")` | `False` | It was already accepted. |
| `top_activity(7, 2)` | `["ana(170)", "bo(60)"]` | Both sides count now. |
| `transfer(8, "ana", "bo", 30)` | `"transfer2"` | It expires at 18. |
| `accept_transfer(18, "bo", "transfer2")` | `False` | The refund ran first. |
| `get_balance(19, "ana", 17)` | `0` | |
| `get_balance(20, "ana", 18)` | `30` | |
| `top_activity(21, 2)` | `["ana(170)", "bo(60)"]` | The refund is not activity. |

**Variant 2, workspace credits with scheduled transfers (the Oct 2026 rotation, coded as `ScheduledWorkspaces`):** Workspaces take the place of accounts, and credits take the place of money.
- **Level 1:** `create_workspace`, `add_credits` and `transfer_credits` match the Level 1 methods of the base problem.
- **Level 2:** `top_workspaces(timestamp, k)` returns the top `k` workspaces. The source does not say what the ranking measures.
- **Level 3:** `schedule_transfer(timestamp, source_id, target_id, amount, run_at)` plans a transfer for the later time `run_at` and returns its id or `None`. `cancel_transfer(timestamp, source_id, transfer_id)` returns `True` or `False`.
- **Level 4:** `merge_workspaces(timestamp, id1, id2)` adds the credits of `id2` to `id1`, retires `id2` and cancels its scheduled transfers. Transfers that are already due run before that. `balance_history(timestamp, workspace_id)` returns the balance at each point in the history, as a list of `(time, balance)` pairs.

| Call | Result | Reason |
|---|---|---|
| `create_workspace(1, "ana")` | `True` | |
| `create_workspace(1, "bo")` | `True` | |
| `add_credits(2, "ana", 100)` | `100` | |
| `add_credits(2, "bo", 50)` | `50` | |
| `transfer_credits(3, "ana", "bo", 10)` | `90` | |
| `schedule_transfer(4, "bo", "ana", 20, 8)` | `"transfer1"` | |
| `schedule_transfer(4, "bo", "ana", 5, 9)` | `"transfer2"` | |
| `schedule_transfer(4, "ana", "bo", 7, 6)` | `"transfer3"` | |
| `cancel_transfer(5, "ana", "transfer3")` | `True` | |
| `merge_workspaces(8, "ana", "bo")` | `True` | `transfer1` runs first, and `transfer2` is cancelled. |
| `cancel_transfer(8, "ana", "transfer2")` | `False` | |
| `top_workspaces(9, 3)` | `["ana(30)"]` | `ana` sent 10 and `bo` sent 20. |
| `balance_history(10, "ana")` | `[(1, 0), (2, 100), (3, 90), (8, 150)]` | |
| `balance_history(10, "bo")` | `None` | `bo` was retired. |

**Variant 3, workspace credits with delayed cashback (coded as `CashbackWorkspaces`):**
- **Level 1:** The methods are the same as in Variant 2.
- **Level 2:** `top_workspaces(timestamp, k)` ranks by the credits that left the workspace, through transfers and through spending.
- **Level 3:** `spend(timestamp, workspace_id, amount)` uses up credits and returns an id such as `"transaction1"`, or `None` when it is refused. A cashback of 2% arrives 24 hours later. `get_cashback_status(timestamp, workspace_id, transaction_id)` returns `"IN_PROGRESS"`, `"CASHBACK_RECEIVED"` or `None`.
- **Level 4:** `merge_workspaces` carries over balances, totals and transactions, and it redirects cashback that is still pending. `get_balance` answers for a past time.

| Call | Result | Reason |
|---|---|---|
| `create_workspace(1, "ana")` | `True` | |
| `create_workspace(2, "bo")` | `True` | |
| `add_credits(3, "bo", 1000)` | `1000` | |
| `transfer_credits(4, "bo", "ana", 100)` | `900` | |
| `spend(5, "bo", 600)` | `"transaction1"` | The cashback of 12 is due at 86405. |
| `top_workspaces(6, 2)` | `["bo(700)", "ana(0)"]` | |
| `merge_workspaces(7, "ana", "bo")` | `True` | |
| `get_cashback_status(86404, "ana", "transaction1")` | `"IN_PROGRESS"` | |
| `get_cashback_status(86405, "ana", "transaction1")` | `"CASHBACK_RECEIVED"` | |
| `get_cashback_status(86405, "bo", "transaction1")` | `None` | `bo` was deleted. |
| `get_balance(86410, "ana", 86404)` | `400` | |
| `get_balance(86410, "ana", 86405)` | `412` | |
| `get_balance(86410, "bo", 6)` | `300` | |

**Titles only:** The problem list of the source also names nine related entries, and only their titles were visible. They cover a workspace credit system (Levels 1 and 2), progressive banking (Levels 1 to 4), and credit accounts with scheduled transfers. They also cover transfers with an activity ranking and a merge, and transfers with a merge and past balances. The last four are scheduled transfers with a merge and past balances, a workspace ledger with scheduled transfers, basic operations with top spenders, and basic account operations. The four classes above appear to cover all of them, but the titles alone cannot confirm that.

## Follow-ups

The source lists no separate follow-ups, because Levels 2 to 4 play that role. These questions are ours, and they suit a review of the finished code.
1. What changes if `top_spenders` is called far more often than `transfer`?
2. After a merge, how would you make a past balance of `id1` include the past of `id2`?
3. What should happen when a caller still uses the id of a merged account?
4. What changes if many threads or many servers call the bank at once?
5. How would you survive a crash without losing money or running a payment twice?
6. What changes if calls can arrive with timestamps out of order?
7. The balance history grows forever. How would you limit it?
8. How would you split the 90 minutes?

## Assumptions

The source says that the assessment contract fixes the return types, the tie-break, the id format and the order of payments with one timestamp. The contract was not shown, so this list replaces it.

1. **Clock:** Timestamps are integers of at least 0, in seconds, and never decrease. Equal timestamps are allowed. A smaller timestamp raises `ValueError`.
2. **Bad arguments:** An empty or non-string id, an amount below 1, a negative delay, a negative `n` or `k`, and a non-integer number raise `ValueError`. Such a call changes nothing, and it does not move the clock.
3. **Tie at the due time:** Everything due at time `t` runs before a call made at time `t`. So a cancellation at the due time returns `False`, and one that comes one unit earlier succeeds.
4. **Order of events:** Events run by due time. Events with the same due time run in the order of their creation.
5. **Zero delay:** A payment with delay 0 runs before the next call is answered, even when that call has the same timestamp. It cannot be cancelled.
6. **Too little money at the due time:** The payment fails for good and is not retried. A failed payment does not count as spending. `schedule_payment` does not check the balance. A payment of exactly the whole balance succeeds.
7. **Ranking details:** Accounts with a total of 0 are listed. When `n` is larger than the number of accounts, all accounts are returned. Ids compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones.
8. **Numbering:** A refused call does not use up a number.
9. **Payments after a merge:** All payments of `id2` belong to `id1`, including finished ones. Only `id1` can cancel them or ask for their status. Past transfers between the two accounts stay in the outgoing total.
10. **History after a merge:** The source asks that a merge keep the balances, the transactions and the spending of both accounts. Here both balance logs stay readable, each under its own id. The past of `id1` is only its own past. The id `id2` still answers for times before the merge, and it answers `None` from the merge time on.
11. **Reused id:** The id `id2` can be opened again after a merge. The new account starts at 0 and owns none of the old payments, transfers or transactions.
12. **Several changes at one time:** `get_balance` returns the balance after the last change made so far at `time_at`. A `time_at` later than `timestamp` raises `ValueError`.
13. **Variant 1, expiry:** A transfer made at time `t` can be accepted before `t + 86400`. At exactly `t + 86400` the refund runs first.
14. **Variant 1, activity:** A deposit counts as incoming, because Levels 1 and 2 have no other incoming money. A transfer counts for both sides at the moment when it is accepted. A held or refunded transfer does not count.
15. **Variant 1, merge:** A waiting transfer between the two merged accounts stays open. `id1` can accept it, and otherwise `id1` gets the refund.
16. **Variant 2, ranking:** The ranking uses outgoing credits, as in the base problem. Scheduled transfers count when they run. A merge adds the two totals.
17. **Variant 2, schedule:** `run_at` must be later than `timestamp`, or the call raises `ValueError`. A missing workspace or equal ids give `None`. A transfer without enough credits at its run time is dropped.
18. **Variant 2, merge:** The merge cancels every waiting transfer that has `id2` as its source or its target. The source says only that the scheduled transfers of the second workspace are cancelled. The transfers of `id1` with other workspaces stay.
19. **Variant 2, history:** The list starts with the opening of the workspace. It has one pair for each time at which credits moved, with the final balance at that time. A retired workspace gives `None`.
20. **Variant 3, cashback:** Each cashback is rounded down to a whole credit, so a spend of 49 earns 0. The status changes even when the cashback is 0. Cashback does not lower the ranking total, and `transfer_credits` earns no cashback.
