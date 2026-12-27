# n026: Design a one-on-one chat system, design answer

**Main idea:** Commit the message to a sharded store first, and tell the sender "sent" after that commit. Then push it to the recipient through Redis as a fast path that is allowed to fail. Sequence numbers, retries and a sync on reconnect repair every lost push, so the store is the only part that must never lose data.

**Plan for 55 minutes:** Spend 5 minutes on scope, 5 on numbers, 10 on the schema and API, 10 on the online and offline paths, and 20 on two or three deep dives. Keep 5 minutes for a summary. In a phone screen, keep the numbers, the partition key, the message bus and the offline path.

**Build order when the interviewer is silent:** Start with one gateway that keeps its connections in an in-memory map. Add more gateways and a way to find the right one. Add Redis Pub/Sub between them, then durable waiting for offline users. End with the conditions for a switch to Kafka.

**Clarify:**

| Question | Choice for this answer |
|---|---|
| What does "exactly once" mean? | Transport is at-least-once. The message is stored once and shown once, because both ends remove duplicates by key. |
| Which order is "reasonable"? | Each conversation has one server-assigned order, by sequence number. Server timestamps are an accepted but weaker choice. There is no global order. |
| When is a message "sent"? | It is sent when two machines in different zones have stored it. |
| What does "one device" mean with several browser tabs? | The tabs share one socket, and a new connection replaces the old one. |
| How long is history kept? | It stays 30 days in the hot store and one year in total. |
| Are delivered and read marks needed? | Only the read position is stored, for unread counts. |

I would say the "exactly once" definition aloud early. No network protocol can promise a single delivery when an acknowledgement can be lost, but a unique key gives the user the same result.

**Scale:**

```text
Messages
  100M x 10                              = 1B per day
  1B / 86,400 s                          = 11,574 per second on average
  x 3                                    = about 35,000 per second at peak

Connections
  100M x 10%                             = 10M open sockets
  10M / 1M per host (given)              = 10 gateways as the floor
  10M / 250,000 per host (my plan)       = 40 gateways
  survive the loss of one of three zones = 40 x 3/2 = 60 gateways

Storage
  1B x 200 bytes of payload              = 200 GB per day, 73 TB per year
  30 days of payload                     = 6 TB
  1B x 500 bytes with ids and indexes    = 500 GB per day
  30 days hot                            = 15 TB, or 45 TB with 3 copies
  15 TB / 64 shards                      = about 234 GB per shard

Database work at peak
  message transactions                   = 35,000 per second
    over 64 shards                       = about 550 per second per shard
  user_chats updates, 2 per message      = 70,000 per second
    over 64 shards                       = about 1,100 per second per shard
  reconnects, 5 per user per day x 3     = about 17,000 list reads per second

Redis at peak
  route refresh, 10M / 30 s              = about 333,000 per second
  route lookup and publish, 35,000 each  = 70,000 per second
  presence rereads, 10M / 30 s           = up to 333,000 per second, if every
                                           client has a chat open
  total                                  = about 403,000 to 737,000 per second
  route data, 10M x 200 bytes            = 2 GB

Message bus
  35,000 x 500 bytes                     = 17.5 MB per second
```

The 500-byte record, 250,000 sockets per gateway, five reconnects per day and 64 shards are my planning guesses. A load test must confirm them.

These numbers lead to three decisions:

- **Write-heavy table:** This is `messages`. Its size and write rate force sharding, so its partition key matters most.
- **Write load:** More app servers do not reduce it. Read replicas do not reduce it either, because every replica repeats every write. Only more primaries spread the writes.
- **Bus size:** The bus traffic is small. At 17.5 MB per second, Kafka and Redis can both carry the bytes. The choice depends on delivery behavior, not on throughput.

**API:**

One WebSocket carries live traffic. HTTP serves history, because paging fits plain requests.

