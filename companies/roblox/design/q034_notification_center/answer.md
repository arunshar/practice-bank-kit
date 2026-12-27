# q034: Notification center with unread counts and action items, design answer

The traffic numbers in this answer are assumptions made for practice, because the source gives none. The latency targets and the first five API shapes follow the source. Say your own numbers aloud and confirm them before you use them.

**Main idea:** Read and resolved are two separate facts, and the server owns both. The client shows a local copy with pending reads laid on top. Each user's inbox rows, counters and change number live on one shard, so one transaction keeps them in step. Live messages only tell the client to catch up, and the stored inbox is the truth.

**Suggested timing for 60 minutes:** Spend 5 to 7 minutes on requirements, 8 to 10 on the data model, 15 on the API, 10 to 15 on the architecture and 10 on deep dives. Keep the rest for questions.

**Clarify:**

| Question | Choice here |
|---|---|
| Do you want the client, the backend or both? | I start with the client contract and then design the backend behind it. |
| What marks an item as read? | Opening the item or using its button does. Loading the page does not. |
| What removes a task from the list? | The server removes it when the task is finished or canceled, or at its expiry time if it has one. |
| Can the user dismiss a required task? | No. The user can archive informational items. |
| Which items count in the badge? | Active items with no read time count. |
| How fresh must it be? | A minute is the worst case. Live updates bring it down to about two seconds. A 60-second poll plus processing time can slightly pass a minute, so a strict limit needs a 45-second poll. |
| Do devices share state? | Yes. Read and resolved state live on the server. |
| Which channels exist? | In-app comes first. Email and push run behind it. |
| How large is the largest audience? | A system announcement can reach all 400 million accounts. |

State the main rule early: "A click can mark an item as read. Only a finished task can remove it."

**Scale:**

A day has 86,400 seconds, and the peak is 5 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Inbox rows | 100M users x 10 per day / 86,400 | 11.6k/s average, 58k/s peak |
| Raw events before grouping | 3 events per row, so 3B per day | 35k/s average, 174k/s peak |
| Inbox transactions | 58k x 2.5 (insert, read, and sometimes resolve) | 145k/s peak |
| Page loads | 100M x 3 per day / 86,400 | 3.5k/s average, 17k/s peak |
| List bandwidth | 17.4k x 30 rows x 500 bytes | 260 MB/s peak |
| Count by polling | 10M connected users / 60 s | 167k/s |
| Count with live updates | 100M x 5 sessions per day / 86,400, then x 5 | 29k/s peak |
| Inbox storage | 1B rows x 500 bytes x 120 days | 60 TB for one copy, 180 TB for three |

The 120 days combine 30 active days and 90 days of history. The numbers lead to four decisions:

- **The count needs its own endpoint:** Polling makes it the busiest read. A count reply is about 200 bytes, and a list page is about 15 KB.
- **Live updates also save load:** They cut count reads from 167k/s to about 29k/s. Ten million connections at 100,000 per node need about 100 gateway nodes, plus spare nodes for failures.
- **128 shards are enough to start:** Each shard takes about 1.1k transactions per second at peak and holds about 470 GB per copy.
- **Announcements must not be copied to every inbox:** Copying one to 400M accounts writes 200 GB. At the normal peak rate of 58k/s it would take about 1.9 hours. One shared row does the same job.

**API:**

The first five calls carry the client contract.

```text
GET /api/v1/notifications/count
 -> { unread_count: 7, active_count: 12, critical_count: 1,
      generated_at: "2025-08-12T16:02:00Z", sync_token: "notif_sync_123" }

GET /api/v1/notifications?filter=active&limit=30&cursor=opaque_cursor
 -> { notifications: [ {
        notification_id: "notif_123", type: "password_expired",
        title, body, severity: "critical",
        created_at: "2025-08-12T15:45:00Z", read_at: null, resolved_at: null,
        persistence_policy: "until_resolved",
        action_item_id: "action_password_123",
        action: { label: "Update password", url: "/settings/security/password" }
      }, ... ],
      next_cursor: "cursor_2", sync_token: "notif_sync_124" }

POST /api/v1/notifications/mark-read
 Idempotency-Key: client_generated_uuid
 { notification_ids: ["notif_123", "notif_456"] }
 -> { updated: [ { notification_id, read_at }, ... ], unread_count: 5 }

POST /api/v1/account/password            (owned by the account feature)
 -> { status: "updated", resolved_action_items: ["action_password_123"],
      notification_updates: [ { notification_id: "notif_123",
                                resolved_at: "2025-08-12T16:05:00Z" } ] }

GET /api/v1/notifications/updates?since=notif_sync_124
 -> { updates: [ { notification_id: "notif_123",
                   read_at: "2025-08-12T16:03:00Z",
                   resolved_at: "2025-08-12T16:05:00Z" } ],
      unread_count: 5, active_count: 11, sync_token: "notif_sync_125" }

error -> { error: { code: "NOTIFICATION_NOT_FOUND", message, retryable: false } }
```

