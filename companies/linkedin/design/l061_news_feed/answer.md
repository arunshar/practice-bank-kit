# l061: Ranked news feed or timeline, full design answer

**Answer in brief:** Push post IDs into follower inboxes for ordinary authors, and pull recent posts at read time for authors with very large audiences. Merge the two at read time, add the viewer's own posts from a strongly consistent read, then rank in two stages. Say this in the first five minutes, because the push and pull boundary shapes every other choice.

## **Clarify:**

Ask these questions first, and offer the default if the interviewer has no preference.

| Question | Default used here |
|---|---|
| How many daily members, page loads and posts? | 200 million members, 10 page loads each, 10 million posts |
| How fresh must a followed post be? | 5 seconds at p95 for ordinary authors |
| How fast must the first page load? | 200 ms at p95 at the server |
| Does the author need stronger consistency than followers? | Yes, the author sees the post on the next read |
| How far back can a member scroll? | 500 recent entries from the inbox, then 12 months from the read path |
| Do I design the ranking model? | No, I call it through a fixed contract |

**Priorities:** Availability matters more than perfect freshness for followers. A slightly stale feed is acceptable, but an empty feed is a failure. The author's own post is the one case where consistency is required.

## **Scale:**

All inputs are assumptions from question.md.

**Request rates:**

- Feed reads are 200M x 10 = 2B a day. That is 2B / 86,400 = about 23,000 a second on average and about 70,000 a second at peak.
- Posts are 10M a day, or about 116 a second on average and about 350 a second at peak.
- The ratio is 200 page loads for each post.

**Ordinary fan-out:**

- Inbox inserts are 10M x 300 = 3B a day. That is about 35,000 a second on average and about 104,000 a second at peak.
- I provision 200,000 inserts a second, which leaves nearly 2 times headroom at peak.

**One very large author:**

- A post to 10M followers needs 10M inserts. At the full 200,000 a second it takes 50 seconds, and every other post waits.
- If one post may use only 10% of the fleet, it gets 20,000 inserts a second. The same post then takes 500 seconds, which is over 8 minutes.
- Twenty such posts in one hour add 200M inserts. That is about 55,600 a second for the whole hour, which is more than the ordinary average load.

**Where the design switches:**

- The freshness budget is 5 seconds. I reserve 2.5 seconds for queueing and 2.5 seconds for writing.
- One post may use 20,000 inserts a second, so 2.5 s x 20,000 = 50,000 followers.
- The first boundary is therefore 50,000 followers. It is a configuration value, and I would tune it from measured delivery lag.

**Inbox memory:**

- An entry holds a post ID, an author ID, a score and flags. I budget 64 bytes with overhead.
- One inbox is 500 x 64 = 32 KB. Caching 250M recently active members needs 8 TB, or 16 TB with one replica.
- At 64 GB of usable memory per node, that is 250 nodes.

**Large-author cache:**

- Suppose 100,000 authors are above the boundary, and I keep 50 recent entries for each at 40 bytes.
- That is 100,000 x 50 x 40 = 200 MB. Every feed server can hold all of it in process memory.

**Bodies:**

- 10M posts x 2 KB = 20 GB a day, or 7.3 TB a year. Three replicas need about 22 TB a year.
- The service fetches 30 bodies to fill 20 slots after filtering. Peak hydration is 70,000 x 30 = 2.1M post lookups a second, and a 95% cache hit rate leaves 105,000 a second for the store.
- Peak text traffic is 70,000 x 40 KB = 2.8 GB a second, or about 22 Gbit a second.

## **API:**

```text
POST /v1/posts
  headers: Idempotency-Key
  body:    { text, media_refs[], visibility }
  201:     { post_id, created_at, post }

GET /v1/feed?limit=20&cursor=<opaque>
  200:     { items: [ {post_id, author, body, counts, reason} ],
             next_cursor, degraded: false }

DELETE /v1/posts/{post_id}
PUT    /v1/follows/{author_id}
DELETE /v1/follows/{author_id}
POST   /v1/feed/events      { impressions[], dwell[], hides[] }
```

- The caller's identity comes from the session token and never from a request field.
- The idempotency key makes a retried publish return the first post, so a timeout does not create a duplicate.
- The cursor is opaque and signed. It names a ranked session and an offset, or a time position for older history.

**Ranking contract:** `score(viewer_id, candidates[], context) -> scores[]` has a 20 ms deadline. The feed service falls back to the stored base score when the call is late.

## **Data model:**

