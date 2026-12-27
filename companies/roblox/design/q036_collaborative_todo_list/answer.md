# q036: To-do list that many users edit together, design answer

**Reported in:** a reported Roblox interview (Sep 2026). The numbers marked "report" come from it. Every other number is a planning assumption.

**Short answer:** Store lists, memberships, tasks and change events as separate rows, and keep all rows of one list on one database shard. Each accepted change runs in one transaction that raises the list version by 1 and saves one event with that version. The version gives every client the same order and an exact way to notice a missed update. Edits carry the version that the user saw, so a stale save cannot silently erase another person's work. Live updates take a short direct path after the commit. Kafka serves only slower work, such as notifications.

**Clarify:**

I would ask these questions in the first five minutes and state a default for each.

| Question | Default | Why it matters |
|---|---|---|
| Do people type together inside one text field, or do they change whole tasks? | They change whole fields. | This decides between simple versions and a text-merging algorithm. |
| Who uses it, a work team or Roblox players? | It serves a general product with 10M daily users. | Player text would need a safety filter before others see it. |
| How large are lists and groups? | Most lists have under 500 tasks and 2 to 20 people. Rare lists reach 10,000 tasks and hundreds of people. | This sets the shard key and the fan-out plan. |
| What should happen when two people change the same field? | The second person is told and chooses. | This is the main conflict rule. |
| Must it work offline? | It must recover from a lost connection. Full offline editing comes later. | Offline editing needs a queue on the client. |
| Does every change create a notification? | No. Only invitations, assignments, mentions and major changes do. | Live events and stored notifications are two systems. |

**In scope:** The design covers lists, tasks, order, sharing with roles, live updates, reconnection and notifications.

**Out of scope at first:** I leave out shared typing in rich text, file attachments and search. I would say so aloud.

**Targets:** A list opens in 100 ms and a change is acknowledged in 150 ms, both at P95. Online collaborators see a change within 1 second. The APIs are available 99.9% of the time, which allows about 43 minutes of downtime in a 30-day month.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| List opens (report) | 10M users x 10 = 100M per day, divided by 86,400 | about 1.2K per second, 24K at a 20x peak |
| Task changes (report) | 10M users x 20 = 200M per day, divided by 86,400 | about 2.3K per second, 46K at a 20x peak |
| Live deliveries (report) | 46K changes x 5 collaborators | about 230K per second at peak |
| Delivery bandwidth | 230K x 500 bytes | 115 MB per second, or about 0.9 Gbit per second |
| Read bandwidth | 24K opens x 100 tasks x 500 bytes for a first page | 1.2 GB per second, or about 9.6 Gbit per second before compression |
| Event storage | 200M x 400 bytes = 80 GB per day, kept 90 days | 7.2 TB for one copy |
| Task storage | 20% of changes create a task, so 40M x 365 x 500 bytes | 7.3 TB per year for one copy |
| Saved results | 200M per day x 500 bytes x 14 days | 1.4 TB for one copy |
| Row writes | 46K changes x 4 rows (task, list, event, saved result) | 184K rows per second at peak |
| Live connections | 10% of 10M users | 1M at peak |
| Gateways | 1M / 50K connections each | 20, and 30 so that one of three zones can fail |

**Shard count:** I plan for 2,000 changes per second on one database primary, with the lighter list reads on top. The peak needs 46K / 2K = 23 primaries, so I start with 32. Each then sees about 1,440 changes and 750 opens per second. After one year, each holds about (7.2 + 7.3 + 1.4) TB / 32 = 500 GB before indexes. A load test must confirm the 2,000 figure.

**What the numbers say:** The total load is moderate, and each list is small. The 230K figure is an upper bound, because it assumes that every collaborator is online. The hard parts are therefore conflicts, order, permissions and missed updates.

**API:**

I use REST for reads and changes, because they map well to resources and are easy to retry. A WebSocket carries updates from the server to the client. Server-sent events would also work, because the server does most of the talking.

