# m052: Online assessment: banking with cashback

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, four levels | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). Only a short summary of the four levels was available, and a second listing gave only the title and keywords. The report says that Meta used this task several times. It gives no examples, no size limits and few return values.

## Problem

You write one in-memory class, `CashbackBank`, in four levels. Each level adds to the same class and keeps the earlier behavior. The report gives the method names, the 2% rate, the 24-hour wait, the payment ids and the two status words. The integer `timestamp` that comes first in every method, most return values and the output format are our choices.

**Level 1:** Basic operations.
- `create_account(timestamp, account_id)` opens an account with balance 0 and returns `True`. It returns `False` when the id is already in use.
- `deposit(timestamp, account_id, amount)` adds money and returns the new balance. It returns `None` when the account is missing.
- `pay(timestamp, account_id, amount)` takes money out of the account. The money leaves the bank, so no other account receives it. The call is refused with `None` when the account is missing or has too little money.

**Level 2:** Ranking.
- `top_spenders(timestamp, n)` returns the `n` accounts with the largest total spending, largest first. The total stays gross, so money that comes back later does not lower it. Equal totals are ordered by account id, ascending. Each entry is a string such as `"ana(30)"`.

**Level 3:** Cashback.
- Every successful payment earns 2% cashback, which reaches the paying account 24 hours after the payment.
- `pay` now returns a payment id. One counter serves the whole bank, so the ids are `"payment1"`, `"payment2"`, and so on.
- `get_payment_status(timestamp, account_id, payment_id)` returns `"IN_PROGRESS"` before the cashback arrives and `"CASHBACK_RECEIVED"` afterwards. It returns `None` when the account is missing or has no such payment.

**Level 4:** Merging.
- `merge_accounts(timestamp, account1, account2)` adds the balance and the spending total of `account2` to `account1`, and then deletes `account2`. It returns `True`, or `False` when the merge is not allowed.
- Cashback that `account2` was still waiting for goes to `account1`.
- Payments that `account2` made before the merge can be looked up under `account1`.

## Examples

The source gives no examples. All four examples below are ours, and they follow the choices in the Assumptions section. Timestamps are in seconds, so 24 hours is 86,400. Cashback that is due at time `t` arrives before a call made at time `t` is answered.

**Example 1:** Levels 1 and 2, with the level 3 return value of `pay`.

| Call | Result |
|---|---|
| `create_account(1, "ana")` | `True` |
| `create_account(2, "ana")` | `False` |
| `create_account(3, "bo")` | `True` |
| `deposit(4, "ana", 1000)` | `1000` |
| `deposit(5, "cy", 10)` | `None` |
| `pay(6, "ana", 400)` | `"payment1"` |
| `pay(7, "ana", 601)` | `None` |
| `pay(8, "cy", 1)` | `None` |
| `deposit(9, "bo", 500)` | `500` |
| `pay(10, "bo", 400)` | `"payment2"` |
| `top_spenders(11, 5)` | `["ana(400)", "bo(400)"]` |
| `top_spenders(12, 1)` | `["ana(400)"]` |
| `deposit(13, "ana", 1)` | `601` |

**Example 2:** Level 3, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `deposit(2, "ana", 1000)` | `1000` | |
| `pay(10, "ana", 500)` | `"payment1"` | Its cashback of 10 is due at 86410. |
| `pay(20, "ana", 49)` | `"payment2"` | Its cashback of 0.98 rounds down to 0. |
| `get_payment_status(86409, "ana", "payment1")` | `"IN_PROGRESS"` | |
| `deposit(86409, "ana", 1)` | `452` | |
| `get_payment_status(86410, "ana", "payment1")` | `"CASHBACK_RECEIVED"` | |
| `deposit(86410, "ana", 1)` | `463` | The cashback of 10 has arrived. |
| `get_payment_status(86419, "ana", "payment2")` | `"IN_PROGRESS"` | |
| `get_payment_status(86420, "ana", "payment2")` | `"CASHBACK_RECEIVED"` | A cashback of 0 still changes the status. |
| `deposit(86421, "ana", 1)` | `464` | |
| `get_payment_status(86422, "ana", "payment3")` | `None` | There is no such payment. |
| `top_spenders(86423, 1)` | `["ana(549)"]` | Cashback does not lower the total. |

