# o054: Team messaging service (Slack-like), design answer

The source gives no scale. Every number here is an assumption made for practice, so say your own numbers aloud and confirm them.

**Main idea:** Save each message once in an ordered log per conversation. Push new events to online devices as a fast hint, and let every device repair gaps by reading the log. The log is the truth, so a lost push never means a lost message.

**A plan for the 60 minutes:** Spend 7 minutes on scope, 5 on numbers, 8 on the API and data, 10 on the full message path, 25 on deep dives and 5 on failures and a summary.

**Clarify:**

| Question | Choice here |
|---|---|
| Which conversations exist? | DMs, group DMs, and public and private channels exist. They share one model. |
| How large is the largest channel? | It has 100,000 members. A larger one is a follow-up. |
| Which order do users expect? | Every device shows the same order inside one conversation. |
| What does "sent" mean? | The message is durable in the home region. |
| Which devices count? | Every signed-in web, desktop and mobile device counts. |
| What triggers a phone alert? | A DM, a mention or a user's own setting triggers it. |
| Are search, files and calls in scope? | They are not in scope. I name the hook for each one. |

The quality targets are these:

- An acknowledged message survives the loss of one zone.
- The p99 time from send to display is 500 ms for online users in the same region.
- Sending and reading history stay available when presence, typing or push fails.
- A removed member stops receiving messages within a few seconds, and history reads refuse that user at once.

**Scale:**

One day has 86,400 seconds, and the peak is 5 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Messages | 20M users x 40 | 800M per day |
| Message rate | 800M / 86,400, then x 5 | 9.3k/s average, 46k/s peak |
| All events | 1.5 per message, with edits and reactions | 69k/s peak |
| Open sockets | 12M online users x 1.5 devices | 18M |
| Gateways | 18M / 100k per server = 180, then x 1.5 to survive the loss of one of three zones | 270 |
| Device deliveries | 69k/s x 20 online devices on average | 1.4M/s peak, about 5k/s per gateway |
| History opens | 20M x 50 = 1B per day | 11.6k/s average, 58k/s peak |
| Storage | 800M x 1 KB = 800 GB per day | 292 TB per year, 876 TB with three copies |

The numbers lead to three conclusions:

- **Fan-out is the main load:** The write rate is modest. Delivery is about 20 times larger, and one big channel makes it uneven.
- **Shard count:** I assume that one database shard safely takes 2,000 events per second. Then 69k / 2k is about 35 shards, and I start with 64. Ninety days of recent data is 72 TB, or about 1.1 TB per shard.
- **One large post is heavy:** A channel with 100,000 members and half of them online has 50,000 x 1.5 = 75,000 sockets. One 1 KB message becomes 75 MB of device traffic.

**API:**

Commands use HTTPS, because retries and errors are simple there. A WebSocket carries events from server to device.

```text
POST /v1/conversations                       {type, name, member_ids}
POST /v1/conversations/{id}/messages         {client_msg_id, text, thread_root_id?}
                                             -> 201 {message_id, event_seq, msg_no, created_at}
PATCH  /v1/conversations/{id}/messages/{mid} {text, expected_version}
DELETE /v1/conversations/{id}/messages/{mid}
GET  /v1/conversations/{id}/messages?before={msg_no}&limit=50
GET  /v1/conversations/{id}/events?after={epoch, event_seq}&limit=200
PUT  /v1/conversations/{id}/read             {last_read_msg_no}
POST /v1/conversations/{id}/members          {user_ids}
DELETE /v1/conversations/{id}/members/{user_id}
GET  /v1/sync                                -> conversations, heads, read cursors
PUT  /v1/devices/{device_id}                 {push_token, platform}

WebSocket, server to device:
  event     {conversation_id, epoch, event_seq, type, body}
  activity  {conversation_id, epoch, event_seq, msg_no}      no body
  read      {conversation_id, last_read_msg_no}
  resync    {conversation_id or all}
WebSocket, device to server:
  focus {conversation_id}, typing, heartbeat
```

