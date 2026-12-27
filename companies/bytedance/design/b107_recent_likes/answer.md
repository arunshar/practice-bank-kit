# b107: Like counts and top posts in the last minute, design answer

**Short version:** The like store commits each like once and stamps its time. Its change log feeds a two-stage counter that keeps 60 one-second buckets for each post and region. The counter publishes a snapshot for time `T` only after every log partition confirms that it has no more changes before `T`. Each post belongs to one counter partition, so merging the partitions' top lists gives an exact top list. The price of exactness is an answer that is about 2 seconds old.

The sources give only a summary, so every number here is an assumption that I would confirm aloud.

**Pacing for the 60-minute slot:** Other reports say that many rounds open with a project discussion, so plan for about 40 minutes of design. Spend 6 minutes on questions, 4 on arithmetic, 10 on the diagram, 15 on deep dives and 5 on failures.

## **Clarify:**

I would ask these questions and offer a default for each one.

| Question | Default I propose | Why it matters |
|---|---|---|
| Does an unlike lower the count? | Yes, if its like is still in the window. | Counts can go down, so a simple heap fails. |
| Does "exact" mean exact now, or exact for a stated time? | It is exact for a stated `T` that is a few seconds old. | This choice allows a stream design. |
| Whose region counts? | The region of the person who likes. | One post can then be in many regional lists. |
| Which clock defines the window? | The server clock when the like commits. | Phone clocks are wrong and can be faked. |
| How long are the lists? | 100 posts are shown. | It sets the size of the merge. |
| How fresh must the answer be? | Within 3 seconds at the 99th percentile. | It sets how long I may wait for slow partitions. |

**Definition that I write on the board:** `count(post, region, T)` is the number of users whose like on the post is still standing at `T` and was committed in `[T - 60 s, T)`. `T` is a whole second. The global count is the sum over regions.

**Out of scope:** I leave out the lifetime like count, notifications and personal feed ranking.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average likes | 10 billion / 86,400 s | about 116,000 per second |
| Design peak | about 4.3 times the average | 500,000 likes per second |
| Changes with unlikes | 500,000 + 50,000 | 550,000 per second |
| Changes in one window | 550,000 x 60 | 33 million |
| Log traffic | 550,000 x 150 bytes | 82.5 MB per second before replication |
| Load on one like shard | 550,000 / 256 shards | about 2,150 writes per second |
| Window changes per counter | 33 million / 64 partitions | about 516,000 |

**Memory:** One change creates at most one bucket entry for a post, a region and a second. The upper bound is therefore 33 million entries. At 64 bytes each this is about 2.1 GB in total, or 33 MB per counter partition. The running totals and sorted sets add a few times that amount. The whole window fits in memory, so storage is the easy part.

**Merge traffic:** Each of 64 partitions sends its best 200 posts for 201 scopes (200 regions and the global list). That is 64 x 200 x 201 = 2.57 million rows each second. At 16 bytes per row this is about 41 MB per second. Most regions will have fewer than 200 active posts in a partition, so the real number is lower.

**What the numbers say:** The hard parts are a very popular post, the moment when a window is complete, and recovery without double counting.

## **API:**

