# b107: Like counts and top posts in the last minute, design answer

**Short version:** The like store commits each like once, and its change log feeds two paths. The first path keeps one counter per post and second in Redis, and a count read adds the last 60 counters. The second path is a stream job that ranks posts and publishes finished lists into Redis every second. The count of one post is exact for a stated time `T` that is about 2 seconds old. The lists use the same rules, but they may run with a missing part when a machine is slow, and they then say so.

The source gives the traffic and this split into two paths. Every other number here is an assumption that I would confirm aloud.

**Pacing for the 60-minute slot:** Other reports say that many rounds open with a project discussion, so plan for about 40 minutes of design. Spend 6 minutes on questions, 4 on arithmetic, 10 on the diagram, 15 on deep dives and 5 on failures.

## **Clarify:**

The first four questions come from the source. I would offer a default for each one.

| Question | Default I propose | Why it matters |
|---|---|---|
| Does the window slide or tumble? | It slides in steps of one second. | A tumbling window restarts each minute, so a count one second after the restart covers one second of likes. |
| Must the numbers be exact? | The count of one post is exact for a stated `T`. A list may be approximate for a short time. | Users see the count. A list only ranks posts, and a small error there does little harm. |
| How is the region decided? | By the IP address of the person who likes, fixed when the like commits. | The three options in the table below give different lists. |
| Does an unlike lower the count? | Yes, if its like is still in the window. | Counts can go down, so the events need a sign and a simple heap fails. |
| Must the count and the lists agree at every moment? | No. Each answer carries its own `as_of`. | This lets the two paths run apart. |
| Which clock defines the window? | The server clock when the like commits. | Phone clocks are wrong and can be faked. |
| How long are the lists, and how fresh? | 100 posts, within 3 seconds at the 99th percentile. | It sets the size of the merge and the time to wait for slow parts. |

**Three meanings of region:** This is a product decision, and the source names these options.

| Option | What the list shows | Weak point |
|---|---|---|
| Location of the IP address | What people who are in a country now like | A VPN or a roaming phone gives the wrong country. |
| Registered country | What the accounts of a country like, wherever they travel | It is out of date for people who moved. |
| Current region of the device | What the phone settings say | The user can change it, and it can differ from the real place. |

**Definition that I write on the board:** `count(post, region, T)` is the number of users whose like on the post is still standing at `T` and was committed in `[T - 60 s, T)`. `T` is a whole second. The global count is the sum over regions.

**Out of scope:** I leave out the lifetime like count, notifications and personal feed ranking.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Likes per day | 100,000 to 300,000 x 86,400 s | 8.64 to 25.92 billion |
| Peak against average | 1,000,000 / 300,000 and 1,000,000 / 100,000 | 3.3 to 10 times |
| Changes with unlikes at the peak | 1,000,000 + 100,000 | 1.1 million per second |
| Changes in one window | 1.1 million x 60 | 66 million |
| Log traffic | 1.1 million x 150 bytes | 165 MB per second before replication |
| Load on one like shard | 1.1 million / 512 shards | about 2,150 writes per second |
| Changes per counter partition | 1.1 million / 64 partitions | about 17,200 per second |
| Window changes per counter partition | 66 million / 64 partitions | about 1.03 million |

**Redis buckets:** One change creates at most one counter for a post and a second. I keep counters for 120 seconds, so the upper bound is 1.1 million x 120 = 132 million. At about 100 bytes each this is 13.2 GB, or about 412 MB on each of 32 primary nodes. The writes are at most 1.1 million / 32 = about 34,400 fields per second per node, and the writer sends them in batches. The 100,000 count reads per second give about 3,125 per node before any cache.

**Ranking state:** The job needs at most 66 million entries for the window. At 64 bytes each this is about 4.2 GB in total, or 66 MB per partition. The running totals and ordered sets add a few times that amount.

**Merge traffic:** Each of 64 partitions sends its best 200 posts for 201 scopes (200 regions and the global list). That is 64 x 200 x 201 = 2.57 million rows each second. At 16 bytes per row this is about 41 MB per second. Most regions will have fewer than 200 active posts in a partition, so the real number is lower.

