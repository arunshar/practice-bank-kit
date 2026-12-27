# u070: One-to-one chat messenger, design answer

This answer uses the round plan from the report: 5 minutes for requirements, 5 for the data model, 5 for the API, 15 to 25 for the high-level design, and 15 to 20 for scaling.

**Main idea:** Confirm a message to the sender only after a durable write, and deliver it to the recipient asynchronously. The message store is the source of truth. The live push is a fast path, and the sync call repairs anything that the push missed.

**Clarify:**

| Question | Choice for this answer |
|---|---|
| Is it one-to-one only? | Yes. Group chat is an extension. |
| What do the checkmarks mean? | One means accepted, two mean delivered, and a color change means read. |
| Can a user have several devices? | Yes. Delivered means that any one device has the message. |
| How long is history kept? | It is kept until a user deletes it. |
| What does "never lost" cover? | It covers machine and zone failure. Region loss needs a separate decision. |
| Which order is required? | One order per conversation. No global order is needed. |

I would say the checkmark definition out loud before drawing, because each state needs a different trigger and a different write.

**Scale:**

```text
Sends
  4B / 86,400 s                       = 46,296 per second on average
  5x burst                            = about 231,000 per second

Connections
  200M x 10%                          = 20M open WebSockets
  20M / 100,000 per gateway           = 200 gateways
  survive one of three zones          = 200 x 3/2 = 300 gateways

Storage
  4B x 300 bytes                      = 1.2 TB per day
  x 365                               = 438 TB per year raw
  x 3 replicas                        = about 1.3 PB per year before compression

Status writes at peak
  delivered, one per message          = about 231,000 per second
  read, one per 4 messages (batched)  = about 58,000 per second
  total                               = about 289,000 per second

Kafka
  231,000 x 500 bytes                 = about 116 MB per second into message_created

Redis operations at peak
  look up recipient sessions          = 231,000 per second
  look up the sender's other devices  = 231,000 per second
  look up the sender for receipts     = 289,000 per second
  refresh sessions, 20M / 60 s        = 333,000 per second
  total                               = about 1.09M per second
  over 24 primary shards              = about 45,000 per second per shard
  memory, 20M x 200 bytes             = 4 GB before replicas
```

The 100,000 connections per gateway, the 500-byte event and the read batch of 4 are my planning guesses. A load test must confirm them. The Redis total leaves out one small item, which is about 58,000 lookups per second to clear unread badges on the reader's other devices.

These numbers teach two things. Status traffic is larger than message traffic, so it needs its own path. Session refresh is the largest single Redis cost, so it is the first thing to reduce.

**API:**

A WebSocket carries live traffic in both directions. HTTP serves the conversation list, history and sync, because those calls are plain requests with paging.

| Direction | Call | Purpose |
|---|---|---|
| Client to server | `send_message(conversation_id, client_message_id, body)` | Sends a message. The client creates the id once and reuses it on every retry. |
| Client to server | `delivery_ack(message_id)` | Says that this device has saved the message. |
| Client to server | `read_receipt(conversation_id, last_read_sequence)` | Says that the user has seen everything up to this sequence. |
| Server to client | `message_accepted(message_id, client_message_id, conversation_id, sequence_number, accepted_at)` | Turns on the first checkmark. |
| Server to client | `new_message(message_id, conversation_id, sender_id, sequence_number, body)` | Delivers a message. |
| Server to client | `message_status(message_id, status, last_read_sequence)` | Reports delivered or read. |
| HTTP | `POST /v1/conversations` | Creates or returns the conversation for a pair of users. |
| HTTP | `GET /v1/conversations?cursor&limit` | Lists conversations by latest activity. |
| HTTP | `GET /v1/conversations/{id}/messages?before_sequence&limit` | Pages back through history. |
| HTTP | `POST /v1/sync` | Returns everything after the client's cursors. |

I make two additions to the reported API. `message_accepted` echoes `client_message_id`, because the client must match the reply to its local bubble. `POST /v1/conversations` makes the creation step explicit.

The server takes the sender id and device id from the authenticated session. It never trusts an id in the frame.

**Data model:**

The message store is a wide-column store in the style of DynamoDB. It must offer a conditional transaction across a few items, and writes must reach a quorum across three zones. Cassandra or ScyllaDB can also work, but the idempotency and sequence logic then needs more care, because their conditional writes stay inside one partition.

