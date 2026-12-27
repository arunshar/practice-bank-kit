# j020: Account balance manager

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** easy | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, time limit not shown | **Reported:** month not shown, counted in the Q1 2026 trend report | **Mentions:** 3

**Source:** a reported Stripe interview (Q1 2026). Only a short listing summary was available. It names the three steps, and its last sentence is cut off in the middle of Step 3. The trend report adds the keywords timestamp, rejection and balance reconciliation. The signatures, exact rules, examples, limits, variants and follow-ups below are mine.

## Problem

A payment platform keeps a balance for each account. You receive a list of transactions and must handle them in the order given. Each one is a `Transaction(account_id, amount)`. A positive amount is a deposit, and a negative amount is a withdrawal. Amounts are whole numbers of cents, and every account starts at 0.

The problem grows in three steps.

**Step 1:** Write `final_balances(transactions) -> dict[str, int]`. Return the final balance of every account that appears in the list. Nothing is refused in this step, so a balance may be negative.

**Step 2:** Write `balances_without_overdraft(transactions) -> CheckedResult`. Reject a withdrawal when it would take its account below 0. A rejected withdrawal changes nothing, and the run continues with the next transaction. The result has two fields:

- `balances` is the final balance of every account that appears in the list.
- `rejected` lists the 0-based positions of the rejected transactions, in increasing order.

**Step 3:** Write `balances_with_platform(transactions, platform_id) -> CoveredResult`. One account belongs to the platform, and it can help the others.

- When a withdrawal is larger than its account's balance, the missing part is the shortfall. The platform account pays exactly the shortfall, and the withdrawing account ends at 0.
- When the platform account holds less than the shortfall, the whole withdrawal is rejected and nothing changes.
- The platform account's own transactions are in the same list. Nobody covers the platform, so its own withdrawal is rejected when it would take the platform below 0.

The result has `balances` and `rejected` as in Step 2, plus `covered`. The `covered` field maps each helped account to the total amount that the platform paid for it. In this step a later deposit does not pay the platform back.

## Examples

The source shows no examples. All of these are mine, and they follow the choices in the Assumptions section.

**Example 1:** Step 1 and Step 2 on the same list.

| Position | Account | Amount | `ana` or `bo` after it in Step 1 | After it in Step 2 |
|---|---|---|---|---|
| 0 | ana | 100 | 100 | 100 |
| 1 | bo | 50 | 50 | 50 |
| 2 | ana | -130 | -30 | 100, rejected |
| 3 | bo | -50 | 0 | 0 |
| 4 | ana | -100 | -130 | 0 |

Step 1 returns `{"ana": -130, "bo": 0}`. Step 2 returns the balances `{"ana": 0, "bo": 0}` and the rejected list `[2]`.

**Example 2:** Step 3 with `platform_id = "plat"`.

| Position | Account | Amount | Result | `plat` | `ana` | `bo` |
|---|---|---|---|---|---|---|
| 0 | plat | 100 | accepted | 100 | 0 | 0 |
| 1 | ana | 30 | accepted | 100 | 30 | 0 |
| 2 | ana | -80 | the platform pays 50 | 50 | 0 | 0 |
| 3 | bo | -60 | rejected, because the platform holds only 50 | 50 | 0 | 0 |
| 4 | bo | -50 | the platform pays 50 | 0 | 0 | 0 |
| 5 | ana | 20 | accepted, with no payback | 0 | 20 | 0 |
| 6 | plat | -1 | rejected | 0 | 20 | 0 |

The result is `balances = {"plat": 0, "ana": 20, "bo": 0}`, `rejected = [3, 6]` and `covered = {"ana": 50, "bo": 50}`.

**Example 3:** An empty list. Steps 1 and 2 return empty balances. Step 3 returns `{"plat": 0}` with nothing rejected and nothing covered.

## Constraints

The source states no limits. I chose these:

- The list has 0 to $10^5$ transactions.
- Each amount is an integer from $-10^{12}$ to $10^{12}$.
- An account id is a string with at least one visible character.
- A bad id or a bad amount raises `ValueError`.

## Variants

The source shows no variants. These are mine. The first one follows the cut-off Step 3 rule, and the third one follows the timestamp keyword.

1. **Later deposits pay the platform back:** Write `balances_with_repayment(transactions, platform_id) -> RepaidResult`. The rules match Step 3 with one addition. A deposit to an account that owes the platform first pays that debt, and only the rest stays in the account. The result has `balances`, `rejected` and `owed`, which maps each account to its unpaid debt at the end. Accounts that owe nothing are left out of `owed`. For the list plat +10, ana -10, ana +10, bo -10, ana -10, the last withdrawal is rejected here and `owed` is `{"bo": 10}`. Step 3 rejects position 3 of the same list, and accepts position 4.
2. **Smallest platform reserve:** Write `minimum_reserve(transactions, platform_id) -> int`. Return the smallest starting balance of the platform account for which Step 3 rejects nothing. For the list in Example 2 the answer is 61.
3. **Text rows with timestamps, in any order:** Write `parse_timed_transactions(text)` and `order_by_time(rows)`. The text has the header `timestamp,account_id,amount` and one row per line. The first function returns `TimedTransaction(timestamp, account_id, amount)` rows in text order. The second returns plain `Transaction` rows by increasing timestamp, ready for any step above.

## Follow-ups

The source shows no follow-ups. These are likely ones, and I wrote them:

1. How would you test that no money is created or lost?
2. Transactions now arrive as a live stream, and the sender may send the same one twice. What changes?
3. Two servers handle withdrawals from the same account at the same time. How do you stop an overdraft?
4. A transaction arrives late, with a timestamp earlier than ones you already handled. What do you do?
5. Accounts can hold several currencies. What changes?
6. Every shortfall now touches the platform account. What happens at high volume?

## Assumptions

1. **Input format:** The source does not give one. I use one signed integer per transaction, and the sign tells a deposit from a withdrawal.
2. **Exact match:** A withdrawal equal to the balance is accepted and leaves 0. A shortfall equal to the platform balance is covered and leaves the platform at 0.
3. **Zero amount:** It is accepted, changes nothing, and still makes its account appear in the output.
4. **Accounts in the output:** Every account in the list appears, even with balance 0 or with only rejected withdrawals. In Step 3 and variant 1 the platform account also appears when it has no transactions.
5. **Partial payments:** They do not happen. A withdrawal is accepted in full or rejected in full.
6. **Rejected transactions:** The source leaves the report open. I return their positions, and a rejected withdrawal is not tried again later.
7. **Step 3 rule:** The summary is cut off after it says that shortfalls are covered from a platform account. I chose that the platform pays only the shortfall, that it cannot go below 0, and that the amount covered is reported per account.
8. **Payback:** The source does not say whether later deposits pay the platform back. The base rule has none, and variant 1 adds it.
9. **Account ids:** Ids are compared exactly, so `Ana` and `ana` are different accounts. An empty or blank id raises `ValueError`, and so does a blank `platform_id`.
10. **Amounts:** Only an `int` is accepted. A float, a string or a `bool` raises `ValueError`.
11. **Timestamps:** They are integers of 0 or more. Rows with the same timestamp keep their input order.
12. **Text rows:** Numbers use the ASCII digits 0 to 9, and only an amount may start with a minus sign. Spaces around a cell are removed, blank lines are skipped, and quoted cells are not supported. A missing header, a wrong cell count or a bad number raises `ValueError`.
