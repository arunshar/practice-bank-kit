# j028: Merchant payout scheduler

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged, and both related reports describe intern sessions. **Round:** phone screen. **Reported month:** Nov 2026 (last asked 7 Nov 2026). **Mentions:** 2, and the source labels the frequency low and new. **Difficulty:** medium.

**Source:** This is a reported Stripe interview (Nov 2026). The source gives all three parts, the field names and the boundary rule. It prints no example and no function signature, so the signatures, the examples and the variants come from this bank. An earlier version of this entry was rebuilt from a cut-off summary and had the boundary rule the wrong way round. That rule is now only Variant B.

**Round context:** Candidates who met the task for the first time completed two parts and explained the third one only in words. Most of them expected a rejection afterward. The interviewer was friendly and helped with hints. A good practice target is Part 1 in 15 minutes.

## Problem

A payment company collects money for merchants and pays it out on a repeating timetable. You get a list of transactions, and you must report what leaves in each payout.

Days are plain integers that start at 0. Each transaction is a dictionary with an `id`, an `amount` in cents and a `day`. The list can be in any order.

**Part 1, one timetable for everyone:** Two payouts are always `payout_interval` days apart, so the payout days are `payout_interval`, `2 * payout_interval` and so on. Every transaction waits for the next payout. A transaction that happens on a payout day misses that payout and joins the following one.

Transactions with the same payout day are combined. Report the payout day, the total and the list of transaction ids. Sort the payouts by day. Convert each total from cents to dollars, and print it with two decimals. Leave out payout days that no transaction joins.

```python
def batch_payouts(transactions, payout_interval) -> list[tuple[int, str, list[str]]]
```

**Part 2, one timetable per merchant:** Each transaction also has a `merchant` field. A second list, `merchants`, holds one dictionary per merchant with a `name`, a `first_payout` day and a `payout_interval`. That merchant is paid on days `first_payout`, `first_payout + payout_interval`, `first_payout + 2 * payout_interval` and so on.

Every transaction waits for the next payout of its own merchant. Two merchants always get separate payouts, also when they share a payout day. Report the payout day, the merchant name, the total and the ids, sorted by day.

```python
def merchant_payouts(transactions, merchants) -> list[tuple[int, str, str, list[str]]]
```

**Part 3, a hold period:** Each merchant also has `hold_days`. New money is locked first, and it becomes free only after a wait of `hold_days` days. The transaction then joins the first payout of its merchant that respects this hold. The output format stays the same, so use the same function as in Part 2. A missing `hold_days` means 0.

**Shared helpers in this bank entry:** `next_payout_day(day, first_payout, interval)` returns the first payout day strictly after `day`, and `format_dollars(cents)` returns a string such as `"12.05"`. The tests call both of them.

## Examples

The source showed no examples, so all of these come from this bank. They share these transactions, shown as `(id, merchant, day, amount)`:

```python
("t1", "acme", 0, 500)
("t2", "bolt", 3, 200)
("t3", "acme", 7, 300)
("t4", "bolt", 8, 1000)
("t5", "acme", 15, 50)
```

**Example 1 (Part 1):** `payout_interval = 7`

```python
[(7, "7.00", ["t1", "t2"]), (14, "13.00", ["t3", "t4"]), (21, "0.50", ["t5"])]
```

Transaction `t3` happens on payout day 7, so it waits for day 14.

**Example 2 (Part 2):**

```python
merchants = [
    {"name": "acme", "first_payout": 5, "payout_interval": 5},
    {"name": "bolt", "first_payout": 2, "payout_interval": 7},
]
# result
[(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"]),
 (10, "acme", "3.00", ["t3"]), (20, "acme", "0.50", ["t5"])]
```

Transaction `t5` happens on day 15, which is a payout day of acme, so it waits for day 20.

**Example 3 (Part 3):** acme now has `hold_days` 3, and bolt has `hold_days` 2.

```python
[(5, "acme", "5.00", ["t1"]), (9, "bolt", "2.00", ["t2"]),
 (15, "acme", "3.00", ["t3"]), (16, "bolt", "10.00", ["t4"]),
 (20, "acme", "0.50", ["t5"])]
```

Transaction `t3` happens on day 7, and its hold runs to day 10. Under this bank's reading it misses the payout of day 10 and joins day 15.

## Constraints

The source gave no limits. This bank uses the following ones.

