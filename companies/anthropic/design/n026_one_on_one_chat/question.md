# n026: Design a one-on-one chat system

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE, and the frontend onsite also uses it | level not stated | round phone screen and onsite system design, 55 minutes | reported Oct 2026 (last asked 23 Oct 2026) | mentions 14 related discussions on the listing card, with 9 counted in the trend guide for May to Oct 2026 (the two counts overlap) | difficulty medium | reported frequency high

**Source:** a reported Anthropic interview (Oct 2026). The answer is adapted from the Uber bank (u070), with new numbers, a new delivery path and new deep dives.

## Problem

Design a chat service for conversations between exactly two people.

- **In scope:** One person sends a text message to one other person. The recipient sees it quickly when online, and after the next connection when offline.
- **Out of scope:** Group chats and channels are excluded.
- **Devices:** Each user has one device, which is a web client.
- **Guarantee:** Each message must reach the recipient exactly once, and the order must be reasonable. Part of the task is to say what these two phrases can mean in practice.

The interviewer expects depth in five areas:

1. How a message travels from the sender to the recipient.
2. How the system knows who is online.
3. Where messages wait when the recipient is offline.
4. How conversation history is stored and read.
5. Whether Kafka or Redis should carry messages between servers, and why.

Type the schema and the trade-offs into the shared document as you go, because the interviewer grades what is written there.

## Examples

**Scale figures given with the question:**

| Quantity | Value | How it follows |
|---|---|---|
| Daily active users | 100M | given |
| Messages per user per day | 10 | given |
| Messages per day | 1B | 100M x 10 |
| Average send rate | about 11,500 per second | 1B / 86,400 s |
| Peak send rate | about 35,000 per second | about 3 times the average |
| Open WebSocket connections | 10M | 10% of daily users online at once |
| Average message payload | 200 bytes | given |
| Storage per day | 200 GB | 1B x 200 bytes |
| Storage per year | about 73 TB | 365 x 200 GB |
| Gateway floor | 10 hosts | 10M sockets at about 1M per host |
| Hot data | about 6 TB | 30 days x 200 GB |

## Constraints

- **Scale:** The service handles 1B messages per day, about 35,000 sends per second at peak, and 10M open connections.
- **Latency:** Delivery from sender to online recipient takes less than 500 ms.
- **Availability:** The target is 99.9% or higher.
- **Ordering:** One order per conversation is enough. A global order is not required.
- **Delivery:** The user sees each message once.

## Variants

- **Phone screen:** The same topics must fit in a shorter slot. The usual ones are the message bus, the partition key and database growth.
- **Screen share:** Some backend loops replace the shared document with full screen sharing and a drawing tool that you choose. A rough diagram is enough.
- **Frontend onsite:** The frontend loop also uses this design. The reports give no separate prompt for it.
- **Weaker alternative:** The interviewer may propose a worse design on purpose. You should trace what goes wrong and defend your choice.
- **Security version:** One commenter asked whether a security design round uses this question. Nobody answered, so treat it as unconfirmed.
- **Which roles get it:** A commenter reported that both SWE and MLE candidates received this question, and that the inference design question is separate. The advice was to prepare it as general distributed systems design and to read the recruiter's description closely. Nobody said which hints in that description point to this question.

## Follow-ups

1. **Connection layer:** Why WebSocket and not long polling? How does the server track the live connection of each user?
2. **Presence:** How does the server learn that a user came online or went away? What do heartbeats and a Redis table do here?
3. **Offline delivery:** Where does a message wait, and how is it delivered on reconnect? Is that at-least-once or exactly-once?
4. **Session storage:** How do you store the history of a conversation, page through it, and decide how long to keep it?
5. **Kafka or Redis:** Which one carries messages between servers, and why? Why not the other one?
6. **Kafka internals:** What is the commit log? How do the consumers of a group share partitions? What happens when a partition loses its leader? Related topics are replication factor, in-sync replicas, offsets and log compaction.
7. **Sharding:** Do you shard by conversation or by user? How does a message cross shards?
8. **Database capacity:** Every message is a write, and every reconnect asks for unread messages. Does the database hold up at 100M daily users?
9. **Finding the chats:** Unread state compares the latest sequence of each chat with the last one the user saw. How do you list all the chats of a user?
10. **Message lifecycle:** Trace one message to an online user and one to an offline user. How does the gateway choose an app server? When is the sender told that the message succeeded? How is the recipient's server found? What happens if a message is lost or reordered between app servers?
11. **Idempotency:** Does your duplicate check survive a restart, and a retry that lands on another host?
12. **Read replicas:** You add replicas. What does replication lag break?
13. **Traffic spike:** Which part fails first, and why does a cache help the message store?
14. **Cross-region:** How does the design serve two users on different continents?
15. **Second device:** Now each user has two devices. What changes?

The source page raises these subjects. The wording and the numbering are ours.

## Assumptions

- **Exactly once:** Transport is at-least-once. Unique keys remove duplicates, so each message is stored once and shown once.
- **Success:** The sender sees "sent" after the message is committed on two machines in different zones. It does not wait for the recipient.
- **Order:** Each conversation has a server-assigned sequence number without gaps.
- **One device:** A user has one live connection. A new connection replaces the old one, and browser tabs share one socket.
- **Content:** Messages are text of at most 4 KB. Media, search, typing indicators and end-to-end encryption are out of scope.
- **Receipts:** The server stores the last read position for unread counts. Delivered and read marks for the sender are an extension.
- **Retention:** The hot store keeps 30 days, which matches the given 6 TB. Older messages move to object storage and are deleted after one year. The source gives no retention period, so this is my choice.
- **Stored size:** The given storage counts only the 200-byte payload. I plan with 500 bytes per stored message to cover ids, timestamps and indexes.
- **Connections per gateway:** About 1M per host is the given figure. I plan with 250,000 so that one failure disconnects fewer users.
- **Regions:** The base design runs in one region with three zones. Follow-up 14 extends it.
- **Level:** The source gives no level, so the answer aims at the senior bar and marks what staff adds.

## Preparation notes (read after your attempt)

**Gap detection:** A client that holds message 10 of a chat and then receives message 12 knows that 11 is missing. It fetches 11 from the message store.

**Schema to be ready to write:**

```text
users(id, last_seen)
conversations(id, user_a, user_b, last_message_id)
messages(id, conversation_id, sender_id, body, server_ts)
user_chats(user_id, chat_id, last_read_seq)
inbox(user_id, client_id, message_id, ttl)
```