```text
POST   /v1/lists                            {list_id, title}
GET    /v1/me/lists?cursor=                 lists that I belong to
GET    /v1/lists/{list_id}?limit=100        -> {list, my_role, version, tasks, next_cursor}
GET    /v1/lists/{list_id}/tasks?cursor=    next pages
GET    /v1/lists/{list_id}/events?after=42  missed events, or 410 if they are too old

POST   /v1/lists/{list_id}/tasks            {task_id, title, after_task_id}
PATCH  /v1/lists/{list_id}/tasks/{task_id}  {base_version, set: {title: "..."}}
POST   /v1/lists/{list_id}/tasks/{task_id}/move     {after_task_id}
DELETE /v1/lists/{list_id}/tasks/{task_id}
POST   /v1/lists/{list_id}/tasks/{task_id}/restore

POST   /v1/lists/{list_id}/members          {user_id, role}   -> status invited
POST   /v1/lists/{list_id}/members/me/accept
PATCH  /v1/lists/{list_id}/members/{user_id}  {role}
DELETE /v1/lists/{list_id}/members/{user_id}
```

- **Idempotency:** Every change carries an `Idempotency-Key` header with a random mutation id. The server saves the result for 14 days, so a retry returns the first answer and changes nothing. The client also creates the ids of new lists and tasks, so a repeated create cannot make a second copy.
- **List id in the path:** The list id is the shard key. A path with only a task id would force a lookup across shards.
- **Success:** A change returns `{task, list_version}`.
- **Conflict:** A stale change to the same field returns 409 with the current task. I send `base_version` in the body, because HTTP defines 412 for a failed `If-Match` header.
- **Set, never toggle:** The client sends `status: completed`. Two people who check the same box then agree, and a retry does no harm.
- **No leak:** A person who is not a member gets 404 for any list id, real or not. A viewer who tries to edit gets 403, because the viewer already knows the list.

```text
client -> {type: "subscribe", list_id: "L1", after: 42}
server -> {type: "event", list_id: "L1", list_version: 43, kind: "task_updated",
           task_id: "T9", task_version: 4, patch: {status: "completed"},
           actor_id: "U7", mutation_id: "m-81"}
server -> {type: "resync_required", list_id: "L1"}
server -> {type: "access_ended", list_id: "L1"}
```

**Data model:**

Reports say that candidates lost credit for skipping the schema, so I would write it before drawing any boxes. I choose PostgreSQL, because one change must update several rows together. Every table in this block is sharded by `list_id`.

```sql
CREATE TABLE todo_lists (
  list_id     UUID PRIMARY KEY,
  owner_id    UUID NOT NULL,
  title       TEXT NOT NULL,
  archived    BOOLEAN NOT NULL DEFAULT false,
  version     BIGINT NOT NULL DEFAULT 1,   -- raised by 1 on every accepted change
  created_at  TIMESTAMPTZ NOT NULL,
  updated_at  TIMESTAMPTZ NOT NULL
);

CREATE TABLE list_memberships (
  list_id     UUID NOT NULL,
  user_id     UUID NOT NULL,
  role        TEXT NOT NULL CHECK (role IN ('owner','editor','viewer')),
  status      TEXT NOT NULL CHECK (status IN ('invited','active','removed')),
  created_at  TIMESTAMPTZ NOT NULL,
  updated_at  TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (list_id, user_id)
);

CREATE TABLE tasks (
  list_id        UUID NOT NULL,
  task_id        UUID NOT NULL,            -- created by the client
  title          TEXT NOT NULL,
  notes          TEXT NOT NULL DEFAULT '',
  status         TEXT NOT NULL CHECK (status IN ('open','completed','deleted')),
  assignee_id    UUID,
  due_at         TIMESTAMPTZ,
  position       BIGINT NOT NULL,          -- sparse, see deep dive 3
  version        BIGINT NOT NULL,
  field_versions JSONB NOT NULL,           -- {"title": 3, "status": 5}
  created_by     UUID NOT NULL,
  updated_by     UUID NOT NULL,
  created_at     TIMESTAMPTZ NOT NULL,
  updated_at     TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (list_id, task_id)
);
CREATE INDEX tasks_in_order ON tasks (list_id, position, task_id);

CREATE TABLE list_change_events (          -- append only
  list_id      UUID NOT NULL,
  list_version BIGINT NOT NULL,
  target_type  TEXT NOT NULL,              -- list, task or membership
  target_id    UUID,
  actor_id     UUID NOT NULL,
  mutation_id  UUID NOT NULL,
  event_type   TEXT NOT NULL,
  before_value JSONB,
  after_value  JSONB,
  created_at   TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (list_id, list_version)
);

CREATE TABLE mutation_results (            -- rows are deleted after 14 days
  list_id     UUID NOT NULL,
  actor_id    UUID NOT NULL,
  mutation_id UUID NOT NULL,
  response    JSONB NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (list_id, actor_id, mutation_id)
);
```

