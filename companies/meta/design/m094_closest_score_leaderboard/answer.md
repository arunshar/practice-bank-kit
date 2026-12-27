# m094 answer: Game leaderboard that shows the closest scores

**Short version:** Keep the one high score per player and game in a strongly consistent store. Send each new best through a durable log into an ordered index for each game. A global query makes two short scans outward from the player's score. A friends query reads the friends' high scores directly and sorts them by distance.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 10 on the diagram, 15 on deep dives and 5 on failures. Explain the two scans early, because the interviewer names range search as the key feature.

The source gives only "hundreds of millions of players" as a number. Every other number here is an assumption or is computed from one.

**Clarify:**

I would ask these questions and then state a default for each.

1. Is the window centered on the last score or on the high score? The prompt says the high score.
2. Does a window of 10 mean 10 in total? I assume 10 in total by smallest distance, and I can add a balanced mode with 5 above and 5 below.
3. How are ties broken? I assume the higher score comes first at equal distance, and then the player nearest in index order. If two are still equal, the larger index key wins.
4. How fresh must other players' scores be? I assume 5 seconds at p99, while the player's own best is correct at once.
5. How fast must the screen be? I assume p99 server times of 150 ms for the submission, 100 ms for global and 150 ms for friends.
6. How large is the friend list? I assume 200 on average and 5,000 at most.
7. Do we need exact rank, seasons or cheat detection? I leave them out of the first version and keep the design open to them.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Submissions per day | 100M active players x 5 games | 500M |
| Submissions, average | 500M / 86,400 s | about 5.8K per second |
| Submissions, peak | 5.8K x 5 | about 29K per second |
| Index updates, peak | 29K x 10% new bests | about 2.9K per second |
| Global queries, peak | one per finished game | about 29K per second |
| Friends queries, peak | one per finished game, if the screen loads both | about 29K per second |
| Friend score lookups, peak | 29K x 200 friends | about 5.8M keys per second |
| High score rows | 300M players x 10 games | 3B |
| High score storage | 3B x 100 bytes x 3 copies | about 900 GB |
| Ordered index in memory | 3B x 100 bytes | about 300 GB for one copy |
| Largest game | 100M players x 100 bytes | about 10 GB for one copy |

These numbers lead to three conclusions.

- **Global scope is a modest load:** Each query reads about 20 entries near one position. The ordered index has to be correct and easy to rebuild, but its request rate is small.
- **Friends scope is the larger load:** It needs 5.8M key lookups per second at peak. At an assumed 500K batched lookups per second per cache node, that is 12 nodes, and I would run 24 for headroom.
- **One game fits on one machine:** Even the largest game needs about 10 GB. I split a game to spread its traffic and to shorten its recovery, and memory alone does not force a split.

**API:**

```text
POST /games/{gameId}/scores
  body:     { submissionId, score, signature }
  response: { bestScore, version, isNewBest }

GET /games/{gameId}/leaderboard/closest
      ?scope=global|friends&window=10&minVersion=7
  response: {
    me:        { playerId, bestScore, version },
    neighbors: [ { playerId, name, score, delta } ],
    asOf, partial
  }
```

The player ID comes from the login session, so a client cannot post a score for someone else. The reported sketch passes `playerId` and `score` in the request. I use the stored high score as the center, so the client does not need to send it.

`minVersion` is the version that the submission returned. If a cached copy of the player's best is older, the service reads the authoritative store. `window` is capped at 50. `asOf` tells the client how fresh the global data is, and `partial` says that some data was missing.

**Data model:**

| Store | Key | Value | Role |
|---|---|---|---|
| `best_score` | partition (game_id, bucket), then player_id | best_score, version, status, updated_at, last_submission_id | the source of truth |
| `outbox` | event_id | game_id, player_id, new score, version, status | written in the same transaction |
| `submission_log` | (game_id, player_id, submission_id) | score, time, validity, is_new_best | recognizes repeated IDs, audit, and repair after a cheat removal |
| `ordered_index` | game_id, then (score, player_id) | nothing more is needed | derived, held in memory |
| `applied_state` | (game_id, player_id) | version, indexed score | the indexer's memory of what it applied |
| `range_map` | game_id | list of key ranges with their shard, map version | routes queries for split games |
| `score_cache` | (game_id, bucket), then player_id | best_score, version | serves the friends scope |

`status` is `ok`, `empty` or `banned`. A row is `empty` when a cheat removal leaves the player with no valid score.

