# j054: Design a payment webhook system

**Metadata:** kind: system-design | topic: ML system design | roles: SWE | level: untagged | round: onsite system design, held remotely | difficulty: untagged | reported: Dec 2025 (last asked 22 Dec 2025) | mentions: 1 (the page calls it a single report and shows no related discussion) | tags: webhook, payment, system-design, idempotency, retry, circuit-breaker, messaging, queueing, scaling, security, http

**Source:** a reported Stripe interview (Dec 2025). The full page was available, and it gives the statement, a registration call, a sample payload and the discussion topics. The numbers in Assumptions are ours. The answer adapts one from our OpenAI bank (o062), which covers a general webhook system at a much larger scale.

## Problem

Online stores take payments through a payments platform. A store must learn quickly that a customer paid, so that it can ship the order. It must also learn about refunds, so that it can correct its stock, and about disputed charges. Design the service that sends these notices to each merchant's own server.

The report states three requirements:

1. **Registration:** A merchant saves a callback URL and chooses the event types that it wants.
2. **Sending:** When a payment event happens, the service sends its data by HTTP POST to every registered webhook that matches.
3. **Reliability:** A brief outage at the merchant delays a notice, but it does not lose one.

The report shows this registration call:

```text
WebhookRegistration registerWebhook(
    String merchantId,
    String callbackUrl,
    List<String> eventTypes      // for example ["payment.success", "refund.created"]
)
```

It also shows the body of one POST:

```json
{
  "id": "evt_1234567890",
  "type": "payment.success",
  "created_at": "2024-12-15T10:30:00Z",
  "data": {
    "payment_id": "pay_abc123",
    "amount": 5000,
    "currency": "usd",
    "customer_id": "cus_xyz789"
  }
}
```

The merchant confirms the notice with an HTTP 200 reply.

Reliability matters most in this round. Be ready to explain the whole life of a webhook: the merchant signs up, the URL is verified, the event is created, the event is queued, and the request goes out. Then go deep on retries, idempotency, and merchants whose servers answer late or fail.

## Examples

The call and the body above come from the source. We wrote the cases below to fix the expected behavior.

```text
Merchant M1
Endpoint E1: shop.example/hook    events: [payment.success, refund.created]
Endpoint E2: books.example/hook   events: [refund.created, dispute.created]
```

| Case | What happens | Expected result |
|---|---|---|
| 1 | A payment of 5000 minor units in USD succeeds. | E1 gets one signed POST. E2 gets nothing. |
| 2 | A refund is created, and E1 answers 503 twice and then 200. | E1 gets three attempts with one event ID. E2 is not delayed. |
| 3 | E1 ships the order, but its 200 response is lost. | E1 gets the same event ID again and must not ship twice. |
| 4 | The payment service crashes just after it commits a refund. | The refund event is still delivered after the restart. |
| 5 | E1 gets the refund event before the payment event. | Both are valid deliveries, and the merchant ends in the refunded state. |
| 6 | An attacker sends E1 a made-up `payment.success` event. | The signature check fails, and E1 changes nothing. |
| 7 | E2 is down for four days while a dispute opens. | The delivery expires after 72 hours. M1 is warned early and can replay the event. |
| 8 | E1 needs 15 seconds to answer 200. | The delivery succeeds on the first attempt, and other merchants see no delay. |
| 9 | M1 types the URL of a server that it does not control. | The endpoint never becomes active, and no payment data goes there. |

This test vector checks the signature. The key is a demo value.

```text
key:        demo-key
timestamp:  1790000000
raw body:   {"id":"evt_1","type":"refund.created"}
signed:     1790000000.{"id":"evt_1","type":"refund.created"}
HMAC-SHA256 (hex):
d6ebbd1dc4afcab00cec20fe91e9dffaea353dab40f7d1c42c2b7c7c9d7006aa
```

## Constraints

