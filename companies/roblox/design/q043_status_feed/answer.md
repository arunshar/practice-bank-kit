# q043: Status update feed (answer)

**One-line answer:** Store each update once, push its id into the timelines of active followers, and pull updates by very large creators at read time. Send open screens a small hint over a socket, and keep presence in a separate in-memory system that never touches the post path.

**Time plan for 60 minutes:** Spend 5 minutes on scope, 7 on scale, 8 on the API and data, 12 on the main flows, 18 on two deep dives, 7 on failures and 3 on a summary. The prompt is one sentence, so agree on the scope aloud first.

**Clarify:**

I would ask these questions and offer a default for each one.

| Question | Default used here |
|---|---|
| Is the graph made of mutual friends, one-way follows, or both? | Both. Friends are capped at 1,000, and creators can have millions of followers. |
| Does the app show who is online? | Yes, to friends only. |
| Is it a history of updates or one current status? | A history, newest first. |
| What does near real time mean? | 5 seconds at p95 for an update by a normal author. |
| What is the traffic? | 100 million daily users, 10 million online at peak, and 20 million updates a day. |
| Must an author see the update at once? | Yes. |
| Are updates screened for safety? | Yes, before others can see them. |

**Priorities:** Reads must stay available, and a timeline that is a few seconds old is acceptable. Three cases are strict. They are the author's own update, a delete, and a block.

A strong opening sentence is: "I will treat updates and presence as two systems, because an update must be durable and a presence change is worthless after a minute."

**Scale:**

Every input is my assumption, and I would say so.

| Quantity | Arithmetic | Result |
|---|---|---|
| Updates, average | 100M x 0.2 / 86,400 | about 231 per second |
| Updates, peak | 231 x 5 | about 1,160 per second |
| Timeline loads, average | 100M x 10 / 86,400 | about 11,600 per second |
| Timeline loads, peak | 11,600 x 5 | about 58,000 per second |
| Update storage at 1 KB | 20M x 1 KB | 20 GB per day |
| One year with 3 copies | 20 GB x 365 x 3 | about 22 TB |

**Push against pull:**

- Push writes to 100 active followers per update. That is 1,160 x 100 = 116,000 timeline inserts per second at peak.
- Pull reads about 200 authors per load. That is 58,000 x 200 = 11.6 million author reads per second at peak.
- Push does about 100 times less work here, so it is the default.

**Creator switch point:**

- I provision 250,000 inserts per second, which is about twice the peak. One update may use 10% of that, or 25,000 per second.
- The freshness target is 5 seconds. I keep 3 seconds for screening and queueing and 2 seconds for writing.
- The switch point is therefore 25,000 x 2 = 50,000 active followers. It is a setting that I would tune from measured lag.
- An update with 5 million active followers would need 200 seconds at that share, so push cannot meet the target.

**Timeline memory:** An entry holds an update id and an author id, which is 16 bytes. For 200 million users active in the last 30 days, 500 entries need 200M x 500 x 16 bytes = 1.6 TB. With 2x overhead and one replica that is 6.4 TB, or 100 nodes with 64 GB of usable memory. The 2x figure needs Redis's compact list encoding for sorted sets of up to 500 entries. The default limit is lower, and the normal encoding would use several times more memory.

**Hydration:** Turning ids into text needs 58,000 x 30 = 1.74 million lookups per second, because I fetch 30 to fill 20 slots. A 95% cache hit rate leaves about 87,000 per second for the store.

**Live connections:** One gateway node holds an assumed 100,000 sockets and runs at 60% of that. Ten million sockets need 10M / 60,000 = about 167 nodes. I also assume that 1 million of those 10 million users have the timeline on screen.

**Presence:** Assume 10 changes per active user each day, such as coming online, joining an experience or leaving.

| Who receives a change | Arithmetic at peak | Messages per second |
|---|---|---|
| Changes themselves | 100M x 10 / 86,400 x 5 | about 58,000 |
| Every friend | 58,000 x 100 | 5.8 million |
| Friends who are online (10%) | 58,000 x 10 | 580,000 |
| Online friends with that person on screen (assume 10%) | 58,000 x 1 | about 58,000 |

The last row decides the design. Presence should go only to clients that are watching. It should never be written into 100 timelines.

**API:**

```text
POST   /v1/updates                   header: Idempotency-Key
       {text, mediaId?, audience: friends|followers}
                                     -> 201 {updateId, createdAt, state}
DELETE /v1/updates/{updateId}        -> 204
GET    /v1/timeline?cursor=&limit=20 -> {items[], nextCursor, refreshToken}
GET    /v1/timeline?since={refreshToken}
                                     -> {items[], refreshToken, reset}
GET    /v1/users/{userId}/updates?cursor=
GET    /v1/presence?userIds=         -> {userId: {state, version}}

Socket, client to server:  watch {userIds[]}, unwatch {userIds[]}, pong
                           timeline_open {}, timeline_closed {}
Socket, server to client:  timeline_hint {}
                           update_removed {updateId}
                           presence {userId, state, version}
```

