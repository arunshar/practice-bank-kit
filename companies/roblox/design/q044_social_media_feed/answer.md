# q044 answer: Media sharing service with a follow feed

**Short version:** Keep the media bytes and the post records on two separate paths. Phones upload straight to object storage, workers make smaller copies, and a CDN delivers them. Post ids are pushed into the feeds of active followers for normal accounts, and posts of very popular accounts are pulled at read time. Every page checks follows, blocks and deletes before it is returned.

**Plan for 60 minutes:**

| Minutes | Work |
|---|---|
| 0 to 7 | Questions and scope |
| 7 to 13 | Arithmetic |
| 13 to 22 | API and tables |
| 22 to 34 | Diagram, publish path and read path |
| 34 to 52 | Deep dives on media delivery, fan-out, and likes and comments |
| 52 to 60 | Failures, one follow-up and a summary |

The source gives no numbers. Every number below is an assumption from `question.md` or is computed from one.

**Clarify:**

I would ask these questions and state a default for each.

1. Does the service carry photos, videos or both? I assume both, because video decides most of the storage and bandwidth.
2. Is the feed ranked or newest first? I assume newest first, and I leave room for ranking.
3. Is a follow one-directional? I assume that it is.
4. How fresh must the feed be? I assume that 60 seconds is fine for new posts.
5. Which changes must apply at once? I assume unfollows, deletes, blocks and privacy changes.
6. Must counts be exact? I assume that counts may lag by seconds, but a user's own action shows at once.
7. What can I leave out? I leave out search, messages, stories, ads and notifications.

**Goals:** A feed page takes under 200 ms at p95 on the server. A published post is never lost. The feed should stay available even when counts or new posts are late.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Feed pages, average | 100M x 10 / 86,400 s | about 11.6K per second |
| Feed pages, peak | 11.6K x 3 | about 35K per second |
| Post lookups, peak | 35K x 40 entries fetched to fill a page of 20 | about 1.4M per second |
| Posts | 20M / 86,400 | about 231 per second, 694 at peak |
| Feed inserts if every follower gets a push | 20M x 200 / 86,400 | about 46K per second |
| Feed inserts to active followers only | 46K x 0.5 | about 23K per second, 69K at peak |
| Likes | 100M x 10 / 86,400 | about 11.6K per second, 35K at peak |
| Comments | 100M / 86,400 | about 1.2K per second, 3.5K at peak |

**Media storage:**

- Photos add 16M x 3.6 MB = 57.6 TB per day.
- Videos add 4M x 55 MB = 220 TB per day.
- The total is about 278 TB per day, or about 101 PB per year before replication or erasure coding.

**Media delivery:**

- Images take 100M x 10 x 20 x 100 KB = 2 PB per day.
- Video plays take 100M x 20 x 3 MB = 6 PB per day.
- The total of 8 PB per day is about 0.74 Tbps on average and 2.2 Tbps at peak.
- If the CDN serves 95% of the bytes, the origin still sends about 111 Gbps at peak. If a shared middle cache raises that to 99%, the origin sends about 22 Gbps.

**Metadata and graph:**

- Post records take 20M x 1 KB = 20 GB per day, or 7.3 TB per year.
- The graph has 500M x 200 = 100 billion edges. Two directions at 50 bytes each take about 10 TB.
- Feeds are kept for users active in the last 14 days. If that is half of all accounts, they take 250M x 200 entries x 24 bytes = 1.2 TB, or 3.6 TB with three copies. A Redis sorted set can use several times more per entry, so I would measure it before I size the cluster.

**What the numbers say:** The post write rate is small, and one ordinary sharded database can take it. The hard parts are media bytes, feed reads and uneven popularity. I would spend the deep dives there.

**API:**

