# u076: Uber payout system

**Kind:** system-design | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** Senior | **Round:** onsite system design | **Reported month:** Jul 2026 (the report was posted in July and its title says June) | **Mentions:** 1 from May to Oct 2026

**Source:** a reported Uber interview (Jul 2026). The candidate called this prompt common and not very hard. The tags are payments, ledger, idempotency, distributed transactions and reconciliation.

## Problem

Design the system that pays Uber's drivers, merchants and other partners. It works out how much each one has earned from finished trips and orders, and then it starts the real money transfer through an outside payment provider.

The design has three goals:

1. **Correctness:** Only valid, completed and eligible trips or orders lead to a payment. The system must also handle cancellations, refunds and later adjustments.
2. **Accuracy:** Every amount is exact, and an auditor can trace it. This includes fees, taxes, currency conversion and incentives.
3. **No double payment:** A recipient is never paid twice for the same earnings. This must hold when messages repeat, calls are retried, services crash, the network times out, or the provider gives an unclear answer.

A complete answer covers these parts:

- the main data model
- the settlement workflow, from earnings to a finished transfer
- the integration with the payment provider
- idempotency (a repeated request has one effect) and the removal of duplicates
- recovery from failures
- reconciliation, which compares your records with the provider and the bank
- monitoring and auditing

## Examples

The source gives no example. These three cases are mine, and they use cents.

**Example 1, computing a payout:** A driver has these entries when the weekly period closes.

| Entry | Amount |
|---|---|
| Trip fare 2,000 minus a 500 service fee | +1,500 |
| Tip on the same trip | +300 |
| Weekly incentive | +400 |
| Tax withheld | -90 |
| Fare correction after a rider complaint | -200 |

The payout is 1,500 + 300 + 400 - 90 - 200 = 1,910 cents.

**Example 2, a late refund:** The driver receives the 1,910 cents on Monday. On Tuesday a refund takes back 150 cents from a trip in that payout. The old payout does not change. The next payout is 150 cents smaller.

**Example 3, an unclear answer:** The system asks the provider to send 1,910 cents, and the call times out. The provider did send the money. The system must find that out, and the driver must receive 1,910 cents once.

## Constraints

The source states the three goals and gives no numbers. These are practice values.

| Quantity | Practice value |
|---|---|
| Finished trips and orders | 40 million per day, with a peak of 5 times the average |
| Scheduled payouts | 5 million in the largest weekly run |
| Window for that run | 4 hours |
| Instant payouts | 1 million per day, with a peak of 10 times the average |
| Provider limit | 500 transfers per second for scheduled payouts and 150 per second for instant ones |
| Correctness target | zero duplicate transfers and zero unexplained cents |
| Audit records | kept for 7 years |

## Variants

The source reports one form of this question. These practice variants are likely changes to it:

- **Recipient:** The recipient is only a driver, or it is a large merchant with very many orders in one payout.
- **Schedule:** Payouts run weekly, daily, or at the moment when the driver asks.
- **Provider:** The provider accepts an idempotency key, or it accepts only a file of bank transfers and reports results the next day.
- **Currency:** Earnings and payouts share one currency, or the system must convert.

## Follow-ups

The source lists no separate follow-up. These practice follow-ups come from the goals above:

1. The provider call times out. What do you do, and what must you never do?
2. The provider does not support idempotency keys. How does the design change?
3. Two workers settle the same driver at the same time. What stops a second payout?
4. A refund arrives after the driver was paid. What happens?
5. An adjustment arrives before the trip completion event. What happens?
6. The provider says "paid", and three days later the bank returns the money. What happens?
7. How do you add instant payouts beside the weekly run?
8. How do you convert currency without losing a cent?
9. One merchant has a million orders in one period. What breaks?
10. How do you prove to an auditor that one payout was right?
11. A pricing bug overpaid many drivers. How do you fix the records?
12. Is this exactly-once payment?

## Assumptions

1. **Scope:** The rider or eater has already been charged by another system. This system starts at a finished trip or order and ends at the recipient's bank account.
2. **Schedule:** The default is a weekly payout per recipient and currency. A driver can also ask for an instant payout of the available amount.
3. **Eligibility:** An entry can be paid when the trip or order is completed, the final fare is known, and its hold time has passed. The hold time is a policy setting per market and recipient type.
4. **Recipient checks:** The recipient must have a verified identity and a verified payout destination, and the account must not be frozen.
5. **Money type:** Amounts are integers in the smallest unit of their currency. Floating-point numbers are never used.
6. **Netting:** A payout is the sum of positive and negative entries in one currency. Debts in one currency do not reduce payouts in another.
7. **Small or negative totals:** A total below the minimum payout stays open and moves to the next period. A practice minimum is 100 cents.
8. **Currency conversion:** The default pays in the currency of the earnings. When conversion is needed, it happens once, when the payout is created.
9. **Provider:** The provider accepts our reference on each transfer and can look a transfer up by it. The main design uses its idempotency support, and a deep dive covers a provider without that support.
10. **Late changes:** A paid payout never changes. Later corrections become new entries in a later payout.
11. **Failed transfers:** A definite failure returns the amount to the open balance. A new payout can then be created with the next version number.
12. **Out of scope:** Identity checks, fraud models and tax forms belong to other services. This design uses only their decisions.