- The caller's identity comes from the session token and never from the body.
- The idempotency key makes a retried post return the first update.
- Cursors are opaque and signed. They hold the last update id, so new updates do not shift later pages.
- The hint carries no content. The client then calls the normal timeline API, so all privacy checks stay in one place.

**Data model:**

| Data | Partition key, then sort key | Contents | Store |
|---|---|---|---|
| Update | author_id, then update_id descending | text, media id, audience, state, version | replicated wide-column store or sharded SQL |
| Following | viewer_id, then author_id | kind (friend or follow), created time | sharded SQL, source of truth |
| Followers | (author_id, bucket), then viewer_id | last active day | derived copy for fan-out |
| Block | user_id, then blocked_id | created time | sharded SQL |
| Author mode | author_id | push or pull, active follower count | sharded SQL, cached |
| Idempotency record | (author_id, key) | update id, kept for 24 hours | key-value store |

**Redis keys:**

```text
tl:{viewerId}      sorted set  score 0, member = updateId + authorId as 16 big-endian bytes, cap 500
upd:{updateId}     hash        text, author, audience, state, version
conn:{userId}      hash        connId -> gatewayId, gateway epoch, activity
gw:{gatewayId}     string      epoch, expires after 15 s
pres:{userId}      hash        state, version, lastSeen
```

- **Ids:** An update id is a 64-bit number that starts with the time in milliseconds. Sorting by id is close to sorting by time.
- **Sorted set detail:** A Redis score is a double, which is exact only up to 2^53, so a 64-bit id must not be the score. All scores are 0, and fixed-width members sort by their bytes.
- **Partition by author:** One write creates both the update and the author's own list. The timeline entry carries the author id, so hydration knows the full key.
- **Two follow tables:** The read path asks whom a viewer follows, and fan-out asks who follows an author. Buckets keep a huge follower list off one partition.
- **What can be lost:** Every Redis key can be rebuilt or will repair itself. The update, following and block tables are the truth.

**Main queries:**

```sql
-- the author's own newest updates, and the pull path
SELECT update_id, text, audience, state, version
FROM   updates
WHERE  author_id = ? AND update_id < ?
ORDER  BY update_id DESC LIMIT 20;

-- one fan-out batch
SELECT viewer_id FROM followers
WHERE  author_id = ? AND bucket = ? AND viewer_id > ?
ORDER  BY viewer_id LIMIT 1000;
```

**Architecture:**

```text
                         client
              HTTP  |                |  socket
                    v                v
            API gateway          Socket gateways <------------------+
            (login, limits)      | connect, close     ^ hints       | presence
              |        |         v                    |             | changes
            POST      GET     Presence service --> Watch router ----+
              v        |         |                 (who watches whom)
        Update service |         v
              |        |     Presence cache
              v        |
         Update store  |
              | change stream
              v        |
        Safety check   |
              | approved
              v        |
          Event log    |
           |     |     |
      push |     | pull authors
           v     |     |
       Fan-out   |     |
        workers  +-----|----> broadcast to timeline servers
         |    |        v
         |    +--> hint for open timelines --> Socket gateways
         v
     Timeline cache -> Timeline service -> Hydration -> page
                       (merge, filter)     (update cache, then store)
```

**Write flow:**

1. The update service claims the idempotency key with a new update id. A retry reuses the same id.
2. It writes one row with state `pending` to a majority of copies and then returns 201. Only the author can see a pending update.
3. The change stream sends the row to the safety check. An approval changes the state from `pending` to `live`, raises the version and emits an event. The change is conditional on `pending`, so a late approval cannot revive an update that the author has deleted. A rejection sets `rejected`, and the author is told.
4. Fan-out reads the author's mode. In push mode it adds the id to each active follower's timeline in batches of 1,000. It skips the wider followers when the audience is friends only.
5. In pull mode it broadcasts one small record to every timeline server.
6. It sends a hint to the gateways of followers who have the timeline on screen. That is 1 million of 100 million daily users, or 1% of active followers. The rate is about 1,160 x 100 x 1% = 1,160 hints per second at peak.

A crash between the store and the log loses nothing, because the change stream is read from the committed rows. Adding the same id twice to a sorted set has no effect, so retries are safe.

**Read flow:**

1. Read the timeline page, the following list and the block list in parallel.
2. Read the viewer's own newest updates with a strong read of the viewer's partition.
3. Add recent updates by followed pull authors from the server's own memory.
4. Merge by update id, and drop duplicates and authors who are no longer followed or are blocked.
5. Hydrate 30 ids. Drop anything that is not live or not visible to this viewer. The viewer's own pending updates stay.
6. Return 20 items. The client asks for presence of the visible friends in a second call, so a slow presence system cannot delay the text.