| Record | Key | Fields |
|---|---|---|
| Conversation | `conversation_id` | participant_a, participant_b, last_sequence_number, updated_at |
| Message | `(conversation_id, bucket)`, then `sequence_number` | message_id, sender_id, client_message_id, body, accepted_at |
| SendDedupe | `(conversation_id, sender_id, client_message_id)` | message_id, sequence_number, body_hash, expiry |
| Outbox | `(outbox_shard, conversation_id, sequence_number)` | event payload, created_at |
| UserInbox | `user_id`, then `conversation_id` | last_sequence_number, last_activity_at |
| DeliveryCursor | `(conversation_id, device_id)` | user_id, delivered_sequence, updated_at |
| ReadCursor | `(conversation_id, user_id)` | last_read_sequence, updated_at |
| DeviceSession (Redis) | `user_id` | a map from device_id to gateway_id, connection_id, device_type and last heartbeat, with a TTL |
| User (relational) | `user_id` | display_name, created_at |

- **Bucket:** The bucket is `sequence_number / 10,000`. It stops one long conversation from growing into a huge partition, and the client can compute it from the sequence.
- **Conversation id:** I derive it from the sorted pair of user ids. Two people who start a chat at the same moment then reach the same record.
- **Delivery state:** The reported model has a MessageDelivery row for each message and device. Two devices per user would mean 8B rows per day. I store one cursor per device and conversation instead, because a device receives a conversation in order. Keep the per-message rows only if the product must show an exact delivery time.
- **Read state:** A single high-water mark replaces a row per message. Reading up to 42 marks everything before 42 as read.

**Architecture:**

```text
 sender device                                         recipient devices
      |  WebSocket                                          ^  WebSocket
      v                                                     |
 +------------+      +--------------+                 +------------+
 | L4 balancer|----->| Gateway A    |                 | Gateway B  |
 +------------+      +------+-------+                 +-----^------+
                            | send_message                  | push
                            v                               |
                     +--------------+                +------+-------+
                     | Chat service |                | Delivery     |
                     +------+-------+                | workers      |
          one transaction   |                        +--^---+---+---+
                            v                           |   |   |
   +--------------------------------+   +-----------+   |   |   +--> push notification
   | Message store (3-zone quorum)  |   |  Kafka    |---+   |       (no live session)
   | message, sequence, dedupe,     |-->| message_  |       v
   | outbox, inbox, cursors         |   | created   |   +---------+
   +---------^-----------^----------+   +-----------+   | Redis   |
             |           |         outbox publisher     | sessions|
             |           |                              +---------+
     +-------+----+  +---+-------------+
     | Sync and   |  | Receipt service |--> receipt events --> sender's gateway
     | history API|  +-----------------+
     +------------+
```

**Connect:** The client authenticates and opens a WebSocket. The gateway writes the session to Redis first. The client then calls sync. Deep dive 3 explains why this order matters.

**Send:**

1. The gateway checks the session, the rate limit and the frame size.
2. The chat service checks that the sender belongs to the conversation and is not blocked.
3. It reads SendDedupe. If the id exists with the same body, it returns the stored `message_accepted` and stops. If the body differs, it returns an error.
4. It reads `last_sequence_number = n`, and commits one transaction. The transaction sets the counter to `n + 1` if it is still `n`, inserts the message, inserts the dedupe record if it is absent, and inserts the outbox record.
5. After the commit, the sender gets `message_accepted`. This event is the first checkmark.
6. The outbox publisher sends `message_created` to Kafka with `conversation_id` as the key, and then deletes the outbox record.

If the transaction loses a race, the service reads again from step 3 and retries. Only two people write to a conversation, so conflicts are rare.

**Deliver:** A worker updates UserInbox for both users and then reads the recipient's sessions from Redis. It pushes the message to each owning gateway. It also pushes to the sender's other devices, so that they show the sent message.

**Acknowledge:** The device saves the message and sends `delivery_ack`. The gateway knows the device from the connection, so the frame needs no device id. The frame carries only `message_id`, and the store has no lookup by that id. The gateway therefore keeps the conversation and sequence of each push that has no ACK yet, and it adds them to the ACK. For messages that arrive through sync, the cursor in the client's next sync call has the same effect as an ACK. The receipt service advances the cursor, and the sender gets the second checkmark.