| Direction | Call | Purpose |
|---|---|---|
| Client to server | `send(conversation_id, client_msg_id, body)` | Sends a message. The client creates the id once and reuses it on every retry. |
| Server to client | `sent(client_msg_id, conversation_id, seq, server_ts)` | Confirms the durable write. |
| Server to client | `message(conversation_id, seq, sender_id, body, server_ts)` | Delivers a message. |
| Client to server | `ack(conversation_id, seq)` | Says that the client has the message. |
| Client to server | `read(conversation_id, last_read_seq)` | Moves the read position. |
| Client to server | `heartbeat()` | Shows that the connection is alive. It is sent every 30 seconds. |
| Server to client | `resync()` | Asks the client to call sync again. |
| Client to server | `watch_presence(user_id)` | Subscribes to the peer of the open chat. |
| HTTP | `POST /v1/conversations {peer_id}` | Creates or returns the chat of this pair. |
| HTTP | `GET /v1/sync?cursor=&limit=` | Lists the user's chats with the latest and last read sequences. |
| HTTP | `GET /v1/conversations/{id}/messages?after_seq=&before_seq=&limit=50` | Fetches a gap or pages back through history. |

The server takes the sender from the authenticated session and checks that this user belongs to the conversation.

**Data model:**

I use a sharded relational store with two groups of shards. Messages are sharded by conversation, and chat lists are sharded by user.

```text
Sharded by conversation_id
  conversations(id PK, user_a, user_b, last_seq, created_at)
     id is derived from the sorted pair of user ids, so a pair has one chat
  messages(conversation_id, seq, sender_id, client_msg_id, body, server_ts)
     PRIMARY KEY (conversation_id, seq, server_ts), weekly partitions on server_ts
     latest N: WHERE conversation_id = ? ORDER BY seq DESC LIMIT N
  send_dedupe(conversation_id, sender_id, client_msg_id, seq, body_hash)
     PRIMARY KEY (conversation_id, sender_id, client_msg_id)
  pending_push(conversation_id, seq, recipient_id, attempts, next_attempt_at)
     PRIMARY KEY (conversation_id, seq), index on next_attempt_at

Sharded by user_id
  users(id PK, last_seen)
  user_chats(user_id, chat_id, peer_id, latest_seq, last_read_seq, last_activity)
     PRIMARY KEY (user_id, chat_id)

Redis
  route:{user_id} -> gateway_id, connection_id, connected_at    TTL 75 s
```

- **Order key:** The primary key of `messages` already serves "latest N messages", so no second index is needed. If the interviewer's schema uses a separate message id, the index is `(conversation_id, id DESC)`.
- **Weekly partitions:** I drop old messages by removing whole weekly partitions. In PostgreSQL, a unique key on a partitioned table must include the partition column, so `server_ts` is part of the primary key. The database then no longer enforces that `(conversation_id, seq)` is unique. The locked counter in `conversations` guarantees it.
- **Dedupe table:** A unique key that includes a server timestamp cannot catch a retry, because the retry gets a new timestamp. The idempotency key therefore lives in its own table without time partitions. Its rows expire after 7 days, and clients stop automatic retries before that. Seven days hold 7B rows. At a guess of 100 bytes each, that is 700 GB, or about 11 GB per shard.
- **Offline queue:** `user_chats` and the message log form the queue together. A chat has waiting messages when `latest_seq` is above what the client holds. One small row replaces one queue entry per message.
- **Alternative store:** Cassandra or DynamoDB also fits the read pattern. The sequence and dedupe steps then need conditional writes, which cost more round trips.

**Architecture:**

```text
  sender (web)                                        recipient (web)
      | WebSocket                                          ^ WebSocket
      v                                                    |
  +---------+  +------------+                       +------------+
  | L4 load |->| Gateway 7  |                       | Gateway 23 |
  | balancer|  +-----+------+                       +-----^------+
  +---------+        | gRPC, any healthy instance         | subscribed to
                     v                                    | channel gw:23
              +--------------+   route lookup      +------+-------+
              | Chat service |-------------------->| Redis        |
              | (stateless)  |   publish to gw:23  | routes, bus  |
              +---+------+---+-------------------->+------^-------+
     1 commit     |      | 2 update both chat lists       |
                  v      v                                |
     +----------------+  +----------------+        +------+-------+
     | conversation   |  | user shards    |<-------| Push relay   |
     | shards:        |  | user_chats     |        | retries old  |
     | messages,      |  +-------^--------+        | pending_push |
     | dedupe, pending|          |                 +------^-------+
     +---+--------+---+          |                        |
         |        +--------------|------------------------+
         | change stream   +-----+--------+
         v                 | Sync and     |<--- HTTP from clients
     +--------+            | history API  |
     | Kafka  |            +--------------+
     +---+----+
         +--> archive to object storage, abuse checks, analytics
```