**Deep dives:**

**1. Freshness on an open screen:**

I compared three ways to deliver changes to the 1 million open timelines.

| Method | Load or delay | Verdict |
|---|---|---|
| Poll every 5 seconds | 1M / 5 = 200,000 requests per second, over 3 times the normal loads, and most return nothing | too costly |
| Poll every 60 seconds | 1M / 60 = about 17,000 small requests per second, and 30 seconds of delay on average | a good safety net |
| Socket hint, then a fetch | about 1,160 hints per second, and 1 or 2 seconds of delay after fan-out | the default |

- The socket is a speed-up and never the source of truth. A lost hint costs freshness but not data.
- The client merges hints. Ten hints in 3 seconds cause one fetch. The screen shows a "new updates" button, so the text does not jump.
- After a reconnect the client always calls the timeline with its refresh token. This finds what it missed while offline, apart from the late case below.
- Fan-out can insert an older id after a newer one. The refresh therefore overlaps the last 60 seconds, and the client removes duplicates by id.
- An update held for a long safety review has an old id, so a refresh can miss it. The next full load finds it.
- If fan-out lag is above 60 seconds, or the gap is longer than the cached timeline, the server sets `reset`. The client then loads the first page again.
- Updates by pull authors would cause a burst of fetches from many open screens at once. I send no hint for them. The 60-second poll finds them, or the next normal load does.

That last choice breaks the 5-second goal for open screens that follow big creators. I would state this to the interviewer. If creators matter more, I send hints for them spread over 30 seconds.

**2. Creators and the hybrid:**

- Authors above 50,000 active followers use pull, and they return to push below 40,000. The gap stops repeated switching.
- The mode is stamped on each update when it is published. The stamp decides its path even if the author changes mode a second later.
- Suppose 20,000 authors use pull and each server keeps 50 ids per author. That is 20,000 x 50 x 16 bytes = 16 MB, so it fits in process memory.
- Pull updates stay in that memory after an author returns to push. The merge removes duplicates.
- A timeline server that restarts reloads this memory from the update store before it takes traffic.
- Pure push is enough for the friends-only variant, because the cap of 1,000 friends bounds every fan-out.

**3. Presence:**

- **Detecting online:** The gateway already knows which sockets are alive, because it pings each one every 30 seconds. It drops a socket after two missed pings.
- **Avoiding heartbeat writes:** One cache write per user every 30 seconds would be 10M / 30 = 333,000 writes per second. I renew one lease per gateway instead. A connection counts only while its gateway's lease is alive and the epoch matches.
- **Avoiding flicker:** A closed socket starts a 20-second grace timer. The user becomes offline only if no device has connected when the timer ends.
- **Silent loss:** A phone that loses signal closes no socket. Detection takes 60 to 90 seconds of missed pings plus the grace period. A clean close takes about 20 seconds. I would state both numbers.
- **Gateway crash:** The presence service sees the lease expire. It then starts the grace timer for every user of that gateway, and most of them reconnect in time.
- **Several devices:** A user is online if any connection is valid. The richest activity wins, so "in an experience" beats "online".
- **Sending changes:** A client watches only the friends on its screen, up to 50 at a time. The watch router maps each watched user to the gateways that need the change.
- **No missed change:** The client starts the watch first and then reads a snapshot. Each state has a version, so an older message cannot replace a newer one.
- **Privacy:** The router checks the friendship, the block list and the user's presence setting when a watch starts. An unfriend, a block or a setting change ends the watch. A hidden user looks the same as an offline user.
- **Memory:** 10 million online users x 200 bytes is about 2 GB, so the size is small. The message rate is the hard part.

**4. Delete, block and audience changes:**

- Timelines hold ids only, so no text can appear without hydration. Hydration is the one place that enforces visibility.
- A delete sets the state and raises the version in the store. It then writes a versioned tombstone to the update cache before it returns.
- A cache write with a lower version is refused, so a slow reader cannot bring the old text back.
- Other regions receive the tombstone through the log. A best-effort `update_removed` message also clears open screens.
- An unfriend or a block takes effect at the filter in step 4 of the read flow. The dead ids can stay in the timeline until they age out.
- A new follow copies the author's newest 20 ids into the timeline in the background.
- A user who returns after 30 days gets a timeline rebuilt from the author partitions.
- A moderation takedown uses the same path as a delete.