The submission log uses the same partition as `best_score`, so one local transaction covers both. At an assumed 100 bytes per row, 500M submissions per day add about 50 GB per day per copy. Old rows can move to cheap storage.

The bucket is `hash(player_id) mod n`. A small game has n = 1, and a large game can have n = 16. A friends query therefore contacts at most 16 cache partitions, even for hundreds of friends.

`best_score` can live in any sharded database that supports a transaction or conditional write within one partition. The `ordered_index` needs an ordered structure with fast "next" and "previous" steps, such as a skip list or a B-tree. A Redis sorted set works for one shard, as long as scores stay within 2^53, because its scores are doubles. It has no direct seek to a (score, player) pair, so the query finds a position by rank and then reads ranks on both sides.

**Architecture:**

```text
  game client / game server
        |                               |
        | POST score                    | GET closest
        v                               v
  +---------------+             +------------------+
  | Score service |             | Query service    |
  +---------------+             +------------------+
        | one transaction         | global    | friends
        v                         |           |
  +---------------------+         |           +--> social graph (friend ids)
  | best_score + outbox |         |           +--> score_cache (batched get)
  | (source of truth)   |         |                    ^
  +---------------------+         v                    |
        |                 +------------------+         |
        | change log      | ordered_index    |         |
        v                 | leader + replicas|         |
  +---------------------+ +------------------+         |
  | durable event log   |         ^                    |
  | key (game, player)  |         |                    |
  +---------------------+   +-----------+              |
        +------------------>|  Indexer  |--------------+
                            +-----------+
```

**Write steps:**

1. The score service checks the session, the signature and the score limits of the game.
2. It opens one transaction and inserts the submission ID into `submission_log`. If the ID is already there, the service stops and returns the recorded outcome with the current best.
   - For a new ID, it runs a conditional write that changes the row only if the new score is higher.
   - The outbox event commits in the same transaction.
3. It returns the resulting best and its version to the client.
4. The event reaches the log with the key (game_id, player_id), so one player's events stay in order.
5. The indexer compares versions, updates the ordered index and refreshes the score cache.

```sql
INSERT INTO best_score (game_id, player_id, best_score, version, status, updated_at, last_submission_id)
VALUES (:g, :p, :s, 1, 'ok', now(), :sub)
ON CONFLICT (game_id, player_id) DO UPDATE
SET best_score = EXCLUDED.best_score,
    version = best_score.version + 1,
    status = 'ok',
    updated_at = EXCLUDED.updated_at,
    last_submission_id = EXCLUDED.last_submission_id
WHERE best_score.status = 'empty'
   OR (best_score.status = 'ok' AND EXCLUDED.best_score > best_score.best_score);
```

The condition runs inside the database. Two devices that submit at the same moment cannot overwrite a higher score with a lower one.

**Read steps:**

1. The query service reads the player's best and checks it against `minVersion`.
2. For global scope, it finds the shard for that score and runs the two scans.
3. For friends scope, it fetches friend IDs and reads their scores in batches.
4. It removes blocked and hidden players, adds names and avatars, and returns the window.

**Latency budget at p99:**

| Step | Global | Friends |
|---|---|---|
| Session check and own best | 15 ms | 15 ms |
| Friend IDs | none | 25 ms |
| Index scans or batched score reads | 20 ms | 50 ms |
| Filters, names and avatars | 30 ms | 30 ms |
| Slack | 35 ms | 30 ms |
| Total | 100 ms | 150 ms |

**Deep dives:**

**1. Closest scores by two bounded scans:**

Entries are sorted by (score, player_id). Let the search position be (my best, my player ID), and let k be the window size.

```text
closest(game, me, best, k):
    pos  = (best, me)
    up   = next k entries after pos, skipping me
    down = previous k entries before pos, skipping me
    merge the two lists by (|score - best|, higher score first, steps from pos, up before down)
    return the first k
```

Within each list, the distance never gets smaller as we move away from the position. The k closest players must therefore be among the first k entries of the two lists. The cost is O(log n + k), and a window of 10 touches about 20 entries among 100 million. I ask for a few extra entries to replace blocked or hidden players.

This query does not need the player's own row to be in the index. It needs only the score, which comes from the authoritative store. A player who just set a new best gets the correct center even if the index is several seconds behind. We must still skip the player's old row, or the player could appear as their own neighbor.

**2. The tie-break has a trap:**

Suppose the rule is "equal distance goes to the lowest player ID". The upward and downward scans enter a group of equal scores from opposite ends. One of them meets the highest IDs first, so k entries are not enough to find the lowest IDs. An exact version has to jump to the start of each equal-score group and read forward from there.