- There can be up to $10^5$ transactions and $10^5$ merchants.
- A day, an interval or a hold can be as large as $10^{12}$, and an interval can be as small as 1.
- `payout_interval` is at least 1. Days, `first_payout` and `hold_days` are at least 0.
- An amount can be negative, which stands for a refund.

## Variants

The source names the hold boundary as a point to clarify, so Variant A covers its other reading. Variants B, C and D come from this bank.

**Variant A, a payout exactly at the end of the hold counts:** A payout on day `d + hold_days` now accepts a transaction of day `d`. A transaction still cannot join a payout on its own day. Call `merchant_payouts(transactions, merchants, boundary="hold_end")`. In Example 3, `t3` then moves to day 10, and the other payouts stay the same.

**Variant B, payout day included (this bank's own older version):** A transaction joins the first payout on or after day `d + hold_days`, so a payout on the day of the transaction counts when the hold is 0. Call the function with `boundary="same_day"`. In Example 2, `t5` then moves to day 15. This contradicts the reported rule, so use it only to practice moving the boundary.

**Variant C, balances on a given day:** Return where each merchant's money is at the end of day `day`, in cents.

```python
def balances_as_of(transactions, merchants, day) -> dict[str, tuple[int, int, int]]
```

Each value is `(paid, pending, held)`. Money is paid when its payout day has come, under the base rule of Part 3. It is held while fewer than `hold_days` days have passed, and it is pending in between. A transaction after `day` has not happened yet, so it counts nowhere. With the Example 3 input and `day = 15`, the answer is `{"acme": (800, 0, 50), "bolt": (200, 1000, 0)}`.

**Variant D, minimum payout:** A merchant is paid only when the balance on a payout day is at least `minimum` cents. A smaller or negative balance carries over to the merchant's next payout, together with its transaction ids.

```python
def payouts_with_minimum(transactions, merchants, minimum)
    -> tuple[list[tuple[int, str, str, list[str]]], dict[str, int]]
```

Return the payouts in the format of Part 2, and the nonzero balance in cents that each merchant still has at the end. With the Example 2 input and `minimum = 350`, the payouts are `[(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"]), (20, "acme", "3.50", ["t3", "t5"])]` and the leftover is `{}`.

## Follow-ups

The source listed no follow-ups. These come from this bank.

1. How do you handle payout days that fall on a weekend or a bank holiday?
2. A merchant changes its interval in the middle of the timetable. What changes in the code?
3. Transactions arrive as a stream, and the payout job must run once per day. How do you store the data?
4. The payout job crashes halfway and runs again. How do you avoid paying a merchant twice?
5. A refund arrives after the original payment was paid out. What should happen?
6. How do you support several currencies and time zones?

## Assumptions

Only the first one comes from the source. Ask about numbers 3, 4 and 5 first, because the source names them as points to clarify.

1. **Transaction on a payout day:** It goes into the next payout.
2. **First payout in Part 1:** It is on day `payout_interval`. A payout on day 0 would be empty in any case, because a transaction of day 0 would miss it.
3. **Early transactions:** A transaction whose hold ends before `first_payout` joins the payout on `first_payout`. One whose hold ends on `first_payout` waits for the payout after it.
4. **Hold boundary:** A payout exactly `hold_days` days after the transaction does not count, so a hold of 0 gives the Part 2 rule. Variant A covers the other reading.
5. **Two merchants on the same day:** They are sorted by name in Python string order, so uppercase letters come before lowercase ones.
6. **Order of the ids:** The ids of one payout keep the order of the input list. In Variant D, carried ids come before the ids of the payout that they join.
7. **Hold days:** They are calendar days.
8. **Dollar format:** There is no currency sign and no thousands separator. A negative total has a leading minus sign, as in `"-0.05"`.
9. **Zero and negative totals:** Parts 1 to 3 still report such a payout, because at least one transaction joined it.
10. **Merchants:** A merchant without transactions has no payouts. Variant C still lists that merchant with `(0, 0, 0)`.
11. **Bad input:** These cases raise `ValueError`: a missing field, an unknown field in a merchant record, an empty id or name, a repeated transaction id, a repeated merchant, a transaction of an unlisted merchant, a value below its limit, a `minimum` below 1, an unknown `boundary`, and a number that is not an integer. Extra fields in a transaction are ignored, so Part 1 accepts rows that already have a merchant.
