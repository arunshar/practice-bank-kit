# i002: Splitwise: settle group balances

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, MLE and Data Engineer | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Jun, Aug and Oct 2026 | **Mentions:** 4 | **Difficulty:** medium

**Source:** a reported Pinterest interview (Oct 2026). The statement and the first two examples below come from the source, restated in my own words. The panels that held the source's approach and its notes on the follow-up were closed, so the answers in this entry are mine.

## Problem

Some friends travel together, and different people pay different bills. You get the bills as a list of transactions. Each transaction is a dictionary with three keys:

- `payer` is the person who paid.
- `amount` is the full amount of the bill.
- `payees` lists everyone who shares the bill in equal parts. The payer may or may not be in this list.

Return a list of paybacks that settles the group. A payback has the same shape as a transaction, but its `payees` list holds exactly one person. The payer of a payback hands the amount to that person.

The group is settled when every person's net balance is zero after the paybacks are added to the original transactions. Any list that settles the group is a correct answer. The base question does not ask for the shortest list.

Implement:

- `net_balances(transactions)` returns `{person: balance}`. A positive balance means that the group owes money to the person.
- `settle(transactions)` returns any valid list of paybacks.

## Examples

**Example 1 (source):**

```python
transactions = [
    {"payer": "Alice", "amount": 4000, "payees": ["Bob", "Alice", "Charlie", "Daisy"]},
    {"payer": "Charlie", "amount": 2000, "payees": ["Alice", "Charlie"]},
]
# One valid answer:
[
    {"payer": "Bob", "amount": 1000, "payees": ["Alice"]},
    {"payer": "Daisy", "amount": 1000, "payees": ["Alice"]},
]
```

The net balances are Alice +2000, Bob -1000, Charlie 0 and Daisy -1000.

**Example 2 (numbers from the source, names mine):** Ann pays 90 for Ann, Ben and Cal. Each share is 30, so Ann's balance is +60, and Ben and Cal are at -30 each.

**Example 3 (mine):** Ann pays 100 for Ben, Cal and Ann. The shares are 34, 33 and 33 under the rounding rule in Assumptions. The balances are Ann +67, Ben -34 and Cal -33.

**Example 4 (mine):** Ann pays 7 for Ben, and Ben pays 7 for Ann. Both balances are zero, so the answer is `[]`.

## Constraints

The source gives no limits. These limits are mine:

- `amount` is a positive integer in the smallest currency unit, such as cents.
- `payees` holds at least one name and no name twice.
- A name is a non-empty string.
- The base question must handle thousands of people and tens of thousands of transactions.
- For the shortest list, at most 16 people have a nonzero balance.

## Variants

1. **Stateful class (suggested by the source, interface mine):** The source advises practicing this question as a class written from a blank file, but it gives no interface. Write `ExpenseGroup` with these methods:
   - `record(payer, amount, payees)` adds one bill, or one payback that was really paid.
   - `balances()` returns the current `{person: balance}`.
   - `settle()` returns paybacks that would settle the group now, and it does not change the group.

## Follow-ups

1. **(source)** Return a settlement with the smallest possible number of paybacks. Implement `settle_minimum(transactions)`.
2. **(source)** Explain why the smallest number is hard to compute for a large group.
3. **(raised in a comment in the source)** Someone claims that sending all money through one person is the best plan. Is that true?
4. (mine) How far from the shortest list can your base answer be?
5. (mine) How would you support unequal shares, or several currencies?
6. (mine) Bills arrive all day, and clients retry requests. What do you store?
7. (mine) How do you test a function that has many correct answers?

## Assumptions

- **Uneven splits:** The source does not say what happens when the amount does not divide evenly. I use integer division, and the first `amount % len(payees)` people in `payees` each pay one unit more. The balances therefore add up to exactly zero.
- **Tiny amounts:** An amount smaller than the number of payees is legal. Some shares are then zero.
- **Direction:** The payer's balance rises by the full amount, and each payee's balance falls by their share. This rule covers bills and paybacks alike.
- **Payer who is also a payee:** Both effects apply. A bill that the payer shares with nobody else changes nothing.
- **People at zero:** `net_balances` includes everyone who was named, even at a balance of zero. A person at zero appears in no payback.
- **Paybacks:** Every payback has a positive amount and two different people. Any order is accepted.
- **New pairs:** Two people may pay each other even when they never shared a bill.
- **Names:** Names are compared exactly, so `"Ann"` and `"ann"` are two people.
- **Bad input:** A transaction that is not a dictionary, a missing key, an amount that is not a positive integer, an empty name, an empty `payees` list or a repeated payee raises `ValueError`. `payees` must be a list or a tuple. Extra keys are ignored.
- **Failed record:** A call to `record` that raises leaves the group unchanged.
- **Limit for the shortest list:** Exactly 16 people with a nonzero balance is accepted, and 17 raises `ValueError`. People at zero do not count.
- **Input:** The functions do not change their input.