**What the numbers say:** The window fits in memory, so storage is the easy part. The hard parts are a very popular post, the moment when a second is complete, and recovery without double counting.

## **API:**

```text
PUT    /v1/posts/{post_id}/like      body: {op_seq}   -> {liked: true}
DELETE /v1/posts/{post_id}/like      body: {op_seq}   -> {liked: false}

GET  /v1/posts/{post_id}/recent-likes
     -> {post_id, count: 1234, as_of: T, window_s: 60, exact: true}

POST /v1/recent-likes:batch          body: {post_ids: [up to 100]}

GET  /v1/top-posts?scope=global&limit=100
GET  /v1/top-posts?scope=region:BR&limit=100
     -> {scope, as_of: T, window_s: 60, complete: true,
         items: [{rank, post_id, count}]}
```

- **User and region:** The server reads the user from the login token and works out the region itself. The client cannot send either one.
- **Retries:** The app increases `op_seq` for each tap on a post. The server ignores a number that is not newer than the stored one. A newer like on a post that is already liked stores the number, keeps `liked_at`, and writes no change event. A late retry of an old like therefore cannot undo a newer unlike. If a user has several devices, the server issues the next number with the like state.
- **Time of the answer:** Every answer carries `as_of`. A client that has seen `T` can send `min_as_of=T`, so a slower replica cannot move it back in time.

## **Data model:**

**Like store, the source of truth:** It is sharded by `hash(post_id, user_id)` into 512 shards.

| Field | Meaning |
|---|---|
| `post_id`, `user_id` | Primary key, so a user has one row per post. |
| `liked` | The current state. |
| `liked_at` | The commit time of the current like. |
| `like_region` | The region that was fixed when the like committed. |
| `op_seq` | The newest client operation that was applied. |

**Change event:** `{shard, log_pos, commit_ts, post_id, delta, like_region, liked_at}`. A like has `delta = +1`. An unlike has `delta = -1`, and it carries the `liked_at` and the region of the like that it removes. The event needs no user ID.

**Partial record from stage 1:** `(shard, second, post_id) -> [(region, bucket_second, delta)]`.

**Redis for the count path:**

```text
likes:{p}:post_id     hash: second -> likes of that second that still stand
                      plus one field "through" with the newest T of this post
closed:{p}            newest T for which every change of partition p is stored
```

The part `{p}` is the number of the counter partition. Redis uses it as the hash tag, so a partition's posts and its `closed` key stay on one node. Each of the 32 nodes holds 2 partitions.

**State of the ranking job:** Each partition keeps this state in memory.

```text
bucket[second][(post, region)]   signed change for that second
total[(post, scope)]             scope is a region or ALL
ranked[scope]                    ordered set of (-count, post_id)
```

**Redis for the list path:** A sorted set for each scope and time, such as `trending:global:T` and `trending:BR:T`. A pointer `latest:{scope}` moves forward after the whole set is written. Old sets have a time to live of 120 seconds.

## **Architecture:**

```text
 app
  | like / unlike
  v
 Like service ---> Like store, 512 shards by hash(post, user)
 (login, one             |  change log in Kafka
  like per user)         |  + "closed up to time t" marks
                         v
                 Stage 1: one task per shard
                 sums changes by post, region and second
                         |  one batch per shard and second
                         v
                 Partial log in Kafka, 64 partitions by hash(post)
                   |                            |
        path 1     v                            v     path 2
           Bucket writer                 Flink ranking job
           one counter per               60 buckets, totals,
           post and second               ordered sets
                   |                            | local top 200
                   v                            v
           Redis hashes                  Top-list merger
                   |                            |
                   |                            v
                   |                     Redis sorted sets
                   v                            v
                 Read API, which caches each answer until the next T
```

**Write path:** The like service runs a conditional update on one row. The primary key removes repeated likes, so no repeat reaches the log. The shard leader stamps `commit_ts` and writes the row and the change event in one transaction. The service answers after that commit, so the counting system cannot slow down or lose a like.

