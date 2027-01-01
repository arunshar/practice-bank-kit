# i039 answer: Leaderboard of the most clicked posts per category

**Short version:** Start with one Redis sorted set per category and window. Put a stream job in front of it that removes repeated clicks, counts per (category, post) and sends each new total in batches. Send totals as absolute values, so that a retry cannot count twice. Pack the count and the tie field into one score that fits exactly in a double. Give each post one writer, so that a hot category spreads over many workers while its board stays in one sorted set.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on numbers, 5 on the API and data, 10 on the diagram and 30 on the deep dives. Keep the last 5 for failures and a summary.

## **Clarify:**

| Question | Default if the interviewer has no preference |
|---|---|
| What is ranked, and by what? | Posts by clicks. Pins and users use the same pipeline. |
| Which windows? | Last hour, 24 hours, 7 days and all time |
| How large is K? | 20 by default, 100 at most |
| How fresh? | 5 s for the one-hour board and 15 s for the others, at p99 |
| Must counts be exact? | Yes, for all clicks that arrive on time |
| What is the tie rule? | Earlier last click, then larger post ID |
| Does one user's repeated click count? | Each `click_id` counts once. A cap per user is a follow-up. |
| Is a personal board needed? | No. Every reader of a category sees the same board. |

## **Scale:**

All inputs are assumptions. The distinct-pair figures are guesses that I would replace with measurements.

**Traffic:**

- The average is 1,000,000,000 / 86,400 = about 11,600 clicks per second. The target is 100,000 per second.
- Each click touches 1.5 categories, so there are 150,000 count changes per second.
- A direct design with four windows needs 150,000 x 4 = 600,000 `ZINCRBY` calls per second, before any expiry.
- The log takes 100,000 x 200 B = 20 MB per second at peak. A day adds 200 GB, and seven days take 1.4 TB before replication.

**Redis memory:** I plan for 100 bytes per sorted set entry.

| Board | Entries | Memory |
|---|---|---|
| 1 hour | 20 million | 2 GB |
| 24 hours | 150 million | 15 GB |
| 7 days | 600 million | 60 GB |
| All time, at most 1,000 posts per category | 500 million | 50 GB |
| Total | 1.27 billion | 127 GB |

I would use 16 primary shards of about 8 GB each, with one replica per primary. Empty categories cost nothing, because a sorted set exists only while it has a member.

**Redis writes after batching:** One flush writes each changed (category, post) pair once.

| Source of writes | Distinct pairs | Writes per second |
|---|---|---|
| 1-hour board, flush every 2 s | 100,000 per flush | 50,000 |
| Three other boards, flush every 10 s | 300,000 per flush, per board | 90,000 |
| Expiry of 1-minute buckets | 1.5 million per minute | 25,000 |
| Expiry of 5-minute buckets | 5 million per 5 minutes | 17,000 |
| Expiry of 1-hour buckets | 20 million per hour | 6,000 |
| Total | | about 188,000 |

That is about 12,000 writes per second on each of 16 shards, which is comfortable with pipelining. Expiry must be spread over the length of a bucket, or it arrives as a burst.

**Reads:** A small cache in each API node holds a board for one second. If it answers 95% of 100,000 reads, Redis sees 5,000 per second.

**What this shows:** Memory is modest. The write rate and one hot category are the real problems.

## **API:**

```
GET /v1/categories/{category_id}/leaderboard?entity=post&window=1h&k=20
GET /v1/categories/{category_id}/leaderboard?entity=post&from=...&to=...&k=20   (history, whole hours)
GET /v1/categories/{category_id}/leaderboard/posts/{post_id}?window=1h          (one post's rank)

200 OK
{
  "category_id": "c42", "entity": "post", "window": "1h",
  "as_of": "2026-10-21T18:00:04Z",
  "stale": false,
  "entries": [{"rank": 1, "post_id": "p901", "clicks": 512}]
}
```

- `window` is one of `1h`, `24h`, `7d` and `all`. `k` must be from 1 to 100.
- An unknown category returns 404. A known category with no clicks returns an empty list.
- `as_of` tells the reader how current the counts are.
- The rank call uses `ZREVRANK`. The all-time board keeps only 1,000 posts, so a post outside it gets its count and a rank of "over 1000".
- There is no public call that adds to a score. Clicks enter only through the event log.

