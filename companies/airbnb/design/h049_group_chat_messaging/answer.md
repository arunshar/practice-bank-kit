# h049 answer: Design a group chat and messaging system

**The idea in three sentences:** A message is safe once it has a sequence number inside its chat and a durable row. Real-time delivery is a fast hint on top of that row, so a lost hint never loses a message. Clients find gaps from the sequence numbers and pull what they missed.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and 10 on the schema. Spend 10 on the architecture and 15 on deep dives. Keep the last 10 for the schema again, because the reports say the interviewer often returns to it.

**Clarify:**

- "Is 100 the hard limit for a group?" I assume yes. This limit bounds the fan-out of one message to 99 people.
- "Does retention mean 30 days from sending?" I assume yes, even for undelivered messages.
- "Must every member see the same order?" I assume yes inside one chat.
- "Can one person use several devices?" I assume yes.
- "Are receipts needed per member in a group?" I assume that a count is enough in the chat view, and names load on demand.
- "Are calls, payments, business accounts and end-to-end encryption out?" I assume yes, and I offer encryption as a follow-up.
- "Which matters more in a failure, accepting a send or never losing one?" I never acknowledge a message before it is durable.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Messages per day | 20,000/s x 86,400 s | 1.73 billion |
| Storage per day | 1.73 billion x 500 B | 864 GB |
| Storage for 30 days | 864 GB x 30 | 25.9 TB, or 77.8 TB with 3 copies |
| Recipients per message | 0.8 x 1 + 0.2 x 9 | 2.6 |
| Deliveries at peak | 50,000/s x 2.6 | 130,000 per second |
| Upper bound on deliveries | 50,000/s x 99 | 4.95 million per second |
| Chat pointer updates at peak | 50,000/s x (2.6 + 1 sender) | 180,000 per second before merging |
| Gateways, tight | 200 million / 1.5 million | 134 |
| Gateways, my plan | 200 million / 500,000 | 400, or 500 with 25% spare |
| Heartbeats | 200 million / 30 s | 6.7 million per second |

- **Connections dominate:** Message inserts are modest, and the per-user pointer updates are the larger write load. The socket count decides the size of the gateway fleet.
- **Smaller gateways are safer:** Losing a server with 1.5 million sockets causes 1.5 million reconnects. If clients spread them over 60 seconds, that is 25,000 per second. With 500,000 sockets it is about 8,300 per second. I would load test before I trust either density.
- **Heartbeats stay local:** Each of 500 gateways handles about 13,300 heartbeats per second in memory. Writing them to a database would cost far more than the messages do.
- **When to add servers or a layer:** At 1 million sockets each, the fleet is already 200 servers. Going past 200 is therefore a choice for safer restarts. Add gateways when sockets, memory or reconnect time reach their limit. Add a routing layer when the gateways spend their effort on finding each other. I separate the two from the start, because gateways hold state and the message service scales on a different number.

**API:**

Clients send over a WebSocket on TLS. History and chat management use HTTPS.

```text
Client to server
  SEND  {client_msg_id, chat_id, body, media_id?}
  ACK   {chat_id, delivered_seq}          this device holds everything up to here
  READ  {chat_id, read_seq}               the user has read up to here
  PING  {}

Server to client
  SENT     {client_msg_id, chat_id, seq, created_at}   the message is durable
  MESSAGE  {chat_id, seq, sender_id, body, media_id?, created_at}
  RECEIPT  {chat_id, read_seq, reader_count}
  PRESENCE {user_id, state, last_seen}

HTTPS
  POST /chats                              {type, member_ids}
  POST /chats/{id}/members                 add a member
  DELETE /chats/{id}/members/{user_id}     remove a member
  GET  /chats?limit=50&cursor=...          my chats, newest activity first
  GET  /chats/{id}/messages?after_seq=&before_seq=&limit=100
  POST /sync                               {device_id, cursors: {chat_id: seq}}
  POST /media                              returns media_id and a signed upload URL
```

- `client_msg_id` is a random id that the client makes once. A retry reuses it, so a retry never creates a second message.
- The server takes `sender_id` from the session. It never trusts one in the payload.
- `SENT` means "stored". It does not mean "delivered".

**Data model:**

I would first draw the five tables that this prompt expects, and then say what I change.

| Table | Key | Purpose |
|---|---|---|
| `Chat` | `chat_id` | one row per conversation |
| `ChatParticipant` | (`chat_id`, `user_id`), index on `user_id` | who is in a chat, and which chats a user has |
| `Messages` | partition `chat_id`, sort `message_id` | the durable log with a 30 day TTL |
| `Inbox` | `user_id`, `message_id` | one row per undelivered message, deleted on ACK |
| `LastSeen` | `user_id` | written on disconnect |

My version keeps those roles and changes three of them.