**Path to an online user:**

1. The gateway forwards the send to any healthy chat service instance. The service is stateless, so a retry can land anywhere.
2. The service runs one transaction on the conversation shard. It locks the `conversations` row, checks `send_dedupe`, and stops with the stored result if the id exists. Otherwise it raises `last_seq`, then inserts the message, the dedupe row and the `pending_push` row.
3. The commit waits for a standby in another zone. The sender then gets `sent`.
4. The service updates `user_chats` for both users with the larger of the stored and new sequence.
5. After that update, it reads the recipient's route from the Redis primary.
6. It publishes the message to the channel of that gateway, and the gateway writes it to the socket.
7. The client keeps the message and sends `ack`. The service deletes the `pending_push` row.

**Path to an offline user:** Steps 1 to 5 are the same. Redis answers that no route exists, so the service deletes the `pending_push` row. The message waits in the log, and `user_chats` points to it. On reconnect, the gateway registers the route first, and the client calls sync second. The client then fetches only the messages it lacks.

A Redis error is different from a missing route. After an error the row stays, and the relay tries again.

```text
Latency plan for the online path (allowances, not measurements)
  sender to gateway                  50 ms
  gateway to chat service             2 ms
  transaction with one standby       15 ms
  user_chats update                   8 ms
  route lookup and publish            4 ms
  gateway to recipient               50 ms
                                    ------
  total                             129 ms, with 371 ms spare under 500 ms
```

**Deep dives:**

### 1. Connection layer

| Option | Strength | Weakness here |
|---|---|---|
| Long polling | It works through almost any proxy. | Every delivery needs a new request, and acks need separate calls. |
| Server-sent events | The push side is simple. | It runs one way, so sends need another channel. |
| WebSocket | One connection carries sends, pushes and acks. | Gateways hold state, and deployments must drain sockets. |

I choose WebSocket and keep long polling as a fallback for networks that block it.

The server must find one user among 60 gateways. Broadcasting each message to all of them costs 35,000 x 60 = 2.1M publishes per second, and almost all are wasted. Two designs avoid this:

- **Route table (my choice):** The load balancer may place a user anywhere, and the gateway records the place in Redis. Each message costs one lookup.
- **Consistent hashing:** A hash ring maps each user to a gateway, so any server can compute the place. It needs a coordination store for ring membership. Every ring change also moves some live connections.

A new connection can race with an old one. A small Redis script writes the route only when the stored connection is older or missing. The older gateway learns that it was replaced and closes its socket. The close code tells the old tab not to reconnect, so two tabs cannot keep replacing each other.

### 2. Presence

1. On connect, the gateway writes `route:{user_id}` with a TTL of 75 seconds. The usual name for this key is `presence:{userId}`, and I use one key for routing and presence.
2. The client sends a heartbeat every 30 seconds, and the gateway refreshes the key. Two heartbeats can be lost before the key expires.
3. On a clean close, the gateway deletes the key only if it still holds its own connection id. It then writes `last_seen`.
4. The gateway waits 10 seconds before it announces "offline", so a page reload does not flicker.

A crashed gateway cannot announce anything. Redis also may expire a key later than its TTL, and its expiry events are not durable. The gateway of the watching user therefore rereads the watched key every 30 seconds.

A client watches only the peer of the chat on screen. Publishing every change to all contacts would multiply the traffic for little value.

Presence is a hint, and no message depends on it being right. When the heartbeat finds its route missing, for example after a Redis failover, the gateway writes the route again and sends `resync`. That covers messages that were treated as offline in the meantime.

If 333,000 refreshes per second cost too much, each gateway can hold one lease key. The routes then point to the lease, and 60 lease refreshes replace the per-user ones. The gateway must then delete the routes of dead sockets itself.

### 3. Loss, duplicates and order

