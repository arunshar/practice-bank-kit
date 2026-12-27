# m098: Microblog with posting, timelines and search (answer)

**One-line answer:** Store each post once and send its id through a log. Push ids to follower inboxes for normal authors, merge celebrity posts at read time, search a time-ordered inverted index, and send every read through one hydration step that hides deleted posts.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the API and data, 10 on the three main flows, 15 on two deep dives, and 5 on failures. The reported feedback criticized weak narrowing, so agree on the scope aloud. Draw the data flow by minute 25, because that candidate reached it too late.

**Clarify:**

I would ask these questions first and then state a default for each one.

1. Which of the three jobs matters most to you? I plan to go deep on the home timeline and search.
2. Is the home timeline newest first or ranked? I assume newest first.
3. How stale may a timeline or a search result be? I assume 5 seconds and 10 seconds at p99.
4. How quickly must a deleted post vanish? I assume at once for the author and within 5 seconds for others.
5. Does search cover all history? I assume a fast tier for 7 days and a slower archive.
6. Are private accounts, replies and likes in scope? I assume that they are not.

A strong opening sentence is: "I will design posting, the home timeline and search, I will treat deletion as a hard requirement, and I will leave ranking and notifications for the end."

**Scale:**

The peaks are given in the practice version. Every other input below is my assumption, and I would say so.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average post writes | 200,000 / 5 | 40,000 per second |
| Posts per day | 40,000 x 86,400 | 3.46 billion |
| Posts per active user per day | 3.46 billion / 200 million | about 17 |
| Home reads per active user per day | 1 million x 86,400 / 200 million | 432 |
| New post storage at 1 KB per post | 3.46 billion x 1 KB | 3.46 TB per day |
| One year with 3 copies | 3.46 TB x 365 x 3 | about 3.8 PB |

**Sanity check:** Seventeen posts and 432 home reads per user per day are high. The peaks probably describe a short burst or include automatic refreshes. I size compute for the peak and storage for the average, and I ask the interviewer whether that is fair.

**Push against pull:** Assume that 200 inboxes receive each post on average, after inactive followers and celebrity authors are left out. Assume also that a user follows 200 accounts.

- Push costs 200,000 x 200 = 40 million inbox inserts per second at peak.
- Pull costs 5 million x 200 = 1 billion author timeline reads per second at peak.
- Push does 25 times less work here, so it is the default.

**Inbox tier:** Each entry holds a post id and an author id, which is 16 bytes. An inbox keeps 800 entries for each of 400 million users active in the last week.

- The raw size is 400 million x 800 x 16 bytes = 5.1 TB. With 2x memory overhead it is 10.2 TB, and two copies need 20.5 TB.
- Assume that a node handles 200,000 inserts or 100,000 page reads per second. The load needs 40M / 200K + 5M / 100K = 250 nodes at full use.
- At 60% use that is about 417 primaries, or 834 nodes with one replica each. Each node then holds about 25 GB, so throughput sets the size of this tier.

**Hydration:** Turning ids into posts is the largest load. Five million pages of 50 posts need 250 million post lookups per second, and 250 GB per second at 1 KB each.

- A small cache inside each timeline server should absorb about half, because popular posts repeat.
- The shared cache then serves 125 million keys per second. At 1 million keys per node in batches and 60% use, it needs about 210 nodes.
- Two days of posts take 6.9 TB per copy.
- A refresh sends the newest id that the client holds, so the server returns only newer posts. This cuts both numbers.

**Search tier:** Assume 200 bytes of index per post. Forty partitions take 200,000 / 40 = 5,000 new posts per second each at peak.

- One partition gets 86.4 million posts per day. Seven days are 605 million posts, or about 121 GB, which fits on a 256 GB host.
- Assume that a result cache answers 60% of queries. The other 200,000 per second each visit 40 partitions, which makes 8 million partition queries per second.
- At 10,000 per node and 60% use, that is about 1,330 nodes, or 34 replicas per partition.

I would measure the per-node rates in a load test before buying hardware.

**API:**

