# h024: Bank account with time-range history

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** tech screen or phone screen, 45 minutes | **Reported:** Feb 2026 (last asked 19 Feb 2026), also Jan 2026 | **Mentions:** 2 | **Difficulty:** easy | **Frequency:** low

**Source:** a reported Airbnb interview (Feb 2026). The four operations, the signed entries, the included range ends, the time order, the overdraft rule and variants 1 and 2 come from the source. The source prints no examples and leaves some rules open. The exact signatures, the examples, variant 3 and the numbered follow-ups are ours.

## Problem

Write a class `BankAccount` for one account that starts with a balance of 0. It has four methods:

- `deposit(timestamp, amount)` adds money at that time. It returns nothing.
- `withdraw(timestamp, amount)` takes money out at that time and returns the amount paid out. An account must not be overdrawn. When the balance is too small, the method raises `OverdraftError` and changes nothing.
- `transaction_history(start, end)` returns the entries from time `start` to time `end`, with both ends included. The list is in time order. The source also calls this method `transactions`.
- `balance(timestamp)` returns the balance at that time, after every entry made at or before it.

Each deposit or withdrawal records one entry, which is a `Transaction(timestamp, amount)` named tuple. Its `amount` is positive for a deposit and negative for a withdrawal. In the base problem, timestamps never decrease.

The source says to ask what an overdraft does, because the interviewer may want the other common rule. `BankAccount(short_fill=True)` follows that rule. A withdrawal that is too large then pays out what is there.

The history can grow very large. The two time queries should then be faster than a scan over the whole history.

This question covers one account at first. The four-level banking assessment is a separate entry (h001).

## Examples

All four examples are ours, and they follow the choices in the Assumptions section.

**Example 1:** The base class, on a new account.

| Call | Result | Reason |
|---|---|---|
| `deposit(1, 100)` | `None` | |
| `deposit(3, 50)` | `None` | |
| `withdraw(3, 30)` | `30` | Two entries may share a time. |
| `withdraw(5, 500)` | raises `OverdraftError` | Only 120 is available. |
| `deposit(8, 20)` | `None` | |
| `balance(0)` | `0` | Nothing had happened yet. |
| `balance(2)` | `100` | |
| `balance(3)` | `120` | Both entries at time 3 count. |
| `balance(99)` | `140` | |
| `transaction_history(3, 5)` | `[(3, 50), (3, -30)]` | The refused withdrawal is not listed. |
| `transaction_history(4, 7)` | `[]` | |
| `totals(1, 5)` | `(150, 30)` | This call belongs to variant 3. |

**Example 2:** The other overdraft rule, on a new `BankAccount(short_fill=True)`.

| Call | Result | Reason |
|---|---|---|
| `deposit(1, 100)` | `None` | |
| `withdraw(2, 130)` | `100` | The account pays out all that it has. |
| `withdraw(3, 5)` | `0` | Nothing is left, and no entry is recorded. |
| `transaction_history(0, 9)` | `[(1, 100), (2, -100)]` | |

**Example 3:** Variant 1, where entries may arrive late, on a new account.

| Call | Result | Reason |
|---|---|---|
| `deposit(10, 100)` | `None` | |
| `withdraw(20, 80)` | `80` | |
| `deposit(5, 10)` | `None` | It arrives late. |
| `balance(5)` | `10` | |
| `balance(20)` | `30` | The late deposit counts here too. |
| `withdraw(12, 40)` | raises `OverdraftError` | Time 12 has 110, but time 20 would fall to -10. |
| `withdraw(12, 30)` | `30` | |
| `balance(12)` | `80` | |
| `balance(20)` | `0` | |

**Example 4:** Variant 2, on a new bank with the accounts `ana` and `ben`. Ana deposits 100 at time 1.

| Call | Result | Reason |
|---|---|---|
| `transfer(2, "ana", "ben", 60)` | `None` | Ana records `(2, -60)` and Ben records `(2, 60)`. |
| `transfer(3, "ana", "ben", 60)` | raises `OverdraftError` | Ana has 40, and neither account changes. |