| What goes wrong | What repairs it |
|---|---|
| The sender never gets `sent`. | The client resends the same `client_msg_id`, and the dedupe row returns the first result. |
| The service crashes after the commit. | The `pending_push` row is older than 5 seconds, so the relay repeats steps 4 to 6. |
| Redis drops the published message. | No ack arrives, so the relay sends it again. |
| Message 12 arrives and 11 does not. | The client sees the gap and fetches 11 from the store. |
| The last message of a chat is lost. | No gap is visible, so only the missing ack reveals the loss. The relay sends it again. |
| A push arrives twice. | The client ignores a `(conversation_id, seq)` that it already has. |
| A client stays connected and never acks. | After three attempts the gateway closes the socket. The client reconnects and syncs. |

**Idempotency across hosts:** A token cache in the memory of one server fails in two cases. A restart empties it, and a retry on another host never sees it. The dedupe row is on the shard that owns the conversation, and it commits together with the message. Every host therefore gets the same answer.

**Sequence without holes:** The counter is a column in the locked `conversations` row. A rollback restores it, so a gap always means a missing message. A database sequence object does not give this guarantee, because a rolled-back transaction still consumes a value.

**Order of two quick sends:** Messages A and B from one user could reach two app servers, and B could commit first. The gateway therefore keeps one send in flight per conversation. After a reconnect the client resends its oldest unconfirmed message first. The client also sorts by `seq`, so the push order does not matter.

**The connect race:** A message can arrive while the user is connecting. The writer updates `user_chats` first and looks up the route second. The client registers the route first and syncs second. If the writer finds no route, its update came before the registration, so the sync sees the message. Both reads must go to a primary for this argument to hold.

### 4. Kafka or Redis for the bus

| Property | Redis Pub/Sub | Redis Streams | Kafka |
|---|---|---|---|
| Storage | It stores nothing. | It stores entries in memory, with optional disk logging. | It stores a replicated log on disk. |
| Delivery | At most once | At least once with consumer groups | At least once with committed offsets |
| Replay | None | Limited by memory | Limited by retention, often days |
| Loss on failover | Messages in flight are lost. | Recent entries can be lost, because replication is asynchronous. | An acknowledged write survives with the settings below. |
| Latency and operations | Lowest latency, and simple | Low latency, and simple | Batching adds delay, and the cluster needs more care. |

**My choice:** Redis Pub/Sub carries live pushes, with one channel per gateway. On a Redis Cluster I use sharded Pub/Sub, because a classic publish is forwarded to every node. Kafka sits behind the store for the archive, abuse checks and analytics.

**Why not Kafka for live pushes, in 30 seconds:** "The message is already durable in the store before I push it, so a lost push costs one retry. Kafka's main strength would protect a copy that I do not need. One topic per user would mean at least 100 million topics, and each partition adds metadata, files and leader elections. A shared topic avoids that, but the consumer of a partition is usually not the gateway that holds the socket. I would then still need a route lookup and a second hop."

**When I would switch:** I would put Kafka in the delivery path in three cases. Several teams may need the same message stream, pushes may need to be buffered through long outages, or regions may need a replicated stream. The key would be `conversation_id`, so one partition keeps the order of a chat.

One topic with a partition per gateway is a fair middle option. It gives replay, but a gateway that joins or leaves needs a partition change.

### 5. Kafka internals

- **Commit log:** A topic is split into partitions. Each partition is an append-only sequence of records on disk, stored in segment files. A record is identified by its offset. Reading does not delete it, and old segments are removed by age or size.
- **Order:** Kafka keeps order inside one partition only. Records with the same key go to the same partition until the partition count changes.
- **Replication:** With replication factor 3, each partition has one leader and two followers that fetch from it. The in-sync replicas (ISR) are the ones that have kept up with the leader. Consumers can read only up to the high watermark, which is the point that every in-sync replica has reached.
- **Safe settings:** I use replication factor 3, `acks=all` and `min.insync.replicas=2`, with unclean leader election turned off. An acknowledged record then exists on at least two brokers.
- **Leader failure:** The controller notices that the broker is gone and picks a new leader from the ISR. Clients refresh their metadata and retry. The leader epoch rises, so a returning old leader cuts off the records that the new leader does not have. If no in-sync replica is alive, the partition stays unavailable, because I prefer that to losing data.
- **Consumer groups:** A broker acts as the group coordinator. Each partition goes to one consumer in the group, so extra consumers beyond the partition count are idle. When a member joins, leaves or stops its heartbeats, the group rebalances. Cooperative rebalancing moves only the affected partitions.
- **Offsets:** A consumer commits its position to the internal topic `__consumer_offsets`. Committing after the work gives at-least-once processing. Committing before the work gives at-most-once.
- **Exactly once:** The idempotent producer removes duplicates that its own retries cause. Transactions cover reads from Kafka and writes to Kafka. They do not cover a push to a browser or a write to another database, so the unique keys are still needed.
- **Log compaction:** Kafka keeps at least the latest record for each key and removes older ones. This suits state such as the current profile of a user. It would delete chat history, so a message topic uses time retention.

