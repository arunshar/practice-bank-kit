# j054: Design a payment webhook system

**Metadata:** kind: system-design | topic: ML system design | roles: SWE | level: untagged | round: untagged | difficulty: untagged | reported: month not shown | mentions: 1 (the listing calls it a single report and shows no related discussion) | tags: webhook, payment, system-design, idempotency (the card hides seven more)

**Source:** a reported Stripe interview (month not shown). Only a two-sentence listing summary was available. The practice form below is our reconstruction, and it is labeled as such. The answer adapts one from our OpenAI bank (o062), which covers a general webhook system at a much larger scale.

## Problem

**What was reported:** A payments platform must tell merchants when something happens to a payment. The events include a successful payment, a refund and a dispute. Design the service that delivers these webhooks. Reliability matters most, and the summary names four parts of it: at-least-once delivery, retries, idempotency and signature verification.

**Practice form (our reconstruction):** A merchant registers an HTTPS address and picks the event types it wants. The platform sends a signed HTTP POST to that address when a matching event occurs. The merchant may then ship an order, update its books or answer a dispute.

Your design should explain these areas:

1. **Capture:** Explain how a committed payment change always produces an event, even when a process crashes.
2. **Delivery:** Explain how the call is made, what counts as success and how at-least-once delivery holds.
3. **Retries:** Explain the retry schedule, its end and what happens to an endpoint that keeps failing.
4. **Idempotency:** Explain how the platform avoids needless copies, and how a merchant handles the copies that remain.
5. **Signatures:** Explain how a merchant proves that a request is real, fresh and unchanged.
6. **Merchant tools:** Explain how a merchant sees failures, replays events and checks that nothing is missing.

## Examples

The source gives no examples. We wrote these cases to fix the expected behavior.

```text
Merchant M1
Endpoint E1: shop.example/hook    events: [payment.succeeded, refund.succeeded]
Endpoint E2: books.example/hook   events: [refund.succeeded, dispute.created]
```

| Case | What happens | Expected result |
|---|---|---|
| 1 | A payment of 5000 minor units in USD succeeds. | E1 gets one signed POST. E2 gets nothing. |
| 2 | A refund succeeds, and E1 answers 503 twice and then 200. | E1 gets three attempts with one event ID. E2 is not delayed. |
| 3 | E1 ships the order, but its 200 response is lost. | E1 gets the same event ID again and must not ship twice. |
| 4 | The payment service crashes just after it commits a refund. | The refund event is still delivered after the restart. |
| 5 | E1 gets the refund event before the payment event. | Both are valid deliveries, and the merchant ends in the refunded state. |
| 6 | An attacker sends E1 a made-up `payment.succeeded` event. | The signature check fails, and E1 changes nothing. |
| 7 | E2 is down for four days while a dispute opens. | The delivery expires after 72 hours. M1 is warned early and can replay the event. |

This test vector checks the signature. The key is a demo value.

```text
key:        demo-key
timestamp:  1790000000
raw body:   {"id":"evt_1","type":"refund.succeeded"}
signed:     1790000000.{"id":"evt_1","type":"refund.succeeded"}
HMAC-SHA256 (hex):
024ec8ae97f7683167b443bb8c64ae9392db4bf54bcf0b232df2491e1800211c
```

## Constraints

- **Guarantee:** Delivery is at least once, so a merchant may see a duplicate.
- **Named topics:** The report names retries, idempotency and signature verification.
- **Event types:** The report names payment success, refund and dispute.
- **Not stated:** The report gives no volume, latency target, payload size, ordering rule, retry window or retention period. Agree on them with the interviewer.

## Variants

The source reports no variants.

## Follow-ups

The source shows no follow-ups for this question. The November 2026 guide says that Stripe design rounds probe the five areas below. The wording of each question is ours.

1. **Idempotency and retries:** A sender crashes after the merchant returns 200 and before we save the result. What happens?
2. **Consistency of money:** What happens to the payment when the webhook system is down?
3. **Append-only records:** How would you prove to an auditor what you sent, and when?
4. **Public API design:** How do errors, pagination and versions work? What happens to old merchants when the payload changes?
5. **Storage migration:** How do you move the delivery data to new shards without downtime?

We wrote these extra questions for practice:

6. A refund event arrives before its payment event. What should the merchant do?
7. One merchant's server is down for two hours. Who notices, and how does it recover?
8. A signing secret leaks. What do you do?
9. A merchant registers an address inside your own network. What stops the call?
10. How do you find an event that was lost without any error?
11. What changes at ten times the volume, or with a second region?
12. Which rules about card data and currencies affect the payload?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Volume:** The platform creates 100 million payment events per day.
2. **Peak:** Peak traffic is ten times the average, as on a large shopping day. We round it to 12,000 events per second.
3. **Fan-out:** An event goes to 1.5 endpoints on average, which gives 150 million deliveries per day.
4. **Attempts:** A delivery needs 1.2 HTTP attempts on average, which gives 180 million attempts per day.
5. **Payload:** A payload averages 3 KB, and headers add about 0.5 KB.
6. **Latency:** For a healthy endpoint, the p99 from the payment commit to the first attempt is under 5 seconds.
7. **Success:** Any 2xx response within 10 seconds is a success. Every other result is a failure.
8. **Retry window:** The system tries for 72 hours, and then the delivery becomes EXPIRED.
9. **Meaning of at least once:** Every event is attempted until a 2xx arrives or the window ends. An expired delivery stays visible and can be replayed.
10. **Order:** Order is not guaranteed. Each event carries the version number of its payment object.
11. **Retention:** Events, deliveries and attempts stay available for 30 days. Compact audit files stay longer, for a period that the legal team sets.
12. **Scope:** The payment service and the ledger already exist. We own everything from the committed change to the merchant's response.
13. **Endpoints:** A merchant may have at most 20 endpoints. Test mode and live mode use separate endpoints and secrets.
14. **Region:** The first version runs in one region across three zones.
15. **Round length:** The listing shows no length. We plan for 60 minutes.