```text
POST   /v1/media                    {type, size, sha256} -> {media_id, upload_urls, expires_at}
POST   /v1/media/{media_id}/complete                     -> {state: "PROCESSING"}
POST   /v1/posts                    {media_ids, caption, audience}
       Idempotency-Key: <key>                            -> {post_id, state}
GET    /v1/posts/{post_id}          -> post, media variants, counts, viewer_has_liked
DELETE /v1/posts/{post_id}

PUT    /v1/me/following/{user_id}   safe to repeat
DELETE /v1/me/following/{user_id}   safe to repeat
PUT    /v1/me/blocks/{user_id}      safe to repeat

PUT    /v1/posts/{post_id}/like     safe to repeat
DELETE /v1/posts/{post_id}/like     safe to repeat
POST   /v1/posts/{post_id}/comments {text, parent_id}
       Idempotency-Key: <key>                            -> {comment_id, state}
GET    /v1/posts/{post_id}/comments?cursor=&limit=20

GET    /v1/feed?cursor=&limit=20                         -> {items, next_cursor}
GET    /v1/users/{user_id}/posts?cursor=&limit=30        profile grid
```

- The server reads the acting user from the login token. No request names its own user id.
- Media bytes never pass through the API servers. The client uploads to object storage with signed links and downloads from the CDN.
- A like is a PUT that sets a state, so a repeated request changes nothing.
- The feed cursor is opaque and holds `(published_at, post_id)` of the last item. An offset would repeat items when new posts arrive, and this pair does not.
- Each media item in a response carries its width, height, a tiny blurred preview and a list of variants. The phone can reserve the space and pick a size.

**Data model:**

| Data | Partition key | Sort key and fields | Store |
|---|---|---|---|
| media | media_id | owner_id, type, state, sha256, variants, pipeline_version | sharded SQL or key-value |
| posts | post_id | author_id, media_ids, caption, audience, state, version, published_at | sharded SQL |
| author_posts | author_id | (published_at, post_id) descending | wide-column |
| following (truth) | follower_id | followee_id, state, created_at | sharded SQL |
| followers (derived) | (followee_id, bucket) | follower_id | wide-column |
| blocks | blocker_id | blocked_id | sharded SQL, cached |
| user_likes (truth) | user_id | post_id, liked, version | wide-column with conditional writes |
| post_likers (derived) | (post_id, bucket) | (liked_at, user_id) | wide-column |
| counters | (post_id, kind, shard) | count, last_position | key-value |
| comments | (post_id, bucket) | (created_at, comment_id), user_id, text, state, parent_id | wide-column |
| home feed | `feed:{user_id}` | newest 200 entries of (published_at, post_id, author_id) | Redis sorted set |

Four choices need a reason.

1. **Feeds hold ids only:** An edit or a new count then touches one record and no feeds. The author id sits in the entry so that the reader can drop unfollowed authors without another lookup.
2. **Follows have one truth:** The `following` table takes the write. The `followers` table is built from its change log, so the two can differ for a moment but cannot drift forever.
3. **Likes are keyed by user first:** A viral post draws likes from many users, so writes spread across all shards. One read on the viewer's partition also answers "did I like these 20 posts?" for the whole page.
4. **Follower lists have buckets:** An account with 50 million followers does not fit well in one partition. Buckets also let many workers read the list in parallel.

**Architecture:**

```text
 PUBLISH PATH
                 signed upload
 phone ------------------------------> object storage (originals, private)
   |                                          | upload event
   |                                          v
   |                                   media workers: check, resize,
   |                                   encode, safety scan
   |                                          |            \
   |                                          v             v
   |                                   media state     object storage (variants)
   | create post                              |                 |
   v                                          v                 v
 API --> post service --> posts DB <-- publisher          middle cache --> CDN --> phones
                              |       (marks post PUBLISHED)
                              | change log
                              v
                        durable event log ------------+--------------------+
                              |                       |                    |
                              v                       v                    v
                       fan-out workers          author_posts          counters,
                        |            |          and followers         post_likers
          normal author |            | popular author
                        v            v
              push ids to feeds   write only to the
              of active followers author's recent list
                        |            |
 READ PATH              v            v
 phone --> API --> feed service --> merge, filter, load posts + counts + own likes
                                    --> page with CDN links
```

**Publish steps:**

1. The phone asks for a media id and signed upload links, and then it uploads in parts. A broken connection resumes with the missing parts only.
2. The phone creates the post. It can do this while the media is still processing, and the post stays in `PENDING`.
3. Workers check the file, remove location data, scan it and create the required copies.
4. The publisher marks the post `PUBLISHED` and sets `published_at` when all of its media is ready. The time is set here so that a slow video does not enter feeds at an old position.
5. The change log carries the event after the database commit. A crash between the commit and the event cannot lose the post.
6. A worker first adds the post to `author_posts`, and then it fans out ids to active followers.

