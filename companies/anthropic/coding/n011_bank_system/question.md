# n011: Four-level bank with held transfers, cashback and account merge

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, Fellows | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** last asked Oct 2026 | **Difficulty:** medium | **Mentions:** 6 (a separate trend count gives 4 for May to Oct 2026, and the two counts overlap)

**Source:** a reported Anthropic interview (Oct 2026). Rotation A was available only as a short description without return types. Rotation B came with full signatures. The source gives no examples and no size limits. Part of the answer is reused from the Meta bank (m052).

## Problem

The assessment asks for an in-memory bank in four levels. Each level adds methods to the same class and keeps the earlier behavior. Two versions rotate, and you get one of them. Look at the method names first. `transfer_accept` means rotation A, and `pay`, `top_spenders` and `merge_accounts` mean rotation B. This entry asks for both, as two classes.

Every method takes an integer `timestamp` in milliseconds as its first argument, and the timestamps of later calls are strictly larger. The source states this for rotation B, and we use it for rotation A too.

### Rotation A: `HeldTransferBank`

The source gives the names `create_account`, `deposit`, `withdraw`, `transfer`, `transfer_accept` and `merge_account` and the rules for them. The return values and the methods marked "ours" are our choices.

**Level 1:** Accounts.
- `create_account(timestamp, account_id)` opens an empty account and returns `True`. It returns `False` when the id is in use.
- `deposit(timestamp, account_id, amount)` adds money and returns the available balance. It returns `None` when the account is missing.
- `withdraw(timestamp, account_id, amount)` takes money out and returns the available balance. It returns `None` when the account is missing or has too little available money.

**Level 2:** Atomic transfers.
- `transfer_now(timestamp, source_id, target_id, amount)` moves money at once and returns the available balance of the source. It returns `None` and changes nothing when an account is missing, when both ids are the same, or when the source has too little money. The name is ours, because level 3 gives `transfer` a new meaning.

**Level 3:** Transfers in two steps.
- `transfer(timestamp, source_id, target_id, amount)` puts the money on hold and returns an id such as `"transfer1"`. The available balance of the source drops, and the balance of the target does not change yet. It returns `None` in the same cases as `transfer_now`.
- `transfer_accept(timestamp, transfer_id)` completes a pending transfer, so the target receives the money. It returns `True`, or `False` when the transfer is not pending.
- A transfer that nobody accepts in time expires, and the source gets the held money back. The reported versions differ in the exact expiry rule. Here the constructor takes `hold_time`, with a default of 24 hours.
- A deposit must never answer with a balance from which expired money is still missing.
- `get_transfer_status(timestamp, transfer_id)` (ours) returns `"PENDING"`, `"ACCEPTED"`, `"EXPIRED"`, or `None` for an unknown id.
- `get_balances(timestamp, account_id)` (ours) returns the pair `(available, on hold)`, or `None` for a missing account.

**Level 4:** Merging and history.
- `merge_account(timestamp, from_id, into_id)` moves everything from `from_id` into `into_id` and deletes `from_id`. The remaining account has the pending transfers and the history of both. It returns `True`, or `False` when the merge is not allowed.
- The deleted id can be created again later. The new account must not see anything from the old one.
- `get_history(timestamp, account_id)` (ours) returns a list of `(time, kind, change)` tuples, oldest first. The `change` is the effect on the available balance. The kinds are `deposit`, `withdraw`, `send` and `receive` for money that moved, `hold` for a new pending transfer, and `release` for money that came back.

### Rotation B: `CashbackBank`

All signatures in this rotation come from the source.

**Level 1:** Accounts and transfers.
- `create_account(timestamp, account_id) -> bool` and `deposit(timestamp, account_id, amount) -> int | None` work as in rotation A.
- `transfer(timestamp, source_id, target_id, amount) -> int | None` moves money at once and returns the new balance of the source. It returns `None` when an account is missing, when both ids are the same, or when the source has too little money.

