# o054: Team messaging service (Slack-like), design answer

The report gives the scale only in words: millions of users online, thousands of workspaces, channels above 10,000 members and delivery in less than 1 second. The exact numbers here are assumptions made for practice, so say your own numbers aloud and confirm them.

**Main idea:** Save each message once in an ordered log per conversation. Push new events to online devices as a fast hint, and let every device repair gaps by reading the log. The log is the truth, so a lost push never means a lost message. Every row, token and index carries the workspace, so one company can never reach the data of another.

**A plan for the 60 minutes:** Spend 7 minutes on scope, 5 on numbers, 8 on the API and schema, 10 on the full path of a direct message, 25 on deep dives and 5 on failures and a summary. Draw the direct message first and then widen the same path to channels. Raise several devices, sharding and failures yourself. The report says that leaving scaling for the last minutes is a mistake.

**Clarify:**

| Question | Choice here |
|---|---|
| Which conversations exist? | DMs, group DMs, and public and private channels exist. They share one model. |
| How large is the largest channel? | It has 100,000 members. A larger one is a follow-up. |
| Which order do users expect? | Every device shows the same order inside one conversation. |
| What does "sent" mean? | The message is durable in the home region. |
| Which devices count? | Every signed-in web, desktop and mobile device counts. |
| What triggers a phone alert? | A DM, a mention or a user's own setting triggers it. |
| Are files and deletion in scope? | Yes, both are in the reported requirements. |
| Are search and calls in scope? | They are not in scope. I name the hook for search. |
| Can a channel belong to two companies? | No. Each channel belongs to one workspace. |

The quality targets are these:

- An acknowledged message survives the loss of one zone.
- The p99 time from send to display is 500 ms for online users in the same region.
- Sending and reading history stay available when presence, typing or push fails.
- A removed member stops receiving messages within a few seconds, and history reads refuse that user at once.
- No request can read or write rows of another workspace.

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
| Files | 800M / 20 = 40M per day x 1 MB | 40 TB per day in object storage, about 2.3k uploads/s at peak |

The numbers lead to three conclusions:

- **Fan-out is the main load:** The write rate is modest. Delivery is about 20 times larger, and one big channel makes it uneven.
- **Shard count:** I assume that one database shard safely takes 2,000 events per second. Then 69k / 2k is about 35 shards, and I start with 64. Ninety days of recent data is 72 TB, or about 1.1 TB per shard.
- **A reported large channel:** A channel with 10,000 members and half of them online has 5,000 x 1.5 = 7,500 sockets, or about 28 on each of 270 gateways.
- **One very large post is heavy:** A channel with 100,000 members and half of them online has 50,000 x 1.5 = 75,000 sockets. One 1 KB message becomes 75 MB of device traffic.

**API:**

Commands use HTTPS, because retries and errors are simple there. A WebSocket carries events from server to device. This split lets a normal load balancer spread the sends, and the number of open sockets does not limit how fast people can post.