The click event has this shape:

```
Click { click_id, post_id, user_id or session_id, clicked_at, surface }
```

## **Data model:**

| Data | Key | Value | Kept for |
|---|---|---|---|
| Click log | user_id picks the partition | Click | 7 days, then archive |
| Seen clicks (stage 1) | click_id | clicked_at | 24 hours |
| Buckets (stage 2) | (category, post, bucket) | clicks | Length of the window |
| Totals (stage 2) | (category, post, window) | clicks, minute of last counted click | While above zero |
| Board (Redis) | `lb:post:{c42:1h}` | sorted set of post_id and score | While it has members |
| Epoch (Redis) | `ep:post:{c42:1h}` | number of the current job attempt | Same as the board |
| Hourly history | (hour, category, post) | clicks | 1 year |

- The braces are a Redis Cluster hash tag. They keep a board and its epoch on one shard, while the four windows of a category hash separately and can land on different shards.
- Stage 2 uses 1-minute buckets for the hour, 5-minute buckets for the day and 1-hour buckets for the week. At 40 bytes per entry this is 3.6 + 57.6 + 134.4 GB. All-time totals for 3 billion pairs add 120 GB.
- Running totals for the three rolling windows hold 770 million entries, or about 31 GB.
- The sum is about 347 GB, or about 11 GB on each of 32 tasks. That fits on local disk with a store such as RocksDB.
- History adds at most 20 million rows per hour. At 30 bytes each, that is about 14 GB per day and 5.3 TB per year in a column store.

## **Architecture:**

```
 Clients --> Click collector --> Click log (replicated, 7 days) --> Archive
                                      |                               |
                                      v  key by user_id               v
                        +-----------------------------+         Nightly recount
                        | Stage 1: 32 tasks           |               |
                        | drop repeats and bots       |<-- post to    |
                        | look up categories          |    category   |
                        | partial counts, 1 s flush   |    changes    |
                        +-----------------------------+               |
                                      |  key by (category, post)      |
                                      v                               |
                        +-----------------------------+               |
                        | Stage 2: 32 tasks           |--> hourly --> History store
                        | buckets, totals, expiry     |    counts           |
                        | one writer for each post    |                     |
                        +-----------------------------+                     |
                                      |  absolute scores, 2 s or 10 s       |
                                      v                                     |
                        +-----------------------------+                     |
                        | Redis Cluster: 16 primaries |                     |
                        | one sorted set per          |                     |
                        | (category, window)          |                     |
                        +-----------------------------+                     |
                                      |                                     |
                                      v                                     v
 Readers <---------- API nodes (1 s cache, hide filter, post details) <------
```

I would run the two stages as one Apache Flink job, because it gives keyed state, event time and consistent checkpoints.

**Path of one click:** The collector appends the click to the log. Stage 1 checks the `click_id`, finds the categories of the post and adds one to a partial count. Stage 2 adds the partial count to a bucket and a total. At the next flush it writes the new score to Redis. A reader then gets the board with one range read.

**Delay for the one-hour board:** The log takes 0.5 s, stage 1 up to 1 s, stage 2 up to 2 s, the Redis write 0.1 s and the cache up to 1 s. The sum is 4.6 s, which is under the 5 s target. The other boards flush every 10 s, so their sum is 12.6 s. A CDN in front would add its own cache time, so I leave it out for the one-hour board.

## **Deep dives:**

### 1. From the simple version to this one

The opening answer has two commands:

```
ZINCRBY lb:{c42} 1 p901               one click, O(log n)
ZRANGE  lb:{c42} 0 19 REV WITHSCORES  top 20, O(log n + K)
```

`ZREVRANGE 0 K-1` is the older name for the second command. Both work with n members in the category.

This version is right for a small service. It fails here for three reasons:

- **Retries:** If a worker times out after `ZINCRBY`, it cannot know whether the click was counted. A retry may count it twice.
- **Write rate:** Every click costs four writes, and a hot category sends all of them to a few keys.
- **Windows:** A single sorted set never forgets old clicks.

The stream job fixes all three. It owns the counts and sends `ZADD` with the full score. Sending the same score twice changes nothing.

