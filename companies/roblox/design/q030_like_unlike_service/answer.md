# q030 answer: Like and unlike service with counts

**The answer in four sentences:** The source of truth is one row per user and item, stored on a shard chosen by user. A like changes that row, the liked list and an outbox event in one local transaction. Workers turn the events into counter rows, and each counter row remembers the last source position it applied, so replays change nothing. Counts are served from Redis and from memory in the API servers, and a daily job repairs any drift.

**Clarify:**

I would ask these questions first, and I would state the default I plan to use.

| Question | Default | Why it matters |
|---|---|---|
| Do we need dislike? | No, but leave room | It sets the state machine |
| Must users see their own change at once? | Yes | It decides where state reads go |
| May the public count lag by seconds? | Yes, if it ends up exact | It allows an asynchronous counter |
| Do we list the users who liked an item? | No | It would add an item-keyed table with hot partitions |
| Do counts appear on browse and search pages? | Yes | It requires a batch read |

Next, I would write the transition rules before drawing any boxes. The server always computes the delta from the stored state, so a client can never send "+1".

| Old state | New state | Like delta | Dislike delta |
|---|---|---|---|
| NONE | LIKE | +1 | 0 |
| LIKE | LIKE | 0 | 0 |
| LIKE | NONE | -1 | 0 |
| NONE | NONE | 0 | 0 |
| DISLIKE | LIKE | +1 | -1 |
| LIKE | DISLIKE | -1 | +1 |
| DISLIKE | NONE | 0 | -1 |
| NONE | DISLIKE | 0 | +1 |
| DISLIKE | DISLIKE | 0 | 0 |

The core version uses only the first four rows.

**Scale:**

The node limits here are planning figures, and a load test should replace them.

- **Writes:** 100K per second for a full day is 100,000 x 86,400 = 8.64B events. At my assumed average of 30K per second, a day holds about 2.6B events.
- **State rows:** 500M users x 200 likes = 100B rows. At 80 to 150 bytes, that is 8 to 15 TB.
- **Liked list rows:** 100B rows x about 60 bytes = 6 TB. With indexes and free space, I plan for 40 TB in total before replication, and 120 TB with three copies.
- **State shards:** I use 128 shards. Each one holds about 40 TB / 128 = 310 GB and takes 100K / 128 = 780 write transactions per second at peak.
- **State reads:** 25% of 1M is 250K per second, or about 2K primary-key reads per second on each shard. The primaries can serve this without a cache.
- **List reads:** 5% of 1M is 50K per second, or about 390 per shard.
- **Count reads:** 70% of 1M is 700K per second. If the hottest item takes 20% of them, one key gets 140K reads per second. I plan for about 100K simple operations per second on one Redis node, so a single key would overload its node.
- **Hot count with a local cache:** Suppose 200 API servers each refresh a hot count once per second. Redis then sees 200 reads per second for that key in place of 140K.
- **Count cache memory:** 100M items x 150 bytes = 15 GB, so every count fits in Redis.
- **Event log:** 2.6B events x 300 bytes = 780 GB per day. Seven days of retention needs about 5.5 TB before replication.
- **Idempotency rows:** A row holds the key, a hash and the saved response, so I plan 250 bytes. Then 2.6B x 250 bytes = 650 GB per day, or about 5 GB on each shard with a 24 hour lifetime.

The main conclusion is that storage is large but easy to split by user. The hard part is one item that receives a big share of the writes or reads.

**API:**

| Call | Purpose |
|---|---|
| `PUT /v1/items/{item_id}/reaction` with `{"state": "LIKE"}` or `{"state": "NONE"}` | Set the state I want |
| `GET /v1/items/{item_id}/reaction` | Read my state |
| `POST /v1/users/me/reactions:batchGet` | Read my state for a page of items |
| `GET /v1/items/{item_id}/like-count` | Read one count |
| `POST /v1/items/like-counts:batchGet` | Read up to 100 counts |
| `GET /v1/users/me/liked-items?limit=50&cursor=...&item_type=...` | Page through my likes |