## Constraints

The source states no limits. We chose these:

- There are up to $10^5$ entries and up to $10^5$ queries, mixed in any order.
- Timestamps are integers of at least 0. Amounts passed to a method are positive integers in cents.
- In the base class, the timestamps of recorded entries never decrease.

## Variants

The source reports variants 1 and 2 as follow-ups. Variant 3 is ours.

1. **Late entries (reported):** Transactions may arrive with any timestamp. Write two classes with the same methods and the same answers.
   - `LateEntryBankAccount` only needs to be correct, and its writes may be slow.
   - `IndexedLateEntryBankAccount` must also be fast. The source expects each insert to take time that grows with the logarithm of the history, and the balances must stay right.
   - A withdrawal is accepted only when the balance stays at 0 or more right after it and right after every entry that comes later in the history. Later entries that share a timestamp are checked one at a time, in their order of arrival.
2. **Transfers between accounts (reported):** Write a `Bank` that owns several accounts. `open_account(account_id)` adds one, and `account(account_id)` returns it. `transfer(timestamp, source, target, amount)` records a withdrawal and a deposit together, or nothing at all. The source says that a talk about the design is enough here, so the code is optional.
3. **Totals over a range (ours):** Add `totals(start, end)`. It returns a pair with the money deposited and the money withdrawn in the range, both as positive numbers, with both ends included. It should not visit every entry in the range.

## Follow-ups

These are ours. The reported follow-ups are variants 1 and 2.

1. How would you store this in a SQL database?
2. Two threads withdraw at the same time, or two transfers run in opposite directions. What can go wrong, and how do you prevent it?
3. The history no longer fits in memory. What do you keep, and what do you move out?
4. A range can hold millions of entries. How should `transaction_history` return them?
5. A deposit turns out to be a mistake. How do you correct it without losing the audit trail?
6. The two accounts of a transfer live in different databases. How do you keep the transfer atomic?

## Assumptions

The source names three points to clarify: the overdraft rule, whether the end of a range is included, and the order of entries that share a timestamp.

- **Order of arrival:** The base class takes entries in time order. A timestamp smaller than the last recorded one raises `ValueError`. Variant 1 drops this rule.
- **Equal timestamps:** They are allowed. Entries with the same timestamp keep their order of arrival, also in variant 1.
- **Overdraft:** A withdrawal larger than the balance raises `OverdraftError`. Nothing is recorded, so it does not affect the order rule either. Taking out the exact balance is allowed. `OverdraftError` is not a `ValueError`, because the arguments are valid.
- **Short fill:** With `short_fill=True`, the method pays the smaller of the amount and the available money, and it never raises `OverdraftError`. A payout of 0 is not recorded. In variant 1, the available money is the smallest balance right after this position or after any later entry.
- **Order of checks:** A bad argument or a timestamp out of order raises `ValueError` before the balance is checked.
- **Range ends:** `start` and `end` are both included. When they are equal, the range covers that single time. When `start > end`, the range is empty, so the history is `[]` and the totals are `(0, 0)`.
- **Balance ends:** `balance(t)` includes entries made exactly at `t`. It is 0 before the first entry. A time after the last entry gives the latest balance.
- **Refusals in variant 1:** A refusal is final. A later deposit with an earlier timestamp does not bring it back.
- **Bad arguments:** A recorded timestamp must be an integer of at least 0, and an amount must be an integer of at least 1. A query time may be any integer, and a negative one comes before all entries. Booleans and all other types raise `ValueError`.
- **Returned list:** The caller may change the returned list, and the account is not affected.
- **Bank rules:** An account id is a non-empty string. A bad id, a repeated id in `open_account`, an unknown id, and a transfer from an account to itself raise `ValueError`. Each account keeps its own time order, so a transfer must not be earlier than the last entry of either account. Accounts in a bank raise `OverdraftError` and never pay a part.