- The server takes the sender identity from the session. It never trusts a sender field in the body.
- A repeated `client_msg_id` from the same sender returns the first result.
- A send returns 201 only after the commit. It does not wait for any recipient.

**Data model:**

| Table | Key | Main fields | Placement |
|---|---|---|---|
| conversation | conversation_id | workspace_id, type, epoch, last_event_seq, last_msg_no | Conversation shard |
| message | conversation_id, message_id | msg_no, sender_id, client_msg_id, text, version, deleted flag, thread_root_id | Conversation shard |
| event | conversation_id, event_seq | type, message_id, body or change | Conversation shard |
| member | conversation_id, user_id | role, joined_at, notification level | Conversation shard |
| user_conversation | user_id, conversation_id | copy of membership for the sidebar | User shard |
| read_state | user_id, conversation_id | last_read_msg_no | User shard, key-value store |
| mention | user_id, conversation_id, message_id | reason, msg_no of the message or of its thread root | User shard, key-value store |
| device | user_id, device_id | push token, platform, last active | User shard |

The conversation shard is a relational database with a synchronous copy in a second zone. One send needs a small transaction over the conversation, message, event and member rows. All of them share the key `conversation_id`, so the transaction stays on one shard.

Three details matter:

- **Two counters:** `event_seq` grows on every change, including edits and reactions. Devices use it to find gaps. `msg_no` grows only for a new top-level message, and unread state uses it. With one counter, a reaction would make a channel look unread. A thread reply has no `msg_no` of its own, so `mention` uses `message_id` as its key.
- **Idempotency:** A unique index covers `(conversation_id, sender_id, client_msg_id)`.
- **Two membership views:** The `member` row is the authority. The `user_conversation` row is a copy that follows through events, because the sidebar needs all conversations of one user from one shard.

**Architecture:**

```text
 device --HTTPS--> [API gateway] --> [message service] --one transaction--> [conversation shards]
   ^                                       |                                   (message + event)
   |                                       v                                          |
   |                                [recent-message cache]                       change log
   |                                                                                  v
   |                                                              [event log, keyed by conversation_id]
   |                                                                 |            |              |
   |                                                                 v            v              v
   |                                                        [channel routers] [notifier]  [search, archive]
   |                                                                 |            |
   |                                          one copy per gateway   |            v
   +------WebSocket------ [connection gateways] <--------------------+     [push workers]
                                   |                                              |
                          [presence, typing]                              mobile push providers

 [user service]: user_conversation, read_state, mention, device
```

One message takes this path:

1. The device creates `client_msg_id`, shows the message as pending and calls the send API.
2. The message service finds the shard and starts a transaction. It locks the conversation row, checks membership and checks for a repeated key.
3. It raises both counters, inserts the message and the event, and commits. It then answers the sender.
4. A relay reads the database change log and appends the event to the event log. The event row is therefore its own outbox, and a crash cannot lose it.
5. The channel router that owns the conversation sends one copy to each gateway with a subscriber.
6. Each gateway writes the event to its local sockets. These include the sender's other devices.
7. The notifier reads the same log and decides who needs a phone alert.
8. Each device checks `event_seq`. It applies the next event, ignores a repeat and fetches the range when it sees a gap.

**Deep dives:**

### 1. Order, retries and gaps

The row lock on the conversation gives each event a number, and the lock is held until commit. Commit order therefore equals number order in one conversation. The relay keeps that order, and the log partition key is `conversation_id`. Client clocks are never used for order, because they disagree.

Failures are handled in these ways:

| Failure | Result |
|---|---|
| The reply to the sender is lost. | The device retries with the same key and gets the first result. |
| The server dies before the commit. | Nothing was saved, and the retry saves it. |
| The server dies after the commit. | The relay still finds the event in the change log. |
| The relay repeats an event. | Devices drop any `event_seq` that they already have. |
| A push to a device is lost. | The next event shows a gap, or the periodic head check finds it. |

