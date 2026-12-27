# m096: Large-scale notification system

**Metadata:** kind system-design | topic ML system design | roles SWE | level E5 | round onsite system design | reported Sep 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (Sep 2026). A trend table lists the same topic once for Sep 2026 with the keywords notification, fan-out and retry.

## Problem

Many product teams inside one company need to tell users that something happened. Design the shared platform that they all call. A product service submits a notification, and the platform gets it to the intended users on one or more channels.

Your design must explain these areas:

- **Storage:** Say which data you keep, which store holds each kind of data, and why.
- **Fan-out:** Say how one request becomes many deliveries, for one recipient and for a very large audience.
- **Load:** Say how the platform behaves when traffic is high and arrives in spikes.
- **Reliability:** Say what happens when a service or machine dies, a message arrives twice, a delivery fails or a send must be retried.
- **Trade-offs:** Compare throughput, latency, cost and consistency for your main choices.

Name the main components and APIs, and trace the path of one notification from the producer to the user. Finish with the decisions that matter most for scale and reliability.

## Examples

The source shows one sample request. The payload and the expiry time are elided in it.

```text
POST /v1/notifications
idempotency_key : a key that the producer generates
template_id     : "comment_reply"
recipient       : type "user", user_id "u123"
channels        : ["in_app", "push"]
payload         : elided
priority        : "normal"
scheduled_at    : null
expiry_at       : elided
```

The cases below were made for this bank, and they only fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| 1 | The producer sends the sample request twice because the first reply was lost. | Both calls return the same notification ID, and u123 gets one inbox item. |
| 2 | u123 turned off push for comment replies. | The inbox item appears, and no push is sent. |
| 3 | The push provider is down until after the expiry time. | The push is dropped and recorded as expired, and the inbox item is unaffected. |
| 4 | A marketing send to 100 million users starts just before a login code request. | The login code is still delivered within its own latency target. |

## Constraints

- The source gives no traffic numbers, latency targets or retention periods. Agree on them with the interviewer.
- Producers are internal product services. End users do not call the create API.
- A request can target one user, a short list of users, or a large segment, topic or group.
- The channels are in-app, push, email and SMS.
- Push, email and SMS go through outside providers that can be slow, fail or time out.
- The source does not state the length of the round. A design round usually lasts about 45 minutes.

## Variants

The source reports no variants.

## Follow-ups

The report does not list separate follow-up questions. It names four subjects that took most of the discussion:

1. Which storage do you choose, and why?
2. Which fan-out strategy do you use, and when does it change?
3. How do you handle high traffic?
4. How do you make the system reliable?

The candidate also described how the E5 bar differs from E4. An E5 answer covers upkeep over the long term, trade-offs and problems in the live system, in addition to a working design.

The next questions were written for this bank as extra practice. They were not reported.

5. A worker crashes after the provider accepts a message but before the worker saves the result. What happens next?
6. A user opts out while a large campaign is already in progress. What do they receive?
7. A post gets 50,000 likes in an hour. How many notifications does its author see?
8. A whole region fails in the middle of a send. How do you limit duplicates?
9. How do you add a fifth channel?

## Assumptions

- **Scale:** The source gives none. This bank assumes 500 million daily active users and 10 notifications per active user per day.
- **Audience size:** The bank assumes 5 recipients per request on average, with campaigns of up to 100 million recipients.
- **Delivery guarantee:** Internal processing is at least once. Deduplication aims to show each notification to the user once, and the platform does not promise exactly-once delivery through outside providers.
- **Meaning of success:** The create call succeeds when the request is durably stored. Delivery happens later.
- **Latency:** The time from acceptance to provider handoff has a p99 of 5 seconds for critical messages and 60 seconds for normal ones. Bulk messages finish within a window that the producer sets.
- **Retention:** Inbox items and notification metadata last 90 days. Delivery state lasts 14 days.
- **Ordering:** Order is best effort per user. No global order exists.
- **Consent:** An opt-out applies to every send that starts after the change is saved.
- **Scope:** Message ranking, the campaign authoring screen and the outside providers themselves are out of scope.