- **PUT with a target state:** Two identical requests ask for the same final state, so the second one has a delta of 0. A toggle endpoint would undo the like on a retry.
- **Idempotency key:** The client makes one key per tap and reuses it on every retry of that tap. The server returns the saved response for a known key. It returns 422 if the same key arrives with a different body.
- **Version in the response:** I would add `version` to the write and state responses. The client can send it back as `If-Match`, and the server answers 412 if the row has moved on.
- **Optimistic display:** The write returns `client_like_delta`. The client adds it to the count on screen until a fresher count arrives.
- **Cursor:** The cursor holds the last `(liked_at, item_id)` pair and a signature. An offset would skip or repeat rows when the list changes between pages.

**Data model:**

The user database is sharded MySQL or Postgres. I first map each user to one of 256 logical buckets with `bucket = hash(user_id) % 256`. Each of the 128 shards owns two buckets, so I can later move to 256 shards without rehashing any user.

```sql
-- User shards. Every table below is placed by the user's bucket.
CREATE TABLE user_item_reactions (
  user_id BIGINT, item_id BIGINT, item_type SMALLINT,
  state SMALLINT,          -- 0 NONE, 1 LIKE, 2 DISLIKE
  version BIGINT,          -- grows by 1 on each real change
  liked_at TIMESTAMP NULL, -- locates the liked-list row
  updated_at TIMESTAMP,
  PRIMARY KEY (user_id, item_id));

CREATE TABLE user_liked_items (
  user_id BIGINT, liked_at TIMESTAMP, item_id BIGINT, item_type SMALLINT,
  PRIMARY KEY (user_id, liked_at, item_id));

CREATE TABLE idempotency (
  user_id BIGINT, idem_key CHAR(36), request_hash BINARY(16),
  response VARBINARY(300), expires_at TIMESTAMP,
  PRIMARY KEY (user_id, idem_key));

CREATE TABLE reaction_outbox (
  event_id CHAR(36) PRIMARY KEY, bucket SMALLINT, user_id BIGINT, item_id BIGINT,
  old_state SMALLINT, new_state SMALLINT, like_delta SMALLINT,
  source_version BIGINT, created_at TIMESTAMP);

-- Count database. Both tables are placed by item_id.
CREATE TABLE item_like_count_shards (
  item_id BIGINT, bucket SMALLINT, like_count BIGINT,
  applied_pos BINARY(20),  -- last source log position included in like_count
  PRIMARY KEY (item_id, bucket));

CREATE TABLE item_like_counts (
  item_id BIGINT PRIMARY KEY, like_count BIGINT,
  revision BIGINT, updated_at TIMESTAMP);
```

- **Unliked rows stay:** An unlike sets the state to NONE and keeps the row, so the version never starts again from zero.
- **The liked list is separate:** Only active likes appear there. A user with years of removed likes still gets a fast first page.
- **Counter rows are sparse:** A row exists only after a user in that bucket has liked the item. The upper limit is 100M x 256 = 25.6B rows, or about 1.3 TB at 50 bytes each. That is far smaller than the state data.

The page query reads one user's rows in order and fetches one extra row to learn whether another page exists:

```sql
SELECT item_id, liked_at FROM user_liked_items
WHERE user_id = :u AND (liked_at, item_id) < (:last_liked_at, :last_item_id)
ORDER BY liked_at DESC, item_id DESC LIMIT 51;
```

Postgres turns this pair comparison into one index range. MySQL may scan the user's newer rows first, so there I would add `AND liked_at <= :last_liked_at`.

| Redis key | Value | Lifetime | Use |
|---|---|---|---|
| `like_count:{item_id}` | count, revision, updated_at | none, rewritten on change | Normal count reads |
| `like_count_hot:{item_id}:{0..31}` | the same value | 10 s, refreshed while hot | Spreads reads of a very hot key |
| `reaction:{user_id}:{item_id}` | state, version | 60 s | Optional, only if state reads outgrow the primaries |
| `user_likes:{user_id}:first` | first page of ids | 30 s, deleted on write | Optional |
| `leaderboard:{scope}:{window}` | sorted set of item ids | per window | Leaderboard follow-up |

I would never keep one `item:{item_id}:users` set. A popular item would put hundreds of millions of members on one node.

**Architecture:**