**Level 2:** Ranking.
- `top_spenders(timestamp, n) -> list[str]` returns the `n` accounts with the largest outgoing total, largest first. Equal totals are ordered by account id, ascending. Transfers sent and payments count as outgoing. Cashback does not change the total. When fewer than `n` accounts exist, all of them are returned. Each entry looks like `"ana(30)"`, with no space inside the parentheses.

**Level 3:** Payments with cashback.
- `pay(timestamp, account_id, amount) -> str | None` takes money out of the bank and returns a unique id such as `"payment1"`. It returns `None` when the account is missing or has too little money.
- Each payment earns 2% cashback, rounded down to a whole number. It reaches the account exactly 86,400,000 ms (24 hours) after the payment.
- `get_payment_status(timestamp, account_id, payment) -> str | None` returns `"IN_PROGRESS"` or `"CASHBACK_RECEIVED"`. It returns `None` when the account or the payment is missing, or when the payment belongs to another account.

**Level 4:** Merging and past balances.
- `merge_accounts(timestamp, account_id_1, account_id_2) -> bool` merges account 2 into account 1 and deletes account 2. Account 1 takes over the balance, the outgoing total and the pending cashback. It can also look up the old payments of account 2 under its own id. The result is `False` when the ids are equal or an account is missing.
- `get_balance(timestamp, account_id, time_at) -> int | None` returns the balance at the moment `time_at`, or `None` when the account did not exist then. After a merge, account 1 also has the earlier balance history of account 2. A new account that reuses the id of account 2 starts at 0 and has no old history.

## Examples

The source gives no examples. All five examples are ours, and they follow the choices in the Assumptions section. Anything that is due at time `t` happens before a call made at time `t` is answered.