```text
POST   /v1/posts                      header: Idempotency-Key
       {text, mediaIds[], visibility}          -> 201 {postId, createdAt}
DELETE /v1/posts/{postId}                      -> 204
PUT    /v1/me/following/{targetId}             -> 204
DELETE /v1/me/following/{targetId}             -> 204
GET    /v1/timelines/home?cursor=&since=&limit=50
GET    /v1/users/{userId}/posts?cursor=&limit=50
GET    /v1/search?q=&hashtags=&from=&to=&sort=recent|relevance&cursor=&limit=50
       list responses                          -> {posts[], nextCursor}
```

- The author id comes from the login token. The server never trusts an author id in the body.
- The idempotency key makes a client retry safe, so one tap creates one post.
- The server extracts hashtags from the text, so the text and the index agree.
- A cursor is an opaque signed string. Offsets are avoided, because new posts shift every offset and deep offsets are slow.

**Data model:**

| Data | Key | Contents | Store |
|---|---|---|---|
| Post | postId | author, time, text, media ids, visibility, state, version | partitioned key-value or wide-column store, 3 copies |
| Author timeline | (authorId, month), then postId descending | post ids | the same kind of store, with a cache |
| Following | followerId, then followeeId | follow time | sharded store |
| Followers | followeeId, bucket, then followerId | last active day | sharded store |
| Home inbox | userId | newest 800 (postId, authorId) pairs | in-memory store, can be rebuilt |
| Search document | partition by hash of postId | terms, hashtags, author, language, time, visibility, version | inverted index |
| Idempotency record | (userId, key) | postId, kept for 24 hours | key-value store |

- **Post id:** The id has 41 bits of milliseconds, 10 bits of worker id and 12 bits of sequence. Sorting by id sorts by time, up to small clock differences. One worker can issue 4,096 ids per millisecond.
- **Why the post is keyed by its id:** Every timeline and search page ends in a lookup by id. A key on the author would put a busy author on one partition.
- **Why follows are stored twice:** The read path asks whom a user follows. The fanout path asks who follows an author. The follower list is split into buckets so that a huge list does not sit on one partition.
- **Source of truth:** The post and following tables are the truth. The follower table, inboxes, caches and index are derived, so each one can be rebuilt.

**Architecture:**

```text
 client -> CDN / gateway (login, rate limits)
             |            |                |
          POST/DELETE    home/profile     search
             v            v                v
        Post service   Timeline service   Search service
             |          |     |    |         |
             v          |     |    |         v
        Post store      |     |    |     Index partitions
             |          |     |    |     (time-ordered)
     change log (outbox)|     |    |         ^
             v          |     |    |         |
        Event log ------|-----|----|---------+  indexer
          |      |      |     |    |
          |      |      |     |    +--> Hydration <-- Search service
          |      |      |     |         post cache, then post store
          |      |      |     |         (drops deleted and hidden posts)
          |      |      |     |
          |      |      |     +--> celebrity posts, held in process
          |      +------|--------> (broadcast of celebrity posts, deletes)
          v             v
        Fanout ---> Home inboxes
          ^
          |
     Followers table
```

**Write flow:**

1. The gateway checks the login and the rate limit. The post service checks the text length.
2. The service creates an id and claims the idempotency key with a conditional write that stores this id. A retry finds the claim and reuses the same id, even if the first attempt stopped halfway. The service then writes one row to the post store on a majority of copies.
3. It also writes the author timeline and the post cache. A consumer repairs these two if the write fails.
4. It returns success. The store's change log acts as the outbox, so a saved post always produces an event.
5. Consumers read the event and update inboxes, the search index and the author timeline. Each consumer is idempotent by post id and version.

**Home read flow:**

1. Read the inbox page and the cached list of followed accounts.
2. Merge recent posts by followed celebrities and the reader's own newest posts.
3. Drop duplicates and any author whom the reader no longer follows.
4. Hydrate a few more than 50 ids, drop deleted posts, and return 50 with a cursor.

**Search flow:**

1. Normalize the query and check the short-lived result cache.
2. Send the query to one replica of each partition, and merge the best results.
3. Hydrate through the same step as the timeline, so a deleted post is dropped there too.

**Deep dives:**

**1. Celebrity fanout:** A post by an author with 50 million followers would add 50 million inserts. That is more than one full second of the whole peak budget, and normal posts would wait behind it.