```
            PUT / GET mine / list                    GET counts, batch
 Client ------> Gateway (auth, rate limit) <------------------- Client
                   |                                    |
             Reaction API                          Count API
                   |                          (local cache, 1 to 2 s)
                   v                                    |
        User DB, 128 shards by user               Redis count keys
   +-------------------------------+                    ^    | miss
   | one transaction:              |                    |    v
   |  idempotency, reaction row,   |                 Count DB, by item
   |  liked list, outbox event     |                 (bucket rows + total)
   +-------------------------------+                    ^        ^
                   | change data capture                |        |
                   v                                    |        |
        Kafka topic, 256 partitions (bucket)            |        |
           |                  |                         |        |
           |                  +--> Counter workers -----+        |
           |                       (1 s batches)                 |
           |                             |                       |
           |                             +--> changed item ids --> Count publisher
           v
        Data lake --> daily reconciliation --> corrections to Count DB
```

**Write path:** All rows for one user are on one shard, so this is a local transaction.

```
BEGIN
  insert (user_id, idem_key, request_hash) into idempotency
    if the key exists: roll back, compare request_hash, return the saved response
  read the reaction row FOR UPDATE (create it as NONE, version 0, if it is missing)
  if If-Match was sent and does not equal version: roll back, return 412
  delta = transition(old_state, new_state)
  if old_state != new_state:
    update state, version = version + 1, updated_at, liked_at
    insert or delete the matching user_liked_items row
    insert the reaction_outbox event
  save the response in the idempotency row
COMMIT
return 200
```

The user gets a response after this commit. The count pipeline adds no delay to the click.

**State read path:** The API reads the primary shard by `(user_id, item_id)`. The user therefore sees their own write, and no cache can return an older value.

**Count read path:** The API checks its local cache, then Redis, then `item_like_counts`. A batch call groups ids by Redis node and sends one pipelined request to each.

**Deep dives:**

**1. How do retries stay safe from end to end?**

| Case | What protects the count |
|---|---|
| Double tap | The row lock orders the two requests. The second one finds LIKE and has a delta of 0 |
| Client retry after a timeout | The key exists, so the saved response comes back |
| API server dies after the commit | The idempotency row was in the same commit, so the retry finds it |
| API server dies before the commit | Nothing was written, so the retry runs as a new request |
| The event relay sends an event twice | The counter row drops positions it has already applied |
| A counter worker restarts | The same position check applies |
| A user likes, unlikes and likes again | Each real change has its own event, and the deltas add up to +1 |

A key kept only in Redis is not enough. The server could commit the like and die before it writes the key. The key must commit with the state.

One case remains. A user likes, the request stalls, the user then unlikes, and the first request finally arrives. Its key is new to the server, so it would set LIKE again. `If-Match` alone does not catch this. The unlike found NONE and changed nothing, so the version is still the one that the stalled like expects. The client must therefore finish one request for an item before it sends the next. It retries the like with the same key until it gets an answer, and only then sends the unlike. A late copy of the like then finds a known key and changes nothing. `If-Match` covers a second device: if that device really changed the state in between, the version has moved on and the stale request gets a 412.

**2. How do counter updates apply exactly once?**

A plain Redis `INCRBY` is not safe to replay. A worker can add the delta, die before it commits its Kafka offset, and add the delta again after a restart. The Kafka offset alone does not solve the problem either. The relay can publish one source event twice, and the two copies have different offsets.

I use the position in the source database log. This must be the commit position of the transaction, because in Postgres the row changes of overlapping transactions can carry log positions that are out of commit order. Three facts make this work:

- One counter row covers one item and one user bucket.
- One bucket lives on exactly one user shard, so all its events come from one log.
- The bucket is also the Kafka partition, so its events arrive in log order. A repeated event arrives later with a position that is not above the mark.

One stored position per counter row is therefore enough to reject every duplicate. For each one-second batch, the worker does this on every count shard it touches:

```
BEGIN
  create missing (item_id, bucket) rows with like_count 0 and applied_pos 0
  read applied_pos FOR UPDATE for each row in the batch, in key order
  drop events with pos <= applied_pos
  sum the remaining deltas for each row
  like_count += sum, applied_pos = highest applied pos
COMMIT
```

After these transactions, the worker publishes the ids of all items in the batch, and it includes items whose events were dropped as duplicates. Without that rule, a crash between the count update and the publish step could leave an old total on display. The worker commits its Kafka offset last. Two workers may briefly hold the same partition during a rebalance. The row lock and the position check keep the result correct.