### 6. Partition key and database capacity

| Shard key for messages | Benefit | Cost |
|---|---|---|
| `conversation_id` (my choice) | One shard owns the order, the dedupe key and the history. A send is one local transaction. | Listing the chats of a user needs another table. |
| `user_id` | Everything a user needs is on one shard. | Each message is stored twice, and two shards must agree on the sequence. |

**Cross-shard step:** The message commits on the conversation shard, and the `user_chats` rows are on two user shards. I do not use a distributed transaction. The `pending_push` row commits with the message, and the relay repeats the update until it succeeds. The update takes the larger sequence, so a repeat or a late update does no harm.

**Does the database hold up?** The peak is about 550 message transactions and 1,100 chat-list updates per second on each shard. That is a modest load for one primary with fast disks. I would still run a load test with real indexes. The shard count comes from recovery time as well as writes, because 234 GB can be copied to a new standby in a reasonable time. I map 4,096 logical partitions to 64 primaries, so growth moves partitions and does not rehash keys.

**Hot shards:** A conversation has only two writers, so one chat cannot overload a shard. A busy bot account can overload its own `user_chats` rows, and a rate limit per sender handles it.

### 7. Reconnect and unread counts

The question "how do you find all chat ids of a user?" has a short answer. `user_chats` is keyed by user, so one range read on one shard returns them.

```sql
SELECT chat_id, peer_id, latest_seq, last_read_seq
FROM user_chats WHERE user_id = ? AND chat_id > ? ORDER BY chat_id LIMIT 200;
```

- **Has unread:** A chat has unread messages when `latest_seq > last_read_seq`.
- **Count:** The difference is the number of new messages from both people. Sending a message also moves the sender's own `last_read_seq` to that message, so the difference then counts only messages from the peer. The cost is that a peer message that arrived just before the send also counts as read.
- **Fetch:** The client compares `latest_seq` with the highest sequence it holds. It fetches the gap for the open chat first and the others on demand. A client with empty storage loads only the last page of a chat.

The copy of `latest_seq` in `user_chats` costs two extra writes per message. Without it, a reconnect would have to ask the conversation shard of every chat. A user with 50 chats would cause up to 50 reads.

### 8. History, paging and retention

Paging uses `before_seq` and a limit of 50. An offset would slow down on deep pages and shift when new messages arrive. Weekly partitions hold the hot 30 days, and a job drops a week after its archive copy is verified. The archive in object storage is grouped by conversation range and month, so an old page needs a few file reads. Reading it is slower, and the client shows a loading state.

### 9. Read replicas and lag

| Read | Can a lagging replica serve it? | Reason |
|---|---|---|
| Old history pages | Yes | Stored messages do not change. |
| A gap fetch for message 11 | Yes, with a fallback | The client knows which sequence it needs. If the replica lacks it, the API asks the primary. |
| The chat list during sync | No | A stale list hides a new message, and nothing reveals the error. |
| The dedupe check and the counter | No | A stale answer creates a duplicate message or a reused sequence. |
| The route lookup | No, it uses the Redis primary | A stale route sends the push to the wrong gateway. |

The rule is simple. A replica is safe when the reader can detect that the answer is old.

### 10. Traffic spike

Two different spikes matter:

- **Message burst:** The conversation primaries fail first, because every send needs a durable commit. The gateway limits each user and returns "try again", and the client keeps the message as pending. A cache does not help this write load.
- **Reconnect storm:** The user shards fail first. If all 10M clients return within 5 minutes, sync receives about 33,000 calls per second, which is twice the normal peak. Clients wait a random time with exponential backoff, and gateways limit new connections.

