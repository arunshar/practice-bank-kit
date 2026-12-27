# q037: Friends who played a game, with live player counts (answer)

**Short answer:** Compute the friend signal at read time. Keep each user's play history in one small in-memory hash, and check the viewer's friends against all 50 candidate games in one batch. Count current players from game server reports, and hold all 100K game counts in the memory of every enrichment host. This avoids write fan-out, and it lets a privacy change take effect on the next read.

**Clarify:**

I would spend about 5 minutes here and ask these questions:

- **Which count is the total?** I choose current players. I will add unique players, 24-hour uniques and total plays as separate metrics.
- **What does "friends played" mean?** I choose friends who ever played, with a count and 3 recent names.
- **Who picks the games?** A discovery service returns 50 IDs, and we enrich them.
- **How strict is privacy?** A confirmed hide, unfriend or block must hold on the next read. Counts can lag by seconds.
- **What happens on failure?** The page loads without the friend line.

The plan for the 60 minutes is requirements 5, data model 5, API 5, main design 20, and scaling with trade-offs 20. That leaves 5 minutes for questions.

**Scale:**

Numbers marked (given) come from the prompt page. The others are my planning assumptions, and I would say so aloud.

| Quantity | Arithmetic | Result |
|---|---|---|
| Dashboard reads (given) | 5M x 5 = 25M a day, / 86,400 | about 290/s, 14.5K/s at 50x |
| Cards (given) | 14.5K x 50 | 725K/s |
| Start events (given) | 10M x 5 = 50M a day, / 86,400 | about 580/s, 29K/s at 50x |
| Start and end events | 29K x 2 | 58K/s at peak |
| Event bytes | 58K x 200 B | about 12 MB/s |
| Friend checks per page (given) | 50 x 100 | 5,000 |
| Friend checks at peak | 14.5K x 5,000 | 72.5M/s |
| Activity rows | 10M users x 50 distinct games | 500M rows |
| Activity in memory | 500M x 40 B, plus 10M x 200 B of key overhead | about 22 GB per copy |
| All game counts | 100K x 12 B | 1.2 MB |
| Average concurrent players | 50M sessions x 20 min / 1,440 min | about 694K |
| Peak concurrent players | 694K x 3 | about 2.1M |
| Live game servers | 2.1M / 20 players each | about 105K |

Four conclusions follow from this table:

- **Per-card calls are impossible:** 725K cards a second must become 14.5K batched page requests.
- **Play history is small:** About 22 GB fits in memory, so 72.5M checks a second is a job for memory and not for disk.
- **Counts are tiny:** Every host can hold the count of every game, so a card count needs no network call.
- **The 50x peak is a request burst:** It cannot apply to concurrency, because 694K x 50 is about 35M and there are only 10M users.

Write fan-out would cost 29K x 100 = 2.9M writes a second at peak. Only a first play changes an "ever played" count. If 1 start in 10 is a first play, the count alone costs 290K writes a second. The recent-names preview still changes on repeat plays.

**API:**

```
GET  /api/game-dashboard?cursor=...            page of cards, viewer comes from the auth token
POST /api/games/enrich                         {game_ids: [up to 100], fields: [counts, friend_activity]}
GET  /api/games/{game_id}/social-summary       single (viewer, game) pair, same code with a batch of one
POST /api/games/{game_id}/play-events          {event_type, session_id, user_id, region, occurred_at}
     Idempotency-Key: <session_id>_<event_type>
POST /internal/server-reports                  {server_id, game_id, seq, player_count}   every 5 s
PUT  /api/me/privacy                           {play_activity: "friends" | "hidden"}
```

- **Viewer identity:** The viewer ID never comes from the request body. Otherwise a caller could read another person's friend data.
- **Event callers:** Only authenticated game servers may post play events and server reports. The service checks that the server really hosts that game.
- **Write response:** The event API returns 202 after the stream has stored the event durably.
- **Missing data:** `friend_activity: null` means that the signal is unavailable. `friend_count: 0` means that no visible friend played. The client hides the line in both cases, but the logs keep them apart.
- **Count age:** Each count carries `as_of`, so the client and the monitors can see staleness.

**Data model:**

The durable store is PostgreSQL, sharded by `user_id`. At peak, 29K start transactions a second over 16 shards is about 1.8K a second for each shard. End events write no row here. They only clear the "playing now" field in Redis.

```sql
-- social graph service, one row in each direction, sharded by user_id
friend_edges(user_id, friend_id, status, created_at, PRIMARY KEY (user_id, friend_id))

-- activity store, sharded by user_id
user_game_activity(user_id, game_id, first_played_at, last_played_at, play_count,
                   PRIMARY KEY (user_id, game_id))
processed_events(user_id, session_id, event_type, processed_at,
                 PRIMARY KEY (user_id, session_id, event_type))   -- kept for 7 days
outbox(id, user_id, game_id, kind, occurred_at)                   -- FIRST_PLAY or PLAY
user_privacy(user_id PRIMARY KEY, play_activity, version)

-- totals, keyed by game
game_aggregates(game_id PRIMARY KEY, unique_players, total_plays,
                like_count, favorite_count, updated_at)
```

