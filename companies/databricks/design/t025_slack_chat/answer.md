# t025: Slack-like chat system with message and conversation deletion, design answer

The source gives no scale. Every number here is an assumption made for practice, so say your own numbers aloud and confirm them.

**Main idea:** Treat a delete as an ordinary numbered change in the conversation. Every change gets the next sequence number under one row lock. A client asks for the changes after its last number, so online and offline clients learn about deletes through the same call. A conversation delete is one small write that every read checks.

**A plan for 60 minutes:** Spend 8 minutes on scope, 4 on numbers, 8 on the API and tables, 8 on the send and read paths, 25 on deletion and the cache, and 7 on failures and a summary. If the interviewer wants only the core flows, skip the numbers.

**Clarify:**

Ask these five questions first. They decide most of the design.

| Question | Choice here |
|---|---|
| Does deletion mean "for everyone" or "for me"? | It means for everyone, for messages and for conversations. |
| Who may delete what? | The author or an admin deletes a message. Any participant deletes a DM or group DM. An owner or admin deletes a channel. |
| How fast must a new message or a delete appear? | A few seconds are fine, so polling works at launch. |
| Must the bytes be erased, and is there a legal hold? | Content is hidden at once and erased later. A legal hold is a named exception. |
| Which part should I go deep on? | I propose deletion first, then the cache, then scaling. |

Then state the priority aloud: "I will keep basic chat simple and spend most of the time on correct deletion for online and offline users."

I also state what the system promises:

- An acknowledged message is durable, and all clients see the same order inside one conversation.
- One second after a delete is acknowledged, no server read returns the message content. File links that were already issued are an exception, and they expire within 5 minutes.
- A client removes its local copy at its next successful sync. A device that never reconnects keeps its copy, and no server design can change that.

**Scale:**

One day has 86,400 seconds.

| Quantity | Arithmetic | Result |
|---|---|---|
| Messages | 10M users x 40 | 400M per day |
| Send rate | 400M / 86,400, then x 5 | 4.6k/s average, 23k/s peak |
| Message deletes | 1% of the sends | 4M per day, 230/s peak |
| Conversation deletes | 100k / 86,400 | 1.2/s average |
| Message storage | 400M x 1 KB = 400 GB per day | 146 TB per year, 438 TB with three copies |
| Message tombstones | 4M x 100 bytes = 400 MB per day | 36 GB for 90 days |
| History opens | 10M x 30 = 300M per day | 3.5k/s average, 17k/s peak |
| Database shards | 23k / 1,000 writes per shard = 23 | Start with 32 |

These numbers give two conclusions:

- **Deletes are rare, so correctness matters more than speed:** I can afford a row lock and a primary read on this path.
- **The cache is optional at first:** 17k opens per second over 32 shards is about 540 per shard. The cache lowers latency and protects hot channels.

Now compare polling with a push channel. An open conversation is polled every 5 seconds, and the conversation list is polled every 60 seconds.

| Users online | Open-conversation polls | List polls x 200 heads each |
|---|---|---|
| 100,000 | 20k/s | 1.7k/s, or 333k heads/s |
| 3,000,000 | 600k/s | 50k/s, or 10M heads/s |

Polling is reasonable at 100,000 users online. The table counts one polling device per user, so 1.5 devices raise each number by half. At 3 million it wastes too much work, so I add a push channel there. The sync call stays the same, so this change does not touch the deletion logic.

**API:**

```text
POST   /v1/conversations                      {type, name?, member_ids}
POST   /v1/messages                           {recipient_ids, client_msg_id, text}
                                              finds or creates the DM or group, then sends
POST   /v1/conversations/{cid}/messages       {client_msg_id, text, thread_root_id?}
                                              -> 201 {message_id, seq} | 410 conversation_deleted
GET    /v1/conversations/{cid}/messages?before={seq}&limit=50
                                              -> {messages, as_of_seq}
PATCH  /v1/conversations/{cid}/messages/{mid} {text} -> 200 {seq} | 410 message_deleted
DELETE /v1/conversations/{cid}/messages/{mid} -> 200 {seq}
DELETE /v1/conversations/{cid}                -> 200 {seq}
GET    /v1/conversations/{cid}/changes?after={seq}&limit=200
                                              -> {changes, next_after, has_more}
                                               | 410 conversation_deleted | 409 reset_required
GET    /v1/sync                               -> {conversations: [{cid, head_seq}], complete}
```