- **Guarantee:** Delivery is at least once, so a merchant may see a duplicate.
- **Confirmation:** The stated reply is HTTP 200.
- **Slow merchants:** Some merchant servers need 10 to 15 seconds to reply.
- **Volume:** The platform creates millions of events per day. The report gives no exact number.
- **Event types:** The report names `payment.success` and `refund.created`, and it describes disputes without a type name.
- **Not stated:** The report gives no latency target beyond "immediately", no payload size, no retry window and no retention period. Agree on them with the interviewer.

## Variants

The source reports no variants.

## Follow-ups

The source reports these topics. The wording is ours.

1. **At least once:** How do you make sure that every event arrives at least once? What should a merchant do with the same event twice, and which ID should it use?
2. **Retries:** A merchant's server is offline. What is your retry plan, and when does it end?
3. **Slow merchants:** A reply can take 10 to 15 seconds. How do you stop these merchants from delaying everyone else?
4. **Signatures:** How does a merchant prove that a request came from you? Do you choose a shared key (HMAC) or a key pair (RSA)?
5. **Volume:** How do you handle millions of events per day?
6. **Circuit breaking:** When do you stop sending to a broken URL, and how does the merchant learn about it?
7. **Event order:** Can events arrive in the wrong order, and what should the merchant do then?
8. **Endpoint ownership:** How do you check that the merchant owns the URL before you send payment data there?
9. **Internal addresses:** How do you stop an attacker who uses your service to reach your own internal servers?
10. **Merchant logs:** How does a merchant find out why a delivery failed?
11. **Backpressure:** A single merchant builds up a queue of several million events. How do the other merchants stay on time?

The November 2026 guide says that Stripe design rounds probe the five areas below. The wording of each question is ours.

12. **Idempotency and retries:** A sender crashes after the merchant returns 200 and before we save the result. What happens?
13. **Consistency of money:** What happens to the payment when the webhook system is down?
14. **Append-only records:** How would you prove to an auditor what you sent, and when?
15. **Public API design:** How do errors, pagination and versions work? What happens to old merchants when the payload changes?
16. **Storage migration:** How do you move the delivery data to new shards without downtime?

We wrote these extra questions for practice:

17. A signing secret leaks. What do you do?
18. How do you find an event that was lost without any error?
19. What changes at ten times the volume, or with a second region?
20. Which rules about card data and currencies affect the payload?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Volume:** We read "millions per day" as 10 million payment events per day.
2. **Peak:** Peak traffic is ten times the average, as on a large shopping day. We round it to 1,200 events per second.
3. **Fan-out:** An event goes to 1.5 endpoints on average, which gives 15 million deliveries per day.
4. **Attempts:** A delivery needs 1.2 HTTP attempts on average, which gives 18 million attempts per day.
5. **Payload:** A payload averages 3 KB, and headers add about 0.5 KB.
6. **Latency:** For a healthy endpoint, the p99 from the payment commit to the first attempt is under 5 seconds.
7. **Success:** The documented reply is 200. We also accept every other 2xx code, because many web frameworks answer 201, 202 or 204 on success.
8. **Timeout:** One attempt may take 20 seconds in total. This is longer than the stated 15 seconds, so a slow merchant still succeeds.
9. **Retry window:** The system tries for 72 hours, and then the delivery becomes EXPIRED.
10. **Meaning of at least once:** Every event is attempted until a 2xx arrives or the window ends. An expired delivery stays visible and can be replayed.
11. **Order:** Order is not guaranteed. Each event carries the version number of its payment object.
12. **Retention:** Events, deliveries and attempts stay available for 30 days. Compact audit files stay longer, for a period that the legal team sets.
13. **Scope:** The payment service and the ledger already exist. We own everything from the committed change to the merchant's response.
14. **Endpoints:** A merchant may have at most 20 endpoints. Test mode and live mode use separate endpoints and secrets.
15. **Region:** The first version runs in one region across three zones.
16. **Round length:** The page shows no length. We plan for 60 minutes.
