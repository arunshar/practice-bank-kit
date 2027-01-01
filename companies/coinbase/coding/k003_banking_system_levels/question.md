# k003: Banking system in four levels

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Difficulty:** untagged, reported as not hard but long | **Roles:** SWE | **Level:** the report carries a Bachelor tag | **Round:** CodeSignal online assessment, 90 minutes, four levels | **Reported:** Mar 2026, also in a May 2026 trend guide | **Mentions:** 6

**Source:** a reported Coinbase interview (Mar 2026). Only a structured summary of a short report was available. It gives the operation names and the main rules, and it leaves the exact return formats and several rules open.

## Problem

You build an in-memory bank that handles a stream of operations. The work has four levels, and each level keeps the behavior of the earlier ones. The source writes the names as `AddUser`, `GetRanking` and so on. We use one class, `BankingSystem`, with Python method names. Methods described as written for this bank are not in the source.

**Level 1:** Accounts and transfers. These three methods return `"SUCCESS"` or `"FAIL"`.
- `add_user(user_id)` opens an account with balance 0. A user id is a unique string.
- `deposit(user_id, amount)` adds a positive integer amount.
- `transfer(from_user, to_user, amount)` moves money between two users. It fails and changes nothing when the sender has too little money.
- Every operation that names an unknown user fails.
- `get_balance(user_id)` returns the balance or `None`. This method was written for this bank, because the source only says that results may include balances.

**Level 2:** Ranking by spending.
- The bank tracks the total that each user has spent. Outgoing transfers count, and so do the scheduled payments of Level 3 that ran.
- `get_ranking(k)` returns the `k` users who spent the most, as pairs `(user_id, spending)`. It returns all users when `k` is larger than the number of users.
- Users with equal spending are ordered by user id, in ascending lexicographic order.

**Level 3:** Scheduled payments.
- `schedule_payment(from_user, to_user, amount, execute_at)` plans a payment for the time `execute_at` and returns a payment id. Our ids are `"payment1"`, `"payment2"` and so on, and a refused call returns `None`.
- `cancel_payment(payment_id)` returns `"SUCCESS"` when it stops a payment that has not run. It returns `"FAIL"` when the payment already ran, when it was already canceled or when the payment id is unknown.
- `tick(time)` moves the clock forward. Every payment with `execute_at <= time` then runs in order. Our version returns pairs of payment id and outcome, in the order of running.
- The balance is checked when the payment runs. A payment without enough money fails.
- `get_payment_status(payment_id)` returns `"SCHEDULED"`, `"EXECUTED"`, `"FAILED"`, `"CANCELED"` or `None`. This method was written for this bank.

**Level 4:** Merging users.
- `merge_users(user_id1, user_id2, new_user_id)` joins two users into one and returns `"SUCCESS"` or `"FAIL"`. The new balance is the sum of both balances.
- `get_payment_history(user_id)` returns the transfers and the executed scheduled payments of a user. Each entry is a `PaymentRecord(time, kind, from_user, to_user, amount)`, which is our format. An unknown user gives `None`.
- The merged user has the histories of both old users. Later records that concern an old user belong to the merged user.

## Examples

Examples 1 and 2 come from the source, which calls them illustrative. Examples 3 to 6 were written for this bank, and they follow the Assumptions section.

**Example 1:** Level 1, from the source.

| Call | Result |
|---|---|
| `AddUser(A)` | `SUCCESS` |
| `Deposit(A, 100)` | `SUCCESS` |
| `AddUser(B)` | `SUCCESS` |
| `Transfer(A, B, 30)` | `SUCCESS`, and the balances are A = 70 and B = 30 |
| `Transfer(A, B, 100)` | `FAIL`, because A has too little money |

**Example 2:** Level 4, from the source.

| Call | Result |
|---|---|
| `Transfer(A, B, 10)` | Both histories record it. |
| `MergeUsers(A, B, C)` | |
| `GetPaymentHistory(C)` | the combined histories of A and B |

In our format, the last call returns one record, `(0, "TRANSFER", "A", "B", 10)`.

**Example 3:** Ranking. The bank starts with ana = 50, bo = 50 and cy = 0.

| Call | Result |
|---|---|
| `transfer("bo", "cy", 20)` | `"SUCCESS"` |
| `transfer("ana", "cy", 20)` | `"SUCCESS"` |
| `get_ranking(2)` | `[("ana", 20), ("bo", 20)]` |
| `transfer("cy", "ana", 40)` | `"SUCCESS"` |
| `get_ranking(1)` | `[("cy", 40)]` |
| `get_ranking(10)` | `[("cy", 40), ("ana", 20), ("bo", 20)]` |

**Example 4:** Scheduled payments. The bank starts with A = 100, B = 0 and C = 0.

| Call | Result | Reason |
|---|---|---|
| `schedule_payment("A", "B", 60, 10)` | `"payment1"` | |
| `schedule_payment("B", "C", 50, 10)` | `"payment2"` | |
| `schedule_payment("A", "C", 70, 5)` | `"payment3"` | |
| `schedule_payment("A", "C", 1, 20)` | `"payment4"` | |
| `schedule_payment("A", "Z", 1, 20)` | `None` | Z is unknown. |
| `tick(4)` | `[]` | Nothing is due. |
| `tick(12)` | `[("payment3", "EXECUTED"), ("payment1", "FAILED"), ("payment2", "FAILED")]` | A has 30 left at time 10, so B gets nothing. |
| `cancel_payment("payment3")` | `"FAIL"` | It already ran. |
| `cancel_payment("payment4")` | `"SUCCESS"` | |
| `cancel_payment("payment4")` | `"FAIL"` | It is already canceled. |
| `tick(20)` | `[]` | |
| `get_payment_history("A")` | `[(5, "PAYMENT", "A", "C", 70)]` | |
| `get_ranking(1)` | `[("A", 70)]` | |