- The server takes the user identity from the session. It never trusts a sender field in the body.
- `client_msg_id` makes a send safe to retry.
- Both deletes are idempotent. A second call returns the first result and creates no new change.
- A 410 tells the client to erase its local copy of the message or the conversation.
- A 403 on a read also erases the local conversation, because the user has lost access. A 403 on a write means only that this action is not allowed, for example when a user tries to delete another person's message. The client then undoes the action and keeps its data.

**Data model:**

```sql
-- Conversation shard: every row here is placed by conversation_id.
conversation(
  conversation_id PK, workspace_id, type, name,
  head_seq        BIGINT,        -- number of the newest change
  min_sync_seq    BIGINT,        -- older cursors must reset
  deleted_at, deleted_by         -- NULL while the conversation is active
)
member(conversation_id, user_id, role, joined_at,  PK(conversation_id, user_id))
message(
  conversation_id, message_id, sender_id, client_msg_id, thread_root_id,
  body,                          -- cleared when the message is deleted
  created_seq     BIGINT,        -- display order, never changes
  changed_seq     BIGINT,        -- last change: create, edit or delete
  created_at, deleted_at, deleted_by,
  PK(conversation_id, message_id),
  UNIQUE(conversation_id, sender_id, client_msg_id),
  INDEX(conversation_id, changed_seq),
  INDEX(conversation_id, created_seq)
)
outbox(conversation_id, seq, type, message_id)     -- same transaction as the change

-- User shard: placed by user_id.
user_conversation(user_id, conversation_id, last_read_seq)

-- Placed by dm_key, a hash of the sorted member ids.
dm_lookup(dm_key PK, conversation_id)
```

Four choices need a reason:

- **Relational shards:** One send or delete changes a few rows that share `conversation_id`. A local transaction covers them all.
- **Two sequence fields:** `created_seq` fixes the display order. `changed_seq` moves to the newest number on an edit or delete, so one index scan returns everything that a client missed.
- **No separate event table for clients:** A message that was created, edited and deleted during an absence arrives once, as a tombstone.
- **A tombstone in place of a removed row:** A missing row cannot tell an offline client that something was deleted. The tombstone also keeps `client_msg_id`, so a late retry cannot bring the message back.

**Architecture:**

```text
 client --HTTPS--> [load balancer] --> [chat service, stateless]
   ^                                      |             |
   |                              one transaction    [shared cache]
   |                                      v           recent pages, heads
   |                            [conversation shards]
   |                                      |
   |                                   outbox
   |                                      v
   |                                  [relay] --> [event log, keyed by conversation_id]
   |                                                 |        |         |          |
   |                                                 v        v         v          v
   +---- hints (added at large scale) ------ [gateways]  [cache    [search,   [purge
                                                          heads]    alerts]    worker]
```

**Send path:**

1. The client creates `client_msg_id`, shows the message as pending and calls the send API.
2. The service locks the conversation row. If `deleted_at` is set, it returns 410.
3. It checks membership. If the `client_msg_id` already exists, it returns the stored result.
4. It takes `seq = head_seq + 1`, inserts the message and the outbox row, updates `head_seq` and commits.
5. It returns 201. Other clients find the new number through a poll or a hint.

**Read path:** The service reads the conversation row and the member row from the primary. It then returns the newest 50 live messages with `as_of_seq`. Older pages use `before={created_seq}`, so new messages do not shift the pages.

**Deep dives:**

### 1. Delete one message

The transaction does the following:

```text
lock the conversation row
if the conversation is deleted      -> 410
if the caller is not author/admin   -> 403
if the message is already deleted   -> 200 with its old changed_seq
seq = head_seq + 1
message: deleted_at = now, deleted_by = caller, body = NULL, changed_seq = seq
conversation: head_seq = seq
outbox: (cid, seq, message_deleted, message_id)
commit
```

Delete is a final state. An edit that arrives later gets a 410, and an edit that arrived earlier is covered by the delete. Clients follow one rule for each message: apply a change only if its `changed_seq` is higher than the local one.

A thread root with replies shows a "message deleted" line, so the replies keep their place. Any other deleted message is not shown. Unread counts use live messages only, so a deleted message cannot leave a permanent unread mark.

### 2. Delete a whole conversation

A simple design would delete every message and every member row in the request. A channel can have millions of messages and 100,000 members, so that request could fail halfway. Some users would then see the conversation, and others would not.

I split the work into a decision and a cleanup:

1. **Decision, in the request:** One transaction locks the conversation row, sets `deleted_at` and `deleted_by`, raises `head_seq` and writes an outbox row. The conversation is now gone for everyone, because sends, history, changes and search all check this row.
2. **Cleanup, in the background:** Workers remove the `user_conversation` rows and the search entries at once. After 7 days, they erase the files and the messages, so an admin can still restore the conversation before then.