Redis holds the serving copy:

```
played:{user_id}   HASH   game_id -> last_played (epoch minutes)
                          _vis    -> 1 (friends may see) or 0 (hidden)
                          _ver    -> version of the privacy setting
                          _now    -> game_id|server_id        (extension: playing now)
friends:{user_id}  SET of friend IDs
friends_ver:{user_id}  graph version, changed in the same script as the set
ccu:{game_id}      current players and as_of
```

- **Key by user, not by game:** Both layouts need 5,000 checks. A hash per user spreads the load evenly. A player set per game would put a popular game's key on almost every dashboard, which is up to 14.5K reads a second on one key.
- **Visibility sits beside the history:** One `HMGET` returns the flag and the plays together, so they cannot disagree. It also avoids a flag on every activity row, which would force a user with 2,000 games to rewrite 2,000 rows.
- **A missing key is not an empty history:** Every loaded hash has `_vis`. If `_vis` is absent, the reader treats the user as hidden and starts a reload from PostgreSQL. A reload can race with a hide, so each write of `_vis` runs in a small script that rejects a lower `_ver`. Without this check, a slow reload could write an old "visible" flag over a newer "hidden" one.

**Architecture:**

```
 READ PATH
 client -> Dashboard API --+--> Discovery Service (50 game IDs)
                           +--> Social Graph Service (friend IDs, blocks removed)
                           |
                           v   one batch
                   Enrichment Service ----> Redis played:{user} (64 shards)
                   | local memory:   |----> Profile Service (names of previews)
                   |  100K counts    |
                   |  100K metadata  |
                   +-----------------+
                           ^ count snapshot every 2 s
                           |
 WRITE PATH                |
 game server --reports--> Presence Aggregators (by game_id) --> ccu:{game_id}
      |
      +--start/end--> Play Event API --> event stream (by user_id)
                                             |
                                             v
                                       Activity Workers --> PostgreSQL + outbox
                                             |                    |
                                             v                    v
                                      Redis played:{user}   Totals Workers --> game_aggregates
 privacy / block change --> owner service --> database, then Redis, then confirm to the user
```

**Read path, step by step:**

1. The Dashboard API checks the token. It asks for the candidate games and for the friend list in parallel.
2. It sends all 50 game IDs and the friend IDs to the Enrichment Service in one call.
3. Enrichment groups the friends by Redis shard. It sends one pipeline to each shard, with `HMGET played:{friend} _vis g1 ... g50` for each friend.
4. It drops every friend whose `_vis` is not 1. It then counts matches per game and keeps the 3 most recent friends.
5. It takes the names of the chosen friends in one batch. A page needs at most 150 previews, and usually far fewer distinct people.
6. It adds counts and metadata from local memory and returns the cards.

The latency budget is about 5 ms for auth, 40 ms for discovery with the friend list in parallel, 30 ms for the hash reads, 10 ms for names and 15 ms for network and assembly. The sum is 100 ms, which leaves 50 ms of slack below the 150 ms target. The social step has a hard 60 ms deadline.

**Write path, step by step:**

1. The game server posts a start event, and the API appends it to the stream with `user_id` as the partition key.
2. An Activity Worker runs one local transaction on the user's shard:

```sql
BEGIN;
INSERT INTO processed_events VALUES (:u, :session, 'started', now())
  ON CONFLICT DO NOTHING;                -- 0 rows: a repeat, so skip the next statements
INSERT INTO user_game_activity AS a VALUES (:u, :g, :t, :t, 1)
  ON CONFLICT (user_id, game_id) DO UPDATE
    SET last_played_at  = GREATEST(a.last_played_at, EXCLUDED.last_played_at),
        first_played_at = LEAST(a.first_played_at, EXCLUDED.first_played_at),
        play_count      = a.play_count + 1
  RETURNING (xmax = 0) AS first_play;    -- true only when the row was inserted
INSERT INTO outbox (user_id, game_id, kind, occurred_at) VALUES (...);
COMMIT;
```

3. After the commit, the worker writes the row's `last_played_at` to `played:{user}`. It commits its stream offset last. A crash in between repeats the step, and the write sets a value, so the repeat is harmless.
4. Totals Workers read the outbox through the database change log, which keeps commit order. They raise `total_plays` on every row and `unique_players` only on `FIRST_PLAY`. They store the last log position per source shard in the same transaction as the totals, so a retry does not count twice. A plain "ID greater than the last one" query could skip a row that commits late.

