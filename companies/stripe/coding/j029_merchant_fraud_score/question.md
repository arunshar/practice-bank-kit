# j029: Merchant fraud score

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged, with one full-time session among the reports | **Round:** online assessment, 60 minutes, and phone screen | **Reported:** Jul 2026 (last asked 25 Jul 2026), with an earlier report in Jan 2026 | **Mentions:** 2, and the source labels the frequency low

**Source:** a reported Stripe interview (Jul 2026). The source gives the three inputs, one sample row of each, one sample output row, and the rule that every matching rule is applied across a merchant's transactions. It says openly that the exact meaning of each score value in a rule is still incomplete.

**What this bank adds:** The meaning of the four numbers in a rule is one possible reading, and it is ours. The examples are ours too, except for the sample rows named in Example 1. Learn the structure, and read the real rule text closely on the day.

**Round context:** The reported solution has about 50 lines. The question also appears in phone screens where AI help may be explicitly allowed, so confirm the tool rule of your round before you start.

## Problem

You receive three lists of comma-separated strings. The lists have independent lengths.

| list | row format | sample row | meaning |
|---|---|---|---|
| `transactions` | `merchant_id,amount,customer_id,timestamp` | `merchant1,980,customer1,15` | One payment. |
| `rules` | `threshold,amount_points,customer_points,time_points` | `1500,2,8,12` | One rule for all merchants. |
| `merchants` | `merchant_id,base_score` | `merchant1,20` | One merchant and its starting score. |

Each rule holds a threshold and three values that are added to a score. The values are tied to properties of a transaction. Check every rule against every transaction, and add the points of each matching rule to the score of that transaction's merchant.

Return one string `merchant_id,final_score` per merchant, such as `merchant1,50`, in the order of the `merchants` list. A merchant without transactions keeps its base score.

```python
def final_scores(transactions, rules, merchants,
                 matches=rule_matches, contribution=rule_contribution) -> list[str]
```

**This bank's reading of a rule:** Because the real meaning is unconfirmed, the scorer takes the meaning as two functions.

- `rule_matches(rule, transaction) -> bool` is true when the amount is greater than the threshold.
- `rule_contribution(rule, transaction) -> int` returns the points of a matching rule. It starts with `amount_points`. It adds `customer_points` when the same customer already paid this merchant in an earlier row. It adds `time_points` when one of those earlier rows also has the same timestamp.

Both functions receive parsed records. `Rule` has the four fields named in the table. `Transaction` has `merchant`, `amount`, `customer` and `timestamp`, and two flags named `repeat_customer` and `repeat_time` for the two facts about earlier rows.

## Examples

**Example 1:** The first transaction, the rule, the base score and the output row are the source's sample data. The other three transactions are ours, and we chose them so that our reading reaches the sample output. They do not prove that the reading is the real one.

```python
transactions = ["merchant1,980,customer1,15", "merchant1,1600,customer1,16",
                "merchant1,2000,customer1,17", "merchant1,1501,customer1,18"]
rules = ["1500,2,8,12"]
merchants = ["merchant1,20"]
# result: ["merchant1,50"]
```

The first payment is not above 1500, so it adds nothing. Each of the other three adds $2 + 8$, because the customer has paid before and the timestamps differ. The total is $20 + 3 \times 10$.

**Example 2 (ours):**

```python
transactions = ["merchant1,980,customer1,15", "merchant2,2000,customer1,15",
                "merchant1,1600,customer1,15", "merchant2,1500,customer2,16",
                "merchant1,900,customer1,15"]
rules = ["1500,2,8,12", "900,1,3,5"]
merchants = ["merchant2,5", "merchant1,20", "merchant3,7"]
# result: ["merchant2,9", "merchant1,52", "merchant3,7"]
```

The payment of 1600 matches both rules and repeats the customer and the timestamp, so it adds $22 + 9$. The payment of 1500 ties with the first threshold and matches only the second rule.

## Constraints

- The source gives no size limits. In the base problem, plan for at most about $10^6$ pairs of a transaction and a rule. Variant 1 lifts that limit.
- Every number in the input is a whole number that is zero or greater, so a threshold is never negative.
- A timestamp is any whole number. The source does not name its unit.
- Every score fits in a signed 64-bit integer. In the shared factor table of the practice version, the product of all factors that are not zero fits as well.
- Use the standard library only. Treat amounts as integers and never as floats.

## Variants

The source shows no variants. These come from this bank.

**Variant 1, a large rule table:** Write `final_scores_large(transactions, rules, merchants) -> list[str]`. It returns the same rows as `final_scores` under this bank's reading. Both lists can now hold $10^5$ rows, so checking every pair is too slow.

**Variant 2, another reading of the rules:** The interviewer says that an amount equal to the threshold also matches, or that a matching rule adds all three values every time. Change the result without editing `final_scores`.