**5. Regions:** Each user has a home region that accepts that user's writes, so versions never conflict. The event log is copied to other regions, and each region fills the timelines of its own users. A strong read of a viewer's own updates goes to the home region. Presence changes are about 58,000 per second x 100 bytes = 5.8 MB per second, so I copy them to every region.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Push by default, pull for creators | cheap reads and bounded writes | two paths and a merge | use pure push if every audience is capped |
| Hint, then fetch | one place for privacy, and loss is harmless | one more request | send the content directly for a chat product |
| Ids in timelines | deletes are correct at once | a hydration step | I would keep this choice |
| Screen after saving, before fan-out | posting stays fast | others wait for the check | screen before the reply if the check is always under 100 ms |
| Presence in memory only | very cheap and fast | state is lost in a crash | I would keep this, because clients reconnect and rebuild it |
| Lease per gateway | removes 333,000 writes per second | a reader must also check the lease | use per-user expiry in a small product |
| Strong read for the author's own updates | the author never misses a post | one extra read, sometimes in a far region | use a version token if that read is too slow |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Fan-out falls behind | updates arrive late | add workers, lower the switch point, and serve inactive users last |
| Safety check is slow or down | updates stay pending | keep them pending, alert, and never skip the check |
| Socket gateway dies | about 60,000 users disconnect | clients reconnect after a random delay, and the lease expires within 15 seconds |
| Many gateways restart together | a flood of new connections | limit accepts per node, deploy in small groups, and drain first |
| Timeline cache shard is lost | some readers miss the cache | promote the replica, or rebuild from author partitions with a concurrency cap |
| Presence cache is down | no online status | hide the status dots and keep serving text |
| A popular update is read by everyone | one cache key is hot | keep it in process memory for up to 3 seconds and combine identical requests |
| Event log is down | updates save but do not spread | the change stream keeps its position and replays later |
| Home region is lost | its users cannot post | keep serving reads elsewhere, then move the home region, and accept the loss of the last moments of writes |

The process-memory copy can also hide a delete. Its 3-second limit stays inside the 5-second delete target.

**Metrics:**

- **Freshness:** Measure the time from commit to approval, to timeline insert, and to display on an open client. Report each by audience size.
- **User view:** Track p50, p95 and p99 latency, the error rate and the rate of empty pages.
- **Presence:** Track changes per second, messages sent per change, and the share of users who go offline and return within a minute.
- **Correctness:** Test accounts post, delete and block every minute in each region, and they check what other accounts see.
- **Audit:** Compare a sample of served timelines with a slow exact version built by pull. This finds lost updates that cause no error.
- **Sockets:** Track open connections, reconnect rate, and the depth of each send buffer.

**First alerts:** I would page a person when freshness p95 stays above 5 seconds for 5 minutes, when the delete probe fails, or when the reconnect rate jumps.

**Follow-ups:**

1. **Push or pull:** I use both, and I switch at 50,000 active followers. The number comes from the write share and the freshness budget.
2. **Open screens:** A socket carries a hint, and the client fetches the new items through the normal API.
3. **Catching up:** The refresh token, a 60-second overlap and the `reset` flag cover short and long gaps.
4. **Online detection:** Socket pings, a lease per gateway and a 20-second grace period decide it.
5. **Presence path:** Presence is short-lived and changes often. It goes only to watchers, and it is never stored in timelines or in the event log for posts.
6. **Delete, unfriend, block and audience:** The read-time filter and the hydration check apply all four on the next load.
7. **Keys and queries:** The data model section gives them. I would write down the partition key first, because it decides which queries are cheap.
8. **Failures:** Updates are durable in the store, and everything else is rebuilt or reconnects.
9. **Safety screening:** Updates start as pending. An automatic check approves or rejects most of them, and unclear cases wait for a person. A report button and the takedown path cover mistakes.
10. **Ranked feed:** The merged ids become candidates, and a scoring step runs before hydration. Newest first stays as the fallback. A saved order keeps pages stable.

**Current status only:** This variant stores one row per user, and a newer version replaces it. The first page reads up to 1,000 friends with batched lookups, and changes reach watchers through the presence router. It needs no timeline fan-out.

**What a strong answer shows at each level:**

The report gives no level or rubric, so these bars are my own guide.

- **Mid-level (IC3):** The candidate draws working write and read paths, explains push and pull, and separates ids from text. They know why sockets help and what a client does after a reconnect.
- **Senior (IC4):** The candidate sets the scope of a vague prompt and derives the switch point from numbers. They treat presence as its own system, make retries and deletes safe, and name a fallback for each failure.
- **Staff (IC5 and above):** The candidate gives Redis keys, partition keys and queries without being asked. They show how presence traffic falls from 5.8 million to 58,000 messages per second. They handle regions, reconnect floods and safety, and they say what to build first.

**Common mistakes:**

- The candidate sends online status through the same queue as updates.
- The candidate treats the socket as reliable and has no way to catch up.
- The candidate forgets that the author must see their own update at once.
- The candidate deletes the row and leaves copies in caches.
- The candidate draws boxes for 30 minutes and gives no keys or numbers.