The cost of the decision does not depend on the size of the conversation. The cleanup can be slow or can repeat, because no reader depends on it. Removing 5 million messages in batches of 1,000 takes 5,000 batches. At 20 batches per second this is about 4 minutes.

**A new chat with the same people:** Ana may delete her DM with Ben and then write to him again. `dm_lookup` still points to the deleted conversation. The service creates a new conversation and swaps the pointer with a compare-and-set, so two parallel attempts agree on one winner. The new conversation has a new ID and an empty history.

### 3. Ana deletes while Ben is sending

Both operations lock the same conversation row, so the database runs them one after the other. The commit order decides. Client clocks are never used.

| Commit order | Server result | Ben's client | Ana's client |
|---|---|---|---|
| Delete, then send | The send finds `deleted_at` and returns 410. No message is stored. | It removes the conversation and says who deleted it. It keeps the text as a local draft that he can copy. | The conversation is gone. |
| Send, then delete | The message is stored as change 41, and the delete is change 42. | The message shows as sent, and then the conversation disappears. | The conversation is gone, and Ben's message never returns. |
| Send commits, its reply is lost, then the delete commits | Ben's retry checks the conversation first and gets 410. | It behaves as in the first row. | The conversation is gone. |

The final state is the same in every row. The conversation is deleted, and no message exists outside it. Without the lock, Ben's service could check the state, Ana's delete could commit, and Ben's insert could then add a message to a deleted conversation.

The same rule covers one message. If Ben edits a message while an admin deletes it, the message ends as deleted in both orders. If a user deletes a message that is still being sent, the client waits for the 201 and then calls delete.

### 4. A delete for an online user

**With polling (launch):** The client polls `changes` for the open conversation every 5 seconds. A message tombstone or a 410 arrives in the next answer. The conversation list is refreshed every 60 seconds. If the user clicks a deleted conversation before that, the open call returns 410, so the content does not load again.

**With hints (large scale):** The client holds a WebSocket to a gateway. The relay sends a small hint after the commit, such as `{cid, seq, type, message_id}`.

- For `conversation_deleted`, the client drops the conversation at once and makes no call back. This avoids 45,000 calls when a channel with 100,000 members is deleted (30% online x 1.5 devices).
- For `message_deleted`, the client applies the hint if `seq` is its cursor plus one. If there is a gap, it calls `changes`.

A hint can be lost, and that is safe. The client still polls the list every 10 minutes and after each reconnect. The hint improves speed, and the sync call gives correctness.

I would not spend more time on sockets unless the interviewer asks. The round is about deletion.

### 5. A delete for an offline user

The client stores a cursor for each conversation, which is the highest `seq` that it has applied. On reconnect it runs this flow before it shows cached content:

```text
list = GET /v1/sync                       # must have complete = true
for each local conversation missing from list:
    r = GET /v1/conversations/{cid}/changes?after=cursor
    if r is 410, 403 or 404: erase the local conversation
for each conversation in list with head_seq > cursor:
    loop: r = GET .../changes?after=cursor
        410            -> erase the local conversation
        409 reset      -> erase the local messages, load the newest page
        200            -> apply the changes and save the cursor in one local transaction
    until has_more is false
send the queued messages with their old client_msg_id
```

These details make the flow correct:

- **Missing means "check":** `user_conversation` is a copy that can lag, so the client confirms before it erases. A partial list never erases anything.
- **Deletes come before sends:** A queued message to a deleted conversation gets 410 and becomes a draft.
- **An unknown tombstone is kept:** An old history page can arrive after the tombstone. The client stores the tombstone even for a message that it has never seen, so the late page cannot show it.
- **The cursor and the data are saved together:** A crash in the middle repeats some changes, and repeated changes have no effect.

**A very long absence:** Message tombstones are kept for 90 days. The purge job then raises `min_sync_seq` before it removes them. A client with an older cursor gets `reset_required` and reloads the conversation. It cannot keep a deleted message, because it drops the whole local copy. Conversation tombstones hold only IDs and dates, so I keep them permanently. At 200 bytes each this is 20 MB per day.

**Ana is offline when she deletes:** A message delete can wait in the local queue. A conversation delete needs a connection, because it would otherwise remove messages that arrived later and that she never saw.

### 6. Where the cache sits, and why it cannot bring back a deleted message

The shared cache sits between the chat service and the database. It holds these two items:

| Key | Value | Use |
|---|---|---|
| `page:{cid}` | The newest 50 messages and their `as_of_seq` | Opening a conversation |
| `head:{cid}` | `head_seq` and the deleted flag | The list in `/v1/sync` |