### 2. Ties

The rule is a pure function of the clicks that were counted: count, then minute of the last counted click, then post ID. Arrival order and batch size cannot change the result, so a replay gives the same board. For an all-time board, the last click is also the moment when the post reached its present count.

**The score:** A Redis score is a double, which holds every integer up to 2^53 exactly. I split 53 bits into 31 for the count and 22 for the time.

```
t     = minutes from 2026-01-01 to the last counted click    (0 <= t < 2^22)
score = count * 2^22 + (2^22 - 1 - t)
```

- **Range:** The largest score is (2^31 - 1) x 2^22 + (2^22 - 1) = 2^53 - 1, so every score is exact.
- **Limits:** The count can reach about 2.1 billion. The minutes last until December 2033, and a new start date is needed before then.
- **Third key:** For equal scores, a reversed range returns the larger member first. Fixed-width post IDs make that the larger ID.

**A one-click difference always wins:** One click adds 2^22 = 4,194,304, and the time part is at most 4,194,303. The best possible score with 5 clicks is 25,165,823. The worst possible score with 6 clicks is 25,165,824.

**A real tie:** Suppose B and C both have 5 clicks, with last clicks at minutes 1001 and 1000. Their scores are 25,164,822 and 25,164,823, so C ranks first.

I must never use `ZINCRBY` on this score, and I must never add a raw Unix time to a click count. The time part has to be replaced on each update, and only a full `ZADD` does that.

**The alternative:** I can keep the plain count as the score and store the time in a hash. The service then sorts equal counts itself. It must also fetch every member that ties with place K, because Redis may cut through the middle of that group. A quiet category can have thousands of posts with one click, so that group can be large. I would use this option if the ranges did not fit in 53 bits.

### 3. Rolling windows

| Option | Write cost | Read cost | Memory |
|---|---|---|---|
| Merge minute sets at read time with `ZUNIONSTORE` | One change per click | Up to 60 sets merged on each read | One entry per (post, minute) in Redis |
| Keep a window total and subtract old buckets | One add, and one later subtract per bucket | O(log n + K) | One entry per post in Redis, buckets on disk |
| Store every click in the window | One add and one delete per click | O(log n + K) if a total is kept | One entry per click |

I choose the second option, because a hot category would otherwise merge 60 large sets again every second or two to stay fresh. The first option is a good start when few boards are read, and its merged result can be cached for a few seconds.

```python
def on_partial(category, post, minute, n):
    if minute <= clock - 60:
        return                         # too old for this window
    bucket[minute][category, post] += n
    total[category, post] += n
    last[category, post] = max(last[category, post], minute)
    changed.add((category, post))

def on_minute(new_clock):              # new_clock = clock + 1
    global clock
    clock = new_clock
    for pair, n in bucket.pop(new_clock - 60, {}).items():
        total[pair] -= n
        changed.add(pair)              # at zero: ZREM, and clear total and last
```

**What the window means:** It is the current partial minute plus the 59 minutes before it. It covers between 59 and 60 minutes, so the error is at most 1.7%. The 24-hour board errs by at most 0.35% and the 7-day board by at most 0.6%.

**Walk through three buckets:** Use the data in Example 2. At 10:02 the totals are A 6, B 5 and C 5. C beats B on the earlier last click, so the top 2 is A and C. At 10:03 the job subtracts the 10:00 bucket, which holds A 5 and B 2. It adds B's new click. The totals are now A 1, B 4 and C 5, so the top 2 is C and B.

**Lesson from the walk:** A rolling board cannot keep only its top K. B was third and moved up when A lost its old clicks. The rolling sorted sets therefore keep every post with a live click.

An all-time board may be trimmed, because its counts only grow. A post outside the top 1,000 can return only through a new click. That click makes stage 2 write the full total again. Hidden posts can leave gaps, and 1,000 entries leave a wide margin above K = 100.

### 4. A hot category

Suppose one category receives 30,000 clicks per second. The direct design sends 30,000 x 4 = 120,000 commands per second for that category.

**Step 1, spread the counting:** Stage 2 uses the key (category, post), so the hot category spreads over all 32 tasks. Each post still has one owner, and that owner holds its full count.

