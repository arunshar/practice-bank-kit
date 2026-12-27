# s110 answer: Todo list full-stack service

**Short version:** A stateless API sits over a relational database, and every list carries a version number. Each write raises that version in the same transaction, so the version drives the cache, the ETag and the live updates. A gateway limits each user, and reads that repeat cost almost nothing. The server checks list membership on every request. A move names a neighbor task, and the server picks the rank under a lock.

**Order for the round:** Draw the API and the schema first. The task is small, so a missing ownership check is easy for the interviewer to notice.

## **Clarify:**

| Question | Choice in this answer |
|---|---|
| Does one user send 500 requests per second, or is that the whole service? | One user sends it. The whole-service case is in the follow-ups. |
| Is that burst reads or writes? | I handle the two differently. |
| Are lists shared? | Yes, with owner, editor and viewer roles. |
| Does each member have a private order? | No. A list has one order. |
| How large is a list? | 100 tasks on average and 1,000 at most. |
| How fresh must reads be? | A user sees their own writes at once. Others may wait a few seconds. |
| Do we need offline editing? | Not in version 1. The design leaves room for it. |

**Not in scope:** I leave out reminders, attachments and full-text search.

## **Scale:**

The user counts are assumptions, so I say them aloud and show the arithmetic.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average reads | 10M users x 30 / 86,400 s | about 3,500 per second |
| Peak reads | 4 x average | about 13,900 per second |
| Average writes | 10M users x 10 / 86,400 s | about 1,160 per second |
| Peak writes | 4 x average | about 4,600 per second |
| Stored tasks | 50M accounts x 200 tasks | 10 billion |
| Task storage | 10 billion x 500 bytes | 5 TB, or 15 TB with 3 copies |
| One list response | 100 tasks x 300 bytes | 30 KB, or about 6 KB compressed |
| Hot cache | 13,900 per second x 600 s / 4 distinct x 6 KB | about 12.5 GB |
| API servers | 18,500 per second at 1,000 per server | 19, so I run 30 across 3 zones |

**What the 500 means:** A normal user sends 40 requests per day here. A user at 500 per second would send 43.2 million per day, which equals about 1.1 million normal users. It is only 2.7% of the peak traffic, so the fleet survives it.

**The real danger is one list:** Every write to a list locks its row to raise the version. If the transaction holds that lock for 4 ms, one list accepts at most about 250 writes per second. A stream of 500 writes per second to one list can never keep up, and more servers do not help. This is why I throttle writes.

## **API:**

| Method and path | Purpose | Role needed |
|---|---|---|
| `POST /v1/lists` | Create a list | any signed-in user |
| `GET /v1/lists` | Show my lists | any signed-in user |
| `POST /v1/lists/{list_id}/tasks` | Add a task | editor |
| `GET /v1/lists/{list_id}/tasks` | Read tasks in order | viewer |
| `PATCH /v1/tasks/{task_id}` | Edit fields or move | editor |
| `DELETE /v1/tasks/{task_id}` | Delete a task | editor |
| `POST /v1/lists/{list_id}/tasks:batch` | Add up to 100 tasks | editor |
| `PUT /v1/lists/{list_id}/members/{user_id}` | Share or change a role | owner |
| `GET /v1/lists/{list_id}/events` | Live changes (server-sent events) | viewer |

**Read a list:**

```
GET /v1/lists/L1/tasks?limit=200
If-None-Match: "L1-7"

200 OK
ETag: "L1-8"
{"list_id": "L1", "list_version": 8,
 "tasks": [{"id": "T1", "title": "Buy milk", "status": "open", "version": 3}],
 "next_cursor": null}
```

The server answers 304 with no body when the version has not changed. The ETag also covers the cursor and the limit when a client reads in pages. If `list_version` changes between two pages, the client starts again from page one.

**Move a task:**

```
PATCH /v1/tasks/T4
Idempotency-Key: 5f0c...
{"move": {"after_task_id": "T1"}}
```

The client sends the intent and never sends a rank. A null `after_task_id` means the top of the list.

**Edit a field:** The client sends `If-Match` with the task version. A mismatch returns 412, and a missing header returns 428. The client then reloads the task.

**Safe retries:** A create or a move carries an idempotency key. The server stores the user, the key, a hash of the body and the response for 24 hours. A repeat returns the stored response. The same key with a different body returns 422.

**Error codes that matter:**