**Deep dives:**

**1. Fan-out on read or on write:** Reading costs 72.5M cheap memory checks a second at peak, and writing costs up to 2.9M durable updates a second.

- **Redis size:** A peak of 14.5K x 100 is 1.45M `HMGET` calls a second, each with about 50 fields. I plan on 40K such calls a second per shard, which must be load tested. That gives about 37 shards, and 61 at 60% load, so I start with 64.
- **Tail latency:** With 64 shards, a viewer with 100 friends touches about 51 of them. One slow shard then slows the page. I use a short deadline and pipelines. If the tail is bad, I place several shards on each host and send one merged request per host. Reading from more replicas would not help, because visibility must come from a primary.
- **Why not write fan-out:** An unfriend, a block or a hide would need repairs on many viewers' rows. That work is slow at the moment when it must be correct.
- **When I would switch:** Precomputed rows make sense for one very hot surface, or if page reads grow far beyond this estimate.

**2. Do we need a friend activity cache?** A usual answer caches `(viewer, game)` for 1 to 5 minutes. I size the system without it. A viewer opens the page 5 times a day, so most opens arrive after the entry has expired. The cache mainly helps quick refreshes.

If measurements show many refreshes, I add a page cache with a 60 second TTL. Its key is `(viewer_id, graph_version, candidate_hash)`, and it stores the matching friend IDs for each game. On a hit, the service reads `_vis` again for those friends and removes the hidden ones. A viewer version alone would miss a friend's privacy change.

**3. Current players:** Start and end events drift, because a crash loses the end event. I use state reports.

- **Reports:** Each game server sends its player count every 5 seconds. That is 105K / 5 = 21K reports a second. Client heartbeats every 15 seconds would be 2.1M / 15 = 140K a second.
- **Aggregation:** An aggregator owns a set of games. It keeps the latest report of each server and publishes the sum every 2 seconds. A report states a level, so a repeated or lost report leaves no permanent error. The `seq` field rejects old reports.
- **Freshness:** A normal change shows after at most 5 s for the report, 2 s for the sum and 2 s for the host snapshot. The total is about 9 s, inside the 10 s target.
- **Crash:** A server that misses three reports is removed after 15 s. Its players stay in the count a little longer than the target, and I would state this openly.
- **Aggregator restart:** It rebuilds from one 5 second round of reports. It publishes nothing until the first full round, so the count does not fall to zero.

**4. Hot games:** Suppose 200K people play one game. They sit on about 10K servers and send 2K reports a second, so one aggregator can handle it. If one game grows further, aggregators in each region add up their own servers and a second level adds the regional sums. On the read side, the count is already in local memory. The totals row is the other hot spot, so Totals Workers combine updates and write each game about once a second.

**5. Privacy:** This is the only part with a strict rule.

- **Hide:** The settings service writes the database with a higher version, and then sets `_vis` to 0 with that version in Redis. It confirms to the user only after both succeed. If Redis fails, the service retries and tells the user that the change is pending.
- **Unhide:** The order is the same. A delay here shows too little, which is safe.
- **Unfriend and block:** The graph service updates both directions in the database, then replaces both `friends:` sets with a higher version. A slow cache fill with a lower version is rejected.
- **Reads:** Visibility and friend sets come from primaries, because a replica can lag. An unknown state counts as hidden.
- **Failover:** A promoted replica could have lost a recent hide. The new primary therefore reapplies recent privacy changes from the database log before it takes traffic.
- **Leaks:** The count covers visible friends only. The page never says that a hidden friend played. A count of exactly 1 current player can also reveal a person, so small counts can show as "fewer than 5".

**6. Each metric has its own method:**

| Metric | Source | Freshness | Repair |
|---|---|---|---|
| Current players | Server reports | up to about 10 s | Fixes itself on the next report |
| Total plays | Outbox of the activity store | seconds to a minute | Nightly recount |
| Unique players | `FIRST_PLAY` rows only | seconds to minutes | Nightly count of activity rows by game |
| Unique players in 24 hours | One HyperLogLog per game and hour, merged over 24 hours | minutes | Rebuild from the stream |
| Likes and favorites | Reaction service totals | seconds to minutes | Recount from reaction rows |
| Friends who played | Read-time check | a few seconds after the event | Reload the hash from PostgreSQL |

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Read-time check over write fan-out | Correct friends and privacy, simple writes | A wide read across shards on every page |
| Hash per user over set per game | No hot key | Cannot list all players of a game quickly |
| No friend cache at first | No stale private data | More Redis capacity |
| Server reports over start and end events | No drift, fewer messages | Up to 15 s of error after a server crash |
| Counts in local memory | No network call for counts | Hosts can differ by 2 s |
| Fail closed on privacy | Never shows hidden activity | Sometimes hides a valid friend |