Two more tables are sharded by `user_id`. A pipeline fills both of them after the commit.

```sql
CREATE TABLE user_lists (                  -- serves the "my lists" page
  user_id UUID, list_id UUID, title TEXT, role TEXT, status TEXT,
  source_version BIGINT,                   -- rejects an older event
  updated_at TIMESTAMPTZ,
  PRIMARY KEY (user_id, list_id)
);
CREATE INDEX my_lists ON user_lists (user_id, status, updated_at DESC);

CREATE TABLE notifications (
  user_id UUID, notification_id UUID, list_id UUID,
  list_version BIGINT, type TEXT,          -- names the source event
  read_at TIMESTAMPTZ, created_at TIMESTAMPTZ,
  PRIMARY KEY (user_id, notification_id),
  UNIQUE (user_id, list_id, list_version, type)
);
CREATE INDEX my_notifications ON notifications (user_id, created_at DESC);
```

- **Separate rows:** One JSON document per list would make two people who touch different tasks fight over one record. It would also make paging and permission checks harder.
- **One shard per list:** The list, its members, its tasks and its events share a shard. One local transaction can therefore check the role, change the task and save the event.
- **The "my lists" page:** It needs all lists of one user, which live on many shards. The `user_lists` copy answers that query and may lag by a second. It never decides access, because the membership row on the list shard does.
- **No separate outbox:** The event row already records what must be sent. A reader that follows the database log uses that row as the outbox.
- **Soft delete:** A deleted task keeps its row for 30 days. This supports undo, and it lets a late edit get a clear answer.

**Architecture:**

```text
  client (confirmed copy + pending edits)
    |  REST                               ^  WebSocket
    v                                     |
 +----------+    2. publish event    +-----------+    subscribe    +-----------+
 | To-do API|----------------------->|  pub/sub  |<----------------|  realtime |
 | servers  |   (after the commit)   | per list  |---------------->|  gateways |
 +----------+                        +-----------+    3. event     +-----------+
    |  1. one transaction                  ^                             |
    v                                      | second copy                 |
 +---------------------------+      +--------------+                     |
 | PostgreSQL, 32 shards     |----->|  log reader  |                     |
 | lists, members, tasks,    |      +--------------+                     |
 | events, saved results     |             |                             |
 | + 2 standbys per shard    |             v                             |
 +---------------------------+         +-------+   +-------------------+ |
    ^                                  | Kafka |-->| notifications     | |
    |  replay of missed events         +-------+   | "my lists" copy   | |
    |                                              | audit archive     | |
    |                                              +-------------------+ |
    +--------------------------------------------------------------------+
```

**Change flow:**

1. The client shows the change at once and sends it with its base version and mutation id.
2. The API signs the user in and routes the request to the shard of the list.
3. One transaction checks the role, applies the change, raises both versions and saves the event.
4. The API answers the author. It also publishes the event to the pub/sub channel of that list.
5. Each gateway with an open copy of the list passes the event to its clients.
6. The log reader sends the same event to Kafka for slower consumers. It also publishes a second copy to the channel, which covers a crash in step 4.

**Open flow:** The API reads the member row, the list row and the first 100 tasks in one database snapshot. It returns the list version V with them. The client then subscribes with `after: V`.

**Share flow:** The owner invites a user, and the row is saved as `invited`. The event leads to a notification. Acceptance sets the row to `active`, and from then on reads and edits succeed.

**Deep dives:**

**1. Conflicting writes:**

The transaction locks the list row first, so changes to one list run one after another.

```sql
BEGIN;
SELECT version, archived FROM todo_lists WHERE list_id = :l FOR UPDATE;
SELECT role FROM list_memberships
 WHERE list_id = :l AND user_id = :u AND status = 'active';
SELECT response FROM mutation_results
 WHERE list_id = :l AND actor_id = :u AND mutation_id = :m;   -- a retry stops here
SELECT * FROM tasks WHERE list_id = :l AND task_id = :t;
-- The code refuses if a requested field has a field version above base_version.
UPDATE tasks SET title = :title, version = version + 1,
       field_versions = jsonb_set(field_versions, '{title}', to_jsonb(version + 1)),
       updated_by = :u, updated_at = now()
 WHERE list_id = :l AND task_id = :t;
UPDATE todo_lists SET version = version + 1, updated_at = now() WHERE list_id = :l;
INSERT INTO list_change_events ...;    -- uses the new list version
INSERT INTO mutation_results ...;
COMMIT;
```