| Code | Meaning |
|---|---|
| 401 | We do not know who you are. |
| 403 | You can see this list, but your role does not allow this change. |
| 404 | The item does not exist, or you are not a member. One code for both hides which lists exist. |
| 409 | The neighbor task in a move is gone or is in another list. |
| 412 | Someone changed this task after you read it. |
| 429 | You are over your limit. `Retry-After` says how long to wait. |

## **Data model:**

I choose PostgreSQL or Azure SQL. The data is relational, and one write must change a task, a version and an event together.

```sql
CREATE TABLE lists (
  id         BIGINT PRIMARY KEY,
  owner_id   BIGINT NOT NULL,
  name       TEXT NOT NULL,
  version    BIGINT NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL,
  deleted_at TIMESTAMPTZ
);
CREATE TABLE tasks (
  id         BIGINT PRIMARY KEY,
  list_id    BIGINT NOT NULL REFERENCES lists(id),
  title      TEXT NOT NULL,
  status     TEXT NOT NULL,
  position   BIGINT NOT NULL,        -- the rank, with gaps of 1024
  version    BIGINT NOT NULL DEFAULT 1,
  updated_at TIMESTAMPTZ NOT NULL,
  deleted_at TIMESTAMPTZ
);
CREATE INDEX tasks_in_order ON tasks (list_id, position, id) WHERE deleted_at IS NULL;

CREATE TABLE list_members (
  list_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  role    TEXT NOT NULL CHECK (role IN ('owner', 'editor', 'viewer')),
  PRIMARY KEY (list_id, user_id)
);
CREATE INDEX lists_of_user ON list_members (user_id, list_id);

CREATE TABLE idempotency_keys (
  day DATE, user_id BIGINT, key TEXT, body_hash TEXT, response JSONB, created_at TIMESTAMPTZ,
  PRIMARY KEY (day, user_id, key)
) PARTITION BY RANGE (day);
CREATE TABLE outbox (
  id BIGSERIAL PRIMARY KEY, list_id BIGINT, list_version BIGINT, event JSONB, sent_at TIMESTAMPTZ
);
```

**Order rule:** Every read sorts by `(position, id)`. The id breaks ties, so the order is the same on every read.

**Idempotency storage:** 100 million writes per day at 500 bytes is 50 GB for one day. I partition this table by day and drop old partitions. PostgreSQL requires the partition column in the primary key, so the key alone cannot stop a repeat on the next day. The service therefore looks in today's and yesterday's partitions while it holds the list lock. `POST /v1/lists` has no list row to lock, so it takes an advisory lock on the user and the key.

**Sharding later:** Peak writes of 4,600 per second may fit one strong primary, but 5 TB makes backups and maintenance slow. I shard by `list_id`, so a list, its tasks and its members stay together. The task id contains the logical shard number, so `/v1/tasks/{task_id}` goes straight to the right shard. A small `user_lists` table, sharded by user, answers "show my lists". Outbox events keep it current.

## **Architecture:**

```
 Web / mobile client
 (local store, optimistic edits, ETag cache)
        |  HTTPS
        v
 +-------------------+     +------------------+
 | API gateway       |---->| Identity provider|
 | token check       |     | (OpenID Connect) |
 | per-user limit    |     +------------------+
 +---------+---------+
           | mTLS + scoped service token
           v
 +-------------------+   version, list body   +---------+
 | Todo service      |<---------------------->| Redis   |
 | membership check  |                        +----^----+
 | rules, ranks      |                             | repair version
 +---------+---------+                             |
           | one transaction                       |
           v                                       |
 +-------------------+   outbox rows   +-----------+------+
 | SQL primary       |---------------->| Outbox relay     |
 | + replicas        |                 +-----------+------+
 +-------------------+                             v
                                       +------------------+
                                       | Live update      |
                                       | service (SSE)    |---> clients
                                       +------------------+
```

I start with one todo service, because lists and tasks change in one transaction. Splitting them would create a distributed transaction for no gain.

**Write path:**

1. The gateway checks the token and the user's write limit.
2. The service opens a transaction and locks the list row. Every write takes this lock first, so two writes cannot deadlock on it.
3. It checks that the user is a member with the editor or owner role.
4. It checks the idempotency key and then the task version.
5. It changes the task, raises `lists.version`, and inserts the outbox row and the idempotency row.
6. It commits, and then it moves the version pointer in Redis forward.
7. The response carries the new list version.

**Client side:**

