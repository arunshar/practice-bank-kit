# j047: Debt Settlement with the Fewest Transfers

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** untagged (counted in a Q1 2026 trend report) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Stripe interview (month untagged, counted in Q1 2026). Only a title and a few keywords were available. The statement below follows the standard form of the problem that usually carries this title, so the wording, signature, examples and limits are mine.

## Problem

A group of friends keeps a list of payments that they made for one another. Each entry `[giver, receiver, amount]` says that `giver` handed `amount` units of money to `receiver`. The receiver therefore owes that amount back.

The friends now want to settle up. In one transfer, any person may pay any amount to any other person, even when those two people never appeared in the same entry. Everyone is settled when each person has received as much money as they handed out, counting both the old payments and the new transfers.

Return the smallest number of new transfers that settles everyone.

## Examples

The source shows no examples. All of these are mine.

| # | transactions | Answer | One best settlement |
|---|---|---|---|
| 1 | `[[0, 1, 10], [2, 0, 5]]` | 2 | 1 pays 0 five units, and 1 pays 2 five units |
| 2 | `[[0, 1, 10], [1, 0, 1], [1, 2, 5], [2, 0, 5]]` | 1 | 1 pays 0 four units |
| 3 | `[[0, 1, 7], [1, 2, 7], [2, 0, 7]]` | 0 | nobody owes anything |
| 4 | `[[0, 2, 3], [0, 3, 2], [1, 4, 4]]` | 3 | 2 pays 0 three, 3 pays 0 two, and 4 pays 1 four |
| 5 | `[]` | 0 | nothing to settle |

In example 1, person 0 handed out 10 and received 5, so person 0 is owed 5. Person 2 is owed 5, and person 1 owes 10. Person 1 has to pay two different people, so one transfer is not enough.

## Constraints

The source gives no limits. These limits are mine:

- Each person is a non-negative integer label. Labels can have gaps and can be large.
- Each amount is a positive integer.
- At most 16 people have an unsettled balance after all entries are counted. The number of entries can be much larger.

## Variants

The source shows no variants. These three are mine, and all are coded:

1. **Return the transfers:** Return an actual shortest list of `[payer, payee, amount]` transfers, in addition to its length.
2. **Large group:** Thousands of people are unsettled. Return a valid list that may be longer than the shortest one, but has fewer transfers than there are unsettled people.
3. **Tight memory:** Return the same smallest number, but keep the extra memory proportional to the number of unsettled people once the balances are known. The running time may be worse.

## Follow-ups

The source shows no follow-ups. These are likely ones that I wrote:

1. Can the exact answer be found in polynomial time?
2. How far from the best answer can the large-group method be?
3. What changes if the goal is to move the least total money?
4. What changes if two people may pay each other only when they already share an entry?
5. New entries arrive all day. What do you store, and when do you compute the settlement?
6. How do you handle cents and several currencies?

## Assumptions

- **Output:** The source does not say whether to return the count or the transfers. The base problem returns the count, and variant 1 returns the transfers.
- **Exactness:** The source does not say whether a short but not shortest list is enough. The base problem asks for the true minimum, and variant 2 drops that demand.
- **Direction:** The giver is owed the money. The standard statement can be read as a loan or as a gift, and I treat every entry as a loan.
- **New pairs:** A new transfer may join any two people.
- **Self-payment:** An entry whose giver and receiver are the same person is legal and changes nothing.
- **Zero amounts:** An amount of zero or less raises `ValueError`.
- **Labels:** A negative label, a boolean or a non-integer raises `ValueError`. An entry that is not a list or tuple of exactly three values also raises `ValueError`.
- **Settled people:** A person whose balance is exactly zero does not count toward the limit of 16.
- **Limit:** Exactly 16 unsettled people is accepted. The exact functions raise `ValueError` for 17 or more, and the large-group function has no limit.
- **Ties:** Several shortest lists can exist. Any one of them is accepted, in any order.
- **Input:** The functions do not change the input list.
