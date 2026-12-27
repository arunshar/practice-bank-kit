# a137: Notification service with burst traffic and tenant limits

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** SDE II | **Round:** Bar Raiser round of a virtual onsite (multi-tenant version), and second round of a virtual onsite after the behavioral questions (burst version) | **Reported:** Sep 2026 and Nov 2026 | **Mentions:** 2 | **Difficulty:** hard | **Frequency:** low

**Source:** a reported Amazon interview (Sep 2026 and Nov 2026). The full write-up is now available for the multi-tenant version, with the burst version listed as its variant.

## Problem

Design a notification service that many tenants (customer teams or companies) share, in the style of Amazon SNS or SES. Tenants call it to send notifications by email, SMS and push. The service must handle 50,000 notifications per second. It must deliver each accepted notification at least once, with no silent loss. It must also hold each tenant to its own rate limit.

The design should show these parts:

1. Show the path from the ingest API through a queue for each priority tier, to workers for each channel, to the external providers.
2. Show where the duplicate check happens and where rate limiting happens.
3. Explain the retry policy with backoff, and when a message goes to a dead-letter queue.
4. Explain the idempotency keys and the token-bucket limiters at the workers.
5. Explain how the queues are partitioned and how large the worker fleet is.

## Examples

The source shows no examples. I wrote the two below to fix the meaning of the terms.

**Example 1 (mine), a retried request:**

| Step | Caller action | Expected result |
|---|---|---|
| 1 | Tenant `acme` submits key `order-81-shipped` for one push message | Accepted with ID `n1` |
| 2 | The response is lost, so `acme` sends the same request again | Accepted with the same ID `n1`, and no second message is created |
| 3 | `acme` reuses the key with a different body | Rejected as a conflict |

**Example 2 (mine), a noisy tenant:** Tenant A has a limit of 1,000 notifications per second and sends 20,000 per second. Tenant B sends 50 per second and is inside its limit. Tenant A is told to slow down, and the delivery time of tenant B stays normal.

## Constraints

- **Throughput:** The multi-tenant version asks for 50,000 notifications per second.
- **Channels:** The multi-tenant version covers email, SMS and push.
- **Delivery guarantee:** The multi-tenant version asks for strict at-least-once delivery.
- **Isolation:** The multi-tenant version asks for a rate limit on each tenant.
- **Latency:** The burst version asks for low latency and gives no number.
- **Burst size:** Neither version gives a burst size or duration.

## Variants

- **Multi-tenant service (main version above, SDE II, Bar Raiser round):** The same round also tested two Leadership Principles, Customer Obsession and Have Backbone; Disagree and Commit.
- **Burst-absorbing receiving microservice:** Design a service that receives notifications, survives a sudden large volume and keeps latency low. Ask about volume, latency targets and delivery needs before you design.
- **Burst version as first reported (Sep 2026, SDE II):** The spoken prompt was very short and gave no scale, channel or tenant count. The design was expected to explain these areas:
  1. Explain how a client submits a notification request and what the response promises.
  2. Explain how the service smooths traffic, limits each caller and pushes back when it is overloaded.
  3. Explain how delivery runs in the background, how it retries and how it recovers from a failure.
  4. Explain how an accepted message is protected from loss, and what happens when one is delivered twice.
  5. Explain the choice of storage, queues and consumers, and what you would monitor and alert on.
  6. Explain how the service scales at peak and which capacity numbers matter.

The two versions share one base design. The burst version tests how you scope an open prompt. The multi-tenant version tests delivery guarantees and isolation between tenants.

## Follow-ups

No interviewer follow-up was recorded. In the burst round, the interviewer left the clarifying questions for the candidate to decide, and time ran out when the diagram was finished.

The write-up suggests three practice tasks:

1. Sketch the path from the ingest API to the providers, and mark the duplicate checks and the rate limiting.
2. Explain in two minutes why at-least-once delivery needs idempotency keys, and how retries reach the dead-letter queue.
3. Size the queue partitions and the worker fleet for 50,000 per second, with one burst case.

I wrote these follow-ups for more practice:

4. A worker crashes after the provider accepts a message and before the worker records it. What happens next?
5. One tenant sends 40% of all traffic. How do you protect the others?
6. The email provider is down for 30 minutes. What do callers and recipients see?
7. A tenant wants to send one message to 50 million recipients. What changes?
8. A tenant asks for messages to arrive in order. Can you offer it?
9. How would you run the service in two regions?
10. How would you test that no accepted message is lost?

## Assumptions

- **Unit of work:** One notification is one message to one recipient on one channel.
- **Sustained rate:** The 50,000 per second is the sustained rate over the whole service.
- **Burst:** The service must accept 200,000 per second for 5 minutes, which is four times the sustained rate.
- **Low latency:** The accept call has a p99 of 100 ms, measured at the service. Delivery latency has a separate target for each priority.
- **Meaning of delivered:** The service has done its part when the external provider accepts the message. Later receipts and bounces update the status.
- **Meaning of strict:** Every accepted notification reaches the provider at least once or ends in a failed state that the tenant can see. Nothing disappears silently.
- **Duplicates:** Rare duplicates are allowed. The service works to reduce them.
- **Order:** Order is not guaranteed.
- **Priorities:** There are three tiers. Critical holds one-time codes, standard holds order updates, and bulk holds marketing.
- **Traffic mix:** Critical is 10%, standard is 40% and bulk is 50%. Email is 50%, push is 40% and SMS is 10%.
- **Record size:** A stored request averages 1 KB, because it holds a template ID and variables.
- **Tenant limits:** Each tenant has an accept limit and a delivery limit for each channel. Both come from its contract.
- **Region:** The first version runs in one region across three availability zones.
- **Months:** Sep 2026 comes from the burst report, and Nov 2026 is the latest date shown for the multi-tenant version. Both are kept.
- **One report:** The full multi-tenant write-up counts as the report that the bank already had, so the mention count stays at 2.
- **Meaning of partition:** A partition is one of the parallel queues or log shards that split one channel and priority tier. The source does not name a queue product.
- **Where limits sit:** The source puts token buckets at the workers. I also add an accept limit at the API, to protect storage and queues.
