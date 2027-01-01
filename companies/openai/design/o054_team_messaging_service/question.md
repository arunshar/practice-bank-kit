# o054: Team messaging service (Slack-like)

**Metadata:** kind system-design | topic ML system design | roles SWE, EM | level untagged | round phone screen and onsite system design, 60 minutes | reported month last asked May 2026, with linked reports from Jan and Feb 2026 | difficulty untagged | mentions 3 | frequency low

**Tags shown:** messaging

**Source:** a reported OpenAI interview (May 2026). The source gives the requirements, the scale in words, the probes and the topics to prepare. Everything that was added for practice is marked.

## Problem

Design a workplace chat product in the style of Slack. People in a company use it to talk one to one and in shared channels.

The report names six areas that the design must cover:

1. **Conversations:** Users send direct messages (DMs), and they post in channels.
2. **Several devices:** One user can be signed in on more than one device, and messages must reach all of them.
3. **Notifications:** The product alerts users about messages that need their attention, whether they are online or not.
4. **Files and deletion:** Users share files in a conversation, and they can delete messages.
5. **Workspaces:** Many companies share the service, and the workspace of one company is strictly isolated from all others.
6. **Scale:** The design must handle very large channels, and it must say how the data is sharded.

Present the API, the data model and the main services. Trace one message from the sender to every recipient device, and then go deep on the hard parts.

**Advice in the report:** Start with direct messages and then move to channels. Raise several devices, scaling and failures yourself, because waiting for the question counts against you. Use exact numbers when you explain fan-out. Expect a deep dive on the database schema.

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
| Deleted message | Ana deletes a message while Ben's phone is offline. | The phone removes the message when it reconnects, and search no longer finds it. |
| Shared file | Ana posts a PDF in a private channel. | Members can open it, and a link that leaks outside the channel does not work. |
| Two companies | A user of company A calls the API with a channel ID of company B. | The service answers "not found", and it reveals nothing about the channel. |

## Constraints

- **Time:** The listing shows a 60-minute round.
- **Reported scale:** The service has millions of users online at the same time and thousands of workspaces. Some channels have more than 10,000 members. A message arrives in less than 1 second.
- **Practice targets:** The Assumptions section sets the exact numbers that the answer uses. State your own numbers aloud and confirm them.

## Variants

The source reports no variants.

## Follow-ups

The first seven come from the probes and the preparation notes in the report. The others were written for this bank.

1. Why do you keep user data apart from message data?
2. Can you use one pull model for every conversation?
3. When do you switch from fan-out per user to fan-out per channel?
4. Do you use Redis Pub/Sub or Kafka between the servers? Do you publish to every gateway or only to some of them?
5. Draw the schema. Which tables map users to channels, what is the shard key, and which indexes do you need?
6. Two messages arrive in one channel at the same moment. What order do users see, and what changes if the order must be strict?
7. A gateway restarts or a database primary fails. How does a client reconnect and find the messages that it missed?
8. What happens when the sender retries, or when a server dies just after it saves the message?
9. How does a device catch up after it was offline for a minute, and after a month?
10. What changes when a channel has 100,000 members, and what changes at 1,000,000?
11. How do you split a shard that has become too hot or too full?
12. How do you avoid a phone alert for a message that the user already read on a laptop?
13. What happens when someone alerts everybody in a huge channel?
14. How do unread counts work without a counter write for each member?
15. What happens when a whole region fails?
16. A user deletes a message with a file. Where do copies remain, and how do you remove them?
17. How would you add search or threads later?
18. For an EM: how would you split this work between teams and release it in stages?

## Assumptions

1. **Scope:** The answer covers text messages, files, edits, deletes, reactions, unread state and notifications. Search and calls are not in the reported requirements, so they are named as extensions only.
2. **Users:** The service has 20 million daily active users in 8,000 workspaces, and each user sends 40 messages per day.
3. **Peak:** Peak traffic is 5 times the average.
4. **Connections:** At peak, 12 million users are online with 1.5 connected devices each.
5. **Membership:** A user belongs to 200 conversations on average. A normal channel can have up to 100,000 members.
6. **Group DMs:** A group DM has at most 9 people. It uses the same model as a private channel.
7. **Order:** Each conversation has one total order. No order is promised across different conversations.
8. **Delivery promise:** An acknowledged message is durable. Devices may receive an event more than once, and they show it once.
9. **Latency:** The p99 time from send to display is 500 ms for online users in the same region. The report asks for less than 1 second.
10. **Offline length:** A device can be offline for any time. It then loads recent history first and older history on demand.
11. **History:** Messages are kept until a workspace retention rule deletes them.
12. **Encryption:** Data is encrypted in transit and at rest. End-to-end encryption is out of scope, because workplace search and compliance export need server access.
13. **Region:** Each workspace has one home region for writes.
14. **Files:** One message in 20 carries a file, and a file has 1 MB on average and at most 1 GB.
15. **Workspace boundary:** A channel belongs to one workspace. Channels that two companies share are out of scope.
