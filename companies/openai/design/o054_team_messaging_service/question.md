# o054: Team messaging service (Slack-like)

**Metadata:** kind system-design | topic ML system design | roles SWE, EM | level untagged | round untagged, 60 minutes | reported month not shown | difficulty untagged | mentions 3 | frequency low

**Tags shown:** messaging

**Source:** a reported OpenAI interview (month not shown). Only a one-line summary was visible, so this entry marks everything that was added for practice.

## Problem

Design a workplace chat product in the style of Slack. People in a company use it to talk one to one and in shared channels.

The report names four areas that the design must cover:

1. **Conversations:** Users send direct messages (DMs), and they post in channels.
2. **Several devices:** One user can be signed in on more than one device, and messages must reach all of them.
3. **Notifications:** The product alerts users about messages that need their attention.
4. **Scale:** The design must handle very large channels, and it must say how the data is sharded.

Present the API, the data model and the main components. Trace one message from the sender to every recipient device, and then go deep on the hard parts.

## Examples

The source gives no examples. The cases below were made for this bank, and they only fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| DM to two devices | Ana sends "hi" to Ben, who has a laptop and a phone online. | Both devices show one copy, and Ana's other devices show it too. |
| Lost reply | Ana's app times out and sends the same message again with key `c-91`. | The conversation holds one message, and both calls return the same ID. |
| Short disconnect | Ben's phone has events up to 40 and reconnects when the channel is at 47. | The phone fetches events 41 to 47 and shows them in order. |
| Read on one device | Ben reads up to message 47 on the laptop. | The unread mark clears on the phone, and a waiting push is canceled. |
| Large channel | A user posts in a channel with 100,000 members. | Online members see it quickly, and the write does not create 100,000 rows. |
| Removed member | Ben is removed from a private channel. | He receives no later messages and cannot read the history. |

## Constraints

- **Time:** The listing shows a 60-minute round.
- **Reported scale:** The source gives no numbers. It only says that large channels and sharding matter.
- **Practice targets:** The Assumptions section sets the numbers that the answer uses. State your own numbers aloud and confirm them.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-up questions. The practice questions below were written for this bank from the four reported areas.

1. How do you keep the order of messages the same on every device?
2. What happens when the sender retries, or when a server dies just after it saves the message?
3. How does a device catch up after it was offline for a minute, and after a month?
4. What changes when a channel has 100,000 members, and what changes at 1,000,000?
5. Which shard key do you choose, and what does the other choice cost?
6. How do you split a shard that has become too hot or too full?
7. How do you avoid a phone alert for a message that the user already read on a laptop?
8. What happens when someone alerts everybody in a huge channel?
9. How do unread counts work without a counter write for each member?
10. What happens when a connection server, or a whole region, fails?
11. How would you add search, threads or files later?
12. For an EM: how would you split this work between teams and release it in stages?

## Assumptions

1. **Scope:** The answer covers text messages, edits, deletes, reactions, unread state and notifications. Search, files and calls are not mentioned in the source, so they are named as extensions only.
2. **Users:** The service has 20 million daily active users, and each sends 40 messages per day.
3. **Peak:** Peak traffic is 5 times the average.
4. **Connections:** At peak, 12 million users are online with 1.5 connected devices each.
5. **Membership:** A user belongs to 200 conversations on average. A normal channel can have up to 100,000 members.
6. **Group DMs:** A group DM has at most 9 people. It uses the same model as a private channel.
7. **Order:** Each conversation has one total order. No order is promised across different conversations.
8. **Delivery promise:** An acknowledged message is durable. Devices may receive an event more than once, and they show it once.
9. **Latency:** The p99 time from send to display is 500 ms for online users in the same region.
10. **Offline length:** A device can be offline for any time. It then loads recent history first and older history on demand.
11. **History:** Messages are kept until a workspace retention rule deletes them.
12. **Encryption:** Data is encrypted in transit and at rest. End-to-end encryption is out of scope, because workplace search and compliance export need server access.
13. **Region:** Each workspace has one home region for writes.
