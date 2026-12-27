# b099: Payment platform with holds, settlement and safe retries

**Metadata:** kind system-design | topic ML system design | roles Infra Eng, SWE, SRE (including USDS) | level untagged | round onsite system design, 60 minutes, and USDS round 3 | reported Sep to Oct 2026 | difficulty hard | mentions 3

**Source:** a reported ByteDance interview (Sep to Oct 2026).

## Problem

Design a payment platform that merchants use to take money from their customers. Merchants integrate through an SDK or a REST API. External banks and payment providers move the actual money, so your design should focus on orchestration, state and reliability.

The platform must support this behavior:

1. **Start a payment:** A payer starts a charge, and the platform asks the bank network to authorize it.
2. **Hold first, settle later:** The payer's funds are held at charge time. A batch job settles the held funds later.
3. **Look up a payment:** A merchant can read the status of a payment at any time, and that status must be correct and up to date.
4. **Notify the merchant:** Webhooks report successes and failures to the merchant.
5. **Retry safely:** Every charge request carries an idempotency key. A repeated request with the same key must never charge the payer twice.
6. **Survive partial failure:** One charge touches the charge service, the ledger and the bank network. The platform must recover from a failure at any step, and it must not lose or repeat a debit.
7. **Handle bad outcomes:** The design must cover bank timeouts, declined payment methods and chargebacks. A timeout is resolved later by asynchronous reconciliation. A decline needs a retry policy. A chargeback is handled by replaying events.

A complete high-level answer covers the features and APIs, the data model with payments and payment attempts, and the full path of one payment. It also covers repeated requests, repeated provider callbacks, unknown outcomes, notifications, reconciliation, scale, monitoring and audit records.

## Examples

The source gives no example. The two short cases below were written for this bank, and they only make the requirements concrete.

| Case | Input | Required result |
|---|---|---|
| Repeated request | Merchant `m_1` sends amount `10000`, currency `USD`, key `k_77`. The connection drops, and the merchant sends the same request again. | The payer has one hold of 10000 cents, and both calls refer to the same payment. |
| Unknown outcome | The platform sends an authorization to the bank and gets no answer before its deadline. | The platform does not report success or failure yet. It finds the true outcome later, and the payer is charged at most once. |

## Constraints

- **Peak load:** The peak is above 1M transactions per second during flash sales.
- **Availability:** The target is 99.99%.
- **Compliance:** Card data handling follows PCI-DSS.
- **Correctness:** The platform never charges twice for one key, and it never loses or repeats a debit.
- **Time:** The full version takes 60 minutes. The short version takes 10 to 15 minutes.

## Variants

1. **USDS short version:** The third round asks for a quick high-level design, and a project deep dive fills the remaining time. Cover the payment state machine, idempotency and the ledger in the first 10 to 15 minutes. Leave out sharding and reconciliation details.
2. **USDS full onsite version:** The design round follows two coding rounds and uses the whole hour. The reported order is hold and batch settlement, safe retries, consistency, and then failure cases. The interviewer chooses which thread to follow.
3. **Online payment system version:** The prompt asks for a high-level design that serves merchants and paying users. It stresses starting a payment, looking up its status, and keeping that status correct while outside providers move the money.
4. **Payment intent version:** The prompt asks for the life cycle of a payment intent. It then moves to the real-time hold with batch settlement, retries that never charge twice, consistency, and behavior under partial failure.

## Follow-ups

1. Why can a retried request not charge the payer a second time?
2. How do the instant hold and the later batch settlement stay in agreement?
3. What does the system do when the bank call times out?
4. What does the system do when one component fails in the middle of a charge?
5. How would you add refunds? The source lists refunds as an optional extension.

## Assumptions

1. **Depth:** The answer targets the full hour. A separate plan covers the 10 to 15 minute version.
2. **State names:** The reports use two different sets of state names. This entry uses `requires_payment_method`, `requires_confirmation`, `processing`, `succeeded` and `failed`, and it adds `canceled`. The other reported set is `CREATED`, `PENDING`, `SUCCEEDED`, `FAILED`, `CANCELLED` and `UNKNOWN`. The answer maps that set to this one.
3. **Meaning of success:** `succeeded` means that the bank approved the hold. A separate `funds_status` field tracks capture and settlement.
4. **Unknown outcomes:** The attempt record holds the `unknown` state. The payment stays in `processing` until the platform learns the truth.
5. **Capture:** Capture is automatic by default, and the next batch picks up the hold. A merchant can choose manual capture, for example to charge at shipping time.
6. **Transaction meaning:** One transaction means one confirmed charge. The peak is 1M charges per second for 10 minutes, and the daily average is 50K per second.
7. **Availability meaning:** The 99.99% target covers accepting a charge durably and returning a truthful status. An issuer's decline or outage is measured separately.
8. **Money type:** Amounts are integers in the minor unit of the currency. Each payment has one currency, and currency conversion is out of scope.
9. **Payment methods:** Cards are the main case. Other methods fit behind the same provider adapter.
10. **Key scope:** An idempotency key is unique per merchant and operation. It protects the payment for as long as the payment record exists.
11. **Refunds:** Refunds are included as an extension with their own record and key.
12. **Out of scope:** Fraud scoring, merchant onboarding, tax and invoices are named as neighbors and are not designed.