A cache helps the store by removing reads. I keep the last 50 messages of active chats in Redis, because most users open a recent chat. The primaries then spend their capacity on writes. The service adds a message to the cache only after the commit, and only when the sequence follows the newest cached one. Otherwise it drops the entry, and the next read fills it again.

### 11. Two continents

- **Home region:** Each user has a home region that holds the user's route and chat list. A small replicated directory maps a user to that region.
- **Owner region:** Each conversation has one region that assigns its sequence numbers. I pick the home of the user who started the chat, and the conversation record stores it.
- **Forwarding:** The push step sends the message to a forwarder in the recipient's home region. The forwarder updates `user_chats` there and publishes locally. The `pending_push` row stays until the ack returns, so a broken link delays messages and does not lose them.

```text
Sender in Europe, owner region in the US, recipient in the US (planning values)
  sender to European gateway          25 ms
  Europe to US, one way               45 ms
  transaction                         15 ms
  chat list, lookup and publish       12 ms
  gateway to recipient                25 ms
                                     ------
  total                              122 ms
  the sender sees "sent" after        25 + 45 + 15 + 45 + 25 = 155 ms
```

In the other direction, the crossing comes after the commit. The total is again 122 ms, and the sender sees "sent" after 25 + 15 + 25 = 65 ms. If both people are in Europe because the owner of the chat moved, a message crosses twice and takes 167 ms.

The cost is one round trip between regions before "sent" on each send from the far side. Two regions that both assign numbers would avoid the trip. They would also create conflicts, and the chat would need a merge rule.

If the owner region fails, its conversations cannot accept writes until a new owner takes over. The copy between regions is asynchronous, so the last seconds of confirmed messages can be lost. I would state that limit and let the clients resend their recent sent messages after a failover.

### 12. The second device

1. The route becomes a map from `client_id` to gateway and connection. The push goes to every live client.
2. The sender's other device also gets a copy of each sent message.
3. Each client needs its own delivery state, because a phone can be behind while the laptop is current.

The explicit form is an inbox table with one row for each message and client:

```text
inbox(user_id, client_id, message_id, conversation_id, seq, ttl)
  PRIMARY KEY (user_id, client_id, message_id), sharded by user_id
```

The service writes the rows before the push, and an ack deletes one row. A client that returns after the TTL has lost its inbox, so it runs a full sync from the message log.

With two clients per user, each message needs three rows, because the sending device already has it. That is 105,000 inserts and as many deletes per second at peak.

The cheaper form keeps one cursor for each client and conversation, and the message log remains the queue. I prefer the cursor because history is kept anyway. I would choose the inbox if the server deleted messages after delivery, or if clients needed exact acks for each message. The read position still belongs to the user, so reading on one device clears the badge on both.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| When to confirm | After the store commit | After Redis or Kafka accepts it | The store is what history and sync read. |
| Bus | Redis Pub/Sub | Kafka or Redis Streams | The store already gives durability, and the push needs low latency. |
| Offline queue | `user_chats` and the message log | One inbox row per message | It needs no insert and delete per waiting message. |
| Shard key | `conversation_id` | `user_id` | Order and duplicate checks stay in one local transaction. |
| Finding the gateway | Route table | Consistent hashing | Any gateway can take any user, and scaling moves nobody. |
| Repair of lost pushes | `pending_push` with acks | Clients poll | Polling by 10M clients costs reads even when nothing is lost. |
| Store type | Sharded relational | Wide-column | One transaction covers four tables. A wide-column store grows more easily. |

**Weaker alternatives the interviewer may offer:**

