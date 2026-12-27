# j028: Merchant payout scheduler

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged. **Round:** untagged coding question. **Reported month:** untagged, and the listing marks it as new or rising. **Mentions:** 2. **Difficulty:** untagged.

**Source:** This is a reported Stripe interview (month not given). Only a short summary was available, and its last sentence was cut off. The summary gives the three parts and the names `payout_interval`, `first_payout`, `interval` and `hold_days`. This bank chose the signatures, the boundary rules and every example.

## Problem

A payment company collects money for merchants and pays it out on a repeating timetable. You get a list of transactions, and you must report how much money leaves in each payout.

Days are plain integers that start at 0. Amounts are integers in cents. A transaction is a tuple `(merchant, day, amount)`, and the list can be in any order.

**Part 1, one timetable for everyone:** Payouts happen on days `payout_interval`, `2 * payout_interval`, `3 * payout_interval` and so on. Each transaction joins the first payout on or after its day. Return `(payout_day, total)` pairs, sorted by day. The totals cover all merchants together.

```python
def batch_payouts(transactions, payout_interval) -> list[tuple[int, int]]
```

**Part 2, one timetable per merchant:** Each merchant now has a `first_payout` day and an `interval`. That merchant is paid on days `first_payout`, `first_payout + interval`, `first_payout + 2 * interval` and so on. Return `(merchant, payout_day, total)` tuples, with one total for each merchant and payout day. Sort them by merchant, then by day.

```python
def merchant_payouts(transactions, schedules) -> list[tuple[str, int, int]]
```

`schedules` maps a merchant name to a dictionary such as `{"first_payout": 5, "interval": 5}`.

**Part 3, a hold period:** A merchant's dictionary can also have `hold_days`. A transaction becomes eligible `hold_days` days after its own day, and it joins the merchant's first payout on or after the day it becomes eligible. Use the same function as in Part 2. A missing `hold_days` means 0.

**Shared helper in this bank entry:** `next_payout_day(day, first_payout, interval)` returns the first payout day on or after `day`. The tests also call it, but the source does not mention it.

**Skipped payouts:** Leave out a payout day that no transaction joins.

## Examples

The source showed no examples, so all of these come from this bank. They share this input:

```python
transactions = [
    ("acme", 0, 500),
    ("bolt", 3, 200),
    ("acme", 7, 300),
    ("bolt", 8, 1000),
    ("acme", 15, 50),
]
```

**Example 1 (Part 1):** `payout_interval = 7`

```python
[(7, 1000), (14, 1000), (21, 50)]
```

The transaction on day 7 joins the payout of day 7. The transaction on day 0 also joins it, because there is no payout on day 0.

**Example 2 (Part 2):**

```python
schedules = {
    "acme": {"first_payout": 5, "interval": 5},
    "bolt": {"first_payout": 2, "interval": 7},
}
# result
[("acme", 5, 500), ("acme", 10, 300), ("acme", 15, 50), ("bolt", 9, 1200)]
```

**Example 3 (Part 3):**

```python
schedules = {
    "acme": {"first_payout": 5, "interval": 5, "hold_days": 2},
    "bolt": {"first_payout": 2, "interval": 7, "hold_days": 2},
}
# result
[("acme", 5, 500), ("acme", 10, 300), ("acme", 20, 50),
 ("bolt", 9, 200), ("bolt", 16, 1000)]
```

The transaction of bolt on day 8 becomes eligible on day 10. It misses the payout of day 9 and joins the one of day 16.

## Constraints

The source gave no limits. This bank uses the following ones.

- There can be up to $10^5$ transactions and $10^5$ merchants.
- A day, an interval or a hold can be as large as $10^{12}$, and an interval can be as small as 1.
- `payout_interval` and `interval` are at least 1. Days, `first_payout` and `hold_days` are at least 0.
- An amount can be negative, which stands for a refund.

## Variants

The source listed no variants. The interviewer could plausibly ask for these three, and they come from this bank.

**Variant A, payout day excluded:** A transaction that becomes eligible on a payout day must wait for the next payout. Add a flag to the same function: `merchant_payouts(transactions, schedules, same_day=False)`. Example 2 then gives acme a payout of 50 on day 20 where it had one on day 15. The other totals stay the same.

**Variant B, balances on a given day:** Return where each merchant's money is at the end of day `day`.

```python
def balances_as_of(transactions, schedules, day) -> dict[str, tuple[int, int, int]]
```

Each value is `(paid, pending, held)`. Money is paid when its payout day has come, held while it is not yet eligible, and pending in between. A transaction after `day` has not happened yet, so it counts nowhere. With the Example 3 input and `day = 9`, the answer is `{"acme": (500, 300, 0), "bolt": (200, 0, 1000)}`.

**Variant C, minimum payout:** A merchant is paid only when the balance on a payout day is at least `minimum`. A smaller or negative balance carries over to the merchant's next payout.

```python
def payouts_with_minimum(transactions, schedules, minimum)
    -> tuple[list[tuple[str, int, int]], dict[str, int]]
```

Return the payouts, sorted as in Part 2, and the nonzero balance that each merchant still has after the last transaction is counted. With the Example 2 input and `minimum = 350`, the payouts are `[("acme", 5, 500), ("acme", 15, 350), ("bolt", 9, 1200)]` and the leftover is `{}`.

## Follow-ups

The source listed no follow-ups. These come from this bank.

1. How do you handle payout days that fall on a weekend or a bank holiday?
2. A merchant changes its interval in the middle of the timetable. What changes in the code?
3. Transactions arrive as a stream, and the payout job must run once per day. How do you store the data?
4. The payout job crashes halfway and runs again. How do you avoid paying a merchant twice?
5. A refund arrives after the original payment was paid out. What should happen?
6. How do you support several currencies and time zones?

## Assumptions

1. **Transaction on a payout day:** It joins the payout of that same day. Variant A covers the other reading. The source does not say which one it uses.
2. **First payout in Part 1:** It is on day `payout_interval`, so there is no payout on day 0.
3. **Early transactions:** A transaction that is eligible before `first_payout` joins the payout on `first_payout`.
4. **Hold rule:** The Part 3 sentence was cut off after the word for "becomes". This bank reads it as "becomes eligible for payout". The hold counts calendar days, and a hold of 0 changes nothing.
5. **Hold ending on a payout day:** The transaction joins that payout, by the same rule as assumption 1.
6. **Part 1 totals:** They combine all merchants, because the summary mentions a merchant key only from Part 2 on.
7. **Zero and negative totals:** A payout whose transactions sum to zero or less is still reported in Parts 1 to 3, because at least one transaction joined it.
8. **Duplicates:** Two equal tuples are two separate transactions.
9. **Merchants:** A transaction for a merchant without a schedule raises `ValueError`. A merchant with a schedule and no transactions has no payouts. Variant B still lists that merchant with `(0, 0, 0)`.
10. **Bad input:** A negative day, an interval below 1, a negative hold, a missing or unknown schedule key, an empty merchant name, a `minimum` below 1, or a number that is not an integer raises `ValueError`. Every schedule is checked, including those without transactions.
11. **Sort order of names:** Merchants sort by Python string order, so uppercase letters come before lowercase ones.