The lowest-ID rule also shows the same few players to everyone when thousands share a score. My rule takes the players nearest in index order, so different players see different neighbors. The last rule, up before down, settles two players who are one step away on opposite sides with the same score. The result is therefore deterministic for one state of the index. For a very large tie, the screen can also say how many players share the score.

**3. One high score, repeated and late submissions:**

Taking the maximum gives the same answer in any order and after any number of repeats. While scores only rise, a retry or a late, lower score therefore cannot damage `best_score`. The submission ID covers the remaining cases. It lets a retry get the same `isNewBest` answer, and it gives the audit log one row per game played. It also stops a repeated submission from restoring a score that was removed for cheating.

`last_submission_id` alone recognizes only the most recent accepted submission. The insert into `submission_log` recognizes every earlier ID, so the service relies on that.

**4. Keeping the index in step:**

Writing to the database and then to the index in one request is unsafe, because a crash between the two loses the update. The outbox row commits with the score, so the event always exists. The log can deliver an event more than once, and the indexer handles that with versions.

```text
on event(game, player, version, score, status):
    old = applied_state[game, player]
    if old exists and version <= old.version: ignore the event
    if status is ok: insert (score, player) into the index
    if old is in the index, and its entry differs or status is not ok: delete the old entry
    save (version, score, status) and refresh score_cache
```

The indexer deletes the entry that it recorded itself. An `old_score` field in the event could be wrong if an earlier event had failed. One worker owns each log partition, and repeating these steps after a crash gives the same final state.

In a single sorted set, replacing a player's score is one atomic step. In a split game, the old and new entries may sit on different shards. Inserting first means that the player can appear twice for a moment. The query service keeps only the higher-scored copy when both are in the window.

**5. Sharding and popular games:**

By default, a whole game lives on one index shard with two replicas, and one machine hosts many small games. If the index used a hash of the player ID, every query would have to ask every shard. Splitting by score keeps neighbors together, so most queries touch one shard.

A popular game gets help in this order.

1. Add read replicas. If one replica serves 50K short scans per second, a tenfold burst of 290K queries per second needs 6 replicas.
2. Split the game by key range. Choose the cut points from the measured score distribution, because equal score steps would leave most players in one shard.
3. Cut inside one score if necessary. The key is (score, player_id), so a score shared by millions of players can still be divided.

A query starts in the shard that owns its position. It moves to a neighbor shard only when one side has fewer than k entries. A split copies the range, replays the log until the copy has caught up, and then publishes a new `range_map` version.

Hash sub-shards inside a score range are the last resort. They spread writes, but each query must read k entries from every sub-shard. At 2.9K index writes per second overall, I do not expect to need them.

**6. Friends scope:**

The service reads up to 5,000 friend IDs, fetches their scores for this game, drops friends without a score, and keeps the k closest with a small heap. For 200 friends this is a very small computation, and the network calls dominate.

I would not store a sorted leaderboard for each friend circle. One new best would have to update 200 of them, or 2.9K x 200 = 580K writes per second at peak, and most would never be read. Reading costs more here, but it uses one simple cache.

The score cache also stores "no score" answers, because many friends do not play the game. The friend list is cached for a few minutes. Block and unfriend events clear it, and the final filter checks blocks again.

**7. What to cache:**

- **Top pages:** Many people ask for the same top 100, so a cache of 1 to 2 seconds works well.
- **Closest windows:** These depend on the exact score and player, so few requests repeat. The index is already in memory, and I would skip this cache unless measurements show repeated keys.
- **Player profiles:** Names and avatars change slowly and are shared by all queries, so they are cached for minutes.

**8. Consistency for the player:**

The player's own best is read from the authoritative row or from a cache entry that has at least `minVersion`. Other players' scores may be up to 5 seconds old. Nobody can easily notice a neighbor's missing update, but everybody notices a wrong personal best. This is why I pay for strong consistency only on the player's own row.

**Trade-offs:**