The last event in a quiet channel needs care, because no later event reveals the gap. Each device compares its cursors with the server heads on reconnect and every few minutes.

A device must also avoid a race when it opens a channel. It subscribes first and buffers live events. It then fetches the history after its cursor and merges both by `event_seq`. The opposite order can miss an event that lands between the two steps.

### 2. Many devices and catch-up

Each device keeps its own `event_seq` cursor for each conversation, because devices go offline at different times. The read position belongs to the user, and all devices share it.

After a reconnect, the device calls sync. The server reads the user's 200 conversations from one user shard and reads their heads from a cache. The device then picks one of three actions per conversation:

- **No change:** It does nothing.
- **Small gap, up to about 200 events:** It fetches the missing events.
- **Large gap:** It drops the local window and loads the newest 50 messages. Older pages load when the user scrolls.

The visible channel is fetched first, and the others load on demand. A month offline therefore costs about the same as a day offline.

The read update takes the larger of the old and new values, so a late update from one device cannot move the cursor back. The user service then sends a `read` event to the user's other devices.

### 3. Fan-out and very large channels

There are three possible designs:

| Design | Good | Bad |
|---|---|---|
| Write a copy to an inbox per member | Reads are simple. | One post in a large channel makes 100,000 writes. |
| Store once and let devices poll | Writes are cheap. | Polling is slow or wasteful. |
| Store once and push live events | It has one write and low latency. | It needs routing state and gap repair. |

I choose the third design for every size. DMs do not need a separate path.

**Routing state:** A gateway subscribes to a conversation at its channel router when the first local member connects. Routers own conversations through consistent hashing. An upper bound is 18M sockets x 200 conversations = 3.6B entries. At 50 bytes each this is 180 GB, or about 3 GB on each of 60 routers. Subscriptions hold only live state, so they can be rebuilt.

**Two-step fan-out:** The router sends at most 270 copies, one per gateway. The gateways then write to 75,000 sockets, which is about 280 each. No single server does 75,000 sends.

**Full event or light event:** Only devices that have the channel open need the text at once. The device reports this with `focus`. Other devices get an `activity` event of about 100 bytes, merged to at most one per second per channel. If 5% of the 75,000 sockets have the channel open, the traffic is 3,750 x 1 KB + 71,250 x 100 bytes. That is about 11 MB and not 75 MB. The light event still carries `msg_no`, so the sidebar can turn bold. A jump in `event_seq` on a light event is expected, so the device fetches the missing events only when the user opens the channel.

**Read spike:** Many users may open the same channel after an announcement. The service caches the newest 100 messages. One request per server fills an empty cache entry, and the others wait for it.

**Write limit:** One conversation has one row lock, so its write rate has a limit. I would load test it. Human conversation is far below hundreds of posts per second, and a slow mode limits bots and floods.

**At 1,000,000 members:** Treat the channel as a broadcast. Restrict who can post, sample or drop typing and presence, send only light events, and page the member list. The storage model does not change.

### 4. Sharding

| Shard key | Good | Bad |
|---|---|---|
| `workspace_id` | A whole company is on one shard, and queries across channels are easy. | A very large company overloads one shard, and channels shared by two companies fit badly. |
| `conversation_id` | Load spreads well, and one send stays on one shard. | A question about one user touches many shards. |
| `user_id` | One user's view is on one shard. | A channel message must be copied or gathered. |

I use `conversation_id` for messages and `user_id` for personal state. The `user_conversation` copy fixes the weak point of the first choice, at the cost of a short delay.

**Partition map:** Hash the ID into 4,096 logical partitions, and map those to 64 physical shards. Growth moves partitions and does not rehash every key.

To move a partition:

1. Copy a snapshot to the new shard.
2. Replay the change log until the new copy is almost current.
3. Block writes to that partition for a moment, and let the last changes arrive.
4. Raise the version of the map entry and send traffic to the new shard. The old shard refuses writes that carry the old version.

**Hot partition:** Move its other conversations away first, and give the hot conversation its own shard if needed. Splitting one conversation would break the single order, so I use caching and rate limits before that.

**Old data:** Messages older than 90 days move to compressed segments in object storage, indexed by conversation and `msg_no` range. The history API reads from both tiers. Retention deletes and legal holds must also cover both tiers.

### 5. Unread state

A channel is unread when `last_msg_no` is larger than the user's `last_read_msg_no`. A post in a large channel therefore changes one row and no member rows. The user's own post also moves that user's read position, but only if they were already caught up.

The red number counts DMs and mentions only. For a named mention, the notifier writes one `mention` row with a deterministic key, so a replay cannot count it twice. A mention of the whole channel writes one marker on the conversation, and the sync call merges it at read time. The number stops at 99, because an exact large number has little value.

### 6. Notifications

The notifier reads the event log and applies rules in this order: membership, mute state, notification level, mention or DM, and quiet hours. For a normal post it loads only members with the "all messages" setting, through an index on that field. It does not scan 100,000 rows.

**Avoid a useless alert:** If the user is active on a desktop, the phone alert waits for about 30 seconds. The worker checks `last_read_msg_no` again just before it sends. If the user has read the message, the alert is dropped. If no device is active, it sends at once.

**Duplicates:** The job key is `(message_id, user_id, device_id)`. A worker claims the key before it sends. It can still crash after the provider accepts the push, so a rare second alert is possible. The push carries a collapse identifier for the message, which lets the phone replace the first alert.

**Whole-channel alerts:** Only allowed roles may alert a channel above a set size, and the app asks for confirmation. The notifier splits the members into chunks of 1,000 and paces them. For example, 100,000 alerts over 60 seconds is about 1,700 per second. DM alerts use a separate queue, so this work cannot delay them.

**Bad tokens:** When a provider says that a token is invalid, the worker deletes it. Push text can hide the message body when a workspace requires that.

### 7. Presence and typing

These signals are short-lived, so they never touch the database. With a heartbeat every 30 seconds, 18M sockets make 600,000 heartbeats per second. The gateway keeps them local and publishes only changes. A device subscribes only to the presence of users on its screen. Typing events are dropped first under load.

### 8. Permissions

The conversation shard checks membership on every send and history read. A removal is a normal event in the log. The router and gateways process it and end the subscription for that user. Live push can lag by a short time, so gateways also refresh memberships with a version check. The removed user's device deletes its local copy of a private channel.

Every request checks that the conversation belongs to a workspace that the session can use. This check prevents a leak between companies.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Store once, push live events | Large channels stay cheap to write. | Devices need gap repair. | A small product could write per-user inboxes. |
| Relational shards | One local transaction covers the counter, message and event. | We must run the partition map. | A wide-column store fits if writes grow far beyond one row lock per conversation. |
| Relay from the change log | No acknowledged event is lost. | It adds some milliseconds. | A direct send after commit can be added as a faster hint, because devices drop repeats. |
| HTTPS for sends | Retries, limits and errors are standard. | It costs one more request path. | Sends can use the socket if mobile latency matters more. |
| Light events for closed channels | It cuts traffic by about 7 times in the example. | Opening a channel may need a fetch. | Small channels can always get full events. |
| One home region per workspace | It gives a simple order. | Distant users wait longer to send. | Place the workspace near most of its users. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A gateway dies | About 67,000 sockets drop (18M / 270). | Devices reconnect to other gateways after a random delay, and then they sync. |
| Many gateways restart | All devices reconnect together. | Deploys drain slowly. Devices use backoff with jitter. With 18M devices over 15 minutes, there are 20,000 syncs per second and 4M cached heads per second. |
| A router dies | Live events stop for its conversations. | Its hash range moves, gateways subscribe again, and devices repair gaps. |
| A database primary dies | Sends to that shard fail for a short time. | The synchronous copy takes over. Devices keep unsent messages and retry with the same keys. |
| The relay or log is delayed | Messages are saved but appear late. | Alert on event age. Devices with an open channel can poll the events API. |
| A device reads slowly | Its queue grows on the gateway. | The queue has a limit. The gateway clears it and sends `resync`. |
| A push provider is down | Phone alerts are late. | Use backoff and expiry, and drop alerts for messages that were read. In-app delivery is not affected. |
| A region fails | Its workspaces lose writes. | Promote the second region with a higher `epoch`. |