I add these calls and fields:

```text
POST   /api/v1/notifications/read-all    { through: sync_token }
DELETE /api/v1/notifications/{id}        archives; 409 for a required open task
GET    /api/v1/notification-preferences
PUT    /api/v1/notification-preferences  { category, channel, enabled }
GET    /api/v1/notifications/stream      SSE, resumes with Last-Event-ID
updates reply also has: critical_count, has_more
mark-read reply also has: sync_token, active_count, critical_count
```

- **No resolve call exists for clients:** The feature that owns the task reports that it is finished. A public resolve call would let a client hide a task that is still open.
- **Read-all carries a token:** The server marks only rows that changed at or before that token. An item that arrives during the tap stays unread.
- **Cursor:** The cursor encodes `(created_at, notification_id)`. New inserts at the top then cannot shift the later pages.
- **Token too old:** The server returns 410, and the client reloads the count and the first page.
- **Identity:** The server takes the user ID from the session. It never accepts one in the request.
- **Links:** The server sends relative URLs from a registered list of routes. The client refuses other targets, so a bad payload cannot send users to an outside site.

**Data model:**

All tables below except the last two are sharded by `user_id`. A sharded relational store fits, because each change touches several rows of one user in one transaction. Each shard also holds an outbox table for the change relay.

```sql
user_notifications (
  user_id, notification_id,
  category, type, severity,             -- info | warning | critical
  title_key, params, action_url, action_label,
  persistence_policy,                   -- until_resolved | until_read | until_expired
  action_item_id, required,
  dedupe_key, group_count,
  created_at, last_event_at, expires_at,
  read_at, resolved_at, archived_at,
  expired_at,                           -- set once by the sweeper
  changed_seq,
  PRIMARY KEY (user_id, notification_id)
)
INDEX  (user_id, created_at DESC, notification_id DESC)
INDEX  (user_id, changed_seq)
UNIQUE (user_id, action_item_id) WHERE action_item_id IS NOT NULL
UNIQUE (user_id, dedupe_key)     WHERE read_at IS NULL AND resolved_at IS NULL
                                   AND archived_at IS NULL AND expired_at IS NULL

user_counters    (user_id PK, unread, active, critical, seq)
processed_events (user_id, event_id, type, PRIMARY KEY (all three))   -- kept 7 days
action_items     (user_id, action_item_id, type, status, target_entity_id,
                  required, completed_at)        -- open | completed | canceled
preferences      (user_id, category, channel, enabled)
broadcast_state  (user_id, broadcast_id, read_at, archived_at)        -- written on use

deliveries  (notification_id, channel, device_id, status, attempts, lease)
broadcasts  (broadcast_id, audience_rule, starts_at, expires_at, payload, broadcast_seq)
```

`seq` is a per-user number that rises by one with every change. Each changed row stores that number in `changed_seq`. The sync token is this number in an opaque form.

| State | Fields | In active list | In badge |
|---|---|---|---|
| Unread | no read time, not resolved | Yes | Yes |
| Read, task still open | read time set, `until_resolved` | Yes | No |
| Read, informational | read time set, `until_expired` | Yes, until it expires | No |
| Read, `until_read` policy | read time set | No | No |
| Resolved | resolved time set | No, history only | No |
| Archived | archived time set, informational only | No | No |
| Expired | `expires_at` has passed | No | No, once the sweeper has set `expired_at` |

Each time field is set once and never cleared. Merging two copies of a row is then simple, because a state that is set always wins.

The per-user client store has the same three parts as the source suggests:

```text
entities: notifications_by_id
queries:  page:{filter,cursor} -> ids[], next_cursor
          count:{user} -> unread, active, critical, sync_token, status
ui:       popover_open, selected_id
overlay:  pending_reads {id -> request_id}, confirmed_resolved_items {action_item_id}
```

**Architecture:**

```text
 CLIENT
 [AppShell]--[NotificationBell]      [NotificationsPage]--[List]--[Row]--> action page
        \            |                       |                                |
         +------ [NotificationDataLayer: store, overlay, sync, retry] <-------+
                     | fetch / updates                ^ SSE events
 --------------------|--------------------------------|-----------------------------
 SERVER              v                                |
             [notification API] ---- [count cache]    |
                     |                                |
                     v                                |
   [inbox shards: rows + counters + seq + outbox] --> [change relay] --> [live gateway]
                     ^
                     |  one transaction per batch
              [inbox writer] <--- inbox topic, keyed by recipient
                     ^
                     |
 [domain services] --outbox--> [event log] --> [orchestrator: template, recipients,
 (social, account,                              preferences, rate limits]
  content, admin)                                     |
                                                      +--> push topic  --> [push workers]
                                                      +--> email topic --> [email workers]
                                                           failures --> delay topics --> DLQ
```

| Component | Job | State it owns |
|---|---|---|
| AppShell | It loads the count after sign-in and shows the bell. | None |
| NotificationBell | It shows the count, a critical mark and a short preview. | Popover open or closed |
| NotificationsPage | It has a pinned "Needs action" section and a "Recent" list. | Filter and selected tab |
| NotificationList | It renders rows and loads more. | Visible window |
| NotificationRow | It shows the text, severity, read state and action button. | Button loading state |
| NotificationDataLayer | It fetches, retries, merges and serves all the others. | Cache and request state |
| Action page | It completes the task. | Its own form |

**Write path:**

1. The comment service saves the comment and an outbox row in one transaction. A relay publishes the event, so a crash cannot lose it.
2. The orchestrator picks the template, finds the recipients and drops blocked actors. It then applies preferences.
3. It sends one message per recipient to the inbox topic, keyed by user ID.
4. The inbox writer inserts the row and updates the counters and `seq` in one transaction.
5. The change relay reads the shard's outbox and tells the live gateway. Push and email jobs run on their own topics.

**Read path, told as one story:**

1. The shell asks for the count and shows 7. If the call fails, the bell hides the number, the app keeps working, and opening the popover retries.
2. The user opens the page. The first 30 rows load, and placeholders of the same height prevent layout jumps.
3. The user opens the password item. The row looks read at once, and the badge drops.
4. The user presses "Update password" and leaves the page. The route carries `action_item_id`.
5. The password call succeeds and names the finished task. The row then leaves the list, and it leaves on other devices through the update stream.
6. If the user goes back without finishing, the row is still there and still looks read.

**Deep dives:**

### 1. Optimistic reads without a wrong badge

A simple client subtracts one from the count and adds it back after an error. This breaks when a refresh arrives in between. I keep the server snapshot untouched and compute what the user sees.

```text
shown_unread = server.unread - number of pending_reads whose server copy is unread
row_is_read  = server.read_at is set OR id is in pending_reads

on success: merge the returned rows and counts together, then drop the pending IDs
on failure: retry with the same key; after the last try drop the pending IDs
```

A rollback is then just a removal from the pending set. The client applies a snapshot only if its token is newer than the one it holds. While reads are pending, the client refreshes through `/updates`, because that reply holds rows and counts from the same moment. A plain count refresh could already include the read, and the client would subtract it twice.

| Change | Optimistic? | Reason |
|---|---|---|
| Mark as read | Yes | It is low risk, and the server corrects the count. |
| Archive an informational item | Yes, with undo | The user can bring it back. |
| Resolve a required task | No | Hiding unfinished work is a correctness bug. |

### 2. Unread count on the server

The writer locks the user's counter row first. All changes for one user then run one after another.