**Step 2, batch the writes:** I assume 10,000 distinct posts in 2 seconds and 25,000 in 10 seconds.

| Board | Clicks per flush | Writes per flush | Writes per second |
|---|---|---|---|
| 1 hour | 60,000 | 10,000 | 5,000 |
| Each of the three others | 300,000 | 25,000 | 2,500 |
| Total for the category | | | 12,500 |

This is about 10 times fewer writes than 120,000, not counting expiry. The price is up to 2 seconds of delay on the one-hour board and up to 10 seconds on the others. Batching saves little if every click lands on a different post, so I would measure this ratio.

**Step 3, give the board its own shard:** The four windows already sit under different hash tags. I can move the slot of a hot board to a dedicated node.

**Step 4, split the board only if one shard is still not enough:** I split it into eight parts by the hash of the post ID. A read takes the top K of each part and merges eight short lists.

- **Why the merge is exact:** Each post lives in one part with its full count. A post in the overall top K has fewer than K posts above it, so it is also in the top K of its part.
- **What does not work:** If I split the clicks of one post at random, each part holds a partial count. Merging top K lists of partial counts can miss the true leader.
- **Consistency contract:** The parts are read at slightly different times. The response reports the oldest `as_of` of the eight.

A hot single post is a smaller problem. Stage 1 combines its clicks, so stage 2 gets at most 32 partial counts per second for each minute bucket. Redis gets one write per flush.

### 5. Millions of categories

- **Placement:** Redis Cluster hashes each board key to one of 16,384 slots. No table of categories is needed, and a slot can move while the system runs.
- **Quiet categories:** Most boards are tiny. Redis stores small sorted sets in a compact form, and a board disappears when its last member leaves.
- **Cold boards:** If memory grows, I would keep the 7-day board in Redis only for categories that were read lately. Others can be rebuilt from stage 2 on demand.
- **New windows:** Each window adds memory and writes for every category. I would add one only for a real product need.

### 6. Consistency and recovery

**The promise:** Each post's count is correct as of its last flush. A board can mix flushes that are up to one flush interval apart. The one-hour count of a post can briefly exceed its 24-hour count, because the two boards flush at different times.

**`as_of`:** Each task reports the event time that it has fully written. The job publishes the lowest value for each window, and the API returns it.

**Repeated clicks:** Stage 1 is keyed by user, so both copies of a retry reach the same task. It keeps each `click_id` for 24 hours. One billion IDs at 60 bytes take 60 GB, or about 1.9 GB per task. A click that is older than 24 hours is rejected by the live path, so an expired ID cannot be counted again there.

**A crash of the stream job:**

1. The job restarts from its last checkpoint, which holds log positions, seen IDs, buckets and totals from one moment.
2. It replays the clicks since then. It holds back Redis writes until it has caught up, so the boards do not go backward.
3. It writes every post that changed during the replay. These are absolute scores, so repeated writes are harmless.

**An old worker that is still running:** Each batch runs a small script that compares the job attempt number with `ep:` and rejects a lower one. An old worker cannot overwrite newer scores.

**A Redis failover:** Replication is asynchronous, so the replica may miss the last writes. Stage 2 rewrites all posts that changed in the last few minutes. If a whole shard is lost, it holds about 79 million entries. At 100,000 writes per second, the reload takes about 13 minutes. The API serves the last cached board with `stale: true` during that time.

### 7. History

A past period needs counts, because lists of leaders cannot be added together. A post that was 101st in every hour could be first for the day. Stage 2 therefore writes the count of each (category, post, hour) to a column store that is sorted by category and hour. A query reads one category and a range of hours, adds the counts and applies the same tie rule. Closed days can be computed once and cached.

The store needs a write that can be repeated safely. Each row is replaced by its key, and the nightly recount from the archive corrects late clicks in the same way.

## **Trade-offs:**

| Decision | Choice | What I give up |
|---|---|---|
| Who owns the counts | Stream state, with Redis as a view that can be rebuilt | A second system to operate |
| Type of write | Absolute `ZADD` | The simplicity of `ZINCRBY` |
| Tie field | Packed into the score | Time detail below one minute, and a limit of 2.1 billion clicks |
| Window | Running total with expiry | Extra writes when old buckets leave |
| Flush interval | 2 s and 10 s | Freshness, in return for fewer writes |
| Exact counts or a sketch | Exact | About 347 GB of disk state in stage 2 |