**Read steps:**

1. The feed service reads the viewer's feed, following list and block list in parallel.
2. It merges in recent posts from the popular accounts that the viewer follows, and also the viewer's own newest posts.
3. It removes duplicates. It drops entries whose author is no longer followed, except the viewer's own posts, and entries with a block in either direction.
4. It loads the posts and drops the ones that are deleted or no longer visible. It fetches about 40 entries for a page of 20, so a page rarely comes up short.
5. It adds counts, the viewer's own likes and the media links.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Gateway and login check | 15 ms |
| Feed, following and block reads, in parallel | 20 ms |
| Merge and filter | 10 ms |
| Posts, counts and own likes, in parallel | 25 ms |
| Sign media links and build the response | 10 ms |
| **Total** | **80 ms** |

Percentiles do not add exactly, so I treat this as a plan and confirm it with tracing. The 120 ms that remain cover slow cache misses now and a ranking step later.

**Deep dives:**

*1. Media processing and delivery*

**Upload:** A signed link allows one object key, one size limit and a short lifetime. The worker does not trust the client's file type. It decodes the file in a sandbox, because a harmful file can attack the decoder.

**Copies for photos:** Workers create about five widths, such as 150, 320, 640, 1080 and 2048 pixels, in one modern format and one widely supported format.

**Copies for video:** Workers cut the video into short segments and encode each segment at several bitrates. The player starts low and switches up when the network allows it. Segments are encoded in parallel, so one long video does not block a machine. If all copies cost 4 CPU core-seconds per second of video, the work is 4M x 30 x 4 / 86,400, or about 5,600 cores on average and 16,700 at peak. Hardware encoders would reduce this.

**Publish early:** A post becomes visible when the small and medium copies exist. The highest quality copy can arrive a little later.

**Repeats:** The output key is built from the media id, the variant and the pipeline version. A retried job overwrites the same object, so retries are safe.

```text
/m/{media_id}/v3/w640.webp
/m/{media_id}/v3/video/720p/seg_004.m4s
```

**Caching:** Objects at these keys never change, so the CDN can keep them for a year. A new encoding gets a new version in the path. No normal update needs a purge.

**Middle cache:** Many CDN sites can miss the same object at once. A shared middle cache takes those misses and sends one request to the origin while the others wait. This matters most for a video that has just become popular.

**Private media:** The links of private accounts carry a signature that expires in about 10 minutes. The CDN checks the signature, but it leaves the signature out of the cache key. All approved followers then share one cached copy.

**Removal:** The order of steps matters.

1. Mark the post deleted, so the API stops handing out links.
2. Block the object at the origin.
3. Purge the middle cache, and then purge the CDN.

If the purge ran before the origin block, a request in between could fill the cache again with the removed file.

*2. Building the feed*

| Method | Cost to publish | Cost to read | Weak point |
|---|---|---|---|
| Push to followers | one insert per follower | one read | an account with millions of followers |
| Pull from authors | none | one query per followed account | a user who follows 1,000 accounts |
| Mixed | bounded | one read plus a few lists | two paths to maintain |

I use the mixed method. An account counts as popular at 100,000 followers, and it returns to push below 80,000. The gap stops an account from switching back and forth.

**Why push fails for popular accounts:** One post from an account with 50 million followers needs up to 50 million inserts. At our full peak rate of 69K per second, that takes about 720 seconds, or 12 minutes. Every other post would wait behind it.

**Cost of the pull side:** Suppose 100,000 accounts are popular and each recent list holds 50 entries of 24 bytes. All lists take 120 MB. Each feed server can hold them in memory and fetch the changes every 15 seconds.

**Switching:** When an account crosses the line, readers start pulling it before the pushes stop. A post can then arrive twice, and the merge removes the duplicate by post id. On the way back, pushes start first, and readers keep pulling the old list until its posts have aged out of the feed.

**Inactive users:** A user who has been away for 14 days gets no pushes. When they return, the service builds the feed by pulling recent posts from the accounts they follow. The cache stores a marker for a user whose feed is truly empty. Without the marker, the service could not tell an empty feed from a lost one.

**Deep scrolling:** The feed cache holds 200 entries, which is 10 pages. Past that point the service pulls older posts from `author_posts`. Those pages are slower and rare.

