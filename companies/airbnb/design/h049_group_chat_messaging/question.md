# h049: Design a group chat and messaging system

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, MLE | **Level:** not tagged | **Round:** onsite system design, and the design slot of the phone screen, 60 minutes | **Reported:** Jun 2026 (last asked 22 Jun 2026), also May 2026 | **Mentions:** 7 related discussions, with 2 counted in the trend window, down from 5 | **Difficulty:** medium | **Frequency:** medium

**Source:** a reported Airbnb interview (Jun 2026).

## Problem

Design a messaging product in which people talk one to one and in groups. Messages should appear at once for people who are connected, and they should wait safely for people who are not.

**Functional requirements:**

- A user can send and receive text in a direct chat or in a group.
- Online recipients get each message in real time.
- Offline recipients get every message they missed when they come back.
- The service keeps messages for a limited period.
- Senders can see read receipts, and users can see who is online or when someone was last seen.
- Image and video attachments are optional, and their bytes belong in blob storage.

**Non-functional requirements:**

- The service has hundreds of millions of active users.
- Peak traffic is tens of thousands of messages per second.
- An online recipient sees a message in under one second, measured from send to display.
- Sending and reading both stay highly available.
- Read receipts and presence may lag, because eventual consistency is acceptable for them.

**Probably out of scope:** Confirm that voice and video calls, payments, business accounts and end-to-end encryption are excluded. Some interviewers still ask about encryption as a probe.

**Where the round goes:** The deep dive tends to move to the busiest groups, the fan-out choice and the message storage schema. The last 10 minutes often stay on the schema and its indexes.

## Examples

The source shows no worked examples. It gives these planning figures, which are not verified:

| Item | Figure |
|---|---|
| Connected users in the connection exercise | 200 million |
| Connections per chat server | 1 to 2 million, with 1.5 million used in the exercise |
| Servers that result | about 130 |
| Group size for a switch from user channels to chat channels | about 25 members |
| Break-even between fan-out on write and on read | about 25 to 50 members |
| Socket heartbeat | every 10 to 30 seconds |
| Fallback poll for missed messages | every 30 to 60 seconds |

## Constraints

- A group has at most about 100 members.
- Messages are kept for about 30 days, and the candidate should confirm this number.
- Active users number in the hundreds of millions.
- Peak load is tens of thousands of messages per second.
- Delivery to an online recipient takes less than one second.

## Variants

- **Phone screen slot:** The same prompt appears in the design part of the phone screen.
- **Onsite slot:** The same prompt appears in the 60 minute onsite design round. A G9 software engineer who passed (posted Jun 2026) had it there and ran out of time before database indexing.
- **Changed requirements:** Interviewers set their own requirements, and these often differ from the well-known version. Follow the stated framing, think aloud, and steer toward the data model. A memorized design does worse.
- **Sibling prompts:** The source groups this prompt with the booking, key-value store and notification designs. It says that one of that family is usually picked.

## Follow-ups

1. How do you handle the N hottest groups?
2. When do you fan out on write, and when do you fan out on read?
3. Do you publish to a channel per user or to a channel per chat, and where is the break-even?
4. How is the message schema laid out, and which index serves each query? Practice until you can draw it in under five minutes.
5. How do you order messages and detect a missing one without trusting client clocks?
6. What exactly happens when a recipient is offline?
7. How many connection servers do you need, and when do you go past 200 servers or add another layer?
8. How would end-to-end encryption work? Only some interviewers ask this.

## Assumptions

1. **Connections:** I plan for 200 million sockets open at once. This is a deliberate worst case.
2. **Traffic:** I use 20,000 messages per second on average and 50,000 at peak. The prompt says only "tens of thousands".
3. **Traffic mix:** I assume that 80% of messages go to direct chats and 20% go to groups with 10 members on average.
4. **Message size:** I use 500 bytes per stored message, including metadata.
5. **Group cap:** I enforce 100 members. I also show what changes if the interviewer raises the cap to 100,000.
6. **Retention:** I delete messages 30 days after they are sent, even when a recipient never came back.
7. **Order:** I promise one order inside each chat. I promise no order between chats.
8. **Delivery:** The network path is at least once, and the client removes duplicates. The user sees each message once.
9. **"Hottest groups":** I read this as a scaling question. I also answer the other reading, in which the product must list the N hottest groups.
10. **Devices:** One user can have several devices, and each device tracks its own delivery position.
11. **Encryption:** The base design uses TLS and encryption at rest. End-to-end encryption is a follow-up.
12. **Role:** The MLE tag does not change the prompt, so I treat it as general system design with no model.
