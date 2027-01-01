# h053: Design a notification system for events and batches

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round onsite system design, 60 minutes | reported Dec 2025 (last asked) and Nov 2025 | mentions 2 | frequency low | difficulty medium

**Source:** a reported Airbnb interview (Dec 2025). The source gives the functional and non-functional requirements, the rate limit example, the status rules and the lock code walkthrough. The detailed volumes and the rules in the Assumptions section are ours. The base of the answer is reused from the Meta bank (m096) and changed for this prompt.

## Problem

Airbnb must tell guests and hosts about things that matter to them. Design the system that sends these messages. It has to support two different kinds of work:

1. **Event pipeline:** It listens to events from other services and notifies the affected user. A booking was placed, or a check-in date is reached.
2. **Batch pipeline:** It sends one message to a large cohort, on a schedule or on demand. A promotion to potential hosts is the example.

The system also needs these features:

- It delivers by email, SMS, mobile push and a third-party social network, which is X (formerly Twitter).
- Each user chooses the channels they accept. Quiet hours apply to everyone.
- Messages come from templates, and each user reads them in their own language.

Explain how a message travels from its trigger to the user in each pipeline. Draw both pipelines in one diagram. Say which parts they share, and name what only the batch pipeline has to do. Cover the APIs, the data model, scaling, failures and duplicate sends.

## Examples

The source names three uses, and it gives no sample data beyond them.

| Trigger | Pipeline | Audience |
|---|---|---|
| A booking is placed | Event | One user |
| A check-in is near, so the lock code is sent | Event | One user |
| A promotion is sent | Batch | A cohort of hosts |

The source asks you to walk through the lock code case from start to end. It starts one hour before check-in and ends with the status report from the SMS provider.

The cases below were made for this bank, and they fix the expected behavior.

| Case | Expected result |
|---|---|
| The event for booking `b1` is published twice | The guest gets one confirmation on each chosen channel. |
| Booking `b2` is canceled one minute before its lock code is due | No lock code is sent. |
| The host changes the lock code after the first message | The guest gets the new code, and a delayed job never sends the old one. |
| A batch of 10 million rows starts one second before a lock code is due | The lock code still leaves within its normal target. |
| A host opts out while the promotion is running | Every send that starts after the opt-out is saved skips that host. |

## Constraints

These come from the source:

- The system sends tens of millions of messages each day, and the event traffic comes in bursts.
- Delivery is at least once with idempotency. One booking must never give a guest two copies of its confirmation.
- Retry and backoff can be set for each channel.
- A batch of 10 million rows must not hold up a booking confirmation.
- A provider limits each account. The example is 100 SMS per second for one account.
- Each notification has a status (queued, sent, delivered or bounced), and an audit log keeps seven days.

The source gives no latency targets, consent rules or cohort sizes beyond that batch.

## Variants

The source reports no variants.

Related entries in other banks ask for a general platform with an in-app inbox (Meta m096) and for burst traffic with tenant limits (Amazon a137). This prompt differs because it names two pipelines and adds X as a channel. The source suggests that you prepare it together with the group chat design (h049).

## Follow-ups

The source names one deep dive, which is number 1. It also expects you to name what only the batch path does, which is number 2. The other questions were written for this bank as practice.

1. How do you make sends idempotent? Compare at-least-once with exactly-once delivery.
2. What does the batch path do that the event path does not? How would you test two versions of a promotion?
3. Why not send both kinds of message through one queue?
4. A worker crashes after the SMS provider accepts a lock code but before the worker saves the result. What happens next? What changes when the message is a booking confirmation?
5. A booking is canceled while its lock code job waits in a queue. What does the guest receive?
6. A marketer starts a campaign with a broken link. How do you stop it?
7. A host opts out in the middle of a campaign. What do they receive?
8. The push provider is down for 30 minutes. What happens to each kind of message?
9. How do you deliver through X, and which messages must never go there?
10. How do you send a campaign at 10 a.m. in each host's local time?
11. How would you prove that no booking confirmation was lost?

## Assumptions

- **Total volume:** There are 50 million notifications per day. Events make 30 million of them, and batches make 20 million.
- **Event volume:** There are 2 million bookings per day with 10 notifications each. Chat alerts, login codes and account alerts add 10 million more.
- **Channels per event:** One event notification uses 1.5 channels on average. A batch uses one channel for each user.
- **Peak:** Event traffic peaks at 10 times its average.
- **Batch size:** The largest batch has 10 million rows, which is the size that the source names.
- **Latency:** The p99 time from accepting an event to provider handoff is 5 seconds for critical messages and 60 seconds for normal ones. A campaign finishes inside a window that its owner sets.
- **Classes:** Lock codes and login codes are critical. Booking confirmations and reminders are normal. Promotions are bulk.
- **Lock code timing:** The job runs one hour before check-in, in the local time of the listing.
- **Lock code privacy:** Push and email link to the signed-in booking page and do not show the code. SMS may carry the code, because a traveler can arrive without mobile data.
- **Meaning of X delivery:** X has two uses here. One is a direct message to a user who linked an account and opted in. The other is one public post from a company account. Neither carries booking details or codes.
- **Delivery guarantee:** Processing is at least once inside the system, with deduplication. The system does not promise exactly-once delivery through outside providers.
- **Consent:** Promotions need an opt-in for each channel. An opt-out applies to every send that starts after it is saved.
- **Quiet hours:** One rule covers all users, from 9 p.m. to 8 a.m. in the user's time zone. Promotions and reminders wait. Critical messages do not wait, and neither does a confirmation, because the guest has just acted.
- **Retention:** The status audit log lasts seven days. Notification and delivery rows last until seven days after their final state.
- **Scope:** Choosing the best promotion for each user, the campaign editor screen, the lock hardware and an in-app inbox are out of scope.