**Example 5:** A merge with a waiting payment. The bank starts with A = 40, B = 5 and D = 0.

| Call | Result | Reason |
|---|---|---|
| `transfer("A", "D", 10)` | `"SUCCESS"` | |
| `schedule_payment("B", "D", 30, 8)` | `"payment1"` | |
| `merge_users("A", "B", "C")` | `"SUCCESS"` | |
| `get_balance("C")` | `35` | |
| `get_balance("A")` | `None` | The old id is deleted by default. |
| `tick(8)` | `[("payment1", "EXECUTED")]` | C pays for B. |
| `get_balance("C")` | `5` | |
| `get_ranking()` | `[("C", 40), ("D", 0)]` | |
| `get_payment_history("C")` | `[(0, "TRANSFER", "A", "D", 10), (8, "PAYMENT", "C", "D", 30)]` | |

**Example 6:** The timed variant, written as input for `run_timed_operations`.

| Operation | Result |
|---|---|
| `(1, "AddUser", "A")` | `"SUCCESS"` |
| `(1, "AddUser", "B")` | `"SUCCESS"` |
| `(2, "Deposit", "A", 50)` | `"SUCCESS"` |
| `(3, "SchedulePayment", "A", "B", 20, 6)` | `"payment1"` |
| `(5, "GetBalance", "B")` | `0` |
| `(6, "CancelPayment", "payment1")` | `"FAIL"`, because the payment ran first |
| `(6, "GetBalance", "B")` | `20` |

## Constraints

- There are up to $10^5$ operations, and the source says that efficiency matters for the ranking.
- The total size of the history is similar.
- Amounts are positive integers.
- The clock never goes back. This limit was written for this bank.

## Variants

1. **Full ranking:** Some prompts ask for the whole sorted list. Here `get_ranking()` without `k` returns it.
2. **Clock in the input:** Time can move through an explicit `Tick`, or through a time on every operation. `run_operations(operations)` handles the first form, and `run_timed_operations(operations)` handles the second. Both return the list of results.
3. **Keep one old id:** Some prompts keep one of the two users as the merged user. Here `new_user_id` may be equal to `user_id1` or `user_id2`.
4. **Fate of the old ids:** The prompt decides whether the old ids are deleted, frozen or redirected. The constructor takes `old_ids="delete"`, `"freeze"` or `"redirect"`.

The candidate also said that Level 2 differed a little from versions seen before, but the report does not say how.

## Follow-ups

The source lists no separate follow-ups, because Levels 2 to 4 play that role. These questions were written for this bank.
1. What changes if `get_ranking` is rare and transfers are very frequent, or the other way round?
2. What changes if many threads or many servers use the bank at once?
3. How would you survive a crash without losing money or running a payment twice?
4. How would you undo a merge?
5. The history grows forever. How would you serve it page by page and limit its size?
6. How would you split the 90 minutes?

## Assumptions

The source leaves these points open, and each line states the choice made here.

1. **Bad arguments:** An empty or non-string id, an amount below 1, a negative `k` or time, and a non-integer number raise `ValueError`. An unknown operation name and an unknown `old_ids` value raise it too. Such a call changes nothing. In the timed variant, the clock has already moved to the time of that operation.
2. **Self transfer:** A transfer or payment from a user to the same user is refused.
3. **Exact balance:** Moving the whole balance succeeds.
4. **Spending:** It is the sum of outgoing transfers and executed payments. Deposits, failed payments and canceled payments do not count.
5. **Ranking details:** Users with spending 0 are listed. Ids compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones. `get_ranking(0)` returns an empty list.
6. **Clock:** The clock starts at 0. `tick` with the current time is allowed, and an earlier time raises `ValueError`.
7. **Tie at the due time:** A payment with `execute_at` equal to the current time is due. In the timed variant it runs before the operation with that time, so canceling it then fails.
8. **Order of payments:** Payments run by `execute_at`, and equal times run in the order of creation. Money received by one payment can be spent by the next one.
9. **Time already reached:** A payment scheduled for the current time or an earlier time runs before `schedule_payment` returns. Its record has the current time.
10. **Failed payment:** It is marked `"FAILED"` and never retried. It cannot be canceled, and it is not in the history.
11. **Payment numbers:** A refused `schedule_payment` uses no number. Scheduling does not check the balance.
12. **Record time:** A record has the time when the money moved. A payment due at 5 that runs during `tick(50)` has time 5.
13. **Record names:** A record keeps the ids that were in use when the money moved, so a merge does not rewrite old records.
14. **Shared records:** A transfer between the two merged users appears once in the merged history. A prompt could also ask for it twice.
15. **Merged spending:** It is the sum of both totals, including transfers between the two users.
16. **Waiting payments after a merge:** They move to the merged user, on both the paying and the receiving side. A waiting payment between the two merged users becomes a self payment, so it is marked `"FAILED"` when it is due.
17. **Merge refusals:** The call returns `"FAIL"` when a user is unknown, when both ids mean the same user, or when the new id is in use or reserved and is not one of the two ids in the call. Under `"redirect"`, the call therefore also fails when the new id is a different id of one of the two users.
18. **Delete:** The old id is unknown after the merge. `add_user` can open it again as a fresh account with no history.
19. **Freeze:** The old id stays reserved. `get_payment_history` still returns its records up to the merge, and every other use is refused.
20. **Redirect:** The old id stands for the merged user in every method. `add_user` refuses it.