**Count path:** The read API loads the hash of the post and adds the counters of the last 60 seconds. It caches the answer until the next `T` is due.

**List path:** Every second each partition sends its best 200 posts per scope with the label `T`. The merger combines them and publishes one finished set per scope. A list read loads 100 rows and computes nothing.

## **Deep dives:**

### 1. What "exact" means and when a second is complete

A count is exact only if I know that no more changes can arrive for that window. Waiting a fixed time is a guess, because one slow shard breaks it.

I use a closed time instead. Each shard leader regularly writes a mark that says, "I will never commit another change with a time before `t`." The leader enforces the promise when it assigns times. A quiet shard still writes marks, because otherwise it would block everyone. In Flink terms, this mark is a watermark that the source of the data writes itself.

Stage 1 sends one record per second to each of the 64 partitions, even when it has no changes for that partition. This passes the mark on, and it costs 512 x 64 = 32,768 small records per second. A consumer handles second `s` only after all 512 shards have closed it. Shard clocks may differ by a few milliseconds. This moves a like slightly near the window edge, but every like still has one time and is counted under one rule.

**Late events:** With closed marks, no change for a closed second can appear. If the log cannot carry marks, I would use a watermark that trails the newest event by 2 seconds. A change that is later than that still names its own second, so it goes to the right counter, and the next answer is correct again. A change that is more than 60 seconds old is dropped, because its second has left the window.

**Freshness budget at the slow end:**

| Step | Count path | List path |
|---|---|---|
| Wait for the current second to end | up to 1,000 ms | up to 1,000 ms |
| Closed mark and log delivery | 300 ms | 300 ms |
| Stage 1 and the partial log | 200 ms | 200 ms |
| Redis write, or ranking update | 100 ms | 200 ms |
| Merge and publish | none | 300 ms |
| **Total:** | about 1,600 ms | about 2,000 ms |

Both totals leave at least 1 second of margin to the target of 3 seconds.

### 2. Buckets for the exact count

The window is cut into 60 buckets of one second. A read adds 60 numbers, so the work does not depend on how many likes the post has. The window slides because the read picks a different set of 60 seconds each time.

```python
def write_second(second, changes):        # every shard has closed `second`
    touched = defaultdict(set)
    for post, region, b, delta in changes:
        if b > second - 60:               # otherwise the like has left the window
            sums[post][b] += delta
            touched[post].add(b)
    for post, seconds in touched.items():
        fields = {b: sums[post][b] for b in seconds}
        redis.hset(key(post), {**fields, "through": second + 1})
    redis.set(closed_key, second + 1)

def read_count(post):
    closed, fields = load(closed_key, key(post))       # one atomic script
    T = max(closed, fields.pop("through", 0))
    return sum(n for b, n in fields.items() if T - 60 <= b < T), T
```

- **Absolute values:** The writer stores the full value of a bucket with `HSET`. It does not send `HINCRBY`. Writing the same value twice is harmless, so a replay cannot count a like twice.
- **Unlike:** An unlike lowers the bucket of the second in which its like was made. If I lowered the current second, the count would drop twice. It would drop once now and again when the original like expires.
- **The time of the answer:** `through` covers the short moment when the writer has updated this post but has not finished the whole second. Both keys are on the same node, so one script can read them together.
- **Cleanup:** The writer deletes buckets older than 120 seconds each time it touches a post. It also sets a time to live of 180 seconds on the whole hash, so a quiet post disappears by itself. A time to live on the hash alone is not enough, because a popular post renews it all the time. A separate key for each post and second would expire by itself, but a read would then load 60 keys.

### 3. How the window moves in the ranking job

A plain sliding window in Flink with a size of 60 seconds and a step of 1 second copies each event into 60 windows. That would be 1.1 million x 60 = 66 million updates per second. I keep one-second buckets in my own keyed state instead.