I leave out a secondary index on `(game_id, last_played_at)`. The dashboard never asks for all players of a game, and that index would make popular games hot for writes. An offline copy can serve that query.

**Failure modes and monitoring:**

| Failure | What the user sees | What the system does |
|---|---|---|
| Social graph is slow or down | Cards without a friend line | Deadline passes, returns null, records the reason |
| One Redis shard is slow | Confirmed names without a total | A partial count would be wrong, so the total is left out |
| Redis shard is lost | Cards miss some friend data for a short time | Fail over, or reload from PostgreSQL at a limited rate |
| Count snapshot is old | The last count, hidden after 60 s | Alert on snapshot age |
| Event stream lags | Friend plays appear late | Events stay stored, and workers catch up |
| Duplicate events | Nothing | `processed_events` drops them |
| Lost end event | Nothing | The count comes from server reports |
| Discovery fails | A cached list of popular games | Social and count fields still fill in |

I would monitor these signals:

- **Latency:** Track P95 and P99 for the page and for each stage.
- **Social coverage:** Track the share of pages with a null friend field, split by reason.
- **Batch cost:** Track games per page, friends per viewer, shards touched and matches found.
- **Freshness:** Send a test account's play event every minute and time its arrival on a friend's card.
- **Ingestion:** Track stream lag, worker retries and outbox age.
- **Drift:** Compare the published player count with a direct sum of server rosters for a sample of games.
- **Privacy:** Hide a test account's activity and read a friend's page at once. Any visible result pages the on-call engineer.
- **Caches:** Track hit rates for the friend list and for the page cache, if we add one.

**Follow-ups:**

1. **Ordering by popularity or friends:** Popularity order uses the counts, with a time-decayed score so old games do not stay on top. For friend order, read the 20 latest games of each visible friend, which is about 2,000 entries for 100 friends. Count them by game and pass the top games to discovery as candidates. This also covers the social recommendation variant.
2. **Playing now or played before:** The workers set `_now` to `game_id|server_id` on a start and clear it on the matching end. The reader accepts it only if that server is in the live server list. A crash then needs no cleanup for each player. The card shows "2 friends playing" first and "7 friends played" second.
3. **Unlike and count correction:** Keep one row per (user, game) with the current state. The change in the total is the new state minus the old state, so a repeated unlike changes nothing. The row and an outbox record commit together. A nightly recount fixes any difference and raises an alert if it is large.
4. **Hiding activity:** The change sets one flag, and the next read obeys it. It covers past and future plays. Per-game hiding would add a small set of hidden game IDs to the same hash.
5. **Client crash:** The game server notices the dropped connection and reports a lower count. If the server itself crashes, its report expires after 15 s.
6. **Popular game:** The count reaches hosts through the snapshot, and friend reads are keyed by user. The two hot places are the aggregator and the totals row, which deep dive 4 covers.
7. **Very large friend list:** 1,000 friends make 50,000 checks. I first raise the parallel work and test the latency. If it is too slow, I keep a precomputed row for those few viewers, and I check visibility again at read time. Compressed bitmaps per game also work when user IDs map to dense integers.
8. **Missing friend line:** I go through the read path in order.
   - Check whether the counts still show. If they do, the fault is in the social path.
   - Look up the logged reason for this request, which can be a deadline, a null or a true zero.
   - Compare the friend list with the graph database. An unfriend or a block is a valid cause.
   - Check `_vis` for the friend. A hide is also a valid cause.
   - Compare `played:{friend}` in Redis with the PostgreSQL row. A difference points to the worker or to a bad reload.
   - Check stream lag, if the play was recent.
   - Do not tell the viewer that a friend chose to hide. Support staff should say only that the friend's activity is unavailable.
9. **Degraded modes:** The table above covers them. The rule is that the page always loads, counts may be old, and social data is either correct or absent.
10. **Several regions:** Each user has a home region that takes writes. Aggregators sum players inside each region, and the regional sums are shared every 2 seconds. A hide must reach every region that serves friend data before we confirm it. The simpler option is to read friends' hashes from their home region and accept the extra delay.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are my own guide.

- **IC3:** The candidate separates current players from total plays, batches the 50 games, stores (user, game) activity, and removes repeated events. The page works, and privacy is mentioned.
- **IC4:** The candidate compares both fan-out directions with numbers and picks one. The design has a clear key layout, uses reports with expiry for live counts, counts unique players only on insert, and hides the friend line on failure.
- **IC5:** The candidate gives exact Redis keys, SQL and partition keys, and explains why the key is the user. The candidate shows that a TTL cache can break privacy, handles crashes between the database and the cache, and plans for tail latency.
- **Above IC5:** The candidate also questions the inputs, such as the 50x peak and the daily user mismatch. The answer covers regions, cost, rollout behind a flag, privacy tests in production, and which team owns each service.
