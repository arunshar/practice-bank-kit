# h053: Design a notification system for events and batches

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round 60 minutes, stage not shown | reported month not shown | mentions 2 | frequency low

**Source:** a reported Airbnb interview (month not shown). Only a short listing summary was available, so the scale and the detailed rules below are assumptions. The base of the answer is reused from the Meta bank (m096) and changed for this prompt.

## Problem

Airbnb must tell guests and hosts about things that matter to them. Design the system that sends these messages. It has to support two different kinds of work:

1. **Event pipeline:** Something happens to one person, and the system sends that person a notification. A confirmed booking and a door lock code for check-in are two cases.
2. **Batch pipeline:** A team picks a large group of users, such as a cohort of hosts, and sends all of them a promotion.

Both pipelines can deliver by email, SMS, push and X (formerly Twitter).

Explain how a message travels from its trigger to the user in each pipeline. Say which parts the two pipelines share and which parts you keep apart. Cover the APIs, the data model, scaling, failures and duplicate sends.

## Examples

The source names three uses, and it gives no sample data beyond them.

| Trigger | Pipeline | Audience |
|---|---|---|
| A booking is confirmed | Event | One user |
| A check-in lock code is sent | Event | One user |
| A promotion is sent | Batch | A cohort of hosts |

The cases below were made for this bank, and they fix the expected behavior.

| Case | Expected result |
|---|---|
| The event for booking `b1` is published twice | The guest gets one confirmation on each chosen channel. |
| Booking `b2` is canceled one hour before its lock code is due | No lock code is sent. |
| The host changes the lock code after the first message | The guest gets the new code, and a delayed job never sends the old one. |
| A promotion to 5 million hosts starts one second before a lock code is due | The lock code still leaves within its normal target. |
| A host opts out while the promotion is running | Every send that starts after the opt-out is saved skips that host. |

## Constraints

- The system needs an event-triggered pipeline for single notifications and a batch pipeline for bulk sends.
- The channels are email, SMS, push and X.
- The round is listed at 60 minutes.
- The source gives no traffic, latency, consent or retention numbers.

## Variants

The source reports no variants.

Related entries in other banks ask for a general platform with an in-app inbox (Meta m096) and for burst traffic with tenant limits (Amazon a137). This prompt differs because it names two pipelines and adds X as a channel.

## Follow-ups

The source reports no follow-ups. The questions below were written for this bank as practice.

1. Why not send both kinds of message through one queue?
2. A worker crashes after the SMS provider accepts a lock code but before the worker saves the result. What happens next?
3. A booking is canceled while its lock code job waits in a queue. What does the guest receive?
4. A marketer starts a campaign with a broken link. How do you stop it?
5. A host opts out in the middle of a campaign. What do they receive?
6. The push provider is down for 30 minutes. What happens to each kind of message?
7. How do you deliver through X, and which messages must never go there?
8. How do you send a campaign at 10 a.m. in each host's local time?
9. How would you prove that no booking confirmation was lost?

## Assumptions

- **Event volume:** There are 2 million bookings per day with 10 notifications each. Chat alerts, login codes and account alerts add 80 million more. The total is 100 million event notifications per day.
- **Channels per event:** One event notification uses 1.5 channels on average.
- **Peak:** Event traffic peaks at 10 times its average.
- **Campaign size:** A typical host cohort has 5 million users. The design must allow 50 million recipients, so that guest campaigns can use it later.
- **Campaign volume:** All campaigns together make 100 million deliveries per day.
- **Latency:** The p99 time from accepting an event to provider handoff is 5 seconds for critical messages and 60 seconds for normal ones. A campaign finishes inside a window that its owner sets.
- **Classes:** Lock codes and login codes are critical. Booking confirmations and reminders are normal. Promotions are bulk.
- **Lock code timing:** The code is released 3 hours before check-in, in the local time of the listing.
- **Lock code privacy:** Push and email link to the signed-in booking page and do not show the code. SMS may carry the code, because a traveler can arrive without mobile data.
- **Meaning of X delivery:** X has two uses here. One is a direct message to a user who linked an account and opted in. The other is one public post from a company account. Neither carries booking details or codes.
- **Delivery guarantee:** Processing is at least once inside the system, with deduplication. The system does not promise exactly-once delivery through outside providers.
- **Consent:** Promotions need an opt-in for each channel. An opt-out applies to every send that starts after it is saved.
- **Quiet hours:** Promotions wait for allowed hours in the user's time zone. Critical messages do not wait.
- **Retention:** Notification and delivery records last 90 days.
- **Scope:** Choosing the best promotion for each user, the campaign editor screen, the lock hardware and an in-app inbox are out of scope.
