# j020: Account balance manager

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** easy | **Roles:** SWE | **Level:** untagged | **Round:** online assessment | **Reported:** May 2026 | **Mentions:** 3

**Source:** a reported Stripe interview (May 2026). The full statement was available, and the three steps, the function names and Examples 1 to 3 come from it. The page labels the question as a single report. The count of 3 comes from a Q1 2026 trend report, which groups account balance and bank transaction questions and adds the keywords timestamp, rejection and balance reconciliation. The variants and their examples are mine.

## Problem

A payment platform keeps a balance for each account. You receive an ordered list of transactions. Each transaction is a dictionary with two keys:

- `account_id` is the name of the account.
- `amount` is the money that moves. A positive amount is a deposit, and a negative amount is a withdrawal.

Every account starts at 0. Handle the transactions in the order given. The problem grows in three steps.

**Step 1:** Write `get_account_balances(transactions)`. Add up the amounts of each account, and return a dictionary from account to total. The dictionary holds only the accounts whose total is greater than 0. Nothing is refused in this step.

**Step 2:** Write `process_transactions(transactions)`. Reject a transaction when it would take its account below 0. A rejected transaction changes nothing, and the run continues with the next one. A deposit is never rejected. Return a pair:

- The first item is the dictionary of final balances. An account with a balance of 0 stays in it.
- The second item is the list of rejected transactions, as the original dictionaries, in input order.

**Step 3:** Write `process_with_coverage(transactions, platform_account_id)`. One account belongs to the platform, and it now helps the other accounts.

- No transaction is rejected in this step.
- When a transaction would take a user's account below 0, the platform account pays the missing part. The user's account then holds exactly 0.
- The platform account may have its own transactions in the same list. They change its balance as in any other account, and nobody covers the platform.
- Treat the platform's money as unlimited here.

Return one number, the total amount that the platform paid for other accounts.

## Examples

Examples 1 to 3 come from the source. Example 4 is mine.

**Example 1:** Step 1.

```python
transactions = [
    {"account_id": "account_A", "amount": 100},
    {"account_id": "account_B", "amount": 50},
    {"account_id": "account_A", "amount": -30},
    {"account_id": "account_C", "amount": 200},
    {"account_id": "account_B", "amount": -50},
]
get_account_balances(transactions) == {"account_A": 70, "account_C": 200}
```

`account_B` ends at 0, so it is left out.

**Example 2:** Step 2.

```python
transactions = [
    {"account_id": "account_A", "amount": 100},
    {"account_id": "account_A", "amount": -150},
    {"account_id": "account_B", "amount": 50},
    {"account_id": "account_A", "amount": -80},
    {"account_id": "account_B", "amount": -100},
]
process_transactions(transactions) == (
    {"account_A": 20, "account_B": 50},
    [
        {"account_id": "account_A", "amount": -150},
        {"account_id": "account_B", "amount": -100},
    ],
)
```

**Example 3:** Step 3 with `platform_account_id = "platform"`. The result is 130.

| Account | Amount | The platform pays | User balance after it | Platform balance | Total paid |
|---|---|---|---|---|---|
| platform | 1000 | 0 | | 1000 | 0 |
| account_A | 100 | 0 | 100 | 1000 | 0 |
| account_A | -150 | 50 | 0 | 950 | 50 |
| account_B | 50 | 0 | 50 | 950 | 50 |
| account_B | -100 | 50 | 0 | 900 | 100 |
| account_A | -30 | 30 | 0 | 870 | 130 |

**Example 4:** An empty list. Step 1 returns `{}`, Step 2 returns `({}, [])`, and Step 3 returns 0.

## Constraints

The source states no limits. I chose these:

- The list has 0 to $10^5$ transactions.
- Each amount is an integer number of cents from $-10^{12}$ to $10^{12}$. The code does not check this range.
- An account id is a string with at least one visible character.

## Practice cases

The source suggests that you write all three steps from an empty file in 25 minutes. It also suggests three test cases:

1. An account makes a withdrawal before any deposit.
2. A withdrawal takes an account to exactly 0.
3. The platform account goes below 0 in Step 3. State what you assume before you code this case.

## Variants

