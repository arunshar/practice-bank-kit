# d032: Notification and alert system

**Metadata:** kind system-design | topic ML system design | roles SWE, EM | level untagged | round onsite system design, 75 min | reported Aug 2026 | mentions 4 | difficulty medium | frequency medium

**Source:** a reported DoorDash interview (Aug 2026)

## Problem

Many internal services need to tell people that something happened. Design the shared platform that accepts an alert from any of those services and delivers it to every subscriber.

The platform must do the following:

1. It accepts alerts from upstream services.
2. It stores what each user wants. One choice covers a user, an alert type and a channel. The channels are email, SMS, push and in-app.
3. It works out who matches an alert and sends it on the channels that each person chose.
4. It lets a user mute by alert type and by channel.
5. It caps each user at `N` notifications a minute, however many alerts the upstream services produce.

## Examples

| Alert | Who should get it | Shape of the fan-out |
|---|---|---|
| An order is ready | The people attached to that order | A few users |
| A dasher has arrived | The customer on that delivery | One user |
| A promotion | A marketing audience | A large group with no urgency |
| A system incident | Everyone affected | Millions of users from one alert |

A publisher may describe its audience with a condition, such as `role=dasher AND region=SF`.

## Constraints

- **Fan-out:** One incident alert can reach millions of subscribers.
- **Push latency:** Push should arrive within seconds.
- **Email and SMS latency:** These channels may take 1 to 2 minutes.
- **In-app latency:** This channel may be eventually consistent.
- **Provider limits:** Email and SMS providers enforce hard rate limits. The pressure must travel back through the system, and messages must not be dropped because of it.
- **Delivery guarantee:** Delivery is at least once. Duplicates are identified by `(user_id, alert_id, channel)`.
- **Discussion time:** The deep dive usually covers subscription rules, duplicates, retries, failure isolation, backpressure and scaling.

## Variants

1. **User notifications:** This is the broad version above, with four channels that end at a person.
2. **Service-to-service alerts:** The end-user channels disappear, and the platform informs downstream services. The interviewer wants the exact retry mechanism, so naming a retry queue is not enough. Failure handling and horizontal scaling are the other two topics. This version may come after about 25 minutes on the architecture of one of your own projects.

## Follow-ups

1. A worker calls the provider and crashes before it commits the dedupe row. How do you keep the user from getting the message twice?
2. One alert has 10M targets. How does the design scale?
3. An upstream service misbehaves and publishes a malformed alert. What happens?
4. How can a user see the alerts that they missed?
5. The interviewer picks one channel. What does reliability look like for that channel?
6. Should clients poll for in-app alerts, or should the server push them over a websocket or SSE?

## Assumptions

The report leaves these points open. Each choice below is ours, and you should confirm it with the interviewer.

1. **Value of `N`:** `N` is 6 a minute across all channels. It is a config value.
2. **What counts toward `N`:** Each push, SMS, email and live in-app banner counts as one. A silent row in the in-app feed does not count, because it does not interrupt anyone.
3. **Limit against no loss:** "No loss" applies to provider limits and failures. The per-user cap is a product rule, so an alert over the cap may be delayed, merged or suppressed. The class of the alert decides which, and the system records the outcome.
4. **Matching rule:** A person receives an alert when the target query includes them and they have an enabled subscription for that type and channel. A mute overrides both.
5. **Mute scope:** A user can mute a type, a channel, or one type on one channel. An unmute restores the earlier choices.
6. **Audience time:** The audience is evaluated while the fan-out runs. Mutes are checked again just before the send.
7. **Order:** Order across alerts is not guaranteed. A newer order status may replace an older one.
8. **Expiry:** Every alert has an expiry time, because a late "dasher has arrived" message is harmful. The expiry for each type must be longer than the longest provider delay that we plan for.
9. **Large broadcast speed:** Push meets the "seconds" target for normal alerts. A 10M broadcast starts within seconds and finishes within 5 minutes.
10. **Traffic:** The report gives no traffic numbers. The scale section of the answer uses invented round figures.
11. **Scope:** Message templates, translation and marketing audience tools exist elsewhere.
