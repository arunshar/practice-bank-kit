# m004: Online assessment: progressive banking system

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, MLE | **Level:** not stated | **Round:** online assessment, 90 minutes, four levels | **Reported:** May 2026 | **Mentions:** 9

**Source:** a reported Meta interview (May 2026). The reports give method signatures and short rules, but they give no examples and no size limits.

## Problem

You write one in-memory `Bank` class in four levels. Each level adds methods to the same class and keeps the earlier behavior. Every method takes an integer `timestamp` as its first argument.

**Level 1:** Basic operations.
- `create_account(timestamp, account_id)` opens an account with balance 0 and returns `True`. It returns `False` when the id is already in use.
- `deposit(timestamp, account_id, amount)` adds money and returns the new balance. It returns `None` when the account is missing.
- `transfer(timestamp, source, target, amount)` moves money and returns the new balance of the source. It returns `None` and changes nothing when an account is missing, when both ids are the same, or when the source has too little money.

**Level 2:** Ranking.
- `top_spenders(timestamp, n)` returns the `n` accounts with the most outgoing money, largest first. Only the source side of a transfer counts as outgoing, so deposits do not count. Equal totals are ordered by account id, ascending. Each entry is a string such as `"ana(30)"`, which is the id followed by the total in parentheses.

**Level 3:** Scheduled payments.
- `schedule_payment(timestamp, account_id, amount, delay)` plans a withdrawal that runs at time `timestamp + delay`. It returns an id from one counter shared by the whole bank: `"payment1"`, `"payment2"`, and so on. It returns `None` when the account is missing.
- `cancel_payment(timestamp, account_id, payment_id)` returns `True` when it stops a payment of that account that is still waiting. It returns `False` otherwise.

**Level 4:** Merging and past balances.
- `merge_accounts(timestamp, id1, id2)` moves the balance, the outgoing total and the waiting payments of `id2` into `id1`, and then deletes `id2`. It returns `True` on success and `False` when the merge is not allowed.
- `get_balance(timestamp, account_id, time_at)` returns the balance that the account had at time `time_at`. It returns `None` when the account did not exist at that time.

## Examples

The source gives no examples. All four examples below are ours, and they follow the choices in the Assumptions section. In every example, a payment or refund that is due at time `t` happens before a call made at time `t`.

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
| `schedule_payment(5, "cy", 1, 1)` | `None` | The account is missing. |
| `deposit(12, "ana", 1)` | `101` | Nothing is due yet. |
| `deposit(13, "ana", 1)` | `62` | The payment of 40 ran first. |
| `cancel_payment(14, "ana", "payment1")` | `False` | It already ran. |
| `cancel_payment(15, "ana", "payment2")` | `True` | |
| `deposit(30, "ana", 1)` | `63` | The cancelled payment did not run. |

**Example 3:** Level 4, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `deposit(4, "bo", 50)` | `50` | |
| `schedule_payment(5, "bo", 20, 10)` | `"payment1"` | It is due at 15. |
| `merge_accounts(8, "ana", "bo")` | `True` | |
| `get_balance(20, "ana", 7)` | `100` | The merge had not happened. |
| `get_balance(21, "ana", 8)` | `150` | The merge counts at its own time. |
| `get_balance(22, "ana", 15)` | `130` | The moved payment charged `ana`. |
| `get_balance(23, "bo", 7)` | `50` | `bo` still existed at 7. |
| `get_balance(24, "bo", 8)` | `None` | `bo` was deleted at 8. |
| `get_balance(25, "bo", 1)` | `None` | `bo` was not open yet. |

**Example 4:** The pending-transfer variant, with a window of 10 time units.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `transfer(4, "ana", "bo", 60)` | `"transfer1"` | |
| `get_balance(5, "ana", 5)` | `40` | The money left at once. |
| `accept_transfer(6, "ana", "transfer1")` | `False` | Only the receiver can accept. |
| `accept_transfer(7, "bo", "transfer1")` | `True` | |
| `transfer(8, "ana", "bo", 40)` | `"transfer2"` | Its window ends at 18. |
| `accept_transfer(18, "bo", "transfer2")` | `False` | The refund ran first. |
| `get_balance(19, "ana", 17)` | `0` | |
| `get_balance(20, "ana", 18)` | `40` | The refund counts at 18. |
| `top_activity(21, 2)` | `["ana(60)", "bo(0)"]` | |

## Constraints

