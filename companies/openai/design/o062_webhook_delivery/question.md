# o062: Webhook delivery system

**Metadata:** kind: system-design | topic: ML system design | roles: SWE, Infra Eng | level: untagged | round: untagged | difficulty: untagged | reported: month not shown | mentions: 1 (the listing shows no linked discussions, so this is a floor) | frequency: low | tags: messaging, retry, caching, scaling (the card hides seven more)

**Source:** a reported OpenAI interview (month not shown). Only a two-sentence listing summary was available. The practice form below is our reconstruction, and it is labeled as such.

## Problem

**What was reported:** Design a webhook delivery system that scales to a very large load. A user registers a callback URL and picks the events that should trigger it. The system takes in 1 billion events per day and delivers each one at least once. The design must cover retries, caching and failure isolation.

**Practice form (our reconstruction):** A platform has many customers. Things happen inside the platform, such as a batch job that finishes, and customers want their own servers to hear about it. The platform sends an HTTP POST to each customer URL that asked for that type of event.

Your design should explain these areas:

1. **Registration:** Explain how a customer adds, changes, tests and removes an endpoint.
2. **Intake:** Explain how an internal service submits an event and what the success response promises.
3. **Matching:** Explain how one event finds every endpoint that wants it, and how a cache makes this cheap.
4. **Delivery:** Explain how the HTTP call is made, what counts as success and when the system tries again.
5. **Isolation:** Explain how one slow or dead endpoint is kept from delaying the others.
6. **Visibility:** Explain how a customer sees failed deliveries and sends them again.

## Examples

The source gives no examples. We wrote these cases to fix the expected behavior.

```text
Endpoint E1: a.example/hook   events: [batch.completed]
Endpoint E2: b.example/hook   events: [batch.completed, batch.failed]
Both endpoints use HTTPS and belong to customer T1.
```

| Case | What happens | Expected result |
|---|---|---|
| 1 | T1 has one `batch.completed` event. | E1 and E2 each get one POST with the same event ID. |
| 2 | E1 returns 503 twice and then 200. | E1 gets three attempts, and E2 is not delayed. |
| 3 | E2 does the work, but its 200 response is lost. | E2 gets the event again with the same event ID, and it can skip the copy. |
| 4 | E1 is down for four days. | Each delivery that waits for 72 hours ends as EXPIRED. T1 can see the failures and can replay events that are still stored. |

## Constraints

- **Volume:** The system handles 1 billion events per day.
- **Guarantee:** Delivery is at least once, so a receiver may see a duplicate.
- **Named topics:** The report names retries, a cache and isolation of failures.
- **Not stated:** The report gives no payload size, fan-out, latency target, retry window, ordering rule or retention period. Agree on them with the interviewer.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. We wrote these for practice:

1. A worker crashes after the receiver returns 200 and before the result is saved. What happens?
2. One customer endpoint takes 9 seconds to answer every call. Who else notices?
3. An endpoint returns after one hour of downtime. How do you avoid knocking it over again?
4. A customer wants events in order. What can you offer?
5. A customer registers a URL that points at your internal network. What stops the call?
6. How does a receiver know that a request really came from you?
7. One event type has 1 million subscribed endpoints. What changes?
8. How would you prove that no accepted event was lost?
9. What changes if the volume grows ten times, or if you add a second region?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Meaning of 1 billion:** It counts events that enter the system. Deliveries are counted separately, after fan-out.
2. **Fan-out:** An event goes to 2 endpoints on average, which gives 2 billion deliveries per day.
3. **Attempts:** A delivery needs 1.2 HTTP attempts on average, which gives 2.4 billion attempts per day.
4. **Peak:** Peak traffic is about five times the average, and we round it to 60,000 events per second.
5. **Payload:** A payload averages 2 KB and is limited to 256 KB. Headers add about 0.5 KB.
6. **Latency:** For a healthy endpoint, the p99 from acceptance to the first attempt is under 5 seconds.
7. **Success:** Any 2xx response within 10 seconds is a success. Every other result is a failure.
8. **Retry window:** The system tries for 72 hours, and then the delivery becomes EXPIRED.
9. **Meaning of at least once:** Every accepted event is attempted until a 2xx arrives or the window ends. No system can force a dead server to accept a message, so an expired delivery stays visible and can be replayed.
10. **Order:** Order is not guaranteed. Each event carries an ID and a creation time.
11. **Retention:** Event payloads stay for 7 days. Delivery and attempt history stays for 30 days.
12. **Customers:** There are 1 million customers with 2 endpoints each. One customer may have at most 20 endpoints for one event type.
13. **Producers:** Internal services submit events. Customers only manage endpoints and read history.
14. **Setting changes:** A changed or deleted endpoint takes effect within 60 seconds.
15. **Region:** The first version runs in one region across three zones.
16. **Round length:** We plan for 60 minutes.