- Authors above about 100,000 active followers become pull authors. The threshold is a setting, and I would tune it from the fanout lag.
- A simple pull creates a new hot spot. If a reader follows 10 such authors, 5 million reads make 50 million extra lookups per second.
- The set of pull authors is small, so each timeline server keeps their recent ids in its own memory. Fifty thousand authors x 100 ids x 16 bytes is only 80 MB.
- Servers receive these posts by broadcast and do not poll. At 10 posts per author per day the stream averages about 6 posts per second, so 1,000 servers together get about 6,000 messages per second.
- An author who crosses the threshold is handled by both paths for a short time. The merge removes duplicates by post id. Separate up and down thresholds stop an author from switching back and forth.
- A very active author with a normal follower count is limited by the posting rate limit.

**2. Deletion:** Cleaning 200 inboxes, several caches and an index takes time, so correctness cannot depend on the cleanup.

- Inboxes and the index hold ids only, so no page can show text without hydration. Hydration is the single gate.
- A delete writes state = deleted and version + 1 in the post store. It then writes a small tombstone to the shared post cache before it returns.
- Cache writes compare versions. A slow reader that loaded the old post cannot overwrite the tombstone.
- The in-process cache receives a delete broadcast. Its entries also expire after 3 seconds, so a missed broadcast has a fixed bound. That leaves 2 seconds of the 5-second target for the tombstone to reach another region.
- The delete call reports success only after the tombstone is in the shared cache of the home region. If that write fails, the service returns an error that is safe to retry, and a log consumer also retries the tombstone.
- Other regions get the tombstone from the log. The 5-second target covers this copy, and the deletion probe checks it.
- Requests from the author skip the in-process cache for the author's own posts, so the author sees the deletion at once.
- Background consumers later remove the id from the index and the author timeline. Inboxes can keep the dead id until it ages out, because hydration hides it.
- Text and media are erased from storage after a retention period that the legal team sets. The tombstone stays.

**3. The search index:** An inverted index maps each term to the list of posts that contain it.

- **Partitioning:** I split by post id, so each partition holds a complete small index. One post then touches one partition. Splitting by term would send a common word to one hot machine, and it would make AND queries move long lists between machines.
- **Recency order:** Each list is stored newest first, in time segments. A newest-first query reads the newest segment and stops when it has enough matches. A time range skips whole segments.
- **Freshness:** New posts go into a small in-memory segment that is searchable within about a second. Segments are frozen and merged later.
- **AND queries:** The partition starts with the shortest list and skips through the longer ones. Hashtags are separate terms, so "#duluth" does not match the plain word.
- **Relevance:** Each partition scores by text match, age and author quality, and returns its best 200. The search service merges them and can rerank with engagement counts.
- **Slow partitions:** With 40 partitions, a query meets at least one partition above its p99 about 33% of the time, because 1 - 0.99^40 = 0.33. The service sends a second copy of a slow request to another replica. After a deadline it returns partial results with a flag.

**4. Pages that change while you read:**

- **Home and profile:** The cursor is the last post id that the page returned. The next page asks for smaller ids, so new posts do not shift it.
- **Late arrivals:** Fanout can deliver an older id after a newer one. A refresh therefore overlaps the last 60 seconds, and the client removes duplicates.
- **Deep scrolling:** After 800 entries the service pulls from the author timelines. This is slower, but few readers go that far.
- **Search by relevance:** Scores change, so I freeze up to 500 result ids for 10 minutes, and the cursor points into that list.

**5. Follow and unfollow:** An unfollow takes effect through the filter in step 3 of the read flow, so no inbox needs a rewrite. A new follow merges the author's latest 50 ids into the inbox in the background. A user who returns after a long absence gets an inbox that is rebuilt from the author timelines.

**6. Rate limits:** The gateway keeps token buckets per user and per address. Example limits are 300 posts per 3 hours and 60 searches per minute. Overload protection is separate. When the system is overloaded, it first drops relevance reranking, then archive search, and keeps posting and home reads.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Hybrid push and pull | reads are fast and celebrity posts are cheap | two paths and a merge | pure pull is enough for a small product |
| Ids in inboxes, not full posts | one gate for deletes and small memory | a large hydration tier | copy the text only if deletion could lag |
| Partition the index by post | cheap writes and even load | every query visits all partitions | split by time first for a large archive |
| Reply after the post is saved | posting stays fast when fanout is slow | followers see it a few seconds later | I would keep this choice |
| In-memory inbox, no disk copy | cheap, high write rate | a lost node needs a rebuild | add snapshots if rebuilds hurt reads |
| Home region for each author's writes | simple versions with no conflicts | distant authors wait longer | only if write latency misses its target |

