# m084 answer: Personalized news feed

**Short version:** Push post ids into follower timelines for normal accounts, and pull celebrity posts at read time. Merge both lists, filter them, and rank them in two stages. Cache timelines, hot posts and features so that the read path stays under 200 ms at p95.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 10 on the main diagram, 15 on deep dives and 5 on failures. Draw the hybrid fan-out early, because most follow-ups start from it. The source advises practicing until you can draw it in 5 minutes.

Numbers marked (reported) come from the source. Every other number is an assumption or is computed from one.

**Clarify:**

I would ask these questions and then state a default for each.

1. Is the feed ranked or chronological? I assume it is ranked, with a chronological fallback.
2. Does the feed show only followed accounts? I assume yes for the first version, and recommendations can be added as another source.
3. How fresh must a new post be? I assume about 1 minute (reported as acceptable).
4. Which cases need stricter rules? I assume blocks, privacy changes and deletes must be checked on every page.
5. What does 200 ms cover? I assume server time at p95, without the mobile network or media download.
6. What is out of scope? I leave out ads, stories, messages, search and notifications.

The functional scope is posting media, following, reading the home feed, liking and commenting. The feed should stay available even when ranking is degraded.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Feed pages, average | 1B users x 10 pages / 86,400 s | about 116K per second |
| Feed pages, peak | 116K x 3 | about 350K per second |
| New sessions that need ranking, peak | 1B x 3 / 86,400 x 3 | about 104K per second |
| Posts, average | 300M / 86,400 | about 3.5K per second |
| Posts, peak | 3.5K x 3 | about 10.4K per second |
| Timeline inserts if every follower gets a push | 300M x 200 / 86,400 | about 694K per second |
| Timeline inserts to active followers only | 694K x 0.5 | about 347K per second, or 1.04M at peak |
| Post lookups for display, peak | 350K x 20 posts | about 7M per second |
| Light ranker scores, peak | 104K x 800 candidates | about 83M per second |
| Heavy ranker scores, peak | 104K x 100 candidates | about 10.4M per second |

**Shortcut to rehearse:** The source suggests preparing daily users x posts per user per day x fan-out factor. Here that is 1B x 0.3 x 200 = 60B inserts per day, which matches the 694K per second above.

**Celebrity cost:** One post from an account with 90M followers (reported order of size) would need 90M inserts. At our full peak rate of 1.04M inserts per second, that single post would take about 86 seconds of the whole fleet. This is the main reason to avoid pushing celebrity posts.

**Timeline memory:** The source estimates 2 KB per user for 2B users, which gives 4 TB. My check is 100 entries x 20 bytes = 2 KB, where an entry holds a post id, an author id and a time. I would cache only active users, so 1B x 2 KB = 2 TB, or 6 TB with three copies.

The 2 KB figure holds only while the cache stores entries compactly. A Redis sorted set switches to a larger structure when it grows past a configured entry count. At roughly 100 bytes per entry, the same data for 1B users is 10 TB before copies, so I would measure this first.

**Other storage:**

- Post metadata is 300M x 1 KB = 300 GB per day, or about 110 TB per year before copies.
- Media at an assumed 2 MB per post for all sizes is 600 TB per day, or about 219 PB per year.
- Image traffic is 10B pages x 20 posts x 100 KB = 20 PB per day. That is about 1.85 Tbps on average before video, so a CDN is required.

**API:**

```text
POST   /v1/media/uploads          -> {media_id, signed_upload_url}
POST   /v1/posts                  {media_ids, caption, audience, idempotency_key} -> {post_id, state}
DELETE /v1/posts/{post_id}
PUT    /v1/follows/{user_id}      (safe to repeat)
DELETE /v1/follows/{user_id}
PUT    /v1/posts/{post_id}/like   (safe to repeat)
DELETE /v1/posts/{post_id}/like
POST   /v1/posts/{post_id}/comments   {text, idempotency_key}
GET    /v1/feed?limit=20&cursor=...   -> {items, next_cursor, ranking_mode}
POST   /v1/feed/events            batched impressions, dwell time, hides
```

- The server takes the viewer's identity from the login token and never from a parameter.
- The cursor is opaque. It holds a feed session id and a position, so new posts do not shift later pages or repeat items.
- `ranking_mode` records whether the response used the full, light or chronological path.

**Data model:**