```text
POST /v1/conversations                       {type, name, member_ids}
POST /v1/conversations/{id}/files            {name, size, sha256} -> {file_id, upload_url}
POST /v1/files/{file_id}/complete            -> 202, scanned before others can open it
GET  /v1/files/{file_id}                     -> short-lived download address, after a membership check
POST /v1/conversations/{id}/messages         {client_msg_id, text, file_ids?, thread_root_id?}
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

- The server takes the sender and the workspace from the session token. A token is valid for one workspace. The server never trusts a sender or workspace field in the body.
- A repeated `client_msg_id` from the same sender returns the first result.
- A send returns 201 only after the commit. It does not wait for any recipient.

**Data model:**

Every table has a `workspace_id` column, and every primary key and index starts with it. The table leaves it out to stay short.

| Table | Key | Main fields | Placement |
|---|---|---|---|
| conversation | conversation_id | type, epoch, last_event_seq, last_msg_no | Conversation shard |
| message | conversation_id, message_id | msg_no, sender_id, client_msg_id, text, version, deleted flag, thread_root_id | Conversation shard |
| event | conversation_id, event_seq | type, message_id, version | Conversation shard |
| channel_to_users | conversation_id, user_id | role, joined_at, notification level | Conversation shard |
| user_to_channels | user_id, conversation_id | copy of membership for the sidebar | User shard |
| file | conversation_id, file_id | message_id, uploader, object key, size, hash, scan state | Conversation shard |
| read_state | user_id, conversation_id | last_read_msg_no | User shard, key-value store |
| mention | user_id, conversation_id, message_id | reason, msg_no of the message or of its thread root | User shard, key-value store |
| device | user_id, device_id | push token, platform, last active | User shard |

The report calls the schema a near-certain deep dive, so I can write the main part from memory:

```sql
CREATE TABLE channel_to_users (          -- who is in this channel?
  workspace_id BIGINT, conversation_id BIGINT, user_id BIGINT,
  role TEXT, notify_level TEXT, joined_at TIMESTAMP,
  PRIMARY KEY (workspace_id, conversation_id, user_id));
CREATE INDEX notify_all ON channel_to_users (workspace_id, conversation_id, notify_level);

CREATE TABLE user_to_channels (          -- which channels is this user in?
  workspace_id BIGINT, user_id BIGINT, conversation_id BIGINT,
  PRIMARY KEY (workspace_id, user_id, conversation_id));

CREATE TABLE message (
  workspace_id BIGINT, conversation_id BIGINT, message_id BIGINT,
  msg_no BIGINT, sender_id BIGINT, client_msg_id TEXT,
  body TEXT, version INT, deleted BOOLEAN, thread_root_id BIGINT,
  PRIMARY KEY (workspace_id, conversation_id, message_id));
CREATE UNIQUE INDEX one_send ON message (workspace_id, conversation_id, sender_id, client_msg_id);
CREATE INDEX history ON message (workspace_id, conversation_id, msg_no);
```

The two membership tables hold the same facts twice on purpose. A join of a channel writes two rows, and in return both questions read one shard.

The conversation shard is a relational database with a synchronous copy in a second zone. One send needs a small transaction over the conversation, message, event and `channel_to_users` rows. All of them share the key `conversation_id`, so the transaction stays on one shard.

Three details matter:

- **Two counters:** `event_seq` grows on every change, including edits and reactions. Devices use it to find gaps. `msg_no` grows only for a new top-level message, and unread state uses it. With one counter, a reaction would make a channel look unread. A thread reply has no `msg_no` of its own, so `mention` uses `message_id` as its key.
- **Idempotency:** The unique index `one_send` covers the conversation, the sender and the `client_msg_id`.
- **Two membership views:** The `channel_to_users` row is the authority. The `user_to_channels` row is a copy that follows through events, because the sidebar needs all conversations of one user from one shard.

**Services:** I name the boundaries, because the report says that interviewers ask about them.

| Service | Owns | Load |
|---|---|---|
| Message service | Messages, events and files | Very many writes, sharded by conversation |
| Channel service | Channels, both membership tables and roles | Few writes, many reads |
| User service | Profiles, devices, read positions and mentions | Sharded by user |
| Gateway service | Open sockets, and no message state | Many connections, little logic |
| Notification service | The choice between an in-app alert, a phone alert and none | Bursts, and it can lag without harm |

The `channel_to_users` rows live on the conversation shard, so the membership check of a send stays local. Only the channel service changes them.

**Why user data is apart from message data:** The two differ in every important way.

- **Load:** Messages are written about 46,000 times per second at peak. Profiles and memberships rarely change.
- **Shard key:** Messages need the channel as their key. Personal data needs the user.
- **Failure:** A hot channel must not stop people from signing in.
- **Rules:** Retention, legal holds and deletion apply to messages in a different way than to accounts.

**Architecture:**

```text
 device --HTTPS--> [API gateway: token, workspace, rate limit]
   ^                    |                 |
   |                    v                 v
   |            [message service]   [channel service]   [user service]
   |                    |                 |              user_to_channels, read_state,
   |                    +---- one transaction ----+      mention, device (user shards)
   |                                              v
   |                    [conversation shards: message, event, channel_to_users, file]
   |                                              |
   |                                         change log
   |                                              v
   |                          [event log, keyed by conversation_id]
   |                              |               |              |
   |                              v               v              v
   |                      [live routers]     [notification   [search, archive,
   |                user topics + channel     service]        file cleanup]
   |                       topics |               |
   |         one copy per gateway |               v
   +----WebSocket---- [gateways] <+          [push workers] --> mobile push providers
                          |
                  [presence, typing]

 files: device --short-lived address--> [object storage] --> [scanner, previews]