```python
def advance(second):                      # every shard has closed `second`
    T = second + 1
    for post, region, b, delta in pending.pop(second, []):
        if b < T - 60:
            continue                      # that like has already left the window
        bucket[b][post, region] += delta
        change(post, region, delta)       # updates the region, ALL and both ranks
    for (post, region), n in bucket.pop(T - 61, {}).items():
        change(post, region, -n)          # the oldest second leaves
```

Each entry is added once and removed once, so the cost follows the traffic. It does not depend on the number of posts on the platform. `change` deletes a key when its total reaches 0.

### 4. The top lists

**Why the lists are computed in advance:** At the peak, 20,000 list reads arrive each second, and all readers of one scope get the same answer for the same `T`. The system needs 201 lists per second. Computing them once is far cheaper than sorting millions of posts for each read.

**Merging is exact when each post has one owner:** Each post lives in one partition, and that partition knows its full total. If a post is in the global top K, fewer than K posts beat it anywhere. Fewer than K posts then beat it inside its own partition, so it is in that partition's top K. The same argument holds for each region.

This proof fails if the likes of one post are split and each part ranks its own share. A post can be 101st in every part and still be first overall. For this reason stage 1 never ranks anything.

A heap of size K is also not enough. Counts fall when likes expire, so a post outside the heap may need to come back. I keep an ordered set of all active posts for each scope. One partition handles about 17,200 changes and a similar number of expiries per second, and each one costs O(log n).

**Where I use the permission to approximate:** The source accepts approximate lists, and I use that in two places. A list does not wait longer than 2 seconds for a slow shard. It is published with `complete: false`, and it is correct again after the shard catches up. I can also publish small regions every 5 seconds to save merge traffic.

**Hidden posts:** A list of block and delete events reaches the ranking job, which removes those posts before ranking. The merger keeps 200 candidates, and the read API checks them once more. A post that was hidden a moment ago therefore does not leave a gap in the 100 that are shown.

### 5. One very popular post

Suppose that one post receives 100,000 likes per second.

- **Like store:** The shard key includes the user, so the post spreads over 512 shards. Each shard sees about 195 of these likes per second.
- **Local sums:** Each stage 1 task adds its likes into one record for the post and the second.
- **Counters:** The owner of the post receives at most 512 records per second for it. It writes each bucket of the post once per second, so Redis sees one write for the post and not 100,000.
- **Reads:** The API cache answers most reads, because the value changes only once per second.
- **Lists:** The post enters a snapshot once per second, whatever its traffic is.

The design needs no special detector for hot posts. The cost is that "who liked this post" cannot be read from one shard, so I serve that list from a separate index that is built from the same change log.

### 6. Recovery without double counting

- **Stage 1 crash:** The task reads its log again and builds the same batch, because a closed second never changes. It skips an event whose `log_pos` it has already added, so a repeated delivery does no harm.
- **Repeated batch:** Both consumers ignore a batch when its second is not newer than the last one that they applied for that shard.
- **Bucket writer crash:** The new writer replays the last 60 seconds of partial records and builds its sums in memory. It writes nothing until it has caught up, because a half-finished sum would replace a correct one.
- **Ranking job crash:** The new worker also replays 60 seconds. That is enough, because an unlike of any like in the window must also be in the window. It is at most about 1.03 million changes for one partition.
- **Redis node loss:** A replica takes over, and it may miss the last writes. The writer holds the values of the last 60 seconds in memory, so it writes them again.

I keep the partial log for 30 minutes, which leaves time for an operator to act.

**Changing the number of partitions:** I start a second group of consumers with the new layout and let it run for 60 seconds. I compare its answers at the same `T`, and then I switch the readers.

### 7. Several data centers

Each data center runs its own like shards and stage 1. Only the partial records travel, and they hold sums without user IDs. This also helps if rules limit where personal data may go. A global answer for `T` must wait for the slowest data center, so the distance between them adds to the freshness budget.

## **Trade-offs:**

