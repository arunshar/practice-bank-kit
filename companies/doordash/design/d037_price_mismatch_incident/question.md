# d037: Wrong merchant prices block couriers at checkout

**Metadata:** kind system-design | topic ML system design | role SWE | level not stated | round onsite incident analysis, length not stated for this report (reports about the process list incident rounds at 60 minutes) | difficulty not stated | reported Jul 2026 | mentions 1 | reported frequency one report | source: a reported DoorDash interview (Jul 2026)

## Problem

Dashers sometimes shop inside a store and pay at the register with a company card. The card only accepts a total up to an amount that was approved before the trip.

A merchant has priced an item far too high by mistake. The register total now passes the approved amount, so the card is declined. Many Dashers are stuck at the same time, and they all contact support.

You own payments and fulfillment. Explain how you would do each of these tasks:

1. **Limit the harm:** Reduce the effect on Dashers, customers and support quickly.
2. **Find the scope:** Decide whether the cause is one order, one store or a wide fault in price data.
3. **Free the Dasher:** Offer dependable ways to get more money approved, cancel, substitute an item or settle the order in another way.
4. **Prevent a repeat:** Change the system so that fewer checkouts fail when the real price is above the approved amount.
5. **Watch and learn:** Design the monitoring, the alerts, the tools for support and operations, and the measures used after the incident.

State the services, the state changes, the idempotency rules, the fraud limits and the way the system degrades under heavy incident traffic.

## Examples

The source gives no examples. The cases below were written for this bank, and they use the policy numbers in the Assumptions list. Tax on the changed item is ignored.

The order has an expected total of $62.00. The buffer is $9.30, so the card limit is $71.30.

| Case | Register total | Expected result |
|---|---|---|
| Normal price drift | $68.00 | The card is approved with no extra step |
| Small overrun | $78.00 | The first swipe is declined, then $6.70 more is approved automatically |
| Wrong price | $106.91, because a $4.99 item rings up at $49.90 | No automatic approval. The app suggests a price check, a removal or a substitute |
| Item removed | $57.01 | The card is approved under the original limit |
| Item substituted | $63.51, with a $6.50 substitute | The card is approved under the original limit |
| Repeated tap | The same $78.00 request arrives twice | One adjustment exists, and both calls return the same answer |

## Constraints

- The Dasher is standing at a register, so an answer must arrive in seconds.
- A repeated request or a repeated message must never raise a limit twice or charge anyone twice.
- Extra approval must stay inside fraud limits, even during an incident.
- The design must keep working when incident traffic is high and when a dependency is down.
- The source gives no traffic numbers, card provider details or policy amounts.

## Variants

1. **Short form as the candidate reported it:** A merchant priced an item wrongly, the company cards could not cover the purchase, and the support line was overwhelmed. The candidate was asked how to handle it. This form describes the card as having too little balance. The longer write-up describes a preapproved amount.
2. **Spoken operations form:** The incident round in d031 lists this scenario as one of its versions. That version has no code and stresses order of action. You measure the impact, free the Dashers and calm support before you trace the price data.

## Follow-ups

**Reported:** The report lists no specific follow-up. It says that interviewers often handed the decision back and asked what the candidate thought.

**Written for this bank as practice:**

1. Would you raise every card limit now? You make the decision.
2. The register price is right and our catalog is out of date. What changes?
3. The Dasher taps the button twice, and the first call timed out. What happens?
4. The customer cancels while the Dasher is swiping. Who wins?
5. How does a dishonest Dasher abuse this flow, and how much can be lost?
6. The risk service or the card provider is down during the incident. What still works?
7. How do you find the bad item when a decline carries only a total?
8. Who pays the difference?
9. When do you call the incident over, and what goes in the post-mortem?

## Assumptions

- **Two separate payments:** The customer's payment hold and the company card's spending limit are different things. The decline happens on the company card.
- **Card control:** The card provider can ask our service to approve each swipe in real time. It also stores a fallback limit that we push to it.
- **Balance or limit:** The short report's "balance" is treated as the per-order limit. The company's funding account has enough money, and an early check confirms this.
- **Which price is wrong:** The base case is a wrong price in the store's register. An out-of-date catalog price causes the same decline, so the design must tell the two apart.
- **Buffer policy:** The card limit is the expected total plus the smaller of 15% and $15.
- **Automatic approval policy:** An order may gain at most $20 above its original limit, in at most 2 adjustments. The new total may not pass 130% of the expected total.
- **Customer protection:** The customer never pays more than the amount that the customer agreed to. The company covers a small overrun and may seek it from the merchant.
- **Dasher protection:** A Dasher who is blocked by this fault may cancel without a penalty and is paid for the time spent.
- **Traffic:** The bank assumes 200,000 shop-and-pay orders a day. All other sizes are derived in the answer.
- **Scope:** Catalog ingestion, Dasher assignment and the refund engine already exist. This design connects to them.
