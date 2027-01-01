# o062: Webhook delivery system

**Metadata:** kind: system-design | topic: ML system design | roles: SWE, Infra Eng | level: untagged | round: onsite system design | difficulty: untagged | reported: Nov 2025 | mentions: 1 (the source shows no linked discussions, so this is a floor) | frequency: low | tags: messaging, retry, caching, scaling, schema design, idempotency, HTTP, backend, distributed systems, queueing, webhook

**Source:** a reported OpenAI interview (Nov 2025). The source gives the requirements, the core rule, the areas and their priority. The examples, the numbers under Assumptions and the practice variant are ours.

## Problem

Design a system that delivers webhooks. A user registers a callback URL for a specific event, such as `user.created`. When that event happens, the system sends an HTTP POST to the URL.

- **Scale:** The system handles 1 billion events per day, which is about 11,500 events per second on average.
- **Reliability:** Delivery is at least once. A failed delivery is tried again.
- **Features:** The system needs security, monitoring and error handling. One failing receiver must not disturb the others.
- **Core rule:** For one user, one `event_id` maps to exactly one callback URL. Here `event_id` is the name of the event, such as `user.created`. It does not identify a single occurrence.

**What the interviewer wants:** The source describes this round as system design with the detail of a coding round. Write down the exact REST endpoints with their JSON. Write the full list of columns and indexes. Name the features of the message queue that you use. A general statement, for example that an API or a table exists, does not count.

| Priority in the source | Area |
|---|---|
| Certain | REST API, database schema, retry logic |
| Very likely | Caching, choice of the message queue |
| Likely | Idempotency, monitoring |
| Possible | Security of outgoing calls, signed requests |

The source says that failures and retries get the most follow-up questions.

## Examples

The source gives no examples. We wrote these cases to fix the expected behavior.

| Case | What happens | Expected result |
|---|---|---|
| 1 | User U1 registers `user.created` with URL A, and then registers `user.created` again with URL B. | The second request fails, because U1 already has a URL for this event. U1 has to update the webhook. |
| 2 | U1 and U2 both register `user.created`. | Both registrations succeed. The rule applies to each user. |
| 3 | The receiver returns 503 twice and then 200. | The delivery ends as a success after three attempts. |
| 4 | The receiver does the work, but its 200 response is lost. | The receiver gets the same delivery again with the same ID, and it can skip the copy. |
| 5 | The receiver is down for a day. | Each delivery fails for good after a fixed number of attempts. The user can see the failed deliveries and can send them again. |

## Constraints

- **Volume:** The system handles 1 billion events per day.
- **Guarantee:** Delivery is at least once, so a receiver may see a duplicate.
- **Uniqueness:** The database must enforce the core rule, also when two requests arrive at the same moment.
- **Not stated:** The source gives no payload size, latency target, peak factor, ordering rule or retention period. Agree on them with the interviewer.

## Variants

**The bank's own practice version:** This version breaks the core rule on purpose. A user can register many endpoints, and each endpoint lists the event types that it wants. So one event can reach several endpoints of the same user. The system keeps trying for 72 hours. Explain what changes in the schema, the fan-out, the storage of waiting deliveries and the sizes.

```text
Endpoint E1: a.example/hook   events: [batch.completed]
Endpoint E2: b.example/hook   events: [batch.completed, batch.failed]
Both endpoints belong to user T1. One batch.completed event of T1 goes to E1 and to E2.
```

## Follow-ups

The first four come from the source. The others are for practice.

1. The receiver's server is down. What happens to its deliveries, step by step?
2. How do you implement growing waits between attempts without polling the database?
3. At which exact moment does a message move to the dead-letter queue?
4. How do you keep one bad receiver from causing a storm of retries?
5. A worker crashes after the receiver returns 200 and before the result is saved. What happens?
6. One callback URL takes 9 seconds to answer every call. Who else notices?
7. A receiver returns after one hour of downtime. How do you avoid knocking it over again?
8. A user wants events in order. What can you offer?
9. A user registers a URL that points at your internal network. What stops the call?
10. How does a receiver know that a request really came from you?
11. One platform-wide event has 1 million subscribed users. What changes?
12. How would you prove that no accepted event was lost?
13. What changes if the volume grows ten times, or if you add a second region?

## Assumptions

The source leaves every point below open. Each choice is ours, and `answer.md` uses it.

1. **Owner of an event:** Each occurrence belongs to one user, so it causes at most one delivery. Ask about this first, because a platform-wide event would go to every user who registered it.
2. **Attempts:** A delivery needs 1.2 HTTP attempts on average.
3. **Peak:** Peak traffic is about five times the average, and we round it to 60,000 events per second.
4. **Payload:** A payload averages 2 KB and is limited to 256 KB. Headers add about 0.5 KB.
5. **Latency:** For a healthy receiver, the p99 from acceptance to the first attempt is under 5 seconds.
6. **Success:** Any 2xx response within 10 seconds is a success.
7. **Order:** Order is not guaranteed. Each delivery carries an ID and the time of the event.
8. **Retention:** Event payloads stay for 7 days. Delivery history stays for 30 days.
9. **Users:** There are 1 million users with 2 registered events each.
10. **Producers:** Internal services submit events. Users only manage webhooks and read the history.
11. **Region:** The first version runs in one region across three zones.
12. **Round length:** We plan for 60 minutes.