The position must survive a database failover, so each commit waits for a quorum of replicas. A Postgres physical replica keeps the same log positions. A new MySQL primary has its own binlog file names and offsets, so stored positions cannot be compared after a failover. On MySQL, I would therefore replace the position check with a recorded `event_id`, as in the DynamoDB version below. A bucket move to another shard needs a pause. I stop writes for that bucket, let the outbox drain, and raise an epoch number that forms the high bits of the position.

**3. How does the design handle a hot item?**

Suppose all 100K writes per second go to one item.

- **User shards:** The writes spread by user, so each shard still takes about 780 per second.
- **Kafka:** Each partition carries 100K / 256 = 390 events per second.
- **Counter rows:** Each of the 256 partitions folds its events into one update per second. The item gets about 256 row updates per second on one count shard. One total row updated on every like would need 100K lock turns per second, and no single row can do that.
- **Publisher:** It collects changed item ids and sums an item at most once per second. The 256 rows sit next to each other under the primary key, so the sum reads only a few pages.

The publisher locks the `item_like_counts` row, runs the sum as a new statement under READ COMMITTED, raises `revision`, and commits. It then writes Redis with a small script that ignores a lower revision. A slow publisher can therefore never replace a newer count with an older one. The publisher marks a changed item id as done only after the Redis write. A crash before that point repeats the work, and repeating a sum is harmless.

Reads need a separate fix. The local cache takes almost all the load from a hot key. It also combines concurrent misses into one request, so an expired entry does not send a burst to Redis. The 32 replica keys help when many servers start with empty caches, such as after a deploy.

**4. How fresh is the count?**

Change capture takes about 0.5 seconds. The worker batch adds up to 1 second, the publisher adds up to 1 second, and the local cache adds up to 2 seconds. The sum is about 4.5 seconds, which fits my P95 target of 5 seconds. These are estimates that I would confirm with a probe.

**5. How do we repair drift?**

The pipeline should not drift, but bugs and operator mistakes happen. A daily job in the data lake computes the correct value for each `(item_id, bucket)`.

A direct comparison would raise false alarms, because the two sides reflect different moments. The job therefore uses a common position. It takes a snapshot of the reaction table at position L and counts the LIKE rows. If the counter row's `applied_pos` is after L, the job adds the logged deltas from L up to that position. If the row is still behind L, the job subtracts the deltas that the row has not applied yet. Any difference that remains is real drift.

The job repairs drift by adding that difference in a transaction that records a unique correction id. Later likes do not disturb the repair, because addition gives the same total in any order. If many items drift at once, the job stops and calls a person, since the job itself may be wrong.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Count update | Asynchronous events | Update the total in the request | A hot total row would block every like |
| Event publishing | Outbox and change capture | Write the database and then Kafka | A crash between two writes loses the event for good |
| State reads | Primary shard | Redis first | 2K reads per second per shard is easy, and it removes stale state |
| Counter layout | 256 rows per item | One total kept in a stream processor | Rows are simple to inspect and repair. The stream processor stores less, but its checkpoints control correctness |
| State store | Sharded SQL | DynamoDB | Local transactions fit the write path. DynamoDB also works, but a transaction costs more write units |
| Shard key for state | User | Item | An item key puts all likes for a popular item on one shard |
| Count accuracy | Exact after a delay | An approximate counter | A distinct-count sketch such as HyperLogLog cannot remove a user who unlikes |

- **DynamoDB version:** The state table uses partition key `user_id` and sort key `item_id`. The liked list uses sort key `liked_at#item_id`. A transactional write covers the state, list and idempotency records. A stream of the table feeds the counter. DynamoDB Streams keeps order only among changes to the same table row, so one stored position per counter row would not be safe. The worker would record each `event_id` in the same transaction as its delta.
- **What I would drop first:** For a small product, I would keep the user tables and one total row per item. I would add the bucket rows when a load test shows lock waits on that total row.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Redis is down | Counts slow down | Serve the local value past its lifetime, then read the count database behind a request limit |
| Kafka is down | Counts stop moving, but likes still work | The outbox keeps the events. Alert on disk use |
| A counter worker crashes | One partition lags | Another worker takes it and replays from the last offset |
| Count database shard is down | Counts for its items stop moving | Redis serves the last value, and the workers wait |
| A user shard loses its primary | Users on that shard cannot like for a short time | A replica takes over. State reads may use a replica and carry a stale flag |
| A bad deploy sends wrong deltas | Counts drift | Fix the bug and run reconciliation |
| Bots like an item in bulk | Counts mislead users | Limit writes per user and device. Remove fraudulent likes through the normal write path |