**When I would use a sketch:** A Count-Min Sketch with a candidate list saves state when keys are far more numerous. It can only overcount, so close posts may swap places. It also needs a separate candidate list for each of a million categories. Exact counts fit here, so I would not pay that error.

**When I would stay simple:** Below about 5,000 clicks per second, I would use one consumer group, one Redis primary with a replica and batched writes. I would add the stream job when windows and exact recovery become requirements.

## **Failure modes and monitoring:**

| Failure | What the reader sees | Response |
|---|---|---|
| Stream job is down | Old counts with an old `as_of` | Restart, replay, then publish |
| Log partition is slow | `as_of` stops moving | Alert on lag, mark idle partitions |
| Redis primary fails | A short pause, then slightly old scores | Promote the replica, rewrite recent changes |
| Redis is unreachable | Cached board with `stale: true` | Circuit breaker in the API |
| Post is deleted or hidden | It must vanish quickly | The API filters it at once, and stage 2 removes it |
| Bots push a post | A false leader | Cap clicks per user and post, then recount from the archive |
| Clock on a device is wrong | A click from the future | Use the collector's time if the gap is over 5 minutes |

The API asks Redis for more than K entries, so that filtering hidden posts still leaves K. If too few remain, it reads the next page.

**Metrics:**

- **Freshness:** I measure now minus `as_of` for each window, and I page when it exceeds the target for five minutes.
- **Correctness:** A job recounts a sample of categories from the archive and compares the top 20 with the saved board.
- **Load:** I watch writes per shard, the share of the busiest category, and clicks per Redis write.
- **State:** I watch checkpoint time and size, memory per shard, and the rate of repeated clicks.
- **Reads:** I watch p99 latency, the cache hit rate and the share of stale responses.

## **Follow-ups:**

1. **How do you break ties?** The order uses the count, the minute of the last counted click and the post ID. All three sit in the score and member name, so Redis returns the right order at the cut after place K.
2. **How do you handle a hot category?** I count by (category, post), batch the writes and give the board its own shard. I split the board by post ID as the last step, and I merge exact lists.
3. **How does a rolling window work?** Each post has a running total and time buckets. When a bucket leaves the window, its clicks are subtracted and the new score is written.
4. **What does batching cost and save?** With my assumptions it cuts writes for the hot category from 120,000 to 12,500 per second. It adds up to 2 or 10 seconds of delay.
5. **How stale can a board be?** The targets are 5 and 15 seconds at p99, and `as_of` shows the real value.
6. **How do you rank users?** Stage 1 also emits (category, author) counts to a second board. A popular author gathers clicks from many posts, and stage 1 combines them before they reach one owner.
7. **What changes with parent categories?** Stage 1 also emits each ancestor. A tree with four levels can raise the count changes about four times, and the top category becomes hot. I would compute it by merging only if each post had exactly one child category, because a post in two children would be split or repeated.
8. **Why not a relational database?** A table with an index on (category, clicks) works at small scale. Each click would update the row and move an index entry, and a hot post would create lock contention.
9. **Is the most clicked post the best post?** A high position brings more clicks, so leaders tend to stay. A short window reduces this effect. A click rate per view, with a minimum number of views, is a fairer signal if the product wants quality.

## **What a strong answer shows at each level:**

The reports do not tag a level, so these bars are my own reading.

- **Mid level:** The candidate gives the sorted set design with correct commands and costs. They shard by category, state the delay and give a fixed tie rule.
- **Senior:** The candidate sees that `ZINCRBY` is unsafe under retries and that time cannot be mixed into it. They explain bucket expiry, show why a rolling board cannot be trimmed and put numbers on batching for a hot category.
- **Staff:** The candidate treats Redis as a view that can be rebuilt and defines who owns each count. They write down the consistency promise, prove when merging lists is exact, plan recovery with times and say when the simple version is enough.

**Common mistakes:**

- The candidate adds a Unix time to the click count.
- The candidate splits one post's counter and then merges top K lists.
- The candidate keeps only K posts for a rolling window.
- The candidate says "real time" without a number.