This trace shows both outcomes. The task starts at version 3, and every field was last set at version 3 or earlier.

| Request | Base version | Check | Result |
|---|---|---|---|
| Ana sets the title to "Load test at 5K". | 3 | The title was not changed after version 3. | Accepted, and the task is at version 4. |
| Ben sets the status to completed. | 3 | The status was not changed after version 3. | Accepted, and the task is at version 5. Both edits survive. |
| Cam sets the title to "Stress test". | 3 | The title was changed at version 4. | Refused with 409 and the current task. |

Cam's client shows both titles and asks which one to keep. If Cam keeps "Stress test", the client sends it again with base version 5. If Cam had sent the same title as Ana, the server would answer success and create no event.

- **Simple first version:** If time is short, I would compare the whole task version and refuse any stale edit. The field map is a small later step that removes most needless refusals.
- **Removal is safe:** A membership change also locks the list row. An edit therefore commits fully before a removal or is refused after it.
- **Delete against edit:** A delete is accepted without a version check, because it can be undone. A later edit gets 409 with the reason `task_deleted` and an offer to restore the task.
- **Why no CRDT or OT:** Those methods merge characters inside shared text. A due date or a check box has no characters to merge. I would add one only for rich notes that people type together.

**2. Live updates without a slow queue:**

The report warns about Kafka between the write and the collaborators. I would compare the paths with a budget. These are planning numbers.

| Step | Direct path | Path through an outbox and Kafka |
|---|---|---|
| Database commit | 10 ms | 10 ms |
| Read from the outbox | none | 0 to 500 ms with polling, or about 50 ms from the log |
| Broker and consumer | 2 ms for pub/sub | 10 to 50 ms when healthy, and seconds or more when consumers fall behind |
| Gateway and network | 50 ms | 50 ms |
| **Total** | **about 60 ms** | **about 70 to 610 ms, with no upper limit during a backlog** |

Kafka itself can be fast. The danger is that a slow consumer turns into a visible delay for every collaborator behind it. I keep Kafka for work that may wait.

The direct path can lose a message, because pub/sub does not store anything. Three rules repair the loss:

1. **Gap rule:** Versions of one list have no holes. A gateway that has sent 45 and receives 47 holds 47, reads 46 from the event table and sends both in order. It drops any version that it has already sent.
2. **Second copy:** The log reader publishes every event again a moment later. This covers an API server that crashed after the commit.
3. **Quiet list check:** The last event of a quiet list has no later event to reveal its loss. Every 30 seconds, each gateway asks the database for the current version of its open lists. The load is at most 1M lists / 30 s = 33K cheap key reads per second, or about 1K per shard, sent in batches.

**3. Order of tasks:**

Numbering tasks 1, 2, 3 would rewrite up to 10,000 rows for one drag. I store sparse positions, so a move usually updates one task row.

- **The client names a neighbor:** It sends `after_task_id`, and the server computes the number under the list lock. Two people who drop tasks into the same gap get different positions.
- **How long a gap lasts:** With a gap of 1000, repeated inserts at the same spot leave gaps of 500, 250, 125, 62, 31, 15, 7, 3 and 1. The gap is full after 9 inserts. I use a gap of 2^32, which allows 32 inserts at one spot. A 64-bit number still leaves room for about 2 billion tasks at the end of the list.
- **When a gap is full:** The same transaction spreads out about 64 neighbors and saves one event with their new positions. A full renumbering is rarely needed.
- **Deleted neighbors:** A deleted task keeps its position. The server includes deleted rows when it looks for the next position, so "after this task" still has a meaning.
- **Conflicts:** The last move wins. A move changes only the position, so a rename at the same time is also kept.

String keys (fractional indexing) are the alternative. They never run out of room, but they grow longer with repeated inserts.

**4. Opening, paging and reconnecting:**