```sql
BEGIN;
SELECT seq FROM user_counters WHERE user_id = :u FOR UPDATE;

UPDATE user_notifications
   SET read_at = now(), changed_seq = :seq + 1
 WHERE user_id = :u AND notification_id = ANY(:ids)
   AND read_at IS NULL AND resolved_at IS NULL AND archived_at IS NULL
   AND (expires_at IS NULL OR expires_at > now())
RETURNING persistence_policy, severity;             -- n rows changed

UPDATE user_counters
   SET unread = unread - :n,
       active = active - :n_until_read,
       critical = critical - :n_until_read_critical,
       seq = :seq + 1
 WHERE user_id = :u;                                 -- skipped when n = 0
COMMIT;
```

- **Repeats are safe:** A second request changes zero rows, so it subtracts zero. The idempotency key only helps the server return the same reply.
- **Every exit adjusts the count:** Finishing, archiving or expiring an unread item must also subtract one. Many candidates forget this, and the badge then shows items that the user cannot find.
- **Expiry:** A sweeper expires rows through the same transaction. It sets `expired_at` only where that field is empty and the row is still active, so a second sweep cannot subtract twice. Until it runs, the list query already hides the row, so the badge can be high for a short time. The sweeper runs every minute, and the API also sweeps a user's expired rows when the user opens the list.
- **Repair is cheap:** A user has at most a few hundred active rows. A job recounts a sample of users daily, and it recounts any user whose list and badge disagree.
- **Cache:** The API caches the counter with its `seq`. A cache write with a lower `seq` is ignored.
- **Display:** The badge shows "99+" above 99, while the server keeps the exact number.

An alternative counts unread rows on every request. It cannot drift, and 200 rows per user make it cheap for one user. I prefer the counter because the badge is the busiest read. I would start with the direct count for a small product.

### 3. Finishing a task

The feature that owns the task is the authority. The account service changes the password, closes the task and writes an outbox event in one transaction. The inbox writer consumes `action_item.completed`, sets `resolved_at` on the matching row and adjusts the counters.

Three races need an answer:

- **The reply is faster than the inbox:** The account service knows at once that the task is done, but the inbox learns a moment later. The account service therefore also makes one short direct call to the inbox. The outbox event covers the case where that call fails.
- **A refresh brings the row back:** The client remembers the finished task IDs that the server confirmed. It hides those rows until the inbox reports them as resolved.
- **"Finished" arrives before "created":** Both events use the user ID as their key, but they can come from different topics. The writer saves the task status in `action_items` even when no row exists. A late "created" event then finds a finished task and inserts nothing.

A password that expires again next quarter gets a new `action_item_id`. The old finished task cannot hide the new one.

### 4. Live updates

I choose SSE because notifications flow in one direction and reads already use normal HTTP calls. SSE runs over plain HTTP, and the browser reconnects by itself. WebSocket is the better choice when the app already holds one open for chat or presence, and notifications can then share it.

```text
id: 4125
event: notification.created      (also notification.read, notification.resolved)
data: { seq: 4125, rows: [...], unread: 6, active: 13, critical: 1 }
```

- **Gap check:** The client applies an event only when its number is the next one. Otherwise it calls `/updates`. The gateway may therefore drop messages without harm.
- **Reconnect:** The client sends the last number it saw. It waits a random time first, because a gateway restart would otherwise bring 100,000 clients back in one second. The browser's built-in reconnect uses a fixed delay, so the server sends each client a different `retry` value.
- **Routing:** The gateway keeps a map from user to nodes in Redis with a short expiry. A user with no entry is offline, and nothing more is needed.
- **Tabs:** One tab holds the connection and shares events with the others. This saves connections.
- **Fallback:** If the stream fails, the client polls every 60 seconds, on focus and on route changes. Polls get random jitter.

Consistency across devices follows from the same rules. Device A marks an item as read, and `seq` rises. Device B gets the event or finds the change at its next refresh. If device B acts on an old row, it accepts a 404 or an "already resolved" reply as success and syncs.

### 5. Fan-out on write or on read

| Audience | Choice | Reason |
|---|---|---|
| One or a few users (comment, follow, task) | Write one row per recipient | Reads stay fast, and each user has their own state. |
| Followers of a large creator | Write in paced chunks, active users first | Each user needs a row, but not at the same second. |
| Everyone (system announcement) | Keep one row and merge it at read time | It avoids 400M writes for users who may never return. |