**Offline:** When Redis shows no session, the worker requests a push notification. The message is already in the store, so nothing else must be queued.

**Read:** The client sends the highest sequence that it has rendered. The receipt service raises the read cursor and notifies the sender. It also notifies the reader's other devices, so their unread badges clear.

**Deep dives:**

### 1. Why the sender's reply waits for the store and not for the recipient

The first checkmark is a promise that the message will survive a crash. The server can make that promise only after a durable write. The recipient may be offline for days, so the sender cannot wait for that person.

This split also protects availability. If Kafka or Redis is down, the system still accepts messages, and delivery catches up later.

A latency plan for online delivery looks like this:

```text
sender to gateway                     80 ms
gateway to chat service                5 ms
store transaction, 3-zone quorum      30 ms
outbox to Kafka                       50 ms
Kafka to worker, with inbox write     30 ms
Redis lookup                           2 ms
worker to recipient gateway            5 ms
gateway to recipient                  80 ms
                                     ------
total                                282 ms, with 218 ms spare under 500 ms
```

These are planning allowances per step and not measurements. P95 values do not add exactly, so I would trace the full path and alert on the end-to-end number.

### 2. The crash between the write and the publish

Suppose the service stores the message, sends the checkmark and crashes before it publishes the event. The recipient then gets no push, although the sender sees a checkmark. That is a correctness bug.

- **Transactional outbox:** The event record is part of the same transaction as the message, so both exist or neither exists. A publisher can crash and restart, because the record stays until the publish succeeds. This is my choice.
- **Change stream:** If the store has a reliable change stream, the message row can act as its own outbox. This removes one write per message, which matters at 231,000 sends per second.
- **Log first:** Kafka can be the durable entry point, and a consumer fills the store. Then the service must still assign a sequence before it replies, and a user may not see their own message in history for a moment.

The outbox gives at-least-once publishing. A duplicate event is harmless, because the inbox update takes the larger value and the client ignores a `(conversation_id, sequence_number)` that it already has.

### 3. Making sure that no message falls between push and sync

A client that connects while a message is in flight could miss it. The worker might see no session, and the sync might run too early. Two ordering rules close this gap:

- **Worker rule:** Update UserInbox first, and look up the sessions second.
- **Client rule:** Register the session first, and call sync second.

Consider a worker that finds no session. Its lookup ran before the registration, so its inbox write also ran before the sync. The sync therefore returns the message. If the lookup ran after the registration, the worker finds the session and pushes. Both paths can deliver the same message, and the client removes the duplicate.

This argument needs strongly consistent inbox reads and session lookups on the Redis primary. A Redis failover can still lose a new session record, so two more checks exist:

- **Gap check:** If a client holds 41 and receives 43, it fetches 42 before it moves its cursor. It also holds the ACK for 43 until it has 42, because the server's cursor marks every earlier message as delivered.
- **Tail check:** A lost last message leaves no gap to notice. The gateway resends a pushed message that has no ACK after about 5 seconds. The client also runs a light sync every few minutes and whenever the app returns to the foreground.

Sync starts from UserInbox, so it also finds new conversations that the client has no cursor for. It also reads the Conversation counter for each cursor that the client sends. A delayed worker or a Kafka outage therefore cannot hide a stored message in a known conversation. The server returns pages, and the client repeats the call until no more pages remain.

### 4. Ordering

Each conversation has its own counter, and the conditional transaction assigns the next value. Timestamps fail here because server clocks differ, and retries arrive late. A global counter would add a bottleneck and give users nothing.

- **Kafka:** The key is `conversation_id`, so one partition holds a conversation in order. The publisher also reads the outbox in sequence order.
- **Client:** It sorts by sequence number, so an out-of-order push cannot change the screen order.
- **Two quick sends:** The client sends the second message of a conversation only after the first is accepted, or it sends them in order on one connection and the service handles them one at a time.

### 5. Can Redis handle the routing load?

Yes, because Redis holds only small, short-lived routing records. It never holds message history.