| Data | Partition key | Fields | Store |
|---|---|---|---|
| posts | post_id | author_id, media_ids, caption, audience, state, version, created_at | replicated database |
| author_posts | author_id | created_at, post_id | wide-column store |
| following | follower_id | followee_id, precomputed, created_at | replicated graph store |
| followers | followee_id + bucket | follower_id | the same store, as a derived index |
| likes | post_id + bucket | user_id, created_at (unique per post and user) | wide-column store |
| comments | post_id + bucket | comment_id, user_id, text, state | wide-column store |
| timeline, hot | user_id | newest 100 entries (post_id, author_id, time) | Redis sorted set |
| timeline, cold | user_id | newest 500 entries | HBase or Cassandra |
| feed_session | session_id | ranked post ids, 30-minute expiry | cache |

- Post ids are sortable by time, so a range scan gives recent posts.
- Timelines hold ids only. An edit or a like count change then touches one post record and no timelines.
- The `author_id` in each entry lets the reader drop unfollowed authors without another lookup.
- The `precomputed` flag on a follow edge says whether that author's posts are pushed to this follower.
- Buckets split the follower list, likes and comments of a very popular account or post across partitions.

**Architecture:**

```text
WRITE PATH
 client --> API --> abuse checks --> Post service --> posts DB
    |                                                   | change log
    +--> object store --> media workers --> CDN         v
                               |                  durable event log
                               +-- media READY -->      |
                                                        v
                                                 Fan-out service
                                     normal author |          | celebrity author
                                                   v          v
                                    push ids to active    append to the author's
                                    follower timelines    recent-post list only
                                                   |          |
READ PATH                                          v          v
 client --> API --> Feed service --> candidates: hot timeline + celebrity lists
                        |              --> filter: follow, block, privacy, deleted
                        |              --> light ranker (800 to 100)
                        |              --> heavy ranker (100)
                        |              --> diversity and safety rules
                        |              --> save feed_session, load first 20 posts
                        v
                 impressions and actions --> event log --> features and training data
```

**Write steps:**

1. The client uploads media directly to object storage with a signed URL.
2. The post service runs quick checks and stores the post with an idempotency key.
3. A change log publishes the event after the database commit, so a crash cannot lose the event.
4. The fan-out service waits until the media is ready and the post is allowed.
5. Workers read followers in chunks of 5,000 and insert ids into active timelines. An insert is safe to repeat because the set member is the post id with its author id, and that pair never changes.

**Read steps:**

1. A first page fetches the timeline and the celebrity lists in parallel.
2. The service adds the viewer's own recent posts, so people see what they just posted.
3. It removes duplicates, filters, ranks and stores the ranked ids in the feed session.
4. Later pages read the feed session, repeat the safety and follow filters, and load post details.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Gateway and login check | 15 ms |
| Candidate fetch, in parallel | 20 ms |
| Follow, block, privacy and delete filters | 10 ms |
| Feature fetch, batched | 25 ms |
| Light ranker | 15 ms |
| Heavy ranker | 50 ms |
| Diversity and safety rules | 5 ms |
| Load post details | 20 ms |
| Build the response | 10 ms |
| **Total** | **170 ms, with 30 ms spare** |

Percentiles do not add exactly, so this table is a planning tool and tracing must confirm it. Each step has a deadline, and a missed deadline triggers a fallback. A database read across regions would not fit this budget, so the caches must hold the common path.

**Deep dives:**

*1. Hybrid fan-out*

- **Push:** Reads are cheap because the timeline is ready. The write cost grows with the follower count.
- **Pull:** Writes are cheap. Each read must query every followed account, which is slow for someone who follows 1,000 accounts.
- **Hybrid:** Normal accounts push and celebrity accounts are pulled. Each reader follows a limited number of celebrities, so the extra read work is bounded.

The threshold should come from measured cost. I start at 100,000 followers and move an account back to push only below 80,000, which prevents constant switching. When an account crosses the line, the system starts pulling before it stops pushing. A post can appear in both lists during the change, and the merge removes the duplicate by post id.

Celebrity lists are small in total. If 1M accounts qualify and each list holds 50 entries of 20 bytes, all lists take 1 GB. A feed server can keep them in local memory and fetch only the changes every 15 seconds, which stays inside the 1-minute budget.

Users who have been inactive for 14 days get no pushes. When one returns, the service builds a timeline by pulling recent posts from followed accounts, and then pushes resume.

*2. Hot keys*

Sharding does not help when one post gets most of the traffic, because one key lives on one shard. I use three layers:

1. Feed servers keep the body of a hot post in a small local cache for a few seconds. The deleted and privacy state is not served from this cache. Each page reads it from the replicated tier in one small batch.
2. Hot posts live in a replicated cache tier, where any replica can answer.
3. Request coalescing lets one request per server refill a missing key while the others wait.

A streaming heavy-hitter counter finds hot posts. Copying every post everywhere would waste memory. If 1% of 900M posts from three days are hot, one replica holds 9M x 1 KB = 9 GB.