**A race on new follows:** Ana follows Ben at the moment Ben publishes. The fan-out may read the follower list before Ana is in it, and the backfill may run before the post exists. Ana would then miss the post. The fix is an order of steps. The backfill starts only after Ana's row is in `followers`, and the fan-out reads `followers` only after the post is in `author_posts`. At least one of the two jobs then sees the post. This needs both tables to give read-after-write guarantees for these jobs.

*3. Unfollow, block and delete*

I do not search millions of feeds when a post is deleted. The read path checks the truth instead.

- **Unfollow:** The row leaves `following`, and the cached following list is updated in the same request. The next page drops that author. A background job removes the old entries.
- **Block:** The check covers both directions. The viewer's own blocks are one partition of `blocks`. The other direction needs one key read of `(author_id, viewer_id)` for each author on the page, sent as one cached batch. The check also applies to comments, likes and direct links to a post.
- **Delete:** The post becomes a tombstone with a higher version. The page load sees the tombstone and skips the post.
- **Late cache refill:** A slow reader may try to write the old post record back after the delete. The cache accepts a record only if its version is higher than the one it holds. The tombstone stays in the cache longer than the slowest refill.
- **Check fails:** If the service cannot confirm a block or a privacy setting, it hides the post.

*4. Likes*

1. The write is conditional on the current row in `user_likes`. If the user already likes the post, nothing changes and no event is sent.
2. A real change raises the row version. The change log publishes an event with +1 or -1.
3. A counter worker adds events to the count of that post.

**Repeated events:** The log can deliver an event twice after a crash. Each counter row stores the last log position that it applied, and the worker updates the count and the position in one write. It skips any event at or below that position.

**Viral posts:** One row cannot take all the updates for a very popular post. The like log is split into 64 partitions by a hash of the user id, and the counter shard is the partition number. Each counter row then has a single source, so its stored position is safe to compare. A post with few likes has few rows, because the first like from a partition creates the row. A background job sums the shards every second or two and caches the total.

**What the user sees:** The heart comes from `user_likes`, so it is right at once. The client also adds the user's own change to the shown count while the total catches up.

**Repair:** A nightly job compares counts with the real rows for a sample of posts and for all posts with heavy traffic. The entry q030 in this bank covers this pipeline in full.

*5. Comments*

- **Write:** The service checks that the viewer may see the post, runs the text filter and stores the comment. The idempotency key stops a double comment after a timeout.
- **Read:** The first page of comments is cached for a few seconds. The author's own new comment is merged in, so they always see it.
- **Popular posts:** A normal post has one bucket. A post with thousands of comments per second can grow to 16 buckets, and new comments are spread by a hash. A reader asks every bucket for its newest 20 comments and merges them. The bucket count only grows, so a reader who knows the current count finds every old comment.
- **Paging:** The cursor is `(created_at, comment_id)`. New comments arrive above the reader's position and do not shift the older pages.
- **Delete:** A deleted comment with replies becomes a placeholder, so the replies keep their place.

*6. Hot posts*

Sharding does not help when one post gets most of the reads, because one key lives on one shard. Feed servers keep hot post bodies in local memory for a few seconds. They still read the deleted and privacy state from a replicated cache on every page. When a key is missing, one request per server refills it and the others wait.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Mixed push and pull | bounded cost for reads and writes | two paths and a merge | pull only, for a small product |
| Direct upload to storage | API servers carry no media | a post can wait for its media | small files on an internal tool |
| All copies made at upload | fast first view | storage for copies that nobody views | make rare sizes on demand |
| Checks at read time | deletes and unfollows apply at once | extra work on every page | never for blocks or privacy |
| Counts that lag | a like never waits for a hot row | numbers can differ briefly between screens | exact counts for money or votes |
| Newest first | simple, predictable and easy to page | good posts can be missed | add ranking when people follow many accounts |

**Consistency or availability:** Feeds and counts favor availability, because an old page is better than an error. Post creation, follows, blocks and deletes favor consistency, because a mistake there loses data or breaks trust.

**Storage choice:** I use sharded SQL for posts and follows because I want conditional writes and a dependable change log. A wide-column store fits lists that are written often and read in time order. A team that already runs one strong key-value store well could use it for both.

**Failure modes and monitoring:**