| Store | Key | Value | Reason |
|---|---|---|---|
| Posts (replicated wide-column or sharded SQL) | partition `author_id`, sort `post_id` descending | body, media refs, visibility, state, delivery mode | One partition holds both the post and the author's outbox, so one write creates both. |
| Follows by viewer | partition `viewer_id`, sort `author_id` | followed_at, affinity | The read path needs the list of followed authors. |
| Followers by author | partition `(author_id, bucket)`, sort `follower_id` | none | Fan-out scans it in pages. Buckets stop one author from filling a partition. |
| Inbox, durable (log-structured key-value) | partition `viewer_id`, sort `post_id` descending | author_id, base score, flags | An insert is an upsert on post ID, so a retry is harmless. |
| Inbox, cache | `viewer_id` | up to 500 recent entries | It serves active members and evicts by LRU. |
| Author state | `author_id` | active follower count (refreshed daily), mode, time of last mode change | It decides push or pull. |
| Feed session, cache | `session_id` | ranked list of about 200 post and author ID pairs, 15 minute expiry | It keeps pagination stable. |

- Post IDs are 64-bit and ordered by time, so sorting by ID is close to sorting by creation time.
- The inbox holds references only. An edited or deleted post changes in one place, and ranking changes never copy bodies.
- The two follow tables are separate because each query needs a different partition key. The viewer table is the source of truth, and a change stream maintains the other one.

**Session memory:** Peak session starts are 200M x 4 / 86,400 x 3 = about 28,000 a second. Each entry holds a post ID and an author ID, because the posts store is partitioned by author. With a 15 minute life and 3.2 KB for each session, that is 28,000 x 900 x 3.2 KB = about 80 GB.

## **Architecture:**

```text
PUBLISH PATH (synchronous, short)
 client -> API -> Post service --write--> Posts store (author partition)
                      |                        |
                      +<-- 201 after commit    | change stream
                                               v
INBOX PATH (asynchronous)                Fan-out planner
                                  mode=push |        | mode=pull
                                            v        v
                       batch queue (small and large  Recent-post broadcast
                       author lanes)                 |
                                            |        v
                                     Fan-out workers   in-process cache of
                                            |          large-author posts
                                            v          (on each feed server)
                            Inbox store --> Inbox cache          |
                                                 |               |
READ PATH                                        v               v
 client -> API -> Feed service --> [ inbox ] + [ pulled authors ] + [ own posts ]
                       |            + follow list      (strong read of own partition)
                       v
        filter, dedupe -> stage 1: base score with decay -> top 200
                       -> stage 2: live features, light rerank, diversity
                       -> save session -> hydrate 20 bodies -> client
```

**Publish path:** The post service writes one row and returns after the commit. The change stream feeds the planner, so a crash between the database write and the queue cannot lose an event.

**Inbox path:** The planner reads the author's mode and stamps it on the event. In push mode it pages through the follower list, skips members who are missing from a shared set of active members, and creates batches of up to 1,000. In pull mode it broadcasts one small record to all feed servers.

**Cache path:** Workers write the durable inbox first and then append to the cached copy if one exists. A cache miss loads the inbox from the durable store. A short lease on the key makes a concurrent append merge with the load, so the load cannot overwrite it.

**Read path:** The feed service fetches its three sources in parallel. It merges by post ID, removes duplicates, ranks, and then hydrates.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Authentication and routing | 10 ms |
| Inbox, follow list and own posts in parallel | 20 ms |
| Merge, filter and stage 1 | 10 ms |
| Live features | 30 ms |
| Rerank | 20 ms |
| Hydrate about 30 bodies, to return 20 after filtering | 30 ms |
| Slack for retries and hedged reads | 80 ms |
| **Total:** | 200 ms |

## **Deep dives:**

### 1. The push and pull boundary

| | Push on write | Pull on read | Hybrid |
|---|---|---|---|
| Write cost per post | One insert per follower | One write | Bounded by the threshold |
| Read cost | One inbox read | One read per followed author | One inbox read plus a memory lookup |
| Freshness | Depends on audience size | Immediate | Seconds in both cases |
| Main weakness | Large authors create bursts | Members who follow many accounts read slowly | Two code paths and a transition to manage |

Pull does not always reduce total work. An author who posts once a day costs one insert per follower. The same author costs four lookups a day for each daily reader who opens four sessions. The hybrid pays off for two other reasons. It removes the burst that delays everyone else, and it turns pull lookups into local memory reads, because the set of large authors is small.

**Active followers only:** Push skips followers who have not opened the feed for 30 days. Their inboxes would be written and never read. The threshold then compares against active followers, which is the number that really drives the cost.

**Changing mode without losing posts:** An author can cross the boundary in either direction, so I use these rules:

1. The planner stamps the mode on each post at publish time. The stamp decides how that post travels, even if the author changes mode a second later.
2. An author moves to pull at 50,000 active followers and returns to push at 40,000. The gap prevents repeated switching.
3. The pull cache keeps an author's pull-stamped posts until they leave the recent window, even after the author returns to push.
4. The merge removes duplicates by post ID, so an overlap is safe.

### 2. Read-your-writes for the author

The queue gives no time guarantee, so it cannot meet this requirement alone. The feed service instead reads the viewer's own partition on each first-page request.

- The read is strongly consistent, through the partition leader or a quorum that overlaps the write quorum.
- A member has one home region that owns the partition. A feed request that lands elsewhere sends this one read to the home region.
- The extra load is one small read per session start, or about 28,000 a second at peak.
- A cheaper version returns a write token at publish time, and a replica answers only if it has reached that version. The token does not reach a second device, so I prefer the strong read.
- Presence in the candidate set is not enough, because ranking could bury the post. A rule reserves a first-page slot for an own post that is under 10 minutes old and not yet seen.
- The client also inserts the post into the visible list right away. That step improves the experience, but the server read gives the guarantee.

Followers get eventual consistency with a 5 second target. This difference is deliberate, because a follower cannot know that a post is late, while the author can.

### 3. Two-stage ranking

**Stage 1 on write:** The worker stores a base score that combines post quality with the viewer's affinity for the author. A score that decays with age would need constant rewriting. I store this form instead:

```text
decayed(now) = q * exp(-(now - t) / tau)
stored       = ln(q) + t / tau
ln(decayed(now)) = stored - now / tau
```

The last term is the same for every candidate at one moment. The stored value therefore keeps the correct order as time passes, as long as `q` and `tau` stay fixed. Stage 2 corrects for quality signals that change later. Pulled posts get the same formula in memory, with affinity taken from the follow list.

**Stage 2 on read:** The service takes the top 200 and adds live features, such as current reactions and whether the viewer has already seen the post. It calls the light ranker and then applies rules, such as at most two posts in a row from one author. At peak this scores at most 70,000 x 200 = 14M candidates a second. Only a new session needs ranking, so the real number is closer to 28,000 x 200 = 5.6M.

**Eviction:** The inbox drops the oldest entries first, because the requirement asks for recent history. Eviction by score would keep strong old posts and lose the fresh ones that live features might lift.

### 4. Pagination and older history

- The first request ranks about 200 posts and saves their post and author IDs in order under a session ID. Later pages read the next slice, so the order cannot shift under the member.
- New posts do not enter an open session. The client shows a "new posts" prompt, and a refresh starts a new session.
- After those 200, the service ranks the next block of unseen inbox entries.
- After the cached sources end, the service reads the followed authors' partitions and merges the results with a heap.
- One shared cutoff would lose posts, because the sources end at different ages. An author with 60 posts newer than the oldest inbox entry has only 50 of them in the pull cache. The session therefore keeps one floor for each source. The floor is the oldest inbox entry for pushed authors, the oldest cached post for each pulled author, and the oldest copied post for a newly followed author.
- Each partition read starts just below its own floor. The merge removes any post that the session has already shown.
- This older path costs one read per followed author. It runs with a concurrency cap and a looser latency target, because few members scroll past 500 entries.
- If a session expires, the service builds a new one and skips posts already marked as seen.

### 5. Follow, unfollow, delete and return

- **Follow:** The service copies the author's 10 latest posts into the inbox in the background.
- **Unfollow:** The read path drops candidates whose author is not in the current follow list, so the effect is immediate. The same filter runs again when a later page is cut from a saved session. A cleanup job removes the entries later.
- **Delete or privacy change:** Hydration checks state and visibility on every item. The service fetches about 30 bodies for 20 slots, so a few removals do not shorten the page. A delete also sends an invalidation to the post cache.
- **Returning member:** The service marks the member active first, so new posts start to arrive. It then rebuilds the inbox from recent posts of followed authors and merges the two by post ID. This order leaves no gap. The first page uses the authors with the highest affinity, and the rest fills in behind it.