**Example 1:** Rotation A, levels 1 to 3, with `HeldTransferBank(hold_time=10)`.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "ana")` | `False` | |
| `create_account(3, "bo")` | `True` | |
| `deposit(4, "ana", 100)` | `100` | |
| `withdraw(5, "ana", 20)` | `80` | |
| `withdraw(6, "bo", 1)` | `None` | |
| `transfer_now(7, "ana", "bo", 10)` | `70` | |
| `transfer(8, "ana", "bo", 50)` | `"transfer1"` | |
| `get_balances(9, "ana")` | `(20, 50)` | |
| `get_balances(10, "bo")` | `(10, 0)` | `bo` has not received the 50 yet. |
| `withdraw(11, "ana", 21)` | `None` | Held money cannot be spent. |
| `transfer_accept(12, "transfer1")` | `True` | |
| `transfer_accept(13, "transfer1")` | `False` | It is no longer pending. |
| `get_balances(14, "bo")` | `(60, 0)` | |
| `transfer(15, "ana", "bo", 20)` | `"transfer2"` | It expires at 25. |
| `get_balances(24, "ana")` | `(0, 20)` | |
| `deposit(25, "ana", 5)` | `25` | The 20 came back first. |
| `transfer_accept(26, "transfer2")` | `False` | |
| `get_transfer_status(27, "transfer2")` | `"EXPIRED"` | |

After these calls, `get_history(28, "ana")` returns `[(4, "deposit", 100), (5, "withdraw", -20), (7, "send", -10), (8, "hold", -50), (15, "hold", -20), (25, "release", 20), (25, "deposit", 5)]`.

**Example 2:** Rotation A, level 4, with `HeldTransferBank(hold_time=100)`.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `create_account(3, "cy")` | `True` | |
| `deposit(4, "ana", 100)` | `100` | |
| `deposit(5, "bo", 40)` | `40` | |
| `transfer(6, "ana", "cy", 30)` | `"transfer1"` | It expires at 106. |
| `transfer(7, "cy", "ana", 1)` | `None` | |
| `transfer(8, "bo", "ana", 15)` | `"transfer2"` | |
| `merge_account(9, "ana", "bo")` | `True` | |
| `get_balances(10, "ana")` | `None` | |
| `get_balances(11, "bo")` | `(95, 45)` | Both holds now belong to `bo`. |
| `create_account(12, "ana")` | `True` | This is a new account with an old id. |
| `get_history(13, "ana")` | `[]` | |
| `transfer_accept(14, "transfer2")` | `True` | The old `ana` is part of `bo` now. |
| `get_balances(15, "bo")` | `(110, 30)` | |
| `get_balances(106, "bo")` | `(140, 0)` | `transfer1` expired. |
| `get_balances(107, "ana")` | `(0, 0)` | |

After these calls, `get_history(108, "bo")` returns `[(4, "deposit", 100), (5, "deposit", 40), (6, "hold", -30), (8, "hold", -15), (14, "receive", 15), (106, "release", 30)]`.

**Example 3:** Rotation B, levels 1 and 2, and the first calls of level 3.

| Call | Result |
|---|---|
| `create_account(1, "ana")` | `True` |
| `create_account(2, "ana")` | `False` |
| `create_account(3, "bo")` | `True` |
| `deposit(4, "ana", 1000)` | `1000` |
| `deposit(5, "cy", 10)` | `None` |
| `transfer(6, "ana", "bo", 300)` | `700` |
| `transfer(7, "ana", "ana", 5)` | `None` |
| `transfer(8, "bo", "ana", 301)` | `None` |
| `top_spenders(9, 5)` | `["ana(300)", "bo(0)"]` |
| `transfer(10, "bo", "ana", 300)` | `0` |
| `top_spenders(11, 2)` | `["ana(300)", "bo(300)"]` |
| `pay(12, "ana", 100)` | `"payment1"` |
| `pay(13, "bo", 1)` | `None` |
| `top_spenders(14, 1)` | `["ana(400)"]` |

**Example 4:** Rotation B, level 3, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `deposit(2, "ana", 1000)` | `1000` | |
| `pay(10, "ana", 500)` | `"payment1"` | Its cashback of 10 is due at 86400010. |
| `pay(20, "ana", 49)` | `"payment2"` | Its cashback of 0.98 rounds down to 0. |
| `get_payment_status(86400009, "ana", "payment1")` | `"IN_PROGRESS"` | |
| `get_payment_status(86400010, "ana", "payment1")` | `"CASHBACK_RECEIVED"` | |
| `deposit(86400011, "ana", 1)` | `462` | |
| `get_payment_status(86400020, "ana", "payment2")` | `"CASHBACK_RECEIVED"` | A cashback of 0 still changes the status. |
| `get_payment_status(86400021, "ana", "payment3")` | `None` | |
| `top_spenders(86400022, 1)` | `["ana(549)"]` | Cashback does not lower the total. |
| `get_balance(86400023, "ana", 86400009)` | `451` | |
| `get_balance(86400024, "ana", 86400010)` | `461` | |

**Example 5:** Rotation B, level 4, on a new bank.

| Call | Result | Reason |
|---|---|---|
| `create_account(1, "ana")` | `True` | |
| `create_account(2, "bo")` | `True` | |
| `deposit(3, "ana", 100)` | `100` | |
| `deposit(4, "bo", 1000)` | `1000` | |
| `pay(5, "bo", 600)` | `"payment1"` | Its cashback of 12 is due at 86400005. |
| `get_payment_status(6, "ana", "payment1")` | `None` | The payment belongs to `bo`. |
| `merge_accounts(7, "ana", "bo")` | `True` | |
| `get_payment_status(8, "ana", "payment1")` | `"IN_PROGRESS"` | |
| `get_payment_status(9, "bo", "payment1")` | `None` | |
| `get_balance(10, "ana", 7)` | `500` | |
| `get_balance(11, "ana", 4)` | `1100` | This is 100 of `ana` plus 1000 of `bo`. |
| `get_balance(12, "ana", 0)` | `None` | Neither account was open at 0. |
| `get_balance(13, "bo", 4)` | `None` | The history of `bo` moved to `ana`. |
| `create_account(14, "bo")` | `True` | This is a new account with an old id. |
| `get_balance(15, "bo", 4)` | `None` | |
| `get_balance(16, "bo", 14)` | `0` | |
| `top_spenders(17, 5)` | `["ana(600)", "bo(0)"]` | |
| `deposit(86400005, "ana", 1)` | `513` | `ana` received the 12. |
| `deposit(86400006, "bo", 1)` | `1` | The new `bo` received nothing. |

## Constraints

- The assessment lasts 90 minutes for all four levels, and each level opens after the one before it passes.
- Timestamps are strictly increasing. The source states this for rotation B.
- The source states no limits on the number of calls, accounts, transfers or payments.
- Amounts are positive integers. This limit is ours.

## Variants

**The two rotations:** Both are coded, as `HeldTransferBank` and `CashbackBank`. The argument order of the merge differs. Rotation A names the deleted account first, and rotation B names the kept account first. One note in the source says that rotation A was used for the Fellows track in fall 2025 and may have left the rotation, so it advises candidates to ask the recruiter which version is in use. The same page was last updated by an Oct 2026 report.

**A deposit takes back live transfers (coded as the option `deposit_reclaims=True`):** The source says that a later deposit to the source account should reclaim a transfer that is still pending. The sentence can be read in two ways. By default, a deposit first gets back money from transfers whose time is over. With this option, a deposit ends every pending transfer that the account sent, even when time is left.

**Other expiry rules (coded as the option `hold_time`):** The value is the time in milliseconds, and `None` means that a transfer never expires.

**Other rates and waits (coded as the options `cashback_percent` and `cashback_delay`):** The defaults are the reported 2 and 86,400,000. The options are ours. A `hold_time` other than `None` must be an integer of at least 1, and so must `cashback_delay`. The value of `cashback_percent` must be an integer from 0 to 100. The constructors raise `ValueError` for other values.

## Follow-ups

The source lists no follow-ups. These questions are ours, and they suit a later conversation about the finished code.
1. What changes if each transfer can have its own expiry time?
2. What changes if `top_spenders` is called far more often than `transfer` and `pay`?
3. The history grows forever. How would you limit it?
4. How would you undo a merge?
5. How would you make the bank safe for many threads and for a crash?
6. How would you split the 90 minutes?

## Assumptions

1. **Clock:** Timestamps are integers of at least 0. A timestamp that is not larger than the last one raises `ValueError`. We extend the clock to rotation A, because an expiry rule needs one.
2. **Bad arguments:** An empty or non-string id, an amount below 1, a negative `n` and a non-integer number raise `ValueError`. Such a call changes nothing and does not move the clock.
3. **Tie at the due time:** Everything due at time `t` happens before a call made at time `t`. So a transfer made at time `s` can be accepted up to `s + hold_time - 1`, and at `s + hold_time` it has expired. Cashback due at `t` can already be spent at `t`.
4. **Who may accept:** `transfer_accept` gets only the transfer id, as in the source. It does not check who is calling.
5. **Refused calls:** They do not use up a transfer or payment number. An account can spend its available balance down to exactly 0.
6. **Pending transfer between the two merged accounts:** It stays pending. The remaining account is then both sender and receiver, so accepting it or letting it expire returns the money to the available balance.
7. **Pending transfers to a deleted id:** They pay the account that the deleted one was merged into, even when the id was created again.
8. **History order:** Entries are sorted by time, and entries with the same time keep the order in which they happened. A release is dated at the expiry time, and with `deposit_reclaims` an early release is dated at the deposit. Opening and merging accounts add no entry. Accepting adds an entry only for the receiver, because the available balance of the sender already dropped.
9. **Past balance after a merge:** For a time before the merge, account 1 answers with the sum of both balances at that time. An account that was not open yet counts as 0. The answer is `None` only when neither account was open. The source says that the history is inherited, and it does not say how the two histories combine.
10. **Past balance of a deleted id:** It is `None` for every time, because the history moved to account 1. After the id is created again, only the new account counts.
11. **Moment of a balance:** `get_balance` returns the balance after the last change at `time_at`. A `time_at` later than `timestamp` raises `ValueError`, and `time_at` equal to `timestamp` gives the present balance.
12. **Ranking details:** Accounts with a total of 0 are listed, and `n = 0` gives an empty list. Ids compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones.
13. **Transfers between merged accounts in the ranking:** They stay in the combined outgoing total, because the source says that the totals are added.