```text
Chat
  PK chat_id
  type, created_at, last_seq, last_message_at, member_count, mode (push | pull)

ChatParticipant
  PK chat_id, SK user_id
  role, joined_seq, left_seq?, read_seq

Messages
  PK (chat_id, bucket)     bucket = floor(seq / 100,000)
  SK seq
  sender_id, client_msg_id, body, media_id?, created_at, ttl = created_at + 30 days

SendKey                    makes a retry safe
  PK (chat_id, sender_id, client_msg_id)
  seq, ttl = 24 hours

UserChat                   replaces the index on user_id and the per-message Inbox
  PK user_id, SK chat_id
  latest_seq, read_seq (copy), last_message_at, mode, muted

DeviceCursor
  PK (user_id, device_id), SK chat_id
  delivered_seq

LastSeen
  PK user_id
  ts
```

- **Message id:** The sort key is a sequence number inside the chat. A snowflake id also sorts by time, but it cannot show a gap. The global id is (`chat_id`, `seq`).
- **Buckets:** A chat with 20 messages per second makes 51.8 million rows in 30 days, or about 26 GB. That is too large for one partition. One bucket of 100,000 rows is about 50 MB, and the reader computes the bucket from `seq`.
- **Coalesced inbox:** A per-message inbox writes and deletes one row for every recipient of every message. In a log-structured store those deletes leave tombstones on the exact range that a returning user reads. `UserChat` keeps one row per chat, so 500 missed messages in a chat still use one row. Each message still updates that row once per recipient, but a worker can merge several updates to one chat into one write.
- **Several devices:** One shared inbox row cannot be deleted when only the phone has ACKed. A cursor per device solves this. Clients batch their ACKs, so one cursor write can cover many messages.
- **Store:** I would use a partitioned store with conditional writes and transactions, such as DynamoDB. Every query has a known key, and no query needs a join.

Each query should map to exactly one key:

| Query | Key used |
|---|---|
| Newest 100 messages in a chat | `Messages`, newest bucket, `seq` descending, then the previous bucket |
| Messages after a gap | `Messages`, range on `seq` |
| My chats by recent activity | `UserChat` for `user_id`, sorted in memory because a user has tens or hundreds of chats |
| May this user post or read? | `ChatParticipant` point read, cached |
| Who are the recipients? | `ChatParticipant` for `chat_id`, at most 100 rows, cached |
| Unread count | `latest_seq - read_seq` in `UserChat`, or the cached `Chat.last_seq` for a pull chat |

- I avoid an index sorted by `last_message_at`. Each message would delete and insert an index entry for every member.
- `ChatParticipant.read_seq` serves receipts by chat. The copy in `UserChat` serves unread counts by user, and it may lag.
- The unread count includes the user's own messages, so sending also moves that user's `read_seq` forward.

**Architecture:**

```text
  clients
     |  WebSocket over TLS                       HTTPS
     v                                             v
 [L4 load balancer]                          [API service] -> [Blob store + CDN]
     v                                             |
 [Gateways: sockets, heartbeats]                   |
     |  SEND, ACK, READ       ^                    |
     v                        | MESSAGE            |
 [Message service] ---> [Pub/sub or direct RPC]    |
     |  one owner per chat    ^                    |
     v                        |                    v
 [Chat, Messages, SendKey] <--+------------ [Sync service]
     |                        |                    |
     v  change stream         |                    v
 [Fan-out workers] -----------+----------> [UserChat, DeviceCursor]
     |
     v
 [Push notification service]      [Redis: sessions, member lists, chat heads]
```

**Send path:**

1. The gateway forwards `SEND` to the message service that owns the chat. Consistent hashing on `chat_id` picks the owner.
2. The owner checks membership from its cache and picks `seq = last_seq + 1`.
3. One transaction inserts the message, inserts `SendKey` if it is absent, and moves `Chat.last_seq` only if it still has the old value.
4. The owner returns `SENT`. The message is now durable on a quorum, which is at least two of the three zones.
5. The owner looks up the recipients' gateways and publishes at once. This is the fast path.
6. A worker reads the change stream, raises `UserChat.latest_seq` for each member and asks for a push notification when a member has no session. This is the durable path.
7. The device stores the message and sends `ACK`. The service moves `delivered_seq` forward.

**Latency budget:** I allow 50 ms for the first network hop, 20 ms for the write, 20 ms for lookup and publish, and 50 ms for the last hop. This totals 140 ms inside one region. A far region can add about 150 ms, so the one second target still holds. These are estimates to check with a load test.

**Deep dives:**

**1. Offline delivery:** The simple version is easy to state. Write the message, write an inbox row for each offline recipient, publish, and delete the row on ACK.