Like counts on a viral post are a hot write. I split the counter into shards, sum them in the background, and show an approximate count. The stored like record remains exact.

*3. Invalidation*

- **Unfollow:** The follow edge is deleted first. The feed service filters every page against the current follow set, so the author disappears on the next request. A background job then removes the old entries from the timeline.
- **Delete:** The post record becomes a tombstone with a higher version, and every replica of the post cache is updated. Every page load checks the state outside the local cache, so stale ids in millions of timelines do no harm. They are dropped at read time and expire later. The CDN copy is purged as a separate job.
- **Stale refill race:** A slow reader may try to write an old post record back after the delete. The cache accepts a write only when its version is higher, and the tombstone stays cached longer than the slowest refill.
- **Block or privacy change:** The check reads a strongly consistent or freshly invalidated record. If the check cannot run, the post is hidden.
- **New follow:** A job adds the author's recent posts to the timeline, and the next session includes them.

*4. Ranking and personalization*

**Framing:** For a viewer and a candidate post, predict the probability of several actions. The final score is a weighted sum of these probabilities with penalties for negative actions.

```text
score = w1*P(like) + w2*P(comment) + w3*P(share) + w4*P(long dwell)
        - w5*P(hide) - w6*P(report)
```

The weights express product values. They are tuned with online experiments, and they are not learned from click data alone.

**Labels:** Each impression gives one row per task. An action within a fixed window is positive, and a post that was really seen without the action is negative. Posts that were never on screen are not negatives. If negatives are sampled at rate r, the model output q must be corrected with p = q / (q + (1 - q) / r).

**Features:**

| Group | Examples |
|---|---|
| Recency | post age, time since the viewer's last session |
| Affinity | past likes, comments and profile visits between viewer and author |
| Engagement | recent action rates of the post, smoothed for small counts |
| Content | media type, length, visual and text embeddings |
| Context | device, network quality, local hour |
| Integrity | classifier scores and account quality |

The service logs the feature values that it used at ranking time. Training on those logged values prevents a mismatch between training and serving, and it prevents future data from leaking into labels.

**Baselines:** The first baseline is the chronological feed. The second is a simple model, such as logistic regression or boosted trees, on recency, affinity and engagement. A deep model must beat both.

**Stages:**

1. Candidate generation returns up to about 800 recent posts. The timeline gives 100, and 70 followed celebrities with 10 recent posts each would give another 700.
2. The light ranker is a small two-tower model or a small tree model. It keeps 100 posts and is trained partly to imitate the heavy ranker.
3. The heavy ranker is a multi-task network with id embeddings, the viewer's recent action sequence and cross features.
4. The final step limits repeated authors, mixes media types and applies safety rules.

At an assumed 100K candidate scores per second per accelerator, 10.4M scores per second needs about 104 accelerators before spare capacity. Without the light ranker, the same traffic would need about 830.

**Offline metrics:** I split data by time. I report normalized entropy and calibration per task, AUC within each viewer, and NDCG on the final order. For the light ranker, I measure how many of the heavy ranker's top posts it keeps.

**Online metrics:** An A/B test uses long-term retention and meaningful interactions as main metrics. Guardrails cover hides, reports, latency, creator reach and the share of harmful views. Friends affect each other, so I would also run tests on clusters of connected users. A small long-term holdout shows effects that short tests miss.

**Serving:** Requests are batched, embeddings are cached, and models roll out through shadow traffic and then a small canary. New models retrain daily, and fast engagement features update in minutes.

**Feedback loops:** The model learns from posts that it chose to show. I log the position, train with a position feature that is fixed at serving time, and reserve about 1% of slots for controlled exploration. New authors get a small exploration allowance, and new viewers start from popular posts among the accounts they follow.

**Safety:** Content that breaks policy is removed before ranking. Borderline content is demoted by a separate score, so an engagement model cannot outvote it. I would check quality by language and region, because integrity models can be weaker in some of them.

*5. Thumbnail pipeline*

1. The client uploads the original file to object storage, and an upload event enters a queue.
2. A worker validates the file type and size, removes location metadata, and runs a safety scan.
3. Image workers create fixed sizes in modern formats. Video workers cut the file into segments, transcode them in parallel and pick a cover frame.
4. Output names are computed from the media id, size and pipeline version, so a retry overwrites the same object.
5. The post becomes ready when the minimum set exists. Higher resolutions can finish later.
6. Failed jobs retry with growing delays and then move to a dead-letter queue.

Short videos and small images get their own queue, so a long video cannot delay them. The feed response carries a tiny blurred preview for display while the image loads.