- **"Keep the duplicate tokens in server memory."** It fails after a restart or when a retry reaches another host.
- **"Send every message to all gateways."** It works for three gateways, and it costs 2.1M publishes per second for 60.
- **"Confirm as soon as Redis has it."** Redis replicates asynchronously, so a failover can lose a message that the sender saw as sent.
- **"Add read replicas for the write load."** Each replica applies every write, so the primary gets no relief on writes.
- **"Order by the client's clock."** Client clocks are wrong or can be changed, and two messages can swap places.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A gateway dies | Up to 250,000 users disconnect. | They reconnect with random delay over 30 seconds, which is about 8,300 per second. Sync fills the gap. |
| A Redis shard fails over | Some routes and pushes are lost. | Heartbeats restore the routes and trigger `resync`. The relay repeats the pushes. |
| Redis is fully down | Live pushes and presence stop. | Sends still succeed. Clients sync every 2 minutes, which is about 83,000 reads per second across 64 shards. |
| A conversation primary fails | Sends to 1/64 of the chats fail for seconds. | A synchronous standby takes over, and clients retry with the same id. |
| A user shard fails | Some users cannot sync. | Sends still succeed, and the relay updates the lists later. |
| The relay stops | Lost pushes are not repeated. | Run several relays that claim rows with a lease, and alert on the oldest row. |
| Kafka is down | Archive and analytics fall behind. | Chat is unaffected. The change stream must be kept long enough, and no week is dropped before it is archived. |

Watch these signals:

- **Send:** Track the success rate and the latency from `send` to `sent`.
- **Delivery:** Track the time from commit to client ack for online users. The target of 500 ms applies to the whole path.
- **Repair:** Track the age of the oldest `pending_push` row and the share of messages that need a second push.
- **Sync:** Track the time from connect to an up-to-date client.
- **Capacity:** Track commit latency per shard, replication lag, sockets per gateway and Redis operations.
- **Audit:** A sampled job checks for missing sequences and for a `client_msg_id` with two messages.

An availability of 99.9% allows about 43 minutes of downtime in 30 days. I measure it on sends and on sync.

**Safety and limits:** Authenticate the socket and check conversation membership on each call. Check blocks and rate limits on each send. Encrypt traffic and stored data, and keep message bodies out of logs.

**Frontend loop:** Spend more time on the client. Show a message at once as pending, and match `sent` by `client_msg_id`. Keep messages in browser storage sorted by `seq`. Share one socket across tabs, load only the visible part of a long list, and keep the scroll position when older pages load.

**Follow-ups:**

1. **Connection layer:** WebSocket carries both directions on one connection. A Redis key maps each user to a gateway. See deep dive 1.
2. **Presence:** The gateway writes a key with a 75-second TTL, and heartbeats refresh it. See deep dive 2.
3. **Offline delivery:** The message waits in the store, and `user_chats` marks it. Delivery is at-least-once, and the client removes duplicates by sequence.
4. **Session storage:** Messages are keyed by conversation and sequence. Paging uses `before_seq`, and hot data stays for 30 days.
5. **Kafka or Redis:** I use Redis for live pushes and Kafka behind the store. See deep dive 4.
6. **Kafka internals:** Deep dive 5 covers the log, consumer groups and leader failure.
7. **Sharding:** Messages use `conversation_id` and chat lists use `user_id`. A retried row connects the two without a distributed transaction.
8. **Database capacity:** The peak is about 550 transactions and 1,100 list updates per second per shard. Reconnects add about 17,000 range reads per second in total.
9. **Finding the chats:** One range read of `user_chats` on one shard returns them.
10. **Message lifecycle:** The two paths above answer this. The sender is told after the commit, and before any push.
11. **Idempotency:** The key is a row that commits with the message, so it survives restarts and works from any host.
12. **Read replicas:** Old history can use them. Sync, counters and duplicate checks use the primary.
13. **Traffic spike:** Message bursts hit the conversation primaries, and reconnect storms hit the user shards. The cache removes reads and does not reduce writes.
14. **Cross-region:** Users have a home region, and one region numbers each conversation. The far side waits one extra round trip for "sent".
15. **Second device:** Routes become per client, and each client gets its own cursor or inbox.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate draws gateways, a service and a store, and saves the message before confirming it. Offline users get messages from the store. The numbers appear, and the partition key has a reason.
- **Senior:** The candidate defines "exactly once" without a prompt and uses sequences, a durable idempotency key and acks. The choice between Kafka and Redis follows from where durability lives. Questions about Kafka internals get precise answers.
- **Staff:** The candidate finds the connect race and the lost last message and closes both. The answer separates reads that may be stale from reads that may not. It also names the data loss limit of a region failover and says when the design should change.

**Common mistakes:** Weak answers treat Kafka as a box without knowing its parts. Others promise a global order, calculate numbers and never use them, or accept the interviewer's weaker option without tracing it.