| Failure | What users see | Response |
|---|---|---|
| Media workers fall behind | new posts stay pending | scale workers, make small copies first, and give photos their own queue |
| Fan-out falls behind | new posts arrive late | serve active followers first, and lower the popularity line for a while |
| A feed cache shard is lost | slower first page | read a replica, then rebuild by pulling with a rate limit |
| Popular-account lists are stale | those posts are late | keep the last lists and retry |
| Counter pipeline stops | counts freeze, and own likes still work | replay the log from the stored positions |
| One CDN provider fails | slow or missing media | send traffic to a second provider, with the middle cache protecting the origin |
| Post database shard fails over | short pause in publishing for some users | retry with the same idempotency key |
| Block or privacy check fails | some posts are missing | hide those posts until the check works |

A job that fails several times moves to a dead-letter queue, and an alert fires when that queue grows.

I would watch these signals:

- **Feed:** p50, p95 and p99 latency per step, error rate, and the share of short or empty pages.
- **Freshness:** time from `PUBLISHED` to presence in active feeds, with an alert when p95 passes 60 seconds.
- **Media:** time from upload to ready by type, failure rate, CDN hit rate by bytes, origin traffic, and video start time on real phones.
- **Counts:** log delay and the difference found by the repair job.
- **Correctness:** test accounts that follow, post, like, unfollow and delete on a schedule and then check the result.
- **Safety:** views of media that was later removed, and the time to remove it everywhere.

**Follow-ups:**

1. **An account with 50 million followers posts:** The fan-out writes one entry to the author's recent list. Followers pull it within about 15 seconds. The real load is then on the media and the post record, which the CDN and the local caches absorb.
2. **A video becomes popular in minutes:** Its segments fill the CDN on the first requests, and the middle cache merges the misses. If most views come soon after publishing, I can also send the first segments of a popular account's video to the CDN in advance.
3. **Old copies after an unfollow, block or delete:** The read path checks the truth on every page. Media removal blocks the origin first and purges second.
4. **Correct like counts:** The like is a conditional state change, and the counter stores the last log position that it applied.
5. **Busy comment threads:** Spread new comments over more buckets, merge the newest from each bucket, and page by time and id. For viewers who watch live, send a sample every second, because nobody can read thousands of comments per second.
6. **Ranking:** Use the merged feed as the candidate list, with several hundred posts per session. Start with a simple model on post age, closeness to the author and early engagement, and compare it with the newest-first feed in an A/B test. Scores change between requests, so I would save the ranked ids for the session and page through that saved list. The newest-first feed remains as the fallback.
7. **Cost:** Originals move to colder storage after about 30 days, because only re-encoding needs them. Rare sizes are made on demand. The most efficient video codec costs more to encode, so I would use it only for videos with many views. Bandwidth is the other large bill, so I would track bytes per view.
8. **Several regions:** Each user has a home region that takes their writes. Posts and follows copy to other regions asynchronously, and each region builds feeds for its own users. A cross-region author's post travels once per region, and fan-out then happens locally. Deletes and blocks go in a high-priority stream. Media is stored in two regions and served by the CDN everywhere.
9. **Young users:** Known harmful files are matched by hash before a post is published. A classifier scores new media, and uncertain posts from new accounts wait for review. Comments pass a text filter before others see them. Accounts of children start with stricter defaults for who may follow and comment. User reports feed a review queue with a target response time.

**What a strong answer shows at each level:**

The report has no level tag, so these bars are this bank's own judgment.

- **IC3:** The candidate covers all six parts with a sensible schema. They upload media to object storage, serve it through a CDN and explain push and pull with some help. They page with a cursor.
- **IC4:** The candidate reaches the mixed feed alone and supports it with arithmetic. They explain why a repeated like is safe, give exact partition keys, and keep the post hidden until its media is ready.
- **IC5:** The candidate leads the session and goes to the hard parts first. They handle deletes in caches, new-follow races, hot posts, repeated events and the removal order for media. They say what users see in each outage.
- **IC6 and above:** The candidate also decides what to leave out of the first version. They reason about cost per view, region ownership, safety for young users, and a staged plan from a simple pull feed to the mixed design.

A common weak answer spends the whole hour on fan-out and says only "use a CDN" about media. The prompt names media delivery directly, so I would give it at least one full deep dive.