- The source states no limits on the number of calls, accounts or payments.
- The source gives 90 minutes for all four levels. A second report gives a range of 70 to 90 minutes and says that Python, Java and JavaScript are offered.
- Timestamps never decrease from one call to the next. Amounts are positive integers, and delays are integers of at least 0. These limits are ours.

## Variants

**Pending transfers (coded as `PendingTransferBank`):** A second report from May 2026 describes a different level 3. The other levels stay close to the base problem.
- `transfer(timestamp, source, target, amount)` takes the money from the source at once, and the target does not receive it yet. Our version returns an id such as `"transfer1"`, or `None` when the transfer is refused.
- `accept_transfer(timestamp, account_id, transfer_id)` pays the waiting money to the receiver `account_id` and returns `True`, or returns `False` when that is not allowed.
- A transfer that nobody accepts within 24 hours goes back to the source on its own.
- `top_activity(timestamp, n)` is the ranking method under a new name, with the same order and format.
- `merge_accounts` also moves waiting transfers, and `get_balance` works as before.

The report names these methods but does not give full signatures. The timestamp argument, the argument order of `accept_transfer` and the return values are our choices.

**Other themes:** The assessment changes its theme between cycles. The house-building, rating and cloud storage themes have their own entries in this bank (m057, m058 and m053). Four more themes are not coded here, because their inputs and outputs are not described.
- **Shape-placing simulator:** You place shapes named A to E on a board. Each shape goes to the first free spot, counted from the top left. Shapes may not overlap or rotate.
- **Array reduction:** You find the leftmost value `x` that is not zero. You then subtract `x` from the values to its right, and you stop at the first value smaller than `x`. You repeat this over the array.
- **Memory allocator and mountain climber:** Only the titles were available.

## Follow-ups

The source lists no separate follow-ups, because levels 2 to 4 play that role. These questions are ours, and they suit a review conversation about the finished code.
1. What changes if `top_spenders` is called far more often than `transfer`?
2. What changes if many threads or many servers call the bank at once?
3. How would you survive a crash without losing money or running a payment twice?
4. What changes if calls can arrive with timestamps out of order?
5. The history grows forever. How would you limit it?
6. How would you split the 90 minutes?

## Assumptions

1. **Clock:** Timestamps are integers of at least 0 and never decrease. Equal timestamps are allowed. A smaller timestamp raises `ValueError`.
2. **Bad arguments:** An empty or non-string id, an amount below 1, a negative delay, a negative `n` and a non-integer number raise `ValueError`. Such a call changes nothing, and it does not move the clock.
3. **Tie at the due time:** Everything due at time `t` runs before a call made at time `t`. So `cancel_payment` at the due time returns `False`, and a cancellation one unit earlier succeeds. The source does not state this order.
4. **Order of payments:** Payments run by due time, and payments with the same due time run in the order of their creation.
5. **Zero delay:** A payment with delay 0 runs before the next call is answered, even when that call has the same timestamp. It cannot be cancelled.
6. **Too little money at the due time:** The payment is dropped for good. It is not retried, and it cannot be cancelled later. `schedule_payment` does not check the balance.
7. **Payments and the ranking:** The source counts only the source side of transfers, so scheduled payments do not count by default. The constructor flag `payments_count_as_spending=True` counts the payments that ran, because an assessment can define it that way.
8. **Ranking details:** Accounts with a total of 0 are listed. When `n` is larger than the number of accounts, all accounts are returned. Ids compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones.
9. **Payment numbers:** A refused `schedule_payment` does not use up a number.
10. **Merge refusals:** `merge_accounts` returns `False` when the ids are equal or when either account is missing.
11. **Merge and ownership:** Moved payments belong to `id1`, so only `id1` can cancel them. Past transfers between the two accounts stay in the outgoing total.
12. **History after a merge:** The past of `id1` is only its own past. The id `id2` still answers for times before the merge, and it answers `None` from the merge time on. The source leaves this open.
13. **Reused id:** `id2` can be opened again after a merge. It starts at 0 and owns none of the old payments.
14. **Several changes at one time:** `get_balance` returns the balance after the last change made so far at `time_at`. A `time_at` later than `timestamp` raises `ValueError`.
15. **Variant, window:** The window defaults to 86,400, so timestamps are in seconds. A transfer made at time `t` can be accepted before `t + window`. At exactly `t + window` the refund runs first.
16. **Variant, ranking:** A transfer counts as outgoing when it is accepted. A refunded transfer never counts.
17. **Variant, merge:** A waiting transfer between the two merged accounts stays open. `id1` can accept it, and otherwise `id1` gets the refund.