- **Load:** The estimate is about 1.09M small operations per second. Over 24 primary shards that is about 45,000 per second each. I would test this figure on the chosen hardware before I commit to the shard count.
- **Memory:** 20M sessions at 200 bytes need about 4 GB, so memory is not the limit.
- **Hot keys:** The key is `user_id`, and a person receives few messages per second. Large business or bot accounts need their own limits.
- **Cheaper refresh:** Per-session refresh costs 333,000 writes per second. A better scheme gives each gateway one lease key and stores the lease id in every session record. A worker ignores sessions whose gateway lease has expired. About 300 lease refreshes then replace the per-session refresh.

If the interviewer still objects, I can change the design without touching durability. A consistent-hash ring can map each user to a gateway, so that no lookup is needed. The cost is that every ring change moves connections. Another choice is one Kafka topic partition per gateway for the fan-out between machines, with Redis kept for presence only.

### 6. Why WebSocket

| Option | Strength | Weakness here |
|---|---|---|
| Long polling | It works through almost any proxy. | Each message costs a new request, and acknowledgements need separate calls. |
| Server-sent events | The server push is simple. | It runs one way, so sends and ACKs need another channel. |
| WebSocket | One connection carries sends, pushes and ACKs. | Gateways hold state, and deployments must drain connections. |
| MQTT | It is small and has built-in delivery levels. | Its ACK covers one hop to the broker, so read state and history still need our own logic. |

WebSocket fits because every state change is a small frame in one direction or the other. The protocol alone does not guarantee delivery. A successful socket write means only that bytes left the server, so the design needs an ACK from the application after the device has saved the message. A closed socket is also a normal event, and sync covers it.

### 7. What each status means

| State | Trigger | Record | If the event is lost |
|---|---|---|---|
| Accepted | The transaction committed. | Message row | The client resends the same `client_message_id` and gets the same reply. |
| Delivered | The first recipient device saved the message. | DeliveryCursor | The next ACK or sync raises the cursor. |
| Read | The recipient rendered the message. | ReadCursor | The next receipt covers all earlier messages. |

- **Any device:** The delivered point is the maximum cursor over the recipient's devices.
- **All active devices:** The delivered point is the minimum cursor over active devices. The system then needs a rule for a laptop that has been closed for a month.
- **Movement:** Cursors only rise. The service ignores a lower value and rejects a value above the last sequence of the conversation.
- **Read implies delivered:** The client shows the highest state that it has seen, so a late delivered event cannot undo a read mark.
- **Two-state variant:** The server keeps all three states, and the client shows only one checkmark until the read event arrives.

Receipts can be delayed for a second and merged, because only the highest value matters. That lowers the write rate when a user reads many messages at once.

### 8. Regions

Each user has a home region, and each conversation has one region that owns its writes. A single owner keeps the sequence simple. A user in another region pays one extra trip between regions on each send.

Other regions receive an asynchronous copy for history reads and disaster recovery. This creates a conflict that I would raise myself. If the owner region is destroyed, the last few seconds of accepted messages may not have been copied. Copying to a second region before the reply would close the gap, but it would add a cross-region round trip to every send.

I would keep the asynchronous copy and state its recovery point clearly. Two measures reduce the harm:

- **Epoch:** Each failover raises an epoch number for the conversation, and clients order by `(epoch, sequence)`. The new owner then cannot reuse an old number for a different message without the client noticing. The old owner is fenced off by the lower epoch.
- **Resend:** Clients keep recent sent messages for a day. After a failover they resend any message that the new owner does not have, with the same `client_message_id`.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Sender reply | After the durable write | After the recipient ACK | The recipient may be offline for days. |
| Event publishing | Transactional outbox | Separate write and publish | A crash cannot split the two. |
| Push path | Through Kafka | Direct push from the chat service after commit | Kafka absorbs bursts and allows replay. The direct push is faster, so I would add it if the latency target became tighter. |
| Fan-out | Push one copy to each session | Clients poll | The latency target rules out slow polling, and fast polling wastes requests. |
| Delivery state | One cursor per device | One row per message and device | The cursor needs far fewer rows, and it gives up exact delivery times. |
| Session store | Redis | Consistent hashing | Redis allows any gateway to hold any user. |
| History store | Wide-column store | Sharded relational store | The main read is one key with a range of sequences. A sharded relational store also works if the team already runs one well. |
| Region copy | Asynchronous | Synchronous | Send latency stays low, and region loss has a stated recovery point. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A gateway dies | Up to 100,000 clients disconnect. | Clients reconnect with random backoff, sessions expire, and sync fills the gap. |
| Many gateways restart | A reconnect storm hits login, Redis and sync. | Drain slowly, spread the reconnects, limit new connections per second, and let sync shed load first. |
| Redis is down | Routing is lost, so live pushes stop. | Sends still succeed. Gateways write their sessions again, and connected clients sync more often until then. |
| Kafka consumers lag | Pushes arrive late. | Sends still succeed. Add consumers up to the partition count, and watch the oldest event. |
| Kafka is down | The outbox grows, and live pushes stop. | Clients sync more often. Size the outbox for hours of traffic, and publish the backlog in order afterwards. |
| A store shard loses its leader | Sends to that shard fail for a few seconds. | The client keeps the message as pending and retries with the same id. |
| A buggy client floods receipts | Write load rises. | Merge receipts at the gateway, and limit each device. |