| Decision | Choice | Alternative | Why |
|---|---|---|---|
| Two paths or one | Redis buckets for counts and a stream job for lists | Serve counts from the ranking job too | Two paths fail apart, and a count read stays a simple Redis read. The price is a second consumer and two answers that can differ for a second. |
| Exact or approximate counts | Exact counts for one post | Count-Min sketch or sampling | Users see this number, and the whole window fits in memory. A sketch gives estimates. |
| Exact or approximate lists | Exact ordered sets that may publish without a slow shard | Space-Saving, which keeps a fixed number of counters | The state is a few gigabytes. I would use a sketch if the window grew to days. |
| Flink or only Redis | A stream job for the lists | One sorted set per scope and second, merged with `ZUNIONSTORE` | The merge must touch every active post of 60 sets each second, and it blocks a single Redis node while it runs. Redis alone is fine at small scale. |
| Partition key of the ranking job | Post | Region, or region and post | See the next paragraph. |
| Completeness | Wait for closed marks | Publish after a fixed delay | A fixed delay can miss likes without a warning. Marks add delay when a shard is slow. |
| Like shard key | Post and user | Post only | The post-only key makes a popular post overload one shard. |
| Recovery | Replay 60 seconds | Regular state checkpoints | The window is short, so replay is simple. Longer windows need checkpoints. |

**Partition key, global against regional:** With the post as the key, one partition knows the global total and every regional total of its posts. Each list then needs one merge over 64 partitions. With the region as the key, one worker owns a whole regional list and needs no merge, but a large region overloads that worker. The global list is then harder, because the total of a post is spread over many regions and must be added up again under the post key. I choose the post.

**When I would build less:** At 500 likes per second the window holds 30,000 likes. One relational database with an index on `(liked_at)` and a query each second is enough. The next step is the Redis-only design. I would add the stream job only when a load test shows that the merge in Redis is too slow.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One like shard stops | Its closed mark stops. Every post is spread over all 512 shards, so no exact count can move. | Move the leader. Counts keep their last exact value with the old `as_of`. Lists publish without that shard after 2 seconds and set `complete: false`. |
| The stall lasts longer than 10 seconds | The counts are too old to call recent. | The writer goes on without that shard, and the API sets `exact: false`. It corrects the buckets when the shard returns. An engineer is paged. |
| A stage 1 task falls behind | Freshness drops for everyone. | Restart or move the task. Its shard is small, so it catches up quickly. |
| A bucket writer dies | The counts of one partition stop. | Start a new writer, replay 60 seconds and continue. Reads still see the last exact value. |
| A ranking partition dies | Its posts are missing from the lists. | Publish without it, set `complete: false`, and replay 60 seconds. |
| The merger dies | New lists stop. Counts still work. | A standby merger takes over. It writes a new set and then moves the pointer, so readers never see half a list. |
| A shard clock jumps ahead | Its likes would carry future times. | Remove a leader whose clock error passes a limit. Never assign a time below the closed mark. |
| A data center is cut off | Exact global counts wait for it. | Its likes still commit locally. Use the incomplete-list rule above. |

**Metrics:** I track the age of `as_of` for each path and scope, the closed-mark delay for each shard, consumer lag, merge size, Redis memory and API latency.

**Correctness checks:** A job picks random posts, recounts their window from the change log, and compares the result with Redis and with the list. The expected difference is 0 for a count and for a list that is marked complete. The two paths also check each other, because they must agree when they describe the same `T`.

**Service targets:** At least 99% of answers are at most 3 seconds old. A read finishes within 50 ms at the 99th percentile inside a region. No count with `exact: true` may differ from the recount.

**Alerts:** An engineer is paged when `as_of` is older than 10 seconds, when any recount is wrong, or when one shard's mark stops for 5 seconds.

## **Follow-ups:**

The source reports no exact follow-up. These answers match the list in `question.md`.