**Region failover detail:** The copy in the second region is asynchronous, so the last few seconds can be missing. New messages could then reuse numbers that some devices already saw. The higher `epoch` tells devices to discard cursors from the old epoch and reload that conversation. Devices also keep recently sent messages for a few minutes, and they send them again with the same keys when the epoch changes. State the remaining risk clearly: an acknowledged message can still be lost if its sender's device is gone.

Watch these signals:

- **Main service level:** Track the time from send to display at p50 and p99, and split it by channel size.
- **Send success:** Track the error rate and commit time per shard.
- **Correctness:** Track gap fetches, resync events and mismatches between device cursors and heads.
- **Pipeline:** Track relay lag, age of the oldest event, and router and gateway queue depth.
- **Skew:** Track the busiest conversations and partitions, and the largest workspaces.
- **Notifications:** Track delay, duplicates, and alerts that were sent after the message was read.
- **Synthetic check:** Test accounts in each region send a message every minute and confirm its arrival on two devices.

**Follow-ups:**

The source reports no follow-ups. These answers match the practice list in `question.md`.

1. **Same order everywhere:** The shard gives each event a number under one row lock, and devices sort by that number.
2. **Retry or crash:** The unique `client_msg_id` removes repeats. The event is in the same transaction as the message, so the relay finds it after a crash.
3. **Catch-up:** A short gap loads the missing events. A long gap loads the newest page and leaves the rest for scrolling.
4. **Large channels:** At 100,000 members, use one stored copy, two-step fan-out and light events. At 1,000,000, also restrict posting and remove presence and typing.
5. **Shard key:** Use `conversation_id` for messages. The cost is a second membership view by `user_id`.
6. **Hot or full shard:** Move logical partitions with a snapshot, a log replay, a short write block and a versioned map.
7. **No alert after reading:** Wait while a desktop is active, and check the read position again before the send.
8. **Alert everybody:** Require a role and a confirmation, store one marker, pace the pushes and keep DMs in another queue.
9. **Unread without many writes:** Compare the head of the conversation with the user's read position.
10. **Server or region loss:** Devices reconnect and repair from the log. A region change raises the epoch.
11. **Extensions:** Search reads the event log into an index, and it filters by membership at query time. Threads use `thread_root_id` with their own read position. Files upload straight to object storage, and the message holds a reference.
12. **EM plan:** Use four areas with clear contracts: messaging core, real-time delivery, notifications and clients. Release DMs first, then small channels, then large ones. Test with internal users, compare the new path with the log, and set a size limit that rises only after each load test. Agree on the service level and the on-call owner before each stage.

**What a strong answer shows at each level:**

The source shows no level. This section is a coaching estimate.

- **Mid level:** The candidate designs DMs and channels with a socket layer, a message store and push. They use a message ID for retries and need prompts to find gaps and large-channel problems.
- **Senior:** The candidate separates durable storage from live delivery. They define the order, explain catch-up, defend the shard key with numbers and find the large-channel cost without a hint.
- **Staff:** The candidate also covers partition moves, reconnect storms, epochs after a region failure, isolation of large customers, and cost. They state what the system does not promise.
- **EM:** The candidate shows the same core design with less detail. They add team boundaries, a release plan, staffing risks, service levels and how to decide what to cut.