**Consistency:** The author's own post and deletion are read-your-writes. The post response returns the new id, and the client sends it back on the next read so that the server can merge it. Home timelines and search are eventually consistent. I choose availability for reads, because a timeline that is a few seconds old is better than an error.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Fanout falls behind | new posts arrive late | add consumers, lower the pull threshold, serve inactive users last |
| Inbox node dies | some readers miss a cache | promote the replica, or rebuild from author timelines with a concurrency limit |
| Shared post cache fails | the post store gets a flood | combine identical requests, limit store traffic, and serve shorter pages |
| Event log is down | posts save, but nothing spreads | the change log keeps the events, and consumers replay them later |
| Bad event blocks a consumer | one partition stops | retry with backoff, then move it to a dead letter queue and alert |
| Index partition is slow or lost | results are slow or incomplete | hedge the request, return partial results, and rebuild from the log |
| Hot search term | one query repeats at a high rate | cache the result for 1 to 2 seconds and combine identical requests |
| Region is lost | users there see errors | route reads to another region, then move the write home of its authors |

**Region loss detail:** Replication between regions is asynchronous, so a failover can lose the last second of writes. I would state that limit. If the product cannot accept it, a write must also wait for a copy in a nearby region, and posting gets slower.

**Metrics:**

- **User view:** Track p50, p95 and p99 latency and the error rate for each endpoint, and the rate of empty home pages.
- **Freshness:** Track the time from post to inbox and from post to searchable. A synthetic account posts every minute and measures both.
- **Deletion:** Track the time from delete to the last sighting. A probe deletes a post and then reads the timeline and search in every region.
- **Pipelines:** Track consumer lag, dead letter counts, and duplicate or out-of-order events.
- **Resources:** Track cache hit rates, hot partitions, and partitions that miss the search deadline.
- **Abuse:** Track rejected requests per user and sudden bursts of equal posts.

**First alerts:** I would page a person when the deletion probe exceeds 5 seconds, when home p99 exceeds 300 ms for 5 minutes, or when fanout lag exceeds 30 seconds.

**Follow-ups:**

1. **Celebrities:** Do not push their posts. Broadcast them to timeline servers, keep them in process, and merge at read time.
2. **Deletion:** Update the truth, write a versioned tombstone to the cache, and hide the post at hydration. Clean the derived copies later.
3. **Paging:** Use the last post id as the cursor. Freeze a result list for relevance order.
4. **Consistency:** Promise read-your-writes to the author only. Let other reads lag by seconds.
5. **Abuse and overload:** Use token buckets for users, and drop optional work first when the system is overloaded.
6. **Growth:** Add store partitions with consistent hashing. Add index replicas for more queries, and add partitions for more posts. A new partition count needs a second index built from the log, followed by a traffic switch.
7. **Ranked timeline:** Keep the same candidate ids and add a scoring step after the merge. Keep newest first as the fallback when the scorer is slow.
8. **Private accounts:** Check visibility at hydration against the follow table, and keep private posts out of the public index.
9. **Search over all history:** Store older months in SSD partitions. Query them only when the time range or a lack of results requires it.

**What a strong answer shows at each level:**

The report does not state a level, so these bars are my own guide.

- **E4:** The candidate draws working write, home and search flows with a clear API and data model. They explain push and pull, and they know what an inverted index does.
- **E5:** The candidate narrows the scope, does the arithmetic, and lets the numbers choose the design. They reach the hybrid fanout, make deletion correct under races, and explain index partitioning without help.
- **E6:** The candidate questions the given traffic, finds the second hot spot in celebrity pull, and names hydration as the largest load. They set freshness and deletion targets, plan region loss and rollout, and say what they would build first.

**Common mistakes:**

- The candidate lists many components and never walks one post through them.
- The candidate deletes from the database and forgets the inboxes, caches and index.
- The candidate names a search product and cannot explain its postings or partitions.
- The candidate uses offsets for paging.