**Partitioning:** I partition by `conversation_id` with hash slots. Every reader of a conversation uses the same entry, and the load spreads well. Partitioning by user would copy one channel page for each member, and a delete would need to find all those copies. If 2 million conversations are active, the pages take 2M x 50 KB = 100 GB. That is 4 primaries with 25 GB each, plus 4 replicas.

**The usual bug:** A reader misses the cache and loads the page at change 50. A delete commits as change 51 and removes the cache key. The reader then writes its old page. The deleted message is visible again until the entry expires.

**The fix is a version check on every read:**

1. Read `head_seq`, `deleted_at` and the member row from the primary by key. This is needed for access control anyway.
2. If the conversation is deleted, return 410 and do not look at the page.
3. If the cached `as_of_seq` equals `head_seq`, return the cached page.
4. If it is lower, read the rows with `changed_seq > as_of_seq`, apply them to the page and write it back. If a delete leaves the page short, read more rows.

Step 1 costs about 540 small reads per shard per second at peak. In return, a stale page is always detected, and a delete does not depend on cache invalidation. I must read the primary, because a replica can lag behind the delete.

The cache write also uses a compare step, so a page with a lower `as_of_seq` never replaces a newer one. This saves work, but correctness does not depend on it.

The `head` entry has no such check, so it can be stale while the relay is behind. A sync that reads a stale head misses that change, and an offline client then keeps a deleted message until a later sync. Opening the conversation still goes through step 1, so it is always correct. The promise about the next successful sync therefore holds only when the relay has caught up. If the promise must always hold, the sync after a reconnect reads `head_seq` from the primary, which adds many database reads when many clients reconnect together.

### 7. What a cache miss does

1. The service has already checked the conversation row, so a deleted or forbidden conversation stops there.
2. One request per server loads the page, and the other requests for that conversation wait for it. A request that joins a load may see data that is a few milliseconds old. That is inside the promise of one second.
3. The load reads the head and the newest 50 live messages in one snapshot. It writes them with `as_of_seq` and an expiry of one hour plus a random part.
4. If the cache is down, the service reads the database under a concurrency limit. The worst case is about 540 page reads per shard per second, which I would confirm with a load test.

A miss on `head:{cid}` reads the row from the database and fills the entry only if its number is higher than the stored one.

### 8. Application memory or shared cache

| Question | Application memory | Shared cache |
|---|---|---|
| Speed | It needs no network call. | It needs one network call, often under 1 ms. |
| Copies | Each server has its own copy. | All servers share one copy per key. |
| Invalidation | A change must reach every server. | A change goes to one place. |
| Restart or deploy | The data is lost, and the server starts cold. | The data survives a service deploy. |
| Size | It is limited by one server. | It grows with more nodes. |

- **Application memory:** I use it for small data that rarely changes or may be slightly old. Examples are the shard map, workspace settings and feature flags. I also use it to share one page load between waiting requests.
- **Shared cache:** I use it for recent pages and heads. The service is stateless, so any server can handle any conversation. At 100 GB the pages do not fit in each server.
- **Hot channel:** After a big announcement, each server can keep that channel's checked page for at most one second. This stays inside the promise, and it removes most calls for one hot key.

Application memory becomes a better choice for pages if requests for one conversation always go to the same server. That design needs ownership and failover rules, so I would not start with it.

### 9. Other copies of the content

A delete is complete only when every copy is handled.

