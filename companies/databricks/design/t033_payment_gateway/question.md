# t033: Payment gateway for several card types

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round not shown, length not shown | reported month not shown | difficulty medium | mentions 1 (single report)

**Source:** a reported Databricks interview (month not shown). The source gives only a short summary. Parts of the answer are adapted from a related entry in the bytedance bank (b099).

## Problem

Design a payment gateway. Merchants call it to take card payments, and it must accept several kinds of credit cards and bank cards.

The reported summary names five areas that the design must cover:

1. **Authorization:** The gateway asks the card's bank to approve an amount.
2. **Capture:** The gateway collects the approved money.
3. **Retries:** A failed or unanswered call can be tried again.
4. **Idempotency:** Repeating a request has the same effect as sending it once.
5. **Failure handling:** The gateway gives a correct result when a component or an outside bank fails.

The topic labels on the report are payment, idempotency and transactions.

## Examples

The source gives no example. The cases below were written for this bank, and they only make the five areas concrete.

| Case | Input | Required result |
|---|---|---|
| Authorize, then capture less | Merchant `m_1` authorizes 10000 cents on a credit card and later captures 8000. | The payer pays 8000 cents, and the other 2000 cents are released. |
| Repeated request | The connection drops after `m_1` sends key `k_77`. The merchant sends the same request again. | The payer has one authorization, and both calls refer to the same payment. |
| Unknown outcome | The gateway sends an authorization and gets no answer before its deadline. | The gateway reports `authorizing`. It finds the true result later, and it does not try a second bank in the meantime. |
| Different card behavior | A debit card uses a network that approves and collects in one step. The merchant asks for a later capture. | The gateway picks another network that supports a separate capture, or it rejects the request before any money moves. |

## Constraints

- **Reported limits:** The source states no traffic rate, latency target, availability target or compliance rule.
- **Difficulty:** The report labels the question as medium.
- **Working numbers:** The Assumptions section sets the numbers that the answer uses. Ask the interviewer for the real ones.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. The questions below are likely ones, and they were written for this bank.

1. How do you add a new card type without changing the core service?
2. When is it safe to send a payment to a second processor?
3. What happens when a capture and a void arrive at the same time?
4. What happens when the merchant captures after the authorization has expired?
5. How would you add refunds and disputes?
6. How does the design change at 100 times the traffic?
7. Is the payment processed exactly once?

## Assumptions

1. **Round length:** The source does not show it. The answer plans for 60 minutes, because the reported design rounds that show a length are 60 minutes long.
2. **Role of the gateway:** It sits between merchants and external processors. It orchestrates payments and records them, but banks move the money.
3. **Card types:** The scope is credit cards, and debit cards that a bank issues. Wallets and bank transfers can use the same adapter interface later.
4. **Transaction rate:** The design handles 20 million payments per day, with a peak of 2,500 per second.
5. **Capture mode:** The merchant chooses manual or automatic capture. Manual capture is the main case, because the report names authorization and capture separately.
6. **Capture amount:** A capture can be smaller than the authorization. It can never be larger. Several captures are allowed only when the card route supports them.
7. **Refunds and disputes:** The report does not mention them. The answer covers them as short extensions.
8. **Card data:** The report does not mention it. The answer keeps card numbers in a separate vault and uses tokens elsewhere, to follow PCI DSS (the card industry's security standard).
9. **Availability:** The target is 99.99% for accepting a request durably and for returning a truthful status. A bank's decline or outage is measured separately.
10. **Money type:** Amounts are integers in the smallest unit of the currency. Each payment has one currency, and conversion is out of scope.
11. **Key scope:** An idempotency key is unique per merchant and operation. For capture, void and refund, the operation includes the payment ID. It is kept for as long as the payment record.
12. **Out of scope:** Fraud scoring, merchant onboarding, tax and invoices are named as neighbors and are not designed.