With 128 shards, one lost shard affects about 0.8% of users. A 99.9% monthly target allows about 43 minutes of full outage.

I would watch these signals:

- **User-facing:** I track latency and error rate for each endpoint.
- **Freshness:** I track the age of the newest applied event for each bucket. A probe user likes a test item and times the public count change.
- **Correctness:** I track the number of drifted items, the size of the drift and the number of rejected duplicates. A negative count triggers an alert at once.
- **Load:** I track Kafka lag by partition, lock waits, the hottest keys, outbox size and local cache hit rate.

I would test the write path with a random mix of likes, unlikes, retries and crashes. After the pipeline drains, each count must equal the number of LIKE rows for that item.

**Follow-ups:**

1. **Leaderboard:** I would keep a sorted set for each scope and window, such as `leaderboard:global:day` or `leaderboard:creator:{creator_id}:all_time`. The publisher updates it when a count changes. Each set holds about 10,000 candidates to serve the top 100, because unlikes can push an item down. A job rebuilds the set from the count database every few minutes. A daily board ranks likes gained that day, so it needs a daily counter and cannot use the all-time total.
2. **Dislike:** I add `dislike_delta` to the event and `dislike_count` to both count tables. A switch from like to dislike is one event with deltas of -1 and +1, applied in one transaction. No reader of the count tables sees a user counted on both sides. The switch also removes the row from the liked list.
3. **Pushing counts:** The clicking user already sees the change through `client_like_delta`. For other viewers, I would poll every 5 seconds with random spacing. With 1M viewers, that is 200K cacheable reads per second. A push once per second would send 1M messages per second. I would use server-sent events only on pages where a moving count matters, with at most one message per second for each item.
4. **Item types:** Item ids are unique across types in my model, and `item_type` is a column. If they are not unique, the key becomes `(item_type, item_id)` everywhere. To filter the liked list by type, I add an index on `(user_id, item_type, liked_at, item_id)`.
5. **Repeated like or unlike:** The delta is 0. The version does not change, and no event is written.
6. **Timeout after a commit:** The retry carries the same key and receives the saved response, including the original delta.
7. **Worker replay:** The position check in the counter row drops the events that were already applied.
8. **Redis keys:** The table in the data model section lists them. Redis holds only copies here, so losing it costs latency and no data.
9. **Several regions:** Each user has a home region that takes their writes, so one user never has two writers. Each region runs its own pipeline and shares its subtotals. The global count is the sum of the regional ones. If writes must be active in all regions, I would settle conflicts on the user row first, with the last write winning by `(updated_at, version)`, and derive the deltas from the winning state. Two regions must never add to the same count without that step.
10. **Finding and repairing drift:** Deep dive 5 covers this. The daily job compares both sides at a common log position and adds the missing difference once.
11. **Deleted items and accounts:** The list endpoint asks the catalog service for item details in one batch and hides deleted items. It fetches more rows when a page comes up short. Account deletion walks the user's liked list and sends normal unlikes, so the counts stay right.

**What a strong answer shows at each level:**

The report has no level tag, so these bars are my own judgment.

- **IC3:** The candidate covers all five actions and keys the state by user and item. They compute the delta from the old state and explain why a retry is safe. They add a cache for counts and a separate liked list.
- **IC4:** The candidate also moves the count out of the request path with an outbox. They split a hot counter, handle hot reads separately, and give exact Redis keys. They support their choices with arithmetic.
- **IC5:** The candidate finds that at-least-once delivery breaks a plain increment, and they fix it with a stored position or a similar mechanism. They compare counts at a common position during reconciliation. They explain bucket moves, failover and what users see in each outage.
- **IC6 and above:** The candidate also decides what to leave out of the first version. They define freshness and drift targets, plan the migration from an existing counter, and set the rules for other teams that read the events.

**Plan for 60 minutes:**

| Minutes | Work |
|---|---|
| 0 to 8 | Questions, transition table and scale |
| 8 to 18 | API and tables |
| 18 to 30 | Diagram, write path and read paths |
| 30 to 50 | Exactly-once counters, hot items and reconciliation |
| 50 to 60 | Failures, one follow-up and a summary |
