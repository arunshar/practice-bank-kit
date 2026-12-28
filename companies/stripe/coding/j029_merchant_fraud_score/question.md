# j029: Merchant fraud score

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** online assessment, 60 minutes | **Reported:** month untagged, counted in the Q1 2026 report | **Mentions:** 2 on the listing, 1 in the Q1 2026 report

**Source:** a reported Stripe interview (Q1 2026). Only a short summary was available. It says that the input holds transactions, rules for scoring fraud, and a starting score for each merchant, and that the answer is each merchant's final score after the rule contributions are applied. It shows no rule format, no parts and no examples.

**What is rebuilt:** The row formats, the three parts, the numbers in the rules and every example below are ours. They are modelled on a version of this assessment that is recalled from general knowledge, and the source pages do not confirm it. Practice the shape of the problem, and read the real rules closely on the day.

## Problem

You receive three lists of comma-separated strings.

| list | row format | meaning |
|---|---|---|
| `transactions` | `merchant_id,amount,customer_id,hour` | One payment. The hour is a whole number from 0 to 23. |
| `rules` | `min_amount,factor,addition,penalty` | One rule per transaction. Rule `i` belongs to transaction `i`. |
| `merchants` | `merchant_id,base_score` | One merchant and its starting score. |

Return one string `merchant_id,score` per merchant, sorted by merchant id. A merchant with no transactions keeps its base score. The three parts are cumulative.

**Part 1:** Write `score_by_amount(transactions, rules, merchants) -> list[str]`. When a transaction's amount is greater than its rule's `min_amount`, multiply the merchant's score by the rule's `factor`.

**Part 2:** Write `score_with_repeat_customers(transactions, rules, merchants) -> list[str]`. Start from the Part 1 result. When a customer has at least 3 transactions at one merchant, add the `addition` of every one of those transactions to the merchant's score, including the first two.

**Part 3:** Write `score_with_hourly_penalty(transactions, rules, merchants) -> list[str]`. Start from the Part 2 result. Look at the transactions with the same merchant, the same customer and the same hour, in input order. The third one and each later one changes the merchant's score by its own rule's `penalty`, and the hour decides the direction.

| hour | effect on the score |
|---|---|
| 12 to 17 | add the penalty |
| 9 to 11, and 18 to 21 | subtract the penalty |
| any other hour | no change |

Also write `penalty_direction(hour) -> int`, which returns 1, -1 or 0 from this table.

## Examples

All examples are ours. They share this input.

```python
merchants = ["m2,20", "m1,10", "m3,5"]
transactions = [            # rules, in the same order
    "m1,1200,c1,13",        # "1000,2,5,3"
    "m1,300,c1,13",         # "500,3,4,2"
    "m1,900,c1,13",         # "800,3,6,7"
    "m2,500,c2,10",         # "500,4,1,9"
    "m2,700,c2,10",         # "600,2,2,8"
    "m2,100,c2,10",         # "50,1,3,6"
    "m2,100,c2,22",         # "200,5,4,5"
]
```

**Example 1 (Part 1):** The result is `["m1,60", "m2,40", "m3,5"]`. Merchant `m1` gets $10 \times 2 \times 3$. The fourth transaction equals its minimum of 500, so its factor of 4 does not apply.

**Example 2 (Part 2):** The result is `["m1,75", "m2,50", "m3,5"]`. Merchant `m1` gains $5 + 4 + 6$, and `m2` gains $1 + 2 + 3 + 4$.

**Example 3 (Part 3):** The result is `["m1,82", "m2,44", "m3,5"]`. The third payment in hour 13 adds 7 to `m1`. The third payment in hour 10 subtracts 6 from `m2`.

## Constraints

- The source gives no size limits. Plan for about $10^5$ transactions and $10^5$ merchants.
- Every number in the input is a whole number that is zero or greater.
- Every score fits in a signed 64-bit integer. In Variant 1, the product of all shared factors that are not zero fits as well.
- Use the standard library only.

## Variants

The source shows no variants. These three are ours, and each one is a different reading of the short summary.

1. **Shared rule table:** Write `score_with_shared_rules(transactions, shared_rules, merchants) -> list[str]`. Each rule is now `min_amount,factor`, and the two lists can have different lengths. Every transaction is checked against every rule, and each rule whose `min_amount` is below the amount multiplies the merchant's score. The rule table can also hold $10^5$ rows. With the shared rules `["1000,2", "500,3"]`, the example input gives `["m1,180", "m2,60", "m3,5"]`.
2. **Arrival order:** Write `score_in_arrival_order(transactions, rules, merchants) -> list[str]`. Each transaction changes the running score at once: first the factor, then the addition, then the penalty. The addition applies only from a customer's third transaction at the merchant, with no change for the first two. The example input gives `["m1,73", "m2,41", "m3,5"]`.
3. **Live scores:** Write a class `RunningFraudScores(merchants)` with `record(transaction, rule)`, `score(merchant_id) -> int` and `report() -> list[str]`. After any number of records, the answers must equal Part 3 on the transactions recorded so far. A `record` call that raises `ValueError` leaves every score as it was. Reads and writes are mixed, so neither may rescan the history.

## Follow-ups

The source shows no follow-ups. These are ours.

1. Return the `k` riskiest merchants with `riskiest_merchants(report, k) -> list[str]`, highest score first.
2. What changes when a factor is a decimal such as 1.15?
3. What can go wrong with very large scores, in Python and in a language with 64-bit integers?
4. How would you score a file that is too large for one machine?
5. How would you support a transaction that is cancelled later?
6. How would you add a fourth kind of rule without rewriting the function?

## Assumptions

- **Rule pairing:** Rule `i` belongs to transaction `i`. Lists of different lengths raise `ValueError`. Variant 1 covers a shared table.
- **Order of the parts:** All factors apply first, then all additions, then all penalties. Variant 2 covers the other order.
- **Tie on the amount:** An amount equal to `min_amount` does not trigger the factor.
- **What counts as a repeat:** Every transaction counts toward the 3, including one that did not pass its `min_amount`. The count is per merchant and customer pair.
- **Hour edges:** Hours 9, 11, 12, 17, 18 and 21 all belong to the ranges that name them. Hours 8 and 22 have no effect.
- **Days:** The rows carry no date, so equal hours count as the same hour.
- **Negative results:** A score may fall below zero in Part 3, and it is not clamped.
- **Output order:** Ids are compared as plain strings, so `m10` comes before `m2`.
- **Ties in the top k:** Equal scores are ordered by merchant id. A `k` above the number of merchants returns all of them, and a negative `k` raises `ValueError`.
- **Bad input:** These cases raise `ValueError`: a wrong number of cells, an empty id, a number that is not made of the ten ASCII digits, an hour above 23, a repeated merchant, and a transaction for an unknown merchant. In `report` rows, a score may start with a minus sign.
- **Spaces:** Spaces around a cell are ignored.
- **Empty input:** No transactions returns the base scores, and no merchants returns an empty list.