```text
PUT    /v1/posts/{post_id}/like      body: {op_seq}   -> {liked: true}
DELETE /v1/posts/{post_id}/like      body: {op_seq}   -> {liked: false}

GET  /v1/posts/{post_id}/recent-likes
     -> {post_id, count: 1234, as_of: T, window_s: 60, complete: true}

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

**Like store, the source of truth:** It is sharded by `hash(post_id, user_id)` into 256 shards.

| Field | Meaning |
|---|---|
| `post_id`, `user_id` | Primary key, so a user has one row per post. |
| `liked` | The current state. |
| `liked_at` | The commit time of the current like. |
| `like_region` | The region that was fixed when the like committed. |
| `op_seq` | The newest client operation that was applied. |

**Change event:** `{shard, commit_ts, post_id, delta, like_region, liked_at}`. A like has `delta = +1`. An unlike has `delta = -1`, and it carries the `liked_at` and the region of the like that it removes. The event needs no user ID.

**Partial record from stage 1:** `(shard, second, post_id) -> [(region, bucket_second, delta)]`.

**Counter state in stage 2:** Each partition keeps this state in memory.

```text
bucket[second][(post, region)]   signed change for that second
total[(post, scope)]             scope is a region or ALL
ranked[scope]                    ordered set of (-count, post_id)
last_second[shard]               newest second applied from each shard
```

**Snapshot store:** The key `(scope, T)` holds the merged list. A pointer `latest(scope)` moves forward after the whole list is written.

## **Architecture:**

```text
 app
  | like / unlike
  v
 Like API ---> Like store, 256 shards by hash(post, user)
                  |  change log + "closed up to time t" marks
                  v
            Stage 1: one task per shard
            sums changes by post, region and second
                  |  one batch per shard and second
                  v
            Partial log, 64 partitions by hash(post)
                  |                         |
                  v                         v
            Stage 2 counter, copy A   Stage 2 counter, copy B
            60 buckets, totals, ranked sets
              |            |
   local top 200           | exact count for one post
              v            |
         Top-list merger   |
              |            |
              v            v
        Snapshot store --> Read API (cache per T) --> app