| Decision | Choice | Alternative and its cost |
|---|---|---|
| Ordered index | in memory, derived from the store | A database index on (game_id, score, player_id) has fewer parts and no lag. It is a good first version, but heavy reads on a popular game would compete with score writes. |
| Index update | asynchronous through a log | A synchronous update removes the lag, but an index failure would then block submissions. |
| Game placement | whole game, then split by score | Hashing by player spreads load evenly, but every query must ask every shard. |
| Friends scope | compute at read time | Stored friend boards read faster, but they multiply writes by the friend count. |
| Tie order | nearest in index order | Lowest player ID is easier to explain, but it needs extra seeks and favors the same players. |
| Window | smallest distance | A balanced window always shows someone to beat, but its players may be farther away. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Client times out after submitting | It sends the score again | The submission ID is already logged, so nothing changes and the reply repeats the stored outcome. |
| Indexer stops | Global data gets old | The log keeps the events. A new worker continues from the last saved position, and `asOf` shows the age. |
| Index leader is lost | Updates for its games pause | A replica takes over and replays the log from its own position. |
| All copies of a game's index are lost | Global scope is down for that game | Load a snapshot or scan `best_score`, then replay the log. Friends scope still works. |
| Event cannot be processed | One player is wrong in the index | Move it to a dead-letter queue, alert, and let reconciliation repair the row. |
| Index drifts from the store | Wrong or missing neighbors | A periodic job compares counts and checksums per game and bucket, and then rewrites the differences. |
| Social graph is slow | Friends scope is slow | Use the cached friend list and mark the reply `partial`. Load the two scopes separately so that global still appears. |
| Score store partition fails | Submissions fail for some players | Fail over to a synchronous replica. The client keeps the signed result and retries. |

**Rebuild time:** At an assumed 500K entries per second, a game with 100M entries takes 200 seconds from one scan. All 3B entries take 6,000 seconds with one worker, or about 2 minutes with 50 workers. Snapshots shorten this further.

I would monitor these signals:

- The time from score commit to index update, at p50 and p99, with an alert above 5 seconds
- Latency and error rate for each endpoint and scope
- Queries and memory for each game and index shard, to find a popular game early
- The share of queries that cross a shard boundary
- Dead-letter count, and rows repaired by each reconciliation run
- A test player per region that submits a score and checks when it appears

**Follow-ups:**

1. **Sudden popularity:** Replicas come first and score-range splits come second. If traffic still exceeds capacity, the service limits the window size and rejects some global queries early. The friends scope keeps working, because it does not use the ordered index.
2. **Repeated or late submissions:** The maximum rule protects the stored best. Versions protect the index, because an event with an old version is ignored.
3. **Delay:** The player's best is always current. The neighbor list carries `asOf`, and the client can refresh it once after a few seconds.
4. **Index loss:** The index holds no original data. We load a snapshot or scan the store, replay the log from the matching position, and then switch traffic.
5. **Thousands of friends:** 5,000 lookups go out as at most 16 parallel batches. At 16 bytes per score entry the reply is about 80 KB. If p99 still misses the target, I would cache the friend scores for that player during the session.
6. **Many equal scores:** The key includes the player ID, so scans stay short and the group can be split. The screen shows the size of the tie.
7. **Exact rank:** An order-statistics tree or a sorted set returns rank in O(log n) within a shard. For a split game, add the entry counts of all higher shards. For a player far from the top, an approximate percentile is usually enough.
8. **Seasons:** Add a period to the game key, such as (game_id, "2026-W38"). Each submission then updates the all-time board and the current period. Old periods move to cheap storage.
9. **Cheat removal:** The stored best must go down here, so the maximum rule does not apply. An admin action marks the submission invalid, finds the next valid best in `submission_log`, and raises the version. If no valid score is left, the row becomes `empty` and the player's next real score is accepted. The indexer follows the version, so it accepts the lower score. A retry of an invalid submission is rejected by its ID.
10. **Several regions:** Each (game, player) row has one home region for writes. Regions copy the event log and build their own index, so reads stay local. Failover to another region can lose the last unreplicated writes, so clients keep signed results and send them again.

**What a strong answer shows at each level:**

The report states no level. The guide below is a coaching view for this bank.

- **E4:** The candidate defines a clear API and one row per player and game. They use an ordered index, scan both sides of the score, and handle a retry safely.
- **E5:** The candidate also does the arithmetic and finds that friend lookups are the larger load. They separate the source of truth from the index, explain the outbox and versions, and give a rebuild plan.
- **E6 and above:** The candidate starts from the simplest version that works and says what measurement would justify each added part. They raise the tie-break problem, score removal and split safety without a prompt, and they connect freshness choices to what a player notices.

**Common mistakes:**

- The candidate designs a top-10 board and never answers the closest-score question.
- The candidate hashes the index by player ID and then cannot explain the range search.
- The candidate updates the store and the index separately with no plan for a crash in between.
- The candidate adds many shards before showing that one game would overload a single machine.