Track these service levels:

- **Accept latency and success rate:** They cover the path from the send frame to `message_accepted`.
- **End-to-end delivery latency:** It is the time from `accepted_at` to the ACK of an online recipient, plus the send leg. The target is P95 under 500 ms.
- **Sync catch-up time:** It is the time from reconnect to an empty sync page.
- **Lag:** Watch the age of the oldest outbox record, Kafka lag, receipt lag and retry rates.
- **Connections:** Watch open sockets per gateway, reconnects per second and expired sessions.
- **Correctness audit:** A sampled job checks that sequences have no holes, that each accepted message is readable, and that no `client_message_id` maps to two messages.

A 99.99% target allows about 4.3 minutes of downtime in a 30-day month. I would measure it on sends and history reads. I would track delivery delay as a separate objective, because a slow push is not data loss.

**Safety and limits:** Limit sends per user and device, connection churn and receipt frames. Check blocks on every send. Encrypt traffic and stored data, and keep message bodies out of logs and push payloads.

**Follow-ups:**

- **Can Redis take the load?** It serves about 1.09M small operations per second across many shards, and it holds no history. Gateway leases remove about a third of that load. If you dislike Redis, a hash ring can replace the lookup.
- **What do the checkmarks mean?** One means a committed write. Two mean that a recipient device saved the message. The read mark means that the recipient rendered it. In the two-state variant, the client hides the middle state.
- **Why this protocol?** The traffic is small and flows both ways, so one WebSocket fits. Delivery is guaranteed by application ACKs, resends and sync, because the socket cannot promise it.
- **Any device or all devices?** I choose any device. The all-device rule needs a policy for devices that stay offline.
- **What if the server crashes before it publishes?** The outbox record was in the same transaction, so another publisher sends it.
- **What if the reply to the sender is lost?** The client resends the same id, and the dedupe record returns the original result. Dedupe records live for 30 days, and clients stop automatic retries after 7 days.
- **How would you add group chat?** Keep one sequence per group, and store the message once. Push to online members of small groups. For very large groups, update no per-member inbox and let members pull on open.
- **How would you add media?** The client uploads the file to object storage with a signed URL, and the message carries only a reference. The socket never carries the file.
- **How would you add typing indicators?** Send them from gateway to gateway with no storage and no retry. A lost indicator does no harm.
- **How would you add end-to-end encryption?** The server then stores ciphertext, and the sender encrypts separately for each device. Server-side search and content checks stop working, and multi-device history needs a key transfer.

**What a strong answer shows at each level:**

- **Mid-level (SDE II):** The candidate draws a gateway, a store and an offline path. Messages have ids, history has paging, and the sender's reply follows the write.
- **Senior:** The candidate defines the checkmarks before designing. Sequences, idempotent sends and the outbox appear without a prompt. The candidate defends WebSocket and Redis with numbers and offers a replacement for each.
- **Staff:** The candidate finds the connect race and the lost last message, and closes both with an ordering rule. The answer also exposes the conflict between asynchronous region copies and "never lost", sets a recovery point, and plans for reconnect storms and gradual rollout.

**Common mistakes:** Weak answers use Redis as the only message store, leave the checkmarks undefined, or reply before the durable write. Others skip the client message id or try to order all messages globally.