- The client keeps tasks in a map by id and keeps the order as a separate list of ids.
- It applies an edit at once and marks it as pending. A rejected edit is rolled back with a clear message.
- It sends edits of one task in sequence. It waits about 300 ms after typing stops, so one title edit becomes one request.
- It ignores any event or response with a list version older than the one it holds. If a version is skipped, it reloads the list.
- It draws only the visible rows of a long list. Reordering also works from the keyboard for accessibility.

## **Deep dives:**

### 1. One user at 500 requests per second

I use a mix, and I treat reads and writes separately.

**Reads:**

1. The client merges identical reads that are in flight, and it sends the ETag.
2. An unchanged list returns 304. That costs a membership check and one version lookup.
3. A changed list comes from Redis. On a miss, one request per server loads the list and the others wait for its result.
4. The gateway allows 100 reads per second with a burst of 200. A broken client that sends 500 per second gets at most 300 through in the first second, and then 100 per second.

**Writes:**

1. The cache cannot absorb writes, and each write to one list waits for the same lock.
2. The gateway allows 10 writes per second with a burst of 50. The rest get 429 with `Retry-After`.
3. A real bulk import uses the batch endpoint. A batch of 100 tasks is one transaction and one version step, and it costs 10 write tokens. An import of 500 tasks takes 5 calls and exactly fills the burst of 50.
4. Clients back off with random delay, so retries do not arrive together.

**Why I do not queue the extra writes:** A queue hides the problem. If 500 arrive and 250 finish each second, the queue grows by 250 per second and never drains. The user would also see edits land minutes late.

Entry s103 covers the limiter itself. The key here is the user id, and an IP limit protects the sign-in path.

### 2. Stable order under concurrent moves

| Method | Cost of a move | Problem |
|---|---|---|
| Dense integers 1, 2, 3 | Up to every row below it | A move in a long list rewrites many rows. |
| Integers with gaps | One row, with a rare reindex | A gap can run out. |
| Fractional text ranks | One row | Keys grow, and the code is harder. |
| Array of ids on the list | One large row | Every move conflicts with every other one. |

I choose integers with gaps of 1,024. A move takes the midpoint between its two neighbors. Repeated inserts at the same spot halve the gap, so 10 inserts fit and the 11th triggers a reindex. The reindex rewrites at most 1,000 rows in the same transaction, under the lock we already hold. Members see no change, because clients never see ranks.

```python
GAP = 1024

def move(tx, user, task_id, after_id, key):
    list_id = tx.list_of(task_id)              # NotFound gives 404
    version = tx.lock_list(list_id)            # SELECT ... FOR UPDATE
    tx.require_role(user, list_id, "editor")   # 404 or 403
    if (saved := tx.saved_response(user, key)) is not None:
        return saved
    order = [t for t in tx.tasks_in_order(list_id) if t.id != task_id]
    if after_id is None:
        i = 0
    else:
        i = 1 + index_of(order, after_id)      # a missing anchor gives 409
    low = order[i - 1].position if i > 0 else None
    high = order[i].position if i < len(order) else None
    if low is None and high is None:
        rank = GAP
    elif low is None:
        rank = high - GAP                      # negative ranks are fine
    elif high is None:
        rank = low + GAP
    elif high - low > 1:
        rank = (low + high) // 2
    else:
        tx.reindex(order, GAP)                 # ranks become GAP, 2*GAP, ...
        rank = i * GAP + GAP // 2
    tx.set_position(task_id, rank)
    return tx.finish(list_id, version + 1, user, key)   # version, outbox, saved response
```

A real query loads only the two neighbors through the index. The code loads the list to keep the logic easy to read.

**Why neighbors and not index numbers:** "Move to slot 3" means something else after another member inserts a task. "Move after T1" keeps its meaning.

**Why a move does not need the latest list version:** Such a rule would reject a move whenever anyone renames any task. The lock keeps the list valid, and the neighbor carries the intent. When two members move the same task, the later commit wins and the order is still valid.

**When fractional ranks win:** I would switch if many members reorder one shared list all day, because each move then rewrites one row and never needs a reindex. Lists with many thousands of tasks and offline clients that create their own ranks are two more reasons.

### 3. Cache that does not serve stale order

Redis holds two kinds of keys.

- `lv:{list_id}` holds the current version and lives for 30 seconds.
- `tl:{list_id}:{version}` holds the ordered tasks for that version and lives for 10 minutes.