| Copy | Action |
|---|---|
| Search index | The relay removes the entry. Search also checks the live state of each result, because the index lags. |
| Files | Download links expire after 5 minutes. The service refuses new links at once. The worker erases the file soon after a message delete, and 7 days after a conversation delete. If 5 minutes is too long, downloads must pass through the service, which checks the row each time. |
| Phone alerts | The worker cancels waiting alerts and asks the phone to withdraw shown ones. This is best effort. |
| Event log | Delete events carry IDs only. Message events also carry IDs only, so the log never holds text. |
| Backups | They expire after 30 days. After a restore, the job replays the deletes before the data is served. |
| Legal hold | The delete copies the content to a separate restricted store in the same step. Users still see it as deleted. |

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Tombstones | Offline clients learn about deletes, and retries cannot restore a message. | They need storage and a purge job. | Never for synced clients. |
| One flag for a conversation delete | It is atomic and has a fixed cost. | Every read must check the flag. | A tiny app could delete the rows in one transaction. |
| Row lock per conversation | It gives one clear order and simple race rules. | One conversation has a write limit. | Split a very busy channel into threads or slow it down before giving up the order. |
| Polling first | It is simple and enough for a few seconds of delay. | It wastes work when little changes. | Add hints when users online or the latency goal grows. |
| Version check on the primary | A stale cache is always detected. | Each open needs one small database read. | Use a short lease if the primary becomes the limit. |
| Shard by `conversation_id` | Sends, deletes and changes stay on one shard. | The user's list needs a second copy. | Shard by user only for an inbox product such as email. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The service dies before the commit. | Nothing changed. | The client retries the delete or the send. |
| The service dies after the commit. | The delete is done, but the reply is lost. | The retry returns the first result. The outbox row still reaches the relay. |
| The relay is behind. | Hints, search cleanup and heads are late. | Alert on the age of the oldest outbox row. Opening a conversation stays correct. |
| The cache fails. | Reads become slower. | Read the database with a concurrency limit, and refill slowly. |
| A database primary fails. | One shard refuses writes for a short time. | A synchronous copy takes over, so no acknowledged delete is lost. |
| Many clients reconnect together. | Sync calls rise. 3M users over 10 minutes is 5k calls and 1M cached heads per second. | Clients add a random delay and sync the visible conversation first. |
| The purge job stops halfway. | Hidden content stays on disk longer. | The job continues from its last batch. Alert when content passes its erase date. |

Watch these signals:

- **Delete delay:** Measure the time from the commit to the client's removal at p50 and p99, for online users and after a reconnect.
- **Deleted content served:** A test account deletes messages and conversations every minute. It then reads history, search and file links from another account. Any hit pages the on-call engineer.
- **Sync health:** Track 410 answers, resets, and the difference between client cursors and heads.
- **Cache:** Track the hit rate, the rate of stale pages found by the version check, and the load on the busiest partition.
- **Lock waits:** Track the wait time on the conversation row, and list the busiest conversations.

**Follow-ups:**

1. **Ana deletes while Ben sends:** The row lock orders them. A send after the delete gets 410, and Ben keeps a draft. A send before the delete is stored and then disappears with the conversation.
2. **Offline client:** It fetches the list, confirms missing conversations, and reads the changes after its cursor. Tombstones and 410 answers remove local data. A very old cursor causes a reset.
3. **Online client:** It sees the delete in the next poll. At large scale a hint arrives in well under a second, and the poll repairs lost hints.
4. **Cache place and partitions:** The cache sits between the service and the database, and it is partitioned by `conversation_id`.
5. **Cache miss:** Check the conversation row first, let one request load the page, and store it with its version.
6. **Application memory or shared cache:** Keep small, slow-changing data in memory. Keep conversation pages in the shared cache, because every stateless server needs them.
7. **Core-flow variant:** Skip the Scale section. Draw the tables, and walk through send, history, message delete and conversation delete on one PostgreSQL database.
8. **Messaging-app variant:** `POST /v1/messages` takes the recipients, finds the group through `dm_lookup` and sends. History uses the `created_seq` index. Deleting a chat is the conversation delete above.
9. **"Delete for me only":** Store `hidden_before_seq` in `user_conversation`. It filters one user's view and changes nothing for other people. The other devices of that user learn it in the sync answer.
10. **Undo:** The client can wait a few seconds before it sends the delete. After that, an admin restore clears `deleted_at`, raises `head_seq` and rebuilds the `user_conversation` rows from the `member` table and the search entries from the messages, because the cleanup removed both. The files are still there, because they are erased only after the 7 days. Clients then load the conversation again. If a new DM with the same people exists, the restored one becomes read-only.

**What a strong answer shows at each level:**

The source shows no level. This section is a coaching estimate.

- **Mid level:** The candidate gives clear tables and APIs, uses `deleted_at` and `deleted_by`, and explains how an online client removes a message. They need prompts for offline clients and races.
- **Senior:** The candidate asks about latency and priorities first. They use one sequence for sends and deletes, write the reconnect flow, solve the race with a transaction and find the stale cache fill without help.
- **Staff:** The candidate also covers tombstone expiry, backups, legal holds and search. They state what cannot be promised, and they show with numbers when polling stops being enough.
- **MLE in this round:** The bar is the same as for SWE. The reports say that candidates with an ML background struggle to name concrete tables, calls and data flows. Practice the send, delete and sync flows aloud with the exact field names.

**Mistakes to avoid:**

- One reported candidate failed after a long talk about WebSockets, because the interviewer wanted deletion.
- A plan that only pushes delete events to connected users ignores offline users.
- A fixed speech ignores the interviewer. Go deeper on a follow-up question, stop a topic when they ask to move on, and follow them when they change the subject.