- **No gap at the start:** The snapshot has version V. The gateway first joins the channel and holds new events. It then reads events after V from the table, sends them, and continues with the held ones. Duplicates are dropped by version.
- **Large lists:** Pages 1 and 3 are read at different times. The client keeps the version of page 1 and applies every event after it. For each task, it keeps the copy with the higher task version. It also remembers deleted task ids, so a slow page cannot bring a deleted task back.
- **A task that jumps pages:** A move event carries the full task. The client can show it even if it never loaded that page.
- **Reconnect:** The client sends its last applied list version. The server replays up to 1,000 events. Beyond that, or beyond the 90 days, it sends `resync_required`, and the client loads the list again.
- **A subtle client bug:** The reply to a user's own change may say list version 46 while the client has applied only 44. The client must not move its marker to 46, because version 45 is still missing.
- **Pending edits:** The client shows the confirmed copy with its unsent edits on top. When an event with its own mutation id arrives, it removes that pending edit. The box does not flicker.

**5. Permissions:**

- **Check on every request:** Each read and change checks the active membership row on the same shard. The check is one key read, so I do not cache roles for changes.
- **Removal during a live session:** The removal is itself an event with a list version. Gateways process events in order, so they end that user's subscription before they send any later version. A recheck every 60 seconds is a backstop.
- **Invite links:** A link carries a random token for one list and one role. It expires, and the owner can revoke it. The database stores only a hash of the token.
- **Audit:** Role changes stay in the event history with the person who made them.
- **Text safety:** If Roblox players use the product, titles and notes must pass the text filter before other people see them. That check belongs in the write path, so its delay must fit the 150 ms budget.

**6. A very active list:**

The transaction takes the list lock first and keeps it until the commit returns. That includes the wait for one standby, so I plan on 10 ms per change. One list then accepts about 1 / 0.010 = 100 changes per second. A team of 500 people who each make one change every 10 seconds needs 50 per second, which is half of the limit.

Fan-out grows faster. Those 50 changes reach 500 people, which is 25,000 deliveries per second for one list. Each gateway subscribes once per list and copies the event locally, so the pub/sub system sends at most one copy to each of 30 gateways. The gateway also groups events for 100 ms on such lists.

If a list needs more than 100 changes per second, a per-list sequencer can commit groups of 20 changes in one transaction. I would add it only after measurements show the need.

**7. Reads and the cache:**

The peak of 24K opens is 750 per second for each shard, and each open is a short index scan. I would start without a cache, because the primary then always returns the user's own latest change. If reads grow, I cache the first page under the key `list_id:version`. The API already reads the list row for the permission check, so it knows the current version. A page under that key can never be out of date.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Conflict rule | Versions per field, with a refusal for the same field | Last write wins | A user's words are never silently lost. The cost is a small dialog on rare conflicts. |
| Text merging | Not included | CRDT or OT for all fields | It is heavy for short fields. It suits only shared rich notes. |
| Order of changes | One list lock and one list version | Independent task updates | Clients can detect any gap. The cost is a limit of about 100 changes per second on one list. |
| Database | Sharded PostgreSQL | A key-value store such as DynamoDB | Local transactions keep the rules simple. A key-value store with conditional multi-item writes also works and is easier to scale. |
| Live path | Pub/sub after the commit, with repair | Kafka in the path | The usual delay is lower. The cost is the repair logic. |
| Push channel | WebSocket | Polling | 1M clients polling every second would add 1M reads per second. |
| Position | Sparse 64-bit numbers | String keys | Numbers are short and fast to sort. They need a rare local rebalance. |

**Failure modes and monitoring:**

| Failure | What users see | Response |
|---|---|---|
| A database primary fails. | Changes on that shard fail for up to about 30 seconds. | A standby takes over. The commit had waited for one standby, so no accepted change is lost. Clients retry with the same mutation id. |
| The API crashes after the commit. | The author sees no answer. | The retry returns the saved result. The log reader delivers the event to the others. |
| Pub/sub is down. | Updates arrive late, but saving works. | Gateways read events from the database every 2 seconds for open lists, with a load limit. |
| A gateway fails. | About 50K clients (or 33K with 30 gateways) lose the connection. | Clients reconnect after a random delay of up to 10 seconds and replay from their last version. |
| A client is slow. | That client falls behind. | Its queue holds 256 events. When it is full, the gateway clears it and asks for a resync. |
| Kafka is behind. | Notifications and the "my lists" page are late. | Live editing is not affected. Consumers catch up, and unique keys prevent duplicates. |
| A script moves tasks in a loop. | Others see constant movement. | A limit per user and per list answers 429. |