**Read:** The service checks membership and reads the pointer. It then reads the body for that version. On any miss, it loads the list and its version from the database and fills both keys.

**After a write:** The service moves the pointer to the new version. Old bodies are never requested again, and they expire on their own. An update, a delete and a move all follow this one rule.

**Three details that prevent the usual bugs:**

1. **Forward only:** The pointer never moves back. A Lua script sets it only when the new version is larger. In the stale cache example, the slow reader stores its copy under version 7. It cannot move the pointer back from 8 while that pointer exists. If the reader pauses for more than 30 seconds, the pointer may have expired. The service therefore throws away any load that took longer than 5 seconds.
2. **One snapshot:** The version and the tasks come from the same database snapshot. With two separate reads, a write could land between them, and old tasks could be saved under the new version. I use one statement or a repeatable-read transaction. If a replica returns a version below the pointer, the service loads from the primary.
3. **Fixed lifetime:** The 30 seconds never extend. A read must not refresh the pointer's lifetime. If the service dies after a commit, the outbox relay repairs the pointer. If that also fails, the old value expires within 30 seconds.

**Own writes:** The client sends the highest list version it has seen in an `X-Min-List-Version` header. If the pointer or a replica is behind that number, the service reads from the primary.

**What goes in the key:** A key with the user id also works, and it is a safe first answer. For a shared list it stores the same body once per member. I leave the user out and check membership before I touch the cache. If the body ever contains data for one user, the user id must return to the key.

**Role changes:** Writes check the role inside the transaction, so a removed editor loses write access at once. Reads may use a role cached for up to 30 seconds. A removal deletes that entry, so the delay matters only when the delete fails.

### 4. Authentication and authorization

**One-minute version:** Authentication answers "who are you?" The identity provider signs the user in, and the gateway checks the token's signature, issuer, audience and expiry. Authorization answers "may you do this to this list?" Only the todo service can answer it, because the answer is in the membership table. A valid token proves the first and says nothing about the second.

- The web client uses OpenID Connect with the authorization code flow and PKCE. The session stays in an HttpOnly, Secure, SameSite cookie, and changes also need a CSRF check.
- Mobile clients keep short-lived access tokens and a rotating refresh token in the system key store.
- `PATCH /v1/tasks/{task_id}` has no list in its path, so it is the easy place to forget the check. The service finds the task's list and then checks membership of that list. The handler can load a task only through a function that takes the user id.
- Hiding a button in the client is a convenience for the user. The server still makes the decision.

### 5. Service-to-service authentication

- Each service has its own identity, and mTLS proves it on every connection. Certificates are short-lived and rotate without manual work.
- The caller also sends a short-lived token with an audience and a scope. For example, the relay may publish list events but may not edit tasks.
- I do not pass the user's token through every hop. Any service that logs or leaks it would give away the user's full access.
- When a later service needs the user, the caller exchanges the token for a new one. The new token names the user, the calling service and one target.
- Network rules allow only the expected callers, but a location inside the network is never proof of identity.

### 6. API versions and old clients

**What the version protects:** It protects the contract that released clients rely on. That means field names, types, meanings, defaults and error codes. A mobile app may stay on a phone for years.

| Change | New version? |
|---|---|
| Add an optional request field or a new response field | No. Clients must ignore unknown fields. |
| Add a new endpoint | No |
| Rename or remove a field, or change a type | Yes |
| Make an optional field required | Yes |
| Add a new `status` value | Treat it as breaking. An old client may crash on it, so `/v1` maps it to a known value. |

- Both versions call the same internal logic through thin adapters. The cache stores the internal form, so `/v1` and `/v2` never share a wrong body.
- `PATCH` changes only the fields that are sent. An old client therefore cannot erase a new field that it does not know.
- Database changes follow three steps: add the new column, move the data and the readers, then remove the old column. Old and new servers can run together during a release.
- I watch `/v1` use per client release, send `Deprecation` and `Sunset` headers, and turn it off only after a published date.