A chunk holds 1,000 recipients. A worker leases a chunk and marks it done at the end. If the worker dies, another one repeats the chunk, and `processed_events` removes the repeats.

For announcements, the API loads the short list of active broadcasts from a cache and keeps those that match the user. The badge adds the matching ones that the user has not read:

```text
unread_count = user_counters.unread + matching active broadcasts without a read record
```

Reading one writes a `broadcast_state` row and raises the user's `seq`. The sync token holds two numbers, one for the user and one for broadcasts. The gateway tells connected clients to refresh, spread over a few minutes.

A required task for everyone, such as accepting new terms, still needs per-user state. I create that row when the user next signs in.

### 6. Duplicates and grouping

| Where a repeat enters | Guard |
|---|---|
| The producer's relay publishes twice | The event ID stays the same. |
| The inbox writer crashes after its commit | An insert into `processed_events` fails on the repeat, and the writer skips it. |
| The client retries a read | The update needs `read_at IS NULL`. |
| A push worker crashes after the provider accepted | A collapse ID lets the phone replace the first alert. |

The key is `event_id + recipient_id + type`. Processing is at least once, and the visible inbox effect happens once. Outside providers cannot give the same promise, and I say so.

Grouping uses the server's `dedupe_key`, and the client never compares titles.

- **Social:** The key is type plus target, such as likes on `post_88`. The row holds a count and a few recent actor IDs. A new like joins the unread group.
- **After a read:** The next like starts a new row, because the partial unique index covers only unread rows. A read time therefore never has to be cleared.
- **Tasks:** One open row exists per task. A reminder updates its text and `last_event_at`. It does not make the row unread again, because the pinned section and critical mark already keep it visible.

### 7. Storms

If a post gets 50,000 likes in an hour, that is 14 per second for one author. A viral post with 1 million likes in 10 minutes gives 1,667 per second, and those would all lock the same counter row. The writer collects likes per group for 5 seconds and commits once with all their event IDs. The author gets one row, and push alerts go out at growing intervals.

Other limits protect the system and the user:

- A cap per actor stops one account from flooding others.
- A cap per recipient and category turns extra pushes into in-app rows only.
- Critical, normal and bulk messages use separate topics and workers. A campaign cannot delay a security alert.
- When lag grows, the system pauses bulk work first. It then delays social items. Security items keep reserved capacity.

### 8. Preferences and other channels

The orchestrator checks preferences early to avoid useless work. Push and email workers check again just before sending, because the user may have opted out while the job waited. If the in-app channel is off for a category, no inbox row is written, so the badge stays right. Required security tasks ignore that switch, and the settings page shows this.

Failed sends move to delay topics of 10 seconds, 1 minute, 10 minutes and 1 hour, with random jitter. Permanent errors, such as an invalid device token, are not retried. After the last attempt, a job goes to a dead letter queue (DLQ) with its error. A push carries the absolute unread count, so a lost push cannot leave the app icon wrong by one.

Many players on this kind of platform are young. I would ask which age and parental rules apply to social alerts and outside channels. Push text should leave out private details.

### 9. Accessibility and tests

- The bell's label reads "7 unread notifications, 1 critical". A polite live region announces changes, at most once every few seconds.
- Critical rows carry an icon and the word "Critical" as well as a color.
- Each row is a list item with a real link and button. After a row disappears, focus moves to the next row.
- Relative times such as "5 minutes ago" also expose the exact time.