The source shows no variants. These four are the bank's own practice. An earlier edition of this entry had only a short summary of the task, and variants 2 and 3 keep the Step 3 rule that it guessed.

1. **Smallest platform reserve:** Write `minimum_reserve(transactions, platform_account_id) -> int`. Return the smallest starting balance of the platform account for which it never goes below 0 under the Step 3 rules. For the list in Example 3 the answer is 0. Without its first row the answer is 130.
2. **The platform can run out:** Write `process_with_limited_platform(transactions, platform_account_id) -> LimitedResult`. When the platform holds less than the shortfall, the whole withdrawal is rejected and nothing changes. The platform's own withdrawal is rejected when it would take the platform below 0. The result has `balances`, `rejected` and `covered`, and `covered` maps each helped account to the total paid for it. Here `balances` lists every account in the list and the platform account. The list plat +100, ana +30, ana -80, bo -60, bo -50, ana +20, plat -1 gives the balances plat 0, ana 20 and bo 0. It rejects bo -60 and plat -1, and it covers 50 for ana and 50 for bo.
3. **Later deposits pay the platform back:** Write `process_with_repayment(transactions, platform_account_id) -> RepaidResult`. The rules match variant 2 with one addition. A deposit to an account that owes the platform first pays that debt, and only the rest stays in the account. The result has `balances`, `rejected` and `owed`, which maps each account to its unpaid debt at the end. Accounts that owe nothing are left out of `owed`. For the list plat +10, ana -10, ana +10, bo -10, ana -10, the last withdrawal is rejected here and `owed` is `{"bo": 10}`. Variant 2 rejects bo -10 from the same list and accepts the last withdrawal.
4. **Text rows with timestamps, in any order:** Write `parse_timed_transactions(text)` and `order_by_time(rows)`. The text has the header `timestamp,account_id,amount` and one row per line. The first function returns dictionaries with the keys `timestamp`, `account_id` and `amount`, in text order. The second returns the same dictionaries by increasing timestamp, ready for any step above.

## Follow-ups

The source asks two of these questions as notes. The rest are likely ones, and I wrote them.

1. **(source)** Should your Step 3 code track the balance of the platform account?
2. **(source)** Why should balances be integers and not floats?
3. How would you test that no money is created or lost?
4. Transactions now arrive as a live stream, and the sender may send the same one twice. What changes?
5. Two servers handle withdrawals from the same account at the same time. How do you stop an overdraft?
6. A transaction arrives late, with a timestamp earlier than ones you already handled. What do you do?
7. Accounts can hold several currencies. What changes?
8. Every shortfall now touches the platform account. What happens at high volume?

## Assumptions

1. **Exact match:** A withdrawal equal to the balance is accepted, leaves 0 and needs no cover.
2. **Zero amount:** It is accepted and changes no balance. In Step 2 its account appears in the output.
3. **Accounts with only rejected transactions:** Step 2 leaves them out of the balances. The source does not state this rule in words, but its reference code behaves this way. Variants 2 and 3 list them with balance 0.
4. **Platform below 0:** In Step 3 the platform balance may go below 0, and the function still covers every shortfall. This keeps the promise that nothing is rejected.
5. **Payback:** In Step 3 a later deposit pays nothing back to the platform, so the total never goes down.
6. **Partial payments:** They do not happen in Step 2 or in variants 2 and 3. A withdrawal is accepted in full or rejected in full.
7. **Retries:** A rejected withdrawal is not tried again later.
8. **Account ids:** Ids are compared exactly, so `Ana` and `ana` are different accounts.
9. **Bad input:** A transaction that is not a dictionary or lacks a key raises `ValueError`. So does an empty or blank account id, a blank platform id, and an amount that is not an `int`. A float, a string and a `bool` are all refused. Extra keys are allowed.
10. **Timestamps:** They are integers of 0 or more, and any other value raises `ValueError`. Rows with the same timestamp keep their input order.
11. **Text rows:** Numbers use the ASCII digits 0 to 9, and only an amount may start with a minus sign. Spaces around a cell are removed, blank lines are skipped, and quoted cells are not supported. A missing header, a wrong cell count or a bad number raises `ValueError`.