That version has a race. A phone in a tunnel looks online until its heartbeat expires, so the service writes no inbox row and the publish goes nowhere. My version updates `UserChat` for every recipient, whether or not they look online. On reconnect, the device calls `/sync`. The service returns each chat where `latest_seq` is above `delivered_seq`, and the device pulls that range.

If the owner crashes after step 3, the change stream still holds the message, so step 6 still happens. If a client retries because `SENT` was lost, the `SendKey` check fails and the owner returns the original `seq`.

**2. Order and gaps:** One owner numbers all messages in a chat. During a failover, two servers may both think that they are the owner. The condition on `last_seq` lets only one of them commit each number, and the other reloads and tries again.

The owner commits before it hands out the next number, or it commits several messages in one batch. The committed sequence therefore has no holes. The client applies `seq = n + 1` at once. If it sees `n + 3`, it holds that message and fetches the missing two. `created_at` comes from an NTP-synced server clock and is only for display.

A gap is invisible when the lost message is the last one. A client in the foreground therefore polls its cursors every 60 seconds. If 10% of 200 million clients are in the foreground, this costs about 333,000 cheap reads per second. I serve them from the cached chat heads. A background client relies on push notifications and on sync when it opens.

**3. Finding the right gateway:** Redis maps (`user_id`, `device_id`) to a gateway. At about 100 bytes each, 200 million entries need about 20 GB before replicas. Each gateway renews one lease for itself. Its sessions become invalid together when that lease expires, so heartbeats never reach Redis.

The alternative is consistent hashing on `userId`, which needs no session table. It has two costs. An L4 balancer cannot see the user id inside TLS, so the client must first ask for its server. Every change in the fleet also moves some live sockets. I prefer the session table, and I would accept hashing if the interviewer prefers it.

**4. User channels or chat channels:** In one sentence, a user channel keeps membership simple and a chat channel avoids repeated publishes. For the bus I would use Redis pub/sub, because it is fast and may drop a message, and the durable log covers that loss. Kafka keeps messages, but one topic per user or per chat would create far too many partitions.

The costs are easy to compare. A user channel costs one publish per recipient, but membership changes need no new subscription. A chat channel costs one publish per message, but each gateway must subscribe to the chats of its users.

The saving needs care. Suppose that 99 recipients are spread at random over 500 gateways. They land on about 90 different gateways, so a chat channel removes only about 9% of the network deliveries. It mainly saves session lookups and publish calls. The switch at about 25 members is therefore a tuning value to measure. I would start with user channels everywhere and use a chat channel only for large or hot chats.

**5. Fan-out on write or on read:** The message body is always stored once. The choice is only about the `UserChat` update.

- **Push mode:** Each message updates one row per member. Sync is one partition read.
- **Pull mode:** No member rows change. Sync reads the cached `Chat.last_seq` for each pull chat.

For a chat with `m` members, push costs about `m` pointer updates per message, one for each member including the sender. Pull costs about one read per member per sync. Group size appears on both sides and cancels. The deciding ratio is messages per day against syncs per member per day. Size still matters, because it sets the burst that one message causes.

I start with push up to 25 members and pull above it. This is within the reported range, and I would then tune it with measured write and read costs. At a cap of 100, push everywhere would also work, so the hybrid is an optimization.

To move a chat to pull, the worker first writes `mode = pull` on every member's row. It stops the updates only after that. A sync during the change then never misses the chat.

**6. The N hottest groups:** I first ask what "hot" costs. A useful measure is messages per second times members.

With the 100-member cap, a chat at 20 messages per second makes 1,980 deliveries per second. One owner and one partition can handle that. The actions are modest:

1. Cache the member list and chat head in Redis and in the owner.
2. Give the chat its own channel, so the owner publishes once.
3. Move the chat to pull mode and give it a dedicated owner.
4. Send receipts and typing events as counts, or drop them first under load.

The answer changes if the cap becomes 100,000. At 50 messages per second, that chat makes 5 million socket writes per second. With one channel, the bus carries 50 messages to 500 gateways, or 25,000 bus deliveries per second. Each gateway then writes to about 200 local members, or 10,000 socket writes per second. The gateway can also send one frame every 200 ms. This cuts 50 frames per second to 5 for each member.

Spreading a hot chat over many servers is safe for delivery and reads. A sticky map from `chat_id` to a server list does this. I keep one owner for numbering, because two writers would break the order.

**Finding the hottest N:** Each chat has one owner, so that owner holds an exact count for a sliding 60 second window. Every owner sends its local top N every 10 seconds, and one merger keeps the best N. The merged list is exact for those snapshots because no chat is split between owners. A chat becomes hot after 30 seconds above the limit. It returns to normal after 5 minutes below half of it, so it does not flip back and forth. The same list answers the product version of the question.