**What I would measure:**

- **Latency:** I track open and change latency at P95 and P99 against the 100 ms and 150 ms targets.
- **Live delay:** I measure the time from the commit to the gateway's send at P99, and I sample the delay seen by clients.
- **Repairs:** I count version gaps, resyncs and events that only the 30-second check found. A rise means that the direct path is losing messages.
- **Conflicts:** I track the share of changes that get 409. A high share points to a client that sends old versions or to a field that needs finer rules.
- **Correctness:** Test clients edit the same lists all day. At the end, every client and the database must hold the same checksum.
- **Security:** An alert fires if any event is sent to a user after that user's removal.

**Follow-ups:**

1. **Conflicting edits:** Edits to different fields both stay. The second edit to the same field gets 409 with the current value. Deep dive 1 gives the trace.
2. **Offline edits:** The client stores each change with its base version and mutation id, and it creates task ids itself. After it reconnects, it first loads missed events and then sends its queue in order. Two offline edits to one task are joined into one, because the second has no confirmed base version. The field rule accepts safe edits, and the user reviews the rest. Phone clocks never decide the winner. A queue older than 14 days needs a review, because the saved results are gone.
3. **Comments and mentions:** Comments live in a table keyed by `(list_id, task_id, comment_id)`. They are only added, so they rarely conflict. The server checks that a mentioned user is an active member before it notifies that user.
4. **Assignees, due dates and reminders:** The task row already has the first two. A reminder table is grouped by minute and by shard. A worker claims due rows with a lease, checks that the task is still open with the same due date, and creates one notification under a unique key.
5. **Undo and audit:** Each event stores the values before and after. Undo is a new change that restores the old value, and it uses the same conflict check. It never deletes history. After 90 days, events move to cheap object storage if the product needs a longer audit.
6. **Permission per task:** I add a `task_permissions` table for exceptions, and the list role stays the default. Reads and gateways must then filter by user. A user who may not see a task still gets an empty event with its version, so that the sequence has no hole. This shows that something changed, so secret work belongs in a separate list.
7. **Cost of a queue:** A queue adds its polling delay and its backlog to every update. I keep it out of the live path and show the budget from deep dive 2.
8. **500 people on one list:** Fan-out is stressed first, at 25,000 deliveries per second. The list lock is the next limit, at about 100 changes per second.
9. **A move while pages load:** The client applies all events after the version of page 1. The move event carries the full task, so the result is right.
10. **A crash after the commit:** The change is safe in the event table. The log reader publishes it, usually within a fraction of a second. The author's retry gets the saved result.
11. **Several continents:** Each list has a home region that accepts its changes, chosen from the owner's location. Other regions hold copies for reading and local gateways. A distant editor waits for a longer round trip and may miss the 150 ms target, but the local screen changes at once. Accepting writes in every region would need a different conflict model.

**What a strong answer shows at each level:**

The report gives no level, so this guide is general.

- **Entry level:** The candidate asks about scope, writes the tables and a clean API, and explains roles. The candidate notices that two stale saves can overwrite each other and adds a version.
- **Mid level:** The candidate uses one transaction for the task, the versions and the event. The candidate explains replay after a lost connection, sparse positions, safe retries and the split between live events and stored notifications.
- **Senior level:** The candidate leads without prompts and picks the shard key from the access patterns. The candidate defends the live path with a delay budget and closes the gaps in joining, paging and lost last messages. The candidate says what to leave out.
- **Staff level:** The candidate also ties the conflict rule to what users expect, plans the rollout in steps, and defines the tests and alerts that prove that all clients agree.

**Common mistakes:**

- The candidate draws boxes for 30 minutes and never writes the schema. Reports mention this as negative feedback.
- The candidate saves a durable notification for every checked box.
- The candidate brings in a text-merging algorithm for whole-field edits.
- The candidate puts a queue in the live path and cannot state its delay.
- The candidate trusts pub/sub to deliver everything.

**A plan for the 60 minutes:** Spend about 5 minutes on requirements, 5 on the data model and 5 on the API. Spend 15 to 25 minutes on the main flows, and 15 to 20 on conflicts, live updates and scale. Keep the last minutes for questions.