**Example 3:** Level 4, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `deposit(4, "bo", 1000)` | `1000` | |
| `pay(5, "bo", 600)` | `"payment1"` | Its cashback of 12 is due at 86405. |
| `get_payment_status(6, "ana", "payment1")` | `None` | The payment belongs to `bo`. |
| `pay(6, "ana", 50)` | `"payment2"` | Its cashback of 1 is due at 86406. |
| `merge_accounts(7, "ana", "bo")` | `True` | |
| `get_payment_status(8, "ana", "payment1")` | `"IN_PROGRESS"` | |
| `get_payment_status(9, "bo", "payment1")` | `None` | `bo` was deleted. |
| `deposit(10, "bo", 5)` | `None` | |
| `deposit(11, "ana", 1)` | `451` | |
| `top_spenders(12, 5)` | `["ana(650)"]` | |
| `create_account(13, "bo")` | `True` | This is a new account with an old id. |
| `get_payment_status(14, "bo", "payment1")` | `None` | |
| `deposit(86405, "ana", 1)` | `464` | `ana` received the 12. |
| `get_payment_status(86405, "ana", "payment1")` | `"CASHBACK_RECEIVED"` | |
| `deposit(86406, "bo", 1)` | `1` | The new `bo` received nothing. |

**Example 4:** The net ranking variant, `CashbackBank(cashback_reduces_spending=True)`.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 1000)` | `1000` | |
| `deposit(4, "bo", 1000)` | `1000` | |
| `pay(5, "ana", 500)` | `"payment1"` | |
| `pay(6, "bo", 495)` | `"payment2"` | |
| `top_spenders(7, 2)` | `["ana(500)", "bo(495)"]` | |
| `top_spenders(86405, 2)` | `["bo(495)", "ana(490)"]` | `ana` got 10 back. |
| `top_spenders(86406, 2)` | `["ana(490)", "bo(486)"]` | `bo` got 9 back. |

## Constraints

- The source states no limits on the number of calls, accounts or payments.
- Timestamps never decrease from one call to the next. Amounts are positive integers. These limits are ours.
- Reports about this assessment format give 70 to 90 minutes for all four levels. They describe the assessment as a round without AI tools.

## Variants

**Net ranking (coded as the option `cashback_reduces_spending=True`):** The source says that the spending total includes refunded amounts, and it does not explain the phrase. The base problem reads it as a gross total. In this variant, cashback lowers the spending total of the account at the moment when it arrives. The variant is ours, because it covers the opposite reading.

**Other rates and waits (coded as the options `cashback_percent` and `cashback_delay`):** The defaults are 2 and 86,400. A test suite that counts time in milliseconds needs a delay of 86,400,000. These options are ours.

**Bank with scheduled payments:** The more common banking assessment has transfers, scheduled payments and past balances. It has its own entry in this bank (m004).

## Follow-ups

The source lists only the four levels. These questions are ours, and they suit a review conversation about the finished code.
1. What changes if each payment can have its own cashback wait, for example by merchant?
2. How would you add a refund of a payment?
3. How would you add `get_balance(timestamp, account_id, time_at)` for a past time?
4. What changes if `top_spenders` is called far more often than `pay`?
5. Rounding each payment down loses money for the customer. What would you do about it?
6. After a long quiet period, one call has to handle a million due cashbacks. Is that a problem?
7. How would you make the bank safe for many threads and for a crash?

## Assumptions

1. **Clock:** Timestamps are integers of at least 0, in seconds. Equal timestamps are allowed. A smaller timestamp than the last one raises `ValueError`.
2. **Bad arguments:** An empty or non-string id, an amount below 1, a negative `n` and a non-integer number raise `ValueError`. Such a call changes nothing, and it does not move the clock. The constructor rejects a percent outside 0 to 100 and a delay below 1 in the same way.
3. **Tie at the due time:** Cashback due at time `t` arrives before a call made at time `t`. So a payment at that moment can already use the money, and the status is already `"CASHBACK_RECEIVED"`. One second earlier it is still `"IN_PROGRESS"`.
4. **Rounding:** Money is in whole units, and each cashback is rounded down for its own payment. A payment of 49 earns 0 and a payment of 50 earns 1.
5. **Zero cashback:** Its status still changes after 24 hours.
6. **Return value of `pay`:** Levels 1 and 2 may expect the new balance. Level 3 clearly asks for the payment id, so the finished class returns the id.
7. **Refused payments:** They do not count as spending and do not use up a payment number. An account can spend its balance down to exactly 0.
8. **Ranking details:** Accounts with a total of 0 are listed. When `n` is larger than the number of accounts, all accounts are returned, and `n = 0` gives an empty list. Ids compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones.
9. **Cashback is not a deposit or a payment:** It only raises the balance. It never earns more cashback by itself.
10. **Merge refusals:** `merge_accounts` returns `False` when the ids are equal or when either account is missing.
11. **Merge at the due time:** Cashback due at the time of the merge arrives first and is then merged as part of the balance. It is credited once.
12. **Old id after a merge:** A lookup under `account2` returns `None`. The id can be opened again, and the new account starts at 0 and owns none of the old payments.