**7. Receipts and presence:** A receipt is a cursor. "Read up to 120" covers every earlier message, and the store keeps the larger value when updates arrive out of order. In a full group, one message can cause 99 reads, and telling everyone about each would send 9,801 events. I batch for 2 seconds and send a count.

The gateway knows who is online. A client subscribes only to people on its screen, and the service waits about 10 seconds before it announces a change. `LastSeen` is written on disconnect. A crashed gateway sends no disconnects, so a sweeper uses the time when its lease expired.

**8. Media:** The client uploads to blob storage with a signed URL and then sends the `media_id`. Message servers never carry the bytes. A scan and a thumbnail job run before others can download the file. The object also expires after 30 days.

**Trade-offs:**

| Choice | Alternative | Why I choose it |
|---|---|---|
| Sequence per chat | Snowflake id | It shows gaps and gives unread counts. The cost is one writer per chat. |
| One pointer row per user and chat | Inbox row per message | It keeps far fewer rows and causes no delete storm. It updates a row for online recipients too, so it saves writes only when updates are merged. The client must then read the message range. |
| Session table | Consistent hashing on user | The fleet can change without moving users. The cost is a lookup and a Redis cluster. |
| Best-effort pub/sub plus sync | Durable queue per user | The log is already durable. A second durable queue would repeat the data. |
| Direct publish after commit | Publish only from the change stream | It is faster. The stream still repairs a lost publish. |
| TTL delete at 30 days | Keep until delivered | Storage stays bounded. A user away for longer loses messages, so the app must say so. |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| A gateway dies | Clients reconnect with random delay and sync. No message is lost. |
| The pub/sub layer fails | Live delivery slows to the poll interval. The next message or poll exposes the gap. |
| A chat owner dies | A new owner takes the hash range and reads `last_seq`. The condition blocks the old owner. |
| Redis loses sessions | Gateways register their sockets again. Until then, clients use sync. |
| Fan-out workers fall behind | Online users still get the direct publish. Returning users may see a stale chat list. |
| A zone fails | Quorum writes continue in the other two zones. |
| A region fails | Each chat has a home region. With asynchronous copies, a failover can lose the last moments of acknowledged messages. Synchronous copies avoid this and make each send slower. I would ask the interviewer which one they want. |
| Reconnect storm | The balancer limits new connections, and clients use exponential backoff with jitter. |

- **Service targets:** Alert when p99 from commit to device ACK passes 1 second for online users. Alert when the send error rate passes 0.1%.
- **Correctness:** Track gap fetches per million messages, duplicate sends caught, and messages that no online device ACKed within 60 seconds.
- **Capacity:** Track sockets per gateway, connection rate, change stream lag, the largest partitions and the current hottest chats.
- **Probe:** Test accounts in each region send a message every few seconds and check arrival, order and count.

**Follow-ups:**

1. **End-to-end encryption:** Each device publishes a public key and keeps its private key. Direct chats set up a shared secret and change keys as they go. In a group, each sender gives every member device a sender key over those direct sessions, and then encrypts each message once. A removed member forces new sender keys. The server still sees who talks to whom and when. It loses text search, content scanning and link previews, so abuse handling must rely on user reports and metadata. For a marketplace that fights scams, I would raise that cost before I agree.
2. **A new member joins:** `joined_seq` marks the first message that they may read. The history API enforces it. `left_seq` does the same after they leave.
3. **Edit and delete:** Append an event with its own `seq` that points to the old message. Offline devices then learn about it through normal sync.
4. **Search:** Feed the change stream into an index partitioned by user or chat, and check membership at query time.
5. **Spam and abuse:** Limit sends per user and per chat at the gateway, and limit new chats with strangers more tightly.
6. **Longer retention:** Move old buckets to object storage. The bucket number makes the address easy to compute.
7. **Schema challenge, "why not one SQL database?":** The keys would be the same, and sharded SQL by `chat_id` works. I choose a key-value store because the service needs no joins and must grow by adding partitions.
8. **Typing indicators:** Send them only through pub/sub. They expire after a few seconds and are never stored.

**What a strong answer shows at each level:**

The source does not tag a level. Reports about the process say that G7 and above get one design round, and that G9 and above get two with a more open second one. The bands below are my own reading.

- **Mid level:** The candidate draws the five tables, gives the send and offline flows, and explains why WebSockets fit. The numbers support the design.
- **Senior:** The candidate leads with the data model and maps each query to a key. They explain retries, gaps and the online or offline race without being asked. They defend a fan-out choice with a cost.
- **Staff:** The candidate questions the usual thresholds and shows what really drives them. They separate the durable path from the fast path, plan the mode change for a live chat, and state what a region failover can lose. They also follow the interviewer when the requirements change.
- **Weak signals:** The candidate recites a known design, trusts client clocks, stores heartbeats in the database, or claims exactly-once delivery without naming the duplicate check.
