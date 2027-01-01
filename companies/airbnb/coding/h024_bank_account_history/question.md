# h024: Bank account with time-range history

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** 45 minutes, stage not shown | **Reported:** month not shown | **Mentions:** 2 | **Difficulty:** easy | **Frequency:** low

**Source:** a reported Airbnb interview (month not shown). Only a two-sentence summary on a listing card was available. It gives the four method signatures and the speed goal. The return values, the rules, the examples, the variants and the follow-ups below are mine.

## Problem

Write a class `BankAccount` for one account that starts with a balance of 0. It has four methods:

- `deposit(timestamp, amount)` adds money at that time. It returns nothing.
- `withdraw(timestamp, amount)` takes money out at that time and returns `True`. When the balance is too small, it returns `False` and changes nothing.
- `transaction_history(start, end)` returns the transactions from time `start` to time `end`, with both ends included. The list is in time order.
- `balance(timestamp)` returns the balance at that time, after every transaction made at or before it.

A transaction is a `Transaction(timestamp, kind, amount)` named tuple. Its `kind` is `"deposit"` or `"withdraw"`, and its `amount` is positive in both cases.

The history can grow very large. The two time queries should then be faster than a scan over the whole history.

This question covers one account. The four-level banking assessment is a separate entry (h001).

## Examples

The source gives no examples. Both examples are mine, and they follow the choices in the Assumptions section.

**Example 1:** The base class, on a new account.

| Call | Result | Reason |
|---|---|---|
| `deposit(1, 100)` | `None` | |
| `deposit(3, 50)` | `None` | |
| `withdraw(3, 30)` | `True` | Two transactions may share a time. |
| `withdraw(5, 500)` | `False` | Only 120 is available. |
| `deposit(8, 20)` | `None` | |
| `balance(0)` | `0` | Nothing had happened yet. |
| `balance(2)` | `100` | |
| `balance(3)` | `120` | Both transactions at time 3 count. |
| `balance(99)` | `140` | |
| `transaction_history(3, 5)` | `[(3, "deposit", 50), (3, "withdraw", 30)]` | The refused withdrawal is not listed. |
| `transaction_history(4, 7)` | `[]` | |
| `totals(1, 5)` | `(150, 30)` | This call belongs to variant 1. |

**Example 2:** Variant 2, where entries may arrive late, on a new account.

| Call | Result | Reason |
|---|---|---|
| `deposit(10, 100)` | `None` | |
| `withdraw(20, 80)` | `True` | |
| `deposit(5, 10)` | `None` | It arrives late. |
| `balance(5)` | `10` | |
| `balance(20)` | `30` | The late deposit counts here too. |
| `withdraw(12, 40)` | `False` | Time 12 has 110, but time 20 would fall to -10. |
| `withdraw(12, 30)` | `True` | |
| `balance(12)` | `80` | |
| `balance(20)` | `0` | |

## Constraints

The source states no limits. I chose these:

- There are up to $10^5$ transactions and up to $10^5$ queries, mixed in any order.
- Timestamps are integers of at least 0. Amounts are positive integers in cents.
- In the base class, the timestamps of recorded transactions never decrease.

## Variants

The source lists no variants. Both are mine.

1. **Totals over a range:** Add `totals(start, end)`. It returns a pair with the money deposited and the money withdrawn in the range, with both ends included. It should not visit every transaction in the range.
2. **Late entries:** Write `LateEntryBankAccount`. It has the same methods, but transactions may arrive with any timestamp. A withdrawal is accepted only when the balance stays at 0 or more right after it and right after every transaction that comes later in the history. Later transactions that share a timestamp are checked one at a time, in their order of arrival.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How would you make late entries fast when they are common?
2. How would you store this in a SQL database?
3. Two threads withdraw at the same time. What can go wrong, and how do you prevent it?
4. The history no longer fits in memory. What do you keep, and what do you move out?
5. A range can hold millions of transactions. How should `transaction_history` return them?
6. A deposit turns out to be a mistake. How do you correct it without losing the audit trail?

## Assumptions

- **Order of arrival:** The base class takes transactions in time order. A timestamp smaller than the last recorded one raises `ValueError`. Variant 2 drops this rule.
- **Equal timestamps:** They are allowed. Transactions with the same timestamp keep their order of arrival, also in variant 2.
- **Overdraft:** A withdrawal larger than the balance returns `False`. Nothing is recorded, so it does not affect the order rule either. Taking out the exact balance is allowed.
- **Order of checks:** A bad argument or a timestamp out of order raises `ValueError` before the balance is checked.
- **Range ends:** `start` and `end` are both included. When they are equal, the range covers that single time. When `start > end`, the range is empty, so the history is `[]` and the totals are `(0, 0)`.
- **Balance ends:** `balance(t)` includes transactions made exactly at `t`. It is 0 before the first transaction. A time after the last transaction gives the latest balance.
- **Refused withdrawals in variant 2:** A refusal is final. A later deposit with an earlier timestamp does not bring it back.
- **Bad arguments:** A recorded timestamp must be an integer of at least 0, and an amount must be an integer of at least 1. A query time may be any integer, and a negative one comes before all transactions. Booleans and all other types raise `ValueError`.
- **Returned list:** The caller may change the returned list, and the account is not affected.