### Practice version (this bank's own older task)

An earlier version of this entry was rebuilt from a short summary, and the reported page contradicts it. There, rule `i` belongs to transaction `i`, and a rule can multiply the score. Keep it only as extra practice for a task that grows in parts.

A transaction row is `merchant_id,amount,customer_id,hour`, with an hour from 0 to 23. A rule row is `min_amount,factor,addition,penalty`. The output is sorted by merchant id.

**Part A:** Write `score_by_amount(transactions, rules, merchants)`. When a transaction's amount is greater than its rule's `min_amount`, multiply the merchant's score by the rule's `factor`.

**Part B:** Write `score_with_repeat_customers(transactions, rules, merchants)`. Start from the Part A result. When a customer has at least 3 transactions at one merchant, add the `addition` of every one of those transactions to the merchant's score, including the first two.

**Part C:** Write `score_with_hourly_penalty(transactions, rules, merchants)`. Start from the Part B result. Look at the transactions with the same merchant, the same customer and the same hour, in input order. The third one and each later one changes the merchant's score by its own rule's `penalty`, and the hour decides the direction. Also write `penalty_direction(hour) -> int`, which returns 1, -1 or 0 from this table.

| hour | effect on the score |
|---|---|
| 12 to 17 | add the penalty |
| 9 to 11, and 18 to 21 | subtract the penalty |
| any other hour | no change |

**Shared factor table:** Write `score_with_shared_rules(transactions, shared_rules, merchants)`. Each rule is now `min_amount,factor`, and the two lists can have different lengths. Every rule whose `min_amount` is below the amount multiplies the merchant's score.

**Arrival order:** Write `score_in_arrival_order(transactions, rules, merchants)`. Each transaction changes the running score at once: first the factor, then the addition, then the penalty. The addition applies only from a customer's third transaction at the merchant, with no change for the first two.

**Live scores:** Write a class `RunningFraudScores(merchants)` with `record(transaction, rule)`, `score(merchant_id) -> int` and `report() -> list[str]`. After any number of records, the answers must equal Part C on the transactions recorded so far. A `record` call that raises `ValueError` leaves every score as it was. Reads and writes are mixed, so neither may rescan the history.

**Example for the practice version (ours):**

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

| function | result |
|---|---|
| Part A | `["m1,60", "m2,40", "m3,5"]` |
| Part B | `["m1,75", "m2,50", "m3,5"]` |
| Part C and live scores | `["m1,82", "m2,44", "m3,5"]` |
| shared factor table with `["1000,2", "500,3"]` | `["m1,180", "m2,60", "m3,5"]` |
| arrival order | `["m1,73", "m2,41", "m3,5"]` |

## Follow-ups

The source shows no follow-ups. These are ours.

1. Return the `k` riskiest merchants with `riskiest_merchants(report, k) -> list[str]`, highest score first.
2. What changes when a score value is a decimal such as 1.15?
3. What can go wrong with very large scores, in Python and in a language with 64-bit integers?
4. How would you score a file that is too large for one machine?
5. How would you support a transaction that is cancelled later?
6. How would you add a new kind of rule without rewriting the function?

## Assumptions

**Base problem:**

- **Tie on the amount:** An amount equal to the threshold does not match.
- **Earlier rows:** "Earlier" means earlier in the input list, and not a smaller timestamp. A row that matches no rule still counts as an earlier row.
- **Same customer at two merchants:** Repeats are counted for each merchant separately.
- **Repeated rules:** Two equal rules both apply.
- **Output order:** The rows follow the `merchants` list. Ask whether a sorted output is expected.

**Practice version:**

- **Rule pairing:** Lists of different lengths raise `ValueError`.
- **Order of the parts:** All factors apply first, then all additions, then all penalties.
- **What counts as a repeat:** Every transaction counts toward the 3, including one that did not pass its `min_amount`. An amount equal to `min_amount` does not pass.
- **Hour edges:** Hours 9, 11, 12, 17, 18 and 21 all belong to the ranges that name them. Hours 8 and 22 have no effect. The rows carry no date, so equal hours count as the same hour.
- **Negative results:** A score may fall below zero in Part C, and it is not clamped.
- **Output order:** Ids are compared as plain strings, so `m10` comes before `m2`.

**Both versions:**

- **Ties in the top k:** Equal scores are ordered by merchant id. A `k` above the number of merchants returns all of them, and a negative `k` raises `ValueError`.
- **Bad input:** These cases raise `ValueError`: a wrong number of cells, an empty id, a number that is not made of the ten ASCII digits, a repeated merchant, and a transaction for an unknown merchant. The practice version also rejects an hour above 23. In `report` rows, a score may start with a minus sign.
- **Spaces:** Spaces around a cell are ignored.
- **Empty input:** No transactions returns the base scores, and no merchants returns an empty list.