*6. Abuse detection on the write path*

- **Inline checks:** Rate limits per user, device and network run first. Known harmful media is matched by hash, and a small model scores the account and text. These checks have a budget of about 50 ms.
- **Asynchronous checks:** Larger image, video and text models run after storage. A graph job looks for groups of accounts that act together.
- **Decisions:** Low risk goes to fan-out. Medium risk is held or sent to limited reach until the larger model finishes. High risk is blocked and can be appealed.
- **Likes and follows:** The same rate and graph signals apply, because fake engagement would otherwise corrupt the ranking features.

If the small model fails, known-hash matching and rate limits still apply. New or risky accounts wait for the asynchronous result, and trusted accounts continue.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Hybrid fan-out | bounded cost for reads and writes | two paths and a merge | pure pull for a small product |
| Ids in timelines | cheap edits and deletes | an extra lookup per post | a tiny feed with fixed content |
| Filter at read time | correct at once after unfollow or delete | extra work per page | not for safety rules |
| Ranked session snapshot | stable pages and less ranking | later pages can be slightly old | refresh when the user pulls down |
| Replicated hot tier | spreads viral reads | more memory and update traffic | sharding alone when no key is hot |
| Two ranking stages | much lower model cost | light ranker can drop good posts | one stage with few candidates |

**Consistency or availability:** The feed itself favors availability. A feed that is 1 minute old is better than an error page. Post creation, deletes, blocks and privacy settings favor consistency, because an error there breaks trust. Each user has a home region for writes, and other regions receive asynchronous copies. Users see their own posts at once because the feed service merges them from the home region.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Heavy ranker is slow | use light ranker scores, and mark the response as degraded |
| All ranking is down | return posts by time after the same safety filters |
| Timeline cache shard is lost | read a replica, then the cold store, and rebuild with a rate limit |
| Fan-out queue grows | process active followers first, and lower the celebrity threshold for a while |
| Celebrity list cache is empty | return the pushed posts and refill with one request per key |
| Privacy or block check fails | hide the affected posts |
| Region is lost | send readers to another region and accept older feeds |

I would watch these signals:

- **Read path:** p50, p95 and p99 latency per step, error rate, degraded response rate and empty feed rate.
- **Freshness:** time from post creation to presence in follower timelines, with an alert when p95 passes 60 seconds.
- **Caches:** hit rate, evictions and the traffic share of the hottest keys.
- **Correctness:** a test account that follows, posts, unfollows and deletes on a schedule, and then checks the feed.
- **Models:** calibration by task, feature drift, missing feature rate and score distribution by model version.
- **Safety:** views of content that was later removed, and appeal results.

**Follow-ups:**

1. **Unfollow:** Remove the edge, filter by author on every page, and clean the timeline in the background.
2. **Post delete:** Write a versioned tombstone and check it when loading details. Do not run a reverse fan-out on the request path.
3. **Thumbnails:** Use an event-driven worker pipeline with repeatable output names, and publish only when the minimum sizes exist.
4. **Abuse on writes:** Run cheap checks inline and heavy checks later, and hold risky posts before fan-out.
5. **Push or pull:** Push for normal accounts because reads are far more common than posts. Pull for celebrities because one push could mean 90M writes.
6. **Consistency or availability:** Favor availability for feed order and counts. Favor consistency for blocks, privacy and deletes.
7. **Viral post:** Use local caches, a replicated hot tier and request coalescing, with sharded like counters.
8. **Ranking stages:** Use a light model to cut 800 candidates to 100, and spend the heavy model only on those. Recency, affinity and engagement are the features to explain first.
9. **Facebook variant:** Store a friendship as two edges. Audience settings are more complex, so the privacy filter needs more attention. Friend limits make most personal accounts safe to push, while pages behave like celebrities.

**What a strong answer shows at each level:**

The source names only E5+. The E4 row and the split between senior levels are this bank's own judgment.

| Level | What the answer shows |
|---|---|
| E4 | A working write path and read path, a sensible data model, and a correct account of push and pull with some help. |
| E5 | The candidate reaches hybrid fan-out alone and supports it with arithmetic. The answer has a latency budget, invalidation, hot-key handling and ranking stages, with a reason for each choice. |
| E6 | The candidate leads the discussion and narrows it to the hard parts. The answer covers threshold changes, refill races, degraded modes, calibration, feedback loops and experiment design. |
| E7 | The answer also covers multi-region ownership, cost, how teams share the platform, and a staged migration from a chronological feed with clear exit tests. |

The common weak answer recites the standard diagram without a reason or a number. The source warns about this directly.