## **Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Delivery | Hybrid at 50,000 active followers | Two paths and a mode change | Pure pull is simpler for a small product with short follow lists. |
| Inbox content | IDs and scores | A second lookup for bodies | I would not store bodies, because edits and deletes would need another fan-out. |
| Durable inbox | Keep it behind the cache | More storage and writes | Drop it if rebuild from author partitions is fast enough after a cache loss. |
| Own posts | Strong read of one partition | One extra read, sometimes across regions | Use write tokens if the cross-region read breaks the latency target. |
| Ranking | Base score on write, light rerank on read | Two scores to keep consistent | Score everything on read if candidate sets stay small and compute is cheap. |
| Pagination | Saved session | About 80 GB of cache and a frozen order | Use a time cursor if the product returns to newest-first. |
| Queue delivery | At least once with upserts | Some repeated writes | Exactly-once delivery adds cost and no visible benefit here. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Fan-out queue backs up | Followers see posts late | Keep separate lanes for small and large audiences, add workers, and lower the threshold so more authors use pull. |
| One worker crashes in a batch | Some inserts run twice | Retry the batch. Upserts on post ID make the retry safe. |
| One inbox cache shard is lost | Its members miss the cache | Serve from the replica, then load from the durable inbox with request coalescing. |
| A whole region loses its inbox cache | A burst of loads reaches the store | Limit concurrent loads, serve a smaller feed from pulled authors and own posts, and warm the most active members first. |
| Broadcast to a feed server stops | That server misses posts by large authors | Each server checks a sequence number, refills from the posts store on a gap, and fails its health check if it stays behind. |
| Ranker is slow or down | The page would time out | Return the stage 1 order and set the degraded flag. |
| A post goes viral | One post key gets very hot | Keep hot bodies in process memory for a few seconds and coalesce misses. |
| Home region is unreachable | The own-post read fails | Return the feed without the guarantee, keep the client's local copy, and count the event. |

**Service objectives:**

- 99.95% of feed requests return a non-empty page when the member follows at least one active author.
- First-page latency stays under 200 ms at p95.
- Delivery lag from commit to inbox stays under 5 seconds at p95, reported by audience size.
- Own-post visibility is 100% in a constant probe. The probe publishes from a test account and reads the feed immediately.

**Other signals to watch:**

- Queue age for each lane, because age shows member impact better than queue length.
- Inbox and post cache hit rates, and the rate of rebuilds for returning members.
- The share of pages served in degraded mode.
- The number of candidates dropped at hydration. A sudden rise suggests a visibility bug or a broken cleanup job.
- A sampled audit that compares a served feed with a slow, exact feed built only by pull. This finds lost posts that no error log shows.

**Rollout:** Build the new feed in shadow mode first and compare candidate sets with the audit. Then move traffic in small steps by member, and keep the old path ready for rollback.

## **Follow-ups:**

1. **One post by a very large creator:** At 10M followers, push needs 10M inserts and over 8 minutes at a fair share of the fleet. Pull needs one database write and one broadcast record per feed server. The design switches at 50,000 active followers.
2. **Where the paths meet:** The publish path meets the inbox path at the change stream. The inbox and cache paths meet the read path at the merge step. The own-post read skips the queue completely.
3. **Two levels of consistency:** Followers get eventual delivery with a 5 second target. The author gets a strong read of one partition and a reserved slot.
4. **An account that crosses the boundary:** Each post keeps the mode stamped at publish time. The pull cache retains earlier pull posts, and the merge removes duplicates. No post is lost or repeated.
5. **Return after six months:** The member becomes active first, and then the inbox is rebuilt from recent posts of followed authors. Close contacts fill the first page.
6. **Unfollow and delete:** Both take effect on the next page that is served, even inside a saved session. The follow list filter handles the first, and the hydration check handles the second.
7. **Order changes while scrolling:** The saved session fixes the order for 15 minutes. Seen-post filtering prevents repeats in the next session.
8. **Regional cache loss:** The durable inbox makes recovery a load instead of a full rebuild. I cap concurrent loads and serve a reduced feed until the cache is warm.
9. **Two devices in two regions:** The own-post read always goes to the member's home region, so the laptop sees the post. A client token alone would fail here.
10. **Recommended posts:** They become a fourth candidate source in front of stage 1, with their own quota and deadline. The merge, ranking and hydration steps stay the same.

## **What a strong answer shows at each level:**

These bands are coaching guidance for this bank. The report states no level or rubric for this question.

- **Mid-level:** The candidate explains push and pull, picks the hybrid, stores IDs apart from bodies, and draws a working publish and read path.
- **Senior:** The candidate derives the threshold from numbers, gives the author a separate consistent path, makes retries safe, and handles pagination over a ranked list. The candidate also names the main failure modes and a fallback for each.
- **Staff:** The candidate shows that pull removes bursts more than it removes total work. The candidate handles the mode change, regional failure and rollout, and defines the contract with the ranking team. The answer also covers how the design affects other teams, because reports say that a design kept inside one service is held to Senior.

**Common mistakes:**

- The candidate draws boxes before stating the push and pull choice.
- The candidate relies on the queue for the author's own post.
- The candidate spends the hour on the ranking model, which is out of scope.
- The candidate uses an offset over a list that is ranked again on every request.

**A plan for 60 minutes:** Spend 5 minutes on questions, 7 on numbers, 5 on the API and data, 13 on the architecture, 20 on deep dives, 7 on failures, and 3 on a summary.