```

**Write path:** The Like API runs a conditional update on one row. The shard leader stamps `commit_ts` and writes the row and the change event in one transaction. The API answers after that commit, so the counting system cannot slow down or lose a like.

**Count path:** The read API finds the partition from `hash(post_id)` and asks one copy for `total[(post, ALL)]`. It caches the answer until the next `T` is due. A cache that instead held every answer for a full second from the read could add 1 second of age and use the whole freshness margin.

**List path:** Every second each partition sends its best 200 posts per scope with the label `T`. The merger waits for all 64 partitions at the same `T`, combines them and publishes one snapshot.

## **Deep dives:**

### 1. What "exact" means and when a second is complete

A count is exact only if I know that no more changes can arrive for that window. Waiting a fixed time is a guess, because one slow shard breaks it.

I use a closed time instead. Each shard leader regularly writes a mark that says, "I will never commit another change with a time before `t`." The leader enforces the promise when it assigns times. A quiet shard still writes marks, because otherwise it would block everyone.

Stage 1 sends one record per second to each of the 64 partitions, even when it has no changes for that partition. This passes the mark on, and it costs 256 x 64 = 16,384 small records per second. Stage 2 moves to snapshot `T` only after all 256 shards have closed every second before `T`. Shard clocks may differ by a few milliseconds. This moves a like slightly near the window edge, but every like still has one time and is counted under one rule.

**Freshness budget at the slow end:**

| Step | Time |
|---|---|
| Wait for the current second to end | up to 1,000 ms |
| Closed mark and log delivery | 300 ms |
| Stage 1 and the partial log | 200 ms |
| Stage 2 update | 200 ms |
| Merge, publish and cache | 300 ms |
| **Total:** | about 2,000 ms, which leaves 1 second of margin |

### 2. How the window moves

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

An unlike subtracts from the second in which its like was made. If I subtracted from the current second, the count would drop twice. It would drop once now and again when the original like expires.

Each entry is added once and removed once, so the cost follows the traffic. It does not depend on the number of posts on the platform. `change` deletes a key when its total reaches 0.

### 3. Exact top lists

Each post lives in one stage 2 partition, and that partition knows its exact total. If a post is in the global top K, fewer than K posts beat it anywhere. Fewer than K posts then beat it inside its own partition, so it is in that partition's top K. Merging the local lists is therefore exact. The same argument holds for each region.

This proof fails if the likes of one post are split and each part ranks its own share. A post can be 101st in every part and still be first overall. For this reason stage 1 never ranks anything.

A heap of size K is also not enough. Counts fall when likes expire, so a post outside the heap may need to come back. I keep an ordered set of all active posts for each scope. One partition handles about 8,600 changes and a similar number of expiries per second, and each one costs O(log n).

**Hidden posts:** A list of block and delete events reaches stage 2, which removes those posts before ranking. The merger keeps 200 candidates, and the read API checks them once more. A post that was hidden a moment ago therefore does not leave a gap in the 100 that are shown.

### 4. One very popular post

Suppose that one post receives 100,000 likes per second.

- **Like store:** The shard key includes the user, so the post spreads over 256 shards. Each shard sees about 390 of these likes per second.
- **Stage 1:** Each shard's task adds its likes into one record for the post and the second.
- **Stage 2:** The owner of the post receives at most 256 records per second for it. Each record holds one number per active region and bucket.
- **Reads:** The API cache answers most reads, because the value changes only once per second.

The design needs no special detector for hot posts. The cost is that "who liked this post" cannot be read from one shard, so I serve that list from a separate index that is built from the same change log.

### 5. Recovery without double counting

- **Stage 1 crash:** The task reads its log again and builds the same batch, because a closed second never changes.
- **Repeated batch:** Stage 2 ignores a batch when its second is not newer than `last_second[shard]`. A replay therefore has no effect.
- **Stage 2 crash:** The new worker replays the last 60 seconds of partial records. That is enough, because an unlike of any like in the window must also be in the window. It is at most about 516,000 changes for one partition.
- **During recovery:** Copy B serves reads. Both copies read the same input, so they produce equal snapshots for equal `T`.

The worker stays hidden until it has processed 60 full seconds. I keep the partial log for 30 minutes, which leaves time for an operator to act.

**Changing the number of partitions:** I start a second counter group with the new layout, let it run for 60 seconds, compare snapshots at the same `T`, and then switch the readers.

### 6. Several data centers

Each data center runs its own like shards and stage 1. Only the partial records travel, and they hold sums without user IDs. This also helps if rules limit where personal data may go. Global `T` must wait for the slowest data center, so the distance between them adds to the freshness budget.

## **Trade-offs:**

| Decision | Choice | Alternative | Why |
|---|---|---|---|
| Counting method | One-second buckets | Redis sorted set of likes per post | The sorted set is exact to the millisecond, but it stores every like and puts a hot post on one node. |
| Top list | Exact ordered sets | Count-Min sketch or Space-Saving | The full window fits in memory. A sketch gives estimates, and the prompt asks for exact counts. |
| Completeness | Wait for closed marks | Publish after a fixed delay | A fixed delay can miss likes without a warning. Marks add delay when a shard is slow. |
| Count reads | Ask the stage 2 owner | Push every count to a cache | A push needs about 1 million writes per second for new and expiring entries. Only 100,000 reads need them. |
| Like shard key | Post and user | Post only | The post-only key makes a popular post overload one shard. |
| Recovery | Replay 60 seconds | Regular state checkpoints | The window is short, so replay is simple. Longer windows need checkpoints. |
| Copies of stage 2 | Two active copies | One copy with a cold spare | It doubles a small cost and removes most of the read downtime. |

**When I would build less:** At 500 likes per second the window holds 30,000 likes. One relational database with an index on `(liked_at)` and a query each second is enough. I would add the stream system only when a load test shows that the query is too slow.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One like shard stops | Its closed mark stops, so `T` cannot move. | Move the leader. Serve the last complete snapshot for up to 10 seconds with its old `as_of`. |
| The stall lasts longer than 10 seconds | Users would see old lists. | Publish lists without that shard and set `complete: false`. Correct them by replay later. The count API keeps its last exact value. |
| A stage 1 task falls behind | Freshness drops for everyone. | Restart or move the task. Its shard is small, so it catches up quickly. |
| One stage 2 copy dies | Half of the read capacity for that partition is lost. | Use the other copy and replay 60 seconds. |
| Both copies of a partition die | Its counts are missing, and the merge is not complete. | Keep the last snapshot, start two workers and replay. |
| The merger dies | New lists stop. Counts still work. | A standby merger takes over. A snapshot for `(scope, T)` is always the same, so a second write is harmless. |
| A shard clock jumps ahead | Its likes would carry future times. | Remove a leader whose clock error passes a limit. Never assign a time below the closed mark. |
| A data center is cut off | Global `T` waits for it. | Its likes still commit locally. Use the incomplete-list rule above. |

**Metrics:** I track the age of `as_of` for each scope, the closed-mark delay for each shard, stage 1 and stage 2 lag, merge size and API latency.

**Correctness checks:** Both copies publish a digest of their totals for each `T`, and any difference raises an alert. A separate job picks random posts, recounts their window from the like store's change log, and compares the result. The expected difference is 0.

**Service targets:** At least 99% of answers are at most 3 seconds old. A read finishes within 50 ms at the 99th percentile inside a region. No snapshot marked complete may differ from the recount.

**Alerts:** An engineer is paged when `as_of` is older than 10 seconds, when any complete snapshot is wrong, or when one shard's mark stops for 5 seconds.

## **Follow-ups:**

The sources show no follow-up. These answers match the practice list in `question.md`.

1. **Meaning of exact:** Each like gets one server time when it commits. The answer names its `T`, and it counts every standing like in that window. Clock differences affect which side of an edge a like falls on, but they never lose or repeat a like.
2. **100,000 likes per second on one post:** A shard that is keyed only by post fails first. The post and user key, together with sums in stage 1, turns this load into at most 256 records per second at the owner.
3. **Heap of size K:** Counts fall when likes expire or are removed. A post that left the heap may then belong in it again, and the heap has forgotten it.
4. **Like, unlike, like:** The count for that user is 1. The unlike removes 1 from the first like's bucket, and the second like adds 1 to its own bucket. I would also limit how often a user can toggle, because a new like refreshes the time.
5. **Crash:** Batches are keyed by shard and second, and closed seconds never change. Replay is safe because stage 2 skips a second that it has already applied.
6. **Redis or a sketch:** Redis sorted sets are a good first version at small scale. A Count-Min sketch can only estimate, so it breaks the main requirement. It could help for a list over many hours where small errors are acceptable.
7. **Exact at the request instant:** I would read the like store itself. An index on `(post_id, liked_at)` in each shard answers the window, and the API adds 256 shard results at one read time. This is far more expensive, so I would offer it only for rare internal reads.
8. **Lost data center:** Exact global data and constant freshness cannot both hold while its likes are out of reach. I choose to show a list that is marked incomplete after 10 seconds. Regional lists for people in healthy data centers can continue if all their likes are recorded there.
9. **Bots:** A one-minute list is easy to push up with fake accounts. A quick risk check runs before the like commits. A like that is found to be fake later is removed as an unlike. The list can also require a minimum number of established accounts.

**Practice variants:**

- **Post region:** Each post then has one region. Stage 1 drops the region from its key, and each post enters only its own list and the global list. This makes the merge smaller.
- **More windows:** For 5 minutes and one hour, I keep the same input and add ten-second or one-minute buckets. An hour is too long for a quick replay, so I add checkpoints. A coarser bucket also means that the window moves in coarser steps, and I would say so.

## **What a strong answer shows at each level:**

The report has no level tag. The level names follow a rough map.

| Level | What the interviewer should hear |
|---|---|
| New grad (1-1, 1-2) | The candidate asks what "last minute" and "region" mean. The design has buckets that expire, a stream and a ranked list, and it handles one like per user. |
| Mid level (2-1, 2-2) | The arithmetic shows that the window fits in memory. The candidate explains unlikes, the hot post, duplicate events, and why merging local lists works only when each post has one owner. |
| Senior (3-1, 3-2) | The candidate defines exactness with a time `T` and explains how the system knows that a second is complete. Recovery, stale answers and the cost of waiting are all covered without a prompt. |
| Staff area (4-1 and above) | The candidate questions whether the product needs exact lists, prices both options, and plans several data centers, abuse, live correctness checks and a safe path from the simple version. |

**Common mistakes:** Weak answers use a counter that expires after 60 seconds, which resets the count and does not slide. Others split a hot post and then rank the parts, or remove an unlike from the current second. Many claim an exact count without saying how late events are handled.
