# u070: One-to-one chat messenger

**Metadata:** kind system-design | topic stacks, queues and monotonic structures | roles SWE | level not stated, with one senior onsite version | round onsite system design | reported Jun 2026 (last asked 21 Jun 2026) | mentions 2 (May to Oct 2026) | difficulty untagged | reported frequency low

**Source:** a reported Uber interview (Jun 2026). A trend table also lists the topic with 2 mentions and the keywords system design, chat and messaging.

## Problem

Design a chat product in which two people exchange text messages, in the style of WhatsApp or Facebook Messenger.

The system must do these things:

- **Send:** A user can send a text message to one other user.
- **Receive live:** A recipient who is online gets the message almost at once over a connection that stays open.
- **Keep history:** Users can load the latest messages of a conversation and page back to old ones.
- **Handle offline users:** A message for an offline recipient is kept and reaches that person after the next connection.
- **Show status:** The sender can see how far each message has progressed. The possible states are accepted by the server, delivered to a recipient device, and read by the recipient.

The starting scope is one-to-one text. Group chat, media, reactions, typing indicators and end-to-end encryption stay out of scope unless the interviewer adds them.

The prompt leaves several points open on purpose. Ask about them before you draw anything.

## Examples

**Load figures given with the question:**

| Quantity | Value |
|---|---|
| Daily active users | 200M |
| Messages per user per day | 20 |
| Messages per day | 4B |
| Average send rate | about 46,000 per second |
| Peak send rate at a 5x burst | about 230,000 per second |
| Users online at peak | 10% of daily users, or 20M connections |
| Stored size per message with metadata | about 300 bytes |
| Raw storage | 1.2 TB per day, about 438 TB per year before replication and compression |
| Status updates at peak | 200,000 or more per second, as a separate write stream |

**Client to server frames:**

```json
{"action": "send_message", "conversation_id": "conv_123", "client_message_id": "local_456", "body": "hello"}
{"action": "delivery_ack", "message_id": "msg_789"}
{"action": "read_receipt", "conversation_id": "conv_123", "last_read_sequence": 42}
```

**Server to client frames:**

```json
{"event": "message_accepted", "message_id": "msg_789", "conversation_id": "conv_123", "sequence_number": 42, "accepted_at": "2025-10-12T18:10:00Z"}
{"event": "new_message", "message_id": "msg_789", "conversation_id": "conv_123", "sender_id": "user_1", "sequence_number": 42, "body": "hello"}
{"event": "message_status", "message_id": "msg_789", "status": "delivered"}
{"event": "message_status", "message_id": "msg_789", "status": "read", "last_read_sequence": 42}
```

**HTTP calls:**

```text
GET  /v1/conversations?cursor=...&limit=20
GET  /v1/conversations/{conversation_id}/messages?before_sequence=42&limit=50
POST /v1/sync   {"cursors": [{"conversation_id": "conv_123", "last_seen_sequence": 120}]}
```

## Constraints

- **Scale:** 200M daily active users send 4B messages per day.
- **Latency:** P95 delivery to an online recipient stays under 500 ms.
- **Availability:** The target is 99.99%.
- **Ordering:** Messages keep one order inside each conversation.
- **Durability:** A message that the server has confirmed to the sender is never lost.
- **Consistency:** It is strong inside a conversation, and eventual across replicas and regions.

## Variants

- **Two-state checkmarks:** One checkmark means that the server accepted the message. Two checkmarks mean that the recipient read it.
- **Three-state status:** Accepted, delivered and read are separate states. Two checkmarks mean delivered, and read has its own marker.
- **Senior onsite version:** The interviewer spends extra time on communication. The candidate must justify the realtime stack, the routing layer, and the fit between the protocol and the delivery guarantee.

## Follow-ups

1. Can Redis really handle the routing throughput at this scale?
2. What exactly does each checkmark mean, and which event triggers it?
3. Why does this realtime protocol fit the delivery semantics that you promised?
4. Does "delivered" mean that one device has the message, or that every active device has it?
5. What happens if a server crashes after it stores the message and before it publishes the event?
6. What happens when a gateway, the Redis cluster or a Kafka consumer group fails?
7. How do you keep order without a global sequence, and why are timestamps not enough?
8. How does the design work across several regions?
9. What do you monitor, and which limits stop abuse or a buggy client?
10. How would you add group chat, media, typing indicators or end-to-end encryption?

The source page raises the subjects of items 1 to 9 and names the extensions in item 10. The wording and numbering here are ours.

## Assumptions

- **Scope:** Chats are one-to-one and text only. Item 10 of the follow-ups covers the extensions.
- **Checkmarks:** I use the three-state model. One checkmark means accepted, two mean delivered, and a color change means read. The two-state variant hides the delivered state in the client.
- **Delivered:** One recipient device with the message is enough. This is the any-device rule.
- **Read:** Read state belongs to the user, so reading on a phone also clears the badge on a laptop.
- **Devices:** A user may have several devices online at once, such as a phone and a web client.
- **Retention:** The server keeps history until a user deletes it.
- **Message size:** A body holds at most 4 KB, and the average record is 300 bytes.
- **Durability boundary:** Confirmed means that a quorum across three zones in one region has stored the message. The loss of a whole region is a separate case, and the answer discusses it.
- **Level:** The source tags the question as SWE without a level. I answer at the senior bar because one report describes a senior onsite.