## **Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| SQL over a document store | One transaction covers the task, version and event | Sharding needs planning |
| One version per list | Simple cache, ETag and events | Writes to one list run one at a time |
| Integer ranks with gaps | Easy to explain and debug | A rare reindex of up to 1,000 rows |
| Error on a conflicting edit | No silent loss of text | The user sometimes repeats an edit |
| Rejecting extra writes | Protects the database, and the client learns at once | A strict limit can hurt a real import, so batch exists |
| Server-sent events over WebSocket | Plain HTTP with automatic reconnect | One direction only, which is enough here |
| Caching whole lists | One key per list and simple rules | A small edit makes the full body reload |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Redis is down | All reads reach the database | Merge duplicate loads, cap the database calls from each server, and shed reads above the cap. Writes continue. |
| Pointer update is lost | Others see old order | The outbox relay repairs it, and the 30-second life bounds it. |
| Primary fails | Writes stop for a short time | A synchronous standby in another zone takes over. Retries are safe because of the idempotency key. |
| A replica lags | A user could miss their own write | Compare versions and read from the primary. |
| Client times out after a commit | A retry could add a second task | The idempotency key returns the first response. |
| Limiter store is down | One user could flood the service | Each gateway uses a small local limit. |
| Outbox relay stops | Live updates pause | Clients reload when the window gets focus and every 60 seconds. |
| Identity provider is down | New sign-ins fail | Valid tokens still work, because signing keys are cached. |

**Metrics:**

- I track the request rate, error rate and p50 and p99 latency per route and API version.
- I track the cache hit rate, the 304 rate and the pointer age at each read.
- I track the 409, 412 and 429 rates. A jump in 412 often means that a client release sends old versions.
- I track lock wait time per list, reindex count, replica lag and the age of the oldest unsent outbox row.
- I count denied membership checks per user. Many denials can mean that someone is guessing ids.

**Alerts:** I page when the p99 target or the availability target is burning too fast, and when the oldest outbox row passes 60 seconds. A sampler also compares cached lists with the database and alerts on any mismatch within the same version.

**Tests I would write first:**

1. 100 parallel moves on one list leave every task present once and in the same order for every reader.
2. A slow reader fills the cache after a delete, and the deleted task never returns.
3. A user calls every endpoint with another user's list and task ids and always gets 404.
4. The same create request sent twice makes one task.
5. Recorded `/v1` requests still pass against the new server.

## **Follow-ups:**

1. **500 requests per second from one user:** I serve repeated reads from ETags and Redis, and I cap reads at 100 per second. I cap writes at 10 per second and offer a batch call.
2. **What the version protects:** It protects released clients from breaking changes. Additions stay in `/v1`, and thin adapters keep both versions alive.
3. **Service identity:** I use mTLS for the connection, plus a short token with one audience and a narrow scope.
4. **Stale cache:** Each write raises the list version, and the cache key contains it. The pointer only moves forward, and it expires after 30 seconds.
5. **Concurrent order changes:** The client names a neighbor, and the server picks a rank under the list lock.
6. **Authentication against authorization:** The token shows that the caller is Ana. The membership row shows that Ana is a viewer on this list, so her edit gets 403.
7. **Retry after a timeout:** The client repeats the same idempotency key, and the server returns the first result.
8. **Redis is down:** Reads go to the database under a cap, and some may be shed. No data is lost, because Redis never holds the only copy.
9. **Optimistic client edits:** The client shows the edit, keeps the old value, and restores it on 409 or 412. It retries on 429 after the stated delay.
10. **Offline editing:** The client creates task ids and stores a queue of operations with idempotency keys. It replays them in order when it reconnects. Title conflicts then need a rule, such as asking the user. Heavy offline use would push me to fractional ranks.
11. **Sharding:** I shard by list, and the task id carries the logical shard. Logical shards can move between machines without a change of ids.
12. **500 per second for the whole service:** Two or three API servers and one database with a standby handle this. I would skip sharding and could skip Redis, but I would keep the ETag, the versions and the limits.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are this bank's judgment.

- **Entry level:** The candidate gives clean endpoints and tables, checks ownership on the server, and explains authentication and authorization correctly.
- **SDE II:** The candidate adds task versions, idempotency keys, a rank with gaps and a cache tied to the list version. They split read bursts from write bursts.
- **Senior:** The candidate finds the race between a slow reader and a writer, and the lock limit on one list. They explain how old clients survive, and they give failure behavior with numbers.
- **Principal:** The candidate keeps the system small on purpose and says which signal would justify each new part. They set rules for version retirement and service identity that other teams can reuse.

**Common mistakes:**

- The candidate says "just use Redis" and gives no rule for old data.
- `PATCH /v1/tasks/{task_id}` checks the token and forgets the list membership.
- The candidate scales out to absorb 500 writes per second to one list.
- The client sends rank numbers, so two clients can choose the same one.
- The candidate spends the whole round on servers and never mentions the client, although the title says full-stack.