```

One message takes this path:

1. The device creates `client_msg_id`, shows the message as pending and calls the send API.
2. The message service finds the shard and starts a transaction. It locks the conversation row, checks membership and checks for a repeated key.
3. It raises both counters, inserts the message and the event, and commits. It then answers the sender.
4. A relay reads the database change log and appends the event to the event log. The event row is therefore its own outbox, and a crash cannot lose it.
5. The live router sends one copy to each gateway that holds a recipient. For a DM or a small channel it uses the topics of the recipients. For a large channel it uses the topic of the channel.
6. Each gateway writes the event to its local sockets. These include the sender's other devices.
7. The notification service reads the same log and decides who needs a phone alert.
8. Each device checks `event_seq`. It applies the next event, ignores a repeat and fetches the range when it sees a gap.

**Two layers:** Steps 2 to 4 are the durable layer, and they guarantee that the message arrives at some point. Steps 5 to 8 are the live layer. It gives the low delay, and it may drop an event. For a direct message, the live layer has only the two users' devices. A channel changes only step 5.

**Deep dives:**

### 1. Order, retries and gaps

The row lock on the conversation gives each event a number, and the lock is held until commit. Commit order therefore equals number order in one conversation. The relay keeps that order, and the log partition key is `conversation_id`. Client clocks are never used for order, because they disagree.

**Message IDs:** `message_id` is a 64-bit Snowflake-style number. It holds 41 bits of milliseconds (about 69 years), 10 bits for the server and 12 bits for a counter, which gives 4,096 IDs per millisecond on each server. Servers create these IDs without a shared lock, and the IDs sort roughly by time.

| | Loose order | Strict order |
|---|---|---|
| Method | Sort by the whole Snowflake ID | One leader per conversation shard gives the next number |
| Two messages in the same millisecond | The server and counter bits break the tie, so all devices agree in the end | The commit order decides |
| Weak point | Server clocks differ by some milliseconds, so a reply can sort before its question. A message with a lower ID can also appear late, above others that the user has read | One conversation has one writer, so its write rate has a limit, and a failed leader stops writes for a short time |
| Gap check | It is not possible, because the IDs have holes | It is simple, because the numbers have no holes |

Loose order is often accepted in this question. It is eventual consistency: all devices reach the same list, but not at the same moment. I still use the strict number, because I need it to find gaps and because one conversation rarely needs more than one writer. I keep the Snowflake ID as the name of the message.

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

**Inbox rows:** A common design also writes one inbox row per recipient, and the report describes it. I know both versions.

- **With an inbox:** Each message in a DM or small channel adds one row `(user_id, inbox_seq, conversation_id, message_id)` per recipient. A device that reconnects asks for everything after its cursor in one query. The cost is one write per member.
- **Without an inbox:** The device compares 200 conversation heads, as described next. A post stays one write.
- **In both cases:** I never store a copy per session or per device. Three devices would triple the rows, and a read on one device would need three deletes. There is one inbox per user and one cursor per device. When the user reads a message, the shared read position clears it on all devices.

I start without the inbox. If the interviewer prefers it, I write inbox rows only for DMs and small channels, and large channels keep their own cursor.

After a reconnect, the device calls sync. The server reads the user's 200 conversations from one user shard and reads their heads from a cache. The device then picks one of three actions per conversation:

- **No change:** It does nothing.
- **Small gap, up to about 200 events:** It fetches the missing events.
- **Large gap:** It drops the local window and loads the newest 50 messages. Older pages load when the user scrolls.

The visible channel is fetched first, and the others load on demand. A month offline therefore costs about the same as a day offline.

The read update takes the larger of the old and new values, so a late update from one device cannot move the cursor back. The user service then sends a `read` event to the user's other devices.

### 3. Fan-out, from a direct message to a very large channel

There are three ways to store and deliver:

| Design | Good | Bad |
|---|---|---|
| Write a copy to an inbox per member | Reads are simple. | One post in a large channel makes 100,000 writes. |
| Store once and let devices poll | Writes are cheap. | Polling is slow or wasteful. |
| Store once and push live events | It has one write and low latency. | It needs routing state and gap repair. |

I choose the third design for storage at every size. Only the live topic changes with the size.

**Per user or per channel:**

| | One topic per user | One topic per channel |
|---|---|---|
| Publishes for a message with $n$ members | $n$ | 1 |
| Subscriptions | One per online user on a gateway | One for each pair of gateway and channel with a member there |
| Fits | DMs and small channels | Large channels |

A post in a channel with 10,000 members would need 10,000 publishes on user topics. On a channel topic it needs one publish and at most 270 copies, one per gateway. A DM is the opposite case. It needs two publishes, and a topic for each of millions of quiet DMs would be wasted state.

The report quotes a switch at about 25 members. The reason matters more than the number. I switch where the extra publishes cost more than the extra subscriptions, and I find that point with a load test. I use two limits, for example up at 30 and down at 20, so that a channel near the limit does not flip back and forth.

**Can everything be pull:** No. With a pull model the client must ask again and again. If 18M sockets ask every 2 seconds, the service gets 9 million requests per second, while only 69,000 events per second exist. The average wait is still one second. For DMs and small channels I push the whole message. In a large channel I push a small signal, and the device pulls the text when the user opens the channel. That is the useful part of pull.

**Redis Pub/Sub or Kafka:** The interviewer may not know Redis Pub/Sub, so I say in one line what it does. A server publishes to a named topic, and every server that is connected and subscribed at that moment gets a copy.

| | Redis Pub/Sub | Kafka |
|---|---|---|
| Delay | Very low | Somewhat higher |
| Subscriber is away | The message is lost | The message stays, and the consumer continues from its offset |
| Topics | It handles many short-lived topics | It suits a limited number of partitions |
| Fits | The live step to the gateways | The change log, notifications, search and archive |

I use both roles. The event log is Kafka or a similar log, because several consumers need replay. The live routers work like Redis Pub/Sub. They may lose an event, because the database holds the truth and devices repair gaps.

**Every gateway or only some:** Sending each event to all gateways needs no map. It would make 69k x 270 = 18.6 million copies per second, and most of them would find no member. I keep a map from topic to gateways, so an event reaches only gateways with a recipient. With 20 online devices per event, that is at most 1.4 million copies per second.

**Routing state:** Routers own topics through consistent hashing. A gateway subscribes to the topic of each connected user, and to each large channel when its first local member connects. I assume that 30 of a user's 200 conversations are above the limit. An upper bound is then 18M sockets x 30 = 540M entries. At 50 bytes each this is 27 GB, or about 450 MB on each of 60 routers. Subscriptions hold only live state, so they can be rebuilt.

**Two-step fan-out:** For a channel with 100,000 members, the router sends at most 270 copies. The gateways then write to 75,000 sockets, which is about 280 each. No single server does 75,000 sends.

**Full event or light event:** Only devices that have the channel open need the text at once. The device reports this with `focus`. Other devices get an `activity` event of about 100 bytes, merged to at most one per second per channel. If 5% of the 75,000 sockets have the channel open, the traffic is 3,750 x 1 KB + 71,250 x 100 bytes. That is about 11 MB and not 75 MB. The light event still carries `msg_no`, so the sidebar can turn bold. A jump in `event_seq` on a light event is expected, so the device fetches the missing events only when the user opens the channel.

**Read spike:** Many users may open the same channel after an announcement. The service caches the newest 100 messages. One request per server fills an empty cache entry, and the others wait for it.

**Write limit:** One conversation has one row lock, so its write rate has a limit. I would load test it. Human conversation is far below hundreds of posts per second, and a slow mode limits bots and floods.

**At 1,000,000 members:** Treat the channel as a broadcast. Restrict who can post, sample or drop typing and presence, send only light events, and page the member list. The storage model does not change.

### 4. Sharding

| Shard key | Good | Bad |
|---|---|---|
| `workspace_id` | A whole company is on one shard, and queries across channels are easy. | A very large company overloads one shard. |
| `conversation_id` | Load spreads well, and one send stays on one shard. | A question about one user touches many shards. |
| `user_id` | One user's view is on one shard. | A channel message must be copied or gathered. |

I use `conversation_id` for messages and `user_id` for personal state. The `workspace_id` stays in every key and filters inside the shard. The `user_to_channels` copy fixes the weak point of the first choice, at the cost of a short delay.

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

The red number counts DMs and mentions only. For a named mention, the notification service writes one `mention` row with a deterministic key, so a replay cannot count it twice. A mention of the whole channel writes one marker on the conversation, and the sync call merges it at read time. The number stops at 99, because an exact large number has little value.

### 6. Notifications

The notification service reads the event log and applies rules in this order: membership, mute state, notification level, mention or DM, and quiet hours. For a normal post it loads only members with the "all messages" setting, through an index on that field. It does not scan 100,000 rows.

**Avoid a useless alert:** If the user is active on a desktop, the phone alert waits for about 30 seconds. The worker checks `last_read_msg_no` again just before it sends. If the user has read the message, the alert is dropped. If no device is active, it sends at once.

**Duplicates:** The job key is `(message_id, user_id, device_id)`. A worker claims the key before it sends. It can still crash after the provider accepts the push, so a rare second alert is possible. The push carries a collapse identifier for the message, which lets the phone replace the first alert.

**Whole-channel alerts:** Only allowed roles may alert a channel above a set size, and the app asks for confirmation. The service splits the members into chunks of 1,000 and paces them. For example, 100,000 alerts over 60 seconds is about 1,700 per second. DM alerts use a separate queue, so this work cannot delay them.

**Bad tokens:** When a provider says that a token is invalid, the worker deletes it. Push text can hide the message body when a workspace requires that.

### 7. Presence and typing

These signals are short-lived, so they never touch the database. With a heartbeat every 30 seconds, 18M sockets make 600,000 heartbeats per second. Writing each one would be a large and useless load. The gateway keeps heartbeats local and writes to a shared presence store only when a user connects or disconnects.

A gateway can die without writing the disconnect. Each presence entry therefore names its gateway, and each gateway renews one lease of its own. When the lease ends, all entries of that gateway count as offline. That is 270 leases and not 18 million timers.

A device subscribes only to the presence of users on its screen. Typing events are dropped first under load.

### 8. Workspace isolation and permissions

Strict isolation separates a workplace product from a consumer chat, and the report says that missing it is a common failure. I use several layers.

- **Token:** A token is valid for one workspace. The API gateway reads the workspace from the token and compares it with the resource on every call.
- **Rows:** Each table, key and index has `workspace_id`. Row-level security in the database adds a second check. The service sets the workspace for the transaction, and the database hides all other rows even when a query forgets the filter.
- **Topics and caches:** Cache keys, topics and file paths start with the workspace ID.
- **Fair share:** Each workspace has its own limits for API calls, posts, uploads and alerts. A script in one company then cannot slow down the others.
- **Encryption:** All traffic uses TLS. Messages and files are encrypted on disk, and a large customer can have its own key.
- **Answer to a wrong ID:** The service says "not found" for a channel of another workspace, so the answer does not reveal that the channel exists.
- **Test:** Automated tests call every endpoint with the token of one workspace and the IDs of another.

Inside a workspace, the conversation shard checks membership on every send and history read. A removal is a normal event in the log. The router and gateways process it and end the subscription for that user. Live push can lag by a short time, so gateways also refresh memberships with a version check. The removed user's device deletes its local copy of a private channel.

### 9. Files and deletion

**Upload:** The device asks for a file ID and sends the bytes straight to object storage with a short-lived address. The message service never carries file bytes. A worker scans the file and makes a preview, and other members can open it only after the scan. The message holds the `file_id`.

**Download:** The service checks membership first and then returns an address that ends after a few minutes. A copied link therefore stops working, and a former member cannot get a new one.

**Deleting a message:** The transaction clears the text, sets the deleted flag, raises the version and adds a `deleted` event. Event rows hold only the message ID and version, so no old text stays in the log of events. Devices that are online remove the message when the event arrives. A device that was offline finds the event when it catches up.

**Other copies:** The same event starts the cleanup of the recent-message cache, the search index, the file and its previews, and waiting phone alerts. A phone alert that was already shown can only be replaced by a new one, and a screenshot is outside our control. The database change log and the event log keep old rows until their retention ends, so that time must be short and stated in the policy.

**Legal hold:** A workspace can require that messages are kept. A delete then hides the message from users, and the text moves to a store that only authorized staff of that customer can read.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Store once, push live events | Large channels stay cheap to write. | Devices need gap repair. | A small product could write per-user inboxes. |
| User topics for small conversations, channel topics for large ones | Each size uses the cheaper live path. | Two paths must be tested, and a channel can change sides. | If almost all channels are small, user topics alone are simpler. |
| Strict number from one leader | Gaps are easy to find, and all devices agree. | One conversation has a limited write rate. | If the interviewer accepts loose order and wants several writers, sort by Snowflake ID. |
| Relational shards | One local transaction covers the counter, message and event. | We must run the partition map. | A wide-column store fits if writes grow far beyond one row lock per conversation. |
| Relay from the change log | No acknowledged event is lost. | It adds some milliseconds. | A direct send after commit can be added as a faster hint, because devices drop repeats. |
| HTTPS for sends | Retries, limits and errors are standard. | It costs one more request path. | Sends can use the socket if mobile latency matters more. |
| Light events for closed channels | It cuts traffic by about 7 times in the example. | Opening a channel may need a fetch. | Small channels can always get full events. |
| One home region per workspace | It gives a simple order. | Distant users wait longer to send. | Place the workspace near most of its users. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A gateway dies | About 67,000 sockets drop (18M / 270). | Gateways hold no message state, so any other gateway can take over. Devices reconnect after a random delay and send their last `event_seq`, and then they fetch what they missed. |
| Many gateways restart | All devices reconnect together. | Deploys drain slowly. Devices wait a random time between 0 and a limit that doubles from 1 second up to 60 seconds. With 18M devices over 15 minutes, there are 20,000 syncs per second and 4M cached heads per second. |
| A router dies | Live events stop for its conversations. | Its hash range moves, gateways subscribe again, and devices repair gaps. |
| A database primary dies | Sends to that shard fail for a short time. | The synchronous copy takes over. Devices keep unsent messages and retry with the same keys. With an asynchronous copy, writes are faster, but the last messages could be missing after the switch. |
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
- **Isolation:** Alert on every request whose token and resource belong to different workspaces.
- **Notifications:** Track delay, duplicates, and alerts that were sent after the message was read.
- **Synthetic check:** Test accounts in each region send a message every minute and confirm its arrival on two devices.

**Follow-ups:**

The numbers match the list in `question.md`. The first seven come from the report.

1. **User data apart from message data:** The load, the shard key, the failure risk and the retention rules differ. A hot channel must not stop sign-in.
2. **One pull model:** No, because clients would have to refresh all the time. Push the message in DMs and small channels. In large channels, push a small signal and let the device pull the text when the user opens the channel.
3. **Switch of the fan-out:** Use user topics while the member count is small and a channel topic when publishes per post become the larger cost. People quote about 25 members. A load test sets the real value, and two limits prevent flipping.
4. **Redis Pub/Sub or Kafka:** Use a log such as Kafka where consumers need replay, and a light publish step for the gateways. Keep a map from topic to gateways, because sending to all 270 would create 18.6 million copies per second.
5. **Schema:** `channel_to_users` answers who is in a channel, and `user_to_channels` answers which channels a user has. Messages are sharded by `conversation_id`, and `workspace_id` is in every key and index.
6. **Same moment:** A Snowflake ID gives a loose order that all devices reach in the end. For strict order, one leader per shard numbers the events, and the price is a limited write rate per conversation.
7. **Reconnect and missed messages:** The client waits with backoff and jitter, connects to any gateway and sends its last number. The server returns the events after it. A database replica takes over, and unsent messages are retried with the same keys.
8. **Retry or crash:** The unique `client_msg_id` removes repeats. The event is in the same transaction as the message, so the relay finds it after a crash.
9. **Catch-up:** A short gap loads the missing events. A long gap loads the newest page and leaves the rest for scrolling.
10. **Large channels:** At 100,000 members, use one stored copy, two-step fan-out and light events. At 1,000,000, also restrict posting and remove presence and typing.
11. **Hot or full shard:** Move logical partitions with a snapshot, a log replay, a short write block and a versioned map.
12. **No alert after reading:** Wait while a desktop is active, and check the read position again before the send.
13. **Alert everybody:** Require a role and a confirmation, store one marker, pace the pushes and keep DMs in another queue.
14. **Unread without many writes:** Compare the head of the conversation with the user's read position.
15. **Region loss:** The second region takes over with a higher epoch, and devices reload and resend recent messages.
16. **Deleted message with a file:** The delete event clears the row, cache, search index, file, previews and waiting alerts. Logs and backups keep old data until their retention ends, and a legal hold changes the rule.
17. **Extensions:** Search reads the event log into an index, and it filters by workspace and membership at query time. Threads use `thread_root_id` with their own read position.
18. **EM plan:** Use four areas with clear contracts: messaging core, real-time delivery, notifications and clients. Release DMs first, then small channels, then large ones. Test with internal users, compare the new path with the log, and set a size limit that rises only after each load test. Agree on the service level and the on-call owner before each stage.

**What a strong answer shows at each level:**

The source shows no level. This section is a coaching estimate.

- **Mid level:** The candidate designs DMs and channels with a socket layer, a message store and push. They draw the two membership tables and put the workspace in every key. They use a message ID for retries and need prompts to find gaps and large-channel problems.
- **Senior:** The candidate separates durable storage from live delivery. They define the order, explain catch-up and defend the shard key with numbers. They raise several devices, isolation and the large-channel cost without a hint, and they can defend the switch from user topics to channel topics.
- **Staff:** The candidate also covers partition moves, reconnect storms, epochs after a region failure, isolation of large customers, and cost. They state what the system does not promise.
- **EM:** The candidate shows the same core design with less detail. They add team boundaries, a release plan, staffing risks, service levels and how to decide what to cut.