1. **Buckets and cleanup:** I cut the window into 60 buckets of one second. A read adds the 60 newest closed buckets. The writer deletes buckets older than 120 seconds when it touches a post, and a time to live of 180 seconds removes the hash of a quiet post.
2. **Lists in advance:** All readers of a scope share one answer per second. The system computes 201 lists per second for 20,000 reads, and a read only loads 100 rows.
3. **Approximate or exact:** I want exact numbers where a user sees the value next to a post, and where money or abuse rules depend on it. I accept approximate numbers in a ranking where neighbors can swap places without harm. An approximate answer should still say how complete it is.
4. **Redis only or Flink:** Redis alone is enough when one node can merge 60 sorted sets each second with time to spare. I need a stream processor when the merge is too large, when late and repeated events need careful rules, or when the job must recover its state after a crash.
5. **Partition key:** I partition by post, so each global and regional total has one owner. The lists then need a small merge. Partitioning by region removes that merge, but it overloads large regions and breaks up the global total.
6. **100,000 likes per second on one post:** A shard that is keyed only by post fails first. The post and user key spreads the writes, and stage 1 adds them up. The owner then gets at most 512 records per second, and Redis gets one write per second for the post.
7. **Meaning of exact:** Each like gets one server time when it commits. The answer names its `T`, and it counts every standing like in that window. Clock differences affect which side of an edge a like falls on, but they never lose or repeat a like.
8. **Heap of size K:** Counts fall when likes expire or are removed. A post that left the heap may then belong in it again, and the heap has forgotten it.
9. **Like, unlike, like:** The count for that user is 1. The unlike removes 1 from the first like's bucket, and the second like adds 1 to its own bucket. I would also limit how often a user can toggle, because a new like refreshes the time.
10. **Crash:** Batches are keyed by shard and second, and closed seconds never change. The writer stores absolute values, so writing them again changes nothing.
11. **Exact at the request instant:** I would read the like store itself. An index on `(post_id, liked_at)` in each shard answers the window, and the API adds 512 shard results at one read time. This is far more expensive, so I would offer it only for rare internal reads.
12. **Lost data center:** Exact global data and constant freshness cannot both hold while its likes are out of reach. I show a list that is marked incomplete, and I hold the last exact count for up to 10 seconds. Regional lists for people in healthy data centers can continue if all their likes are recorded there.
13. **Bots:** A one-minute list is easy to push up with fake accounts. A quick risk check runs before the like commits. A like that is found to be fake later is removed as an unlike. The list can also require a minimum number of established accounts.

**Practice variants:**

- **Lists that agree with the counts:** Both paths read the same closed batches under the same rules, so they give equal numbers for equal `T`. The page should show the count that the list itself carries. The count path cannot answer for an older `T`, because later unlikes have already changed its buckets.
- **Post region:** Each post then has one region. Stage 1 drops the region from its key, and each post enters only its own list and the global list. This makes the merge smaller.
- **Small scale:** I would use the single database described under "When I would build less".
- **More windows:** For 5 minutes and one hour, I keep the same input and add ten-second or one-minute buckets. An hour is too long for a quick replay, so I add checkpoints. A coarser bucket also means that the window moves in coarser steps, and I would say so.

## **What a strong answer shows at each level:**

The report has no level tag. The level names follow a rough map.

| Level | What the interviewer should hear |
|---|---|
| New grad (1-1, 1-2) | The candidate asks the four opening questions. The design has buckets that expire, a stream and a ranked list, and it handles one like per user. |
| Mid level (2-1, 2-2) | The candidate draws both paths and shows that the window fits in memory. The answer explains unlikes, the hot post, duplicate events, and why merging local lists works only when each post has one owner. |
| Senior (3-1, 3-2) | The candidate defines exactness with a time `T` and explains how the system knows that a second is complete. Recovery, stale answers, cleanup and the cost of waiting are all covered without a prompt. |
| Staff area (4-1 and above) | The candidate questions whether the product needs exact lists, prices both options, and plans several data centers, abuse, live correctness checks and a safe path from the simple version. |

**Common mistakes:** Weak answers use a counter that expires after 60 seconds, which resets the count and does not slide. Others split a hot post and then rank the parts, or remove an unlike from the current second. Many claim an exact count without saying how late events are handled. Some send `HINCRBY` from a consumer that can replay, so a crash counts likes twice.