| Test | What it proves |
|---|---|
| Read a required task | It stays in the list, and the badge drops by one. |
| Finish an unread task | The row leaves, and unread and active both drop by one. |
| Send the same bulk read twice | The count changes once. |
| Fail a read after a newer snapshot arrived | The count returns to the server value. |
| Send events 5 and 7 without 6 | The client calls `/updates`. |
| Shuffle and repeat random events (property test) | The final state is the same, and the counters equal a recount. |
| Fail, delay and stale-load the count | The app still works, and the bell shows no false number. |
| Use only a keyboard and a screen reader | Every action works, and the labels are correct. |

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Stored counter | Badge reads are very fast. | Every state change must adjust it. | A small product can count rows directly. |
| One shard per user | One transaction covers rows, counters and `seq`. | Admin queries across users need a separate copy. | It stays, because user queries dominate. |
| SSE with polling as backup | It is simple and one-way. | It holds many open connections. | I share a WebSocket if the app already has one. |
| Polling only | It needs no gateway. | It costs 167k count reads per second and is slower. | It is the right first release. |
| Mark as read on open | The state means that the user looked. | The badge falls more slowly. | Auto-read after a short visible time suits social items. |
| New group after a read | Read times never reverse. | A busy post can make several rows. | The page can fold them by target. |
| Broadcast merge at read time | One write reaches everyone. | Count and list reads do more work. | Small segments are written out. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The count call fails | The bell has no number. | The app stays usable and retries. An older number stays only if it is marked stale. |
| A gateway node dies | 100,000 users lose live updates. | Clients reconnect with jitter and catch up through `/updates`. |
| The inbox writer lags | New items appear late. | Workers scale on the oldest message age, and bulk work pauses. |
| A shard loses its primary | Its users see a stale list and cannot save reads. | A replica takes over. Clients keep reads pending and retry. |
| A "finished" event is lost or stuck | A done task stays visible. | A job compares open rows with the task owner's status and repairs them. |
| A counter drifts | The badge is wrong. | The recount fixes it, and an alert counts the repairs. |
| A push provider is down | Pushes wait. | A circuit breaker opens, and expired pushes are dropped. The inbox is unaffected. |
| A bad template ships | Users see broken text or links. | Staged rollout and a stop switch per template limit the harm. |

Watch these signals:

- **Freshness:** Track the time from event to stored row and from event to screen, at p50 and p99 by category.
- **Client speed:** Track count time against 300 ms and first page P95 against 500 ms, measured on real devices.
- **Correctness:** Track counter repairs per million users, and open rows whose task is finished.
- **Sync:** Track gap rate, 410 rate, reconnects and share of clients on polling.
- **Delivery:** Track the oldest message age, retries, DLQ size, provider errors and suppressed repeats.
- **User value:** Track open rate, task completion rate, opt-outs and archives by type. A type that everyone archives should change or stop.

One trace ID runs from the event through the inbox to the client, so an engineer can answer "why did I not get this?".

**Follow-ups:**

1. **Live updates?** Add SSE with numbered events, a gap check and polling as backup.
2. **Grouping?** The server groups by `dedupe_key`. Twelve friend events become one unread row with a count of 12.
3. **Preferences per type?** Start with category and channel. A type setting can override its category. Lock required security tasks.
4. **Archive informational items?** Set `archived_at`, subtract from unread if the item was unread, and offer undo. Undo within a few seconds cancels the request before it is sent. Required tasks return 409.
5. **State across devices?** The server owns it, and `seq` orders it. Every device reaches the same state through events or `/updates`.
6. **Fan-out on write or read?** Write for small audiences, pace large ones, and merge announcements at read time.
7. **A correct unread count?** Change rows and the counter in one transaction, act only on rows that really change, and recount to repair drift.
8. **Repeated or failed deliveries?** Use the event key, conditional updates, backoff, a DLQ and collapse IDs.
9. **A storm?** Group in short batches, cap by actor and recipient, isolate by priority, and shed bulk work first.
10. **An item arrives during "mark all as read"?** Its `changed_seq` is above the token, so it stays unread. The badge shows 1.
11. **"Finished" before "created"?** The stored task status stops the late row, so the user sees nothing.
12. **An unread item expires or is finished elsewhere?** The same transaction lowers unread and active, and the other devices hear about it.
13. **An announcement to everyone?** Store one row. The badge adds it at read time until the user reads it.

**What a strong answer shows at each level:**

The source confirms only that staff and principal frontend interviewers press on the backend. The rest is a coaching estimate.

- **IC3:** The candidate separates read from resolved, uses a small count endpoint, sketches components and makes read retries safe.
- **IC4:** The candidate also handles optimistic updates with a clean rollback, cursor paging, grouping, cross-device sync and accessibility. They explain polling against SSE with a number.
- **IC5:** The candidate gives keys, indexes and the counter transaction without a prompt. They find the exits that change the badge and the out-of-order events, and they size the system.
- **Staff and principal:** The candidate defends the backend contract behind the client. They cover gap detection, broadcasts in the badge, storms, isolation, repair jobs and a staged rollout. A sensible order is polling first, then SSE, then grouping and more channels.
