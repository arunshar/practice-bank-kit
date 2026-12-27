# d030: Three-day charity donation service

**Metadata:** kind system-design | topic ML system design | roles SWE and EM | level untagged (one report of the generic variant came from a full-stack E4 onsite) | round onsite system design, 75 minutes | reported Nov 2026 | difficulty medium | frequency high | mentions 13 (the Q4 2026 trend guide counts 3 from May to Oct 2026, down from 8 in the six months before)

**Source:** a reported DoorDash interview (Nov 2026)

## Problem

DoorDash plans a charity drive that lives inside its app for three days. You design the service that takes the donations and gets the money to the charities.

The service must do the following:

1. Show users a hand-picked list of charities while the drive is open.
2. Let a user choose one charity and type any amount.
3. Charge the user through the outside payment provider that DoorDash already uses. Treat it as similar to Stripe.
4. Tell the user the outcome in the app and by email. The user expects the app to react at once.
5. Show each charity its donation total for each day.
6. Support refunds. The time limit for a refund is not the same in every case.
7. Move the collected money on to the charities. Your drawing must include the payment provider.

You must also explain what the system does when a payment fails, when the network drops, and when the same request arrives twice.

The discussion centers on payment integration. Expect questions on idempotency, exactly-once behavior, synchronous against asynchronous flows, webhooks and reconciliation.

## Examples

The source gives these load figures:

| Item | Value |
|---|---|
| Money raised, in one framing | $100M in three days |
| Peak load | 10,000 or more donations per minute |
| When the peak happens | the first hours after a push notification |
| Sustained load | about 1,000 donations per minute |

The cases below were written for this bank, so that you can test a design by hand:

| Case | What happens | Expected result |
|---|---|---|
| A | A user taps Donate twice on one $25 screen. | One donation and one $25 charge exist. |
| B | The app sends a request and loses its connection before the reply. It sends the request again. | The second reply describes the first donation. |
| C | A user finishes a $25 donation, opens a new screen and gives $25 more on purpose. | Two donations and two charges exist. |
| D | The provider charges the card, but its reply never arrives. | The system learns the true result and does not charge again. |

## Constraints

- One donation intent produces exactly one charge. A double tap or a lost connection must not change that.
- The confirmation page must feel faster than one second. The charge itself may finish later.
- The daily totals may be a few minutes behind.
- Traffic arrives in bursts, so the design must survive the minutes after a push notification.
- The drive lasts three days, but refunds and payouts continue after it closes.

## Variants

1. **Generic payment flow for a short event:** The charity story is removed. You design a payment flow on an outside processor for a brief event with heavy traffic. The expected topics stay the same:
   - idempotency keys and protection from double charges
   - retries with exponential backoff, and dead-letter queues
   - a queue that absorbs the spike
   - a rough estimate of queries per second
   - the API and the data model
   - the choice between SQL and NoSQL

   One report of this version came from a full-stack E4 onsite.
2. **Fundraising target as the only input:** This practice version comes from the source's preparation advice. You get the $100M figure, assume a mean donation and derive the load yourself.

## Follow-ups

The source lists six questions:

1. The payment provider times out in the middle of a charge. What do you do?
2. Two webhooks for one charge arrive 10 minutes apart. What happens?
3. How do refunds work?
4. How do the daily totals scale?
5. How would you audit one donation?
6. Do the donation and payment tables belong in SQL or NoSQL?

The source also suggests preparing these topics:

7. Give a firm explanation of exactly-once behavior.
8. Compare a redirect to the provider's page with an embedded payment form.
9. Explain how you secure a webhook endpoint.
10. Extend the drawing to payouts. Cover settlement, the charity's balance, the reserved payout, the provider transfer and the confirmation. Mark which steps save state and which cross the network.
11. Handle payout requests that run at the same time, a transfer that times out, and repeated callbacks. Show that the available, reserved and paid amounts still agree.

**Round format:** The round often starts with 20 to 25 minutes on a system that you built. The interviewer questions your decisions and the alternatives. About 50 minutes then remain for this design, so keep the project part short and draw its data flow.

**Common reason for failure:** Several recent candidates failed because their idempotency answer was missing or weak.

## Assumptions

The source leaves these points open. Each line states the choice that `answer.md` uses.

1. **Mean donation:** It is $25. The load figures then agree with the $100M target.
2. **Currency and country:** All donations are in US dollars, and amounts are stored as whole cents.
3. **Amount limits:** The minimum is $1 and the maximum is $5,000 per donation.
4. **Donor identity:** The donor is signed in to the DoorDash app. Guest donations are out of scope.
5. **Refund window:** The window is a setting on each campaign, and the default is 7 days. Each donation stores the deadline that applied when it was made.
6. **Refund size:** Only full refunds are supported.
7. **Processing fees:** DoorDash pays the provider's fees, so the charity receives the full donation. This is a product decision to confirm.
8. **Payout timing:** Money becomes payable after the provider settles it and the refund window closes. Payouts then run once a day.
9. **Money path:** DoorDash collects the money and then transfers it to each charity through the provider. Legal and tax teams must approve this path.
10. **Provider features:** The provider accepts idempotency keys, sends signed webhooks, allows lookup by our own reference and publishes daily settlement reports.
11. **Provider payment object:** The provider lets one payment object succeed at most once, even after several card attempts.
12. **Day boundary:** A day follows the charity's own time zone, and a donation counts on the day when its charge succeeded.
13. **Charity onboarding:** An operations team checks each charity and its bank account before the drive starts.
14. **Recurring gifts:** Monthly donations are out of scope.
