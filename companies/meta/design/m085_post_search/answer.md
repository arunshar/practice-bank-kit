# m085: Search over posts, with AND and OR queries (answer)

**One-line answer:** Build an inverted index sharded by document, evaluate the whole AND/OR tree inside each shard with sorted posting iterators, and merge the per-shard top K at a broker. A log feeds a searchable in-memory segment, which gives freshness in seconds.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the API and data model, 10 on the architecture, 15 on two deep dives, and 5 on failures and trade-offs. The best deep dives here are Boolean evaluation and fan-out latency.

**Clarify:**

Ask these questions, and state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| Is ranking in scope, or only matching? | Matching with newest first is the core. Relevance is a second mode. |
| Do users need every match or the top K? | Return pages of K with a cursor. |
| How do AND and OR combine? | AND binds tighter, and parentheses are allowed. |
| How fresh must results be? | New posts are searchable within 10 seconds at p95. |
| Who may see a post? | The viewer sees public posts and posts from friends. |
| Do edits and deletes matter? | Yes. A deleted post must never be shown. |

Then narrow the scope aloud: "I will design text search over posts with AND and OR. I will leave out media, spelling correction and autocomplete."

**Scale:**

The reports give 10 billion posts, 10,000 queries per second and 200 ms at p95. The other inputs are assumptions, so say so in the room.

*Writes*

- 20M posts per day / 86,400 s is about 230 posts per second. The 5x peak is about 1,200 per second.
- With 100 shards, one shard takes about 12 new posts per second at peak. Writes are easy, and reads drive the design.

*Index size*

| Part | Arithmetic | Size |
|---|---|---|
| Postings | 10B posts x 15 terms = 150B postings, x 2 bytes compressed | 300 GB |
| Dictionary and skip data | 20% of the postings | 60 GB |
| Per-post fields (author, time, audience, length, counters) | 10B x 32 bytes | 320 GB |
| Map from post id to local id | 10B x 12 bytes | 120 GB |
| **One full copy** | | **800 GB** |

The raw text is about 10B x 200 bytes = 2 TB. It stays in the post store.

*Posting list length*

- If the vocabulary has 100M terms, the average list has 150B / 100M = 1,500 postings.
- That average misleads, because word use is very skewed. A word found in 1% of posts has a list of 100M postings, and users search for common words often. Size the system for those lists.

*Shards and hosts*

- 10B posts / 100 shards = 100M posts and 8 GB per shard. The index fits in memory.
- A 1% word has 1M postings in one shard. A full scan takes about 1 ms at an assumed decode speed of 1 billion postings per second.
- Every query visits every shard, so 10,000 QPS x 100 = 1M shard calls per second.
- At an assumed mean of 2 ms of CPU per call, 2,000 cores are busy. A 50% utilization target needs 4,000 cores, which is about 64 hosts with 64 cores each.
- Three replicas take 2.4 TB of memory, or about 38 GB per host. CPU sets the host count, and memory does not.
- These hosts serve the full peak in one region. A second region that can absorb a failover doubles the count.

The 2 ms figure carries most of this estimate, so benchmark it first on real queries.

**API:**

```text
GET /v1/posts/search?q=coffee AND (duluth OR tea)&sort=recent&limit=20&cursor=...
  -> 200 { results: [{post_id, author_id, created_at, snippet}],
           next_cursor, complete: true }
  -> 400 { error: "unbalanced parenthesis", position: 14 }
  -> 429 when the caller is over its rate limit
```

- The client URL-encodes `q`. The viewer id comes from the session, and the client never sends it.
- `sort` is `recent` or `relevance`.
- For `recent`, the cursor holds the `(created_at, post_id)` of the last result. New posts appear above the cursor, so they do not shift later pages.
- `complete: false` tells the client that some shards did not answer.
- Writes have no public search endpoint. The indexer reads changes from the post store.

Internal events have the form `{post_id, version, op: upsert|delete, author_id, created_at, audience, text}`.

**Data model:**

Each shard holds one mutable memory segment and several immutable segments.

```text
Immutable segment
  header:       doc count, min and max created_at
  dictionary:   term -> (document frequency, offset of its posting list)
  postings:     blocks of 128 entries, delta-encoded local ids + term counts
  skip data:    per block: last local id, offset, max score contribution
  doc fields:   local id -> post_id, author_id, created_at, audience, length
  live bitmap:  one bit per local id, cleared on delete or edit
  id map:       post_id -> local id
```

- **Local ids run from newest to oldest:** At flush time the shard sorts posts by `created_at` descending, with ties broken by `post_id` descending. This is the same order that the cursor uses. A forward scan therefore meets the newest matches first and can stop early.
- **Postings use small local ids:** Gaps between 32-bit local ids compress well, and 64-bit post ids would cost more.
- **One analyzer serves both paths:** Indexing and querying must share the same versioned tokenizer, Unicode normalization and lowercasing. Two different analyzers cause silent misses.
- **Stop words stay in the index:** A query such as `the AND who` is legal, and early stopping keeps it cheap.

**Architecture:**

```text
WRITE PATH
 post store --change stream--> analyzer workers --> indexing log
                              (tokenize,           (partition =
                               normalize)           hash(post_id) % 100)
                                                         |
                                  each replica reads its own partition
                                                         v
READ PATH                                 +--------------------------+
 client                                   | shard i, replicas a b c  |
   |                                      |  memory segment          |
   v                                      |   | flush                |
 gateway --> query broker ---fan-out----> |   v                      |
             | parse to a tree            |  immutable segments      |
             | result cache               |   ^ merge in background  |
             | load friend list <-------- +--------------------------+
             | merge top K     shard top K       |
             | final privacy check               v
             | fetch post text              snapshots + log offset
             v                              in object storage
          response
```

*Read path*

1. The broker parses the query into a tree and puts it in a standard form. `b AND a` and `a AND b` become the same cache key.
2. It checks the result cache and loads the viewer's friend list from the graph service.
3. It sends the tree to one replica of all 100 shards, with a deadline.
4. Each shard evaluates the full tree and returns its newest matches.
5. The broker merges the lists with a heap and keeps slightly more than K.
6. It asks the privacy service about those candidates, fetches their text from the post store, and drops any post that is deleted or hidden.

*Write path*

1. The change stream emits each new, edited or deleted post. The write therefore cannot succeed in the store and be missed by search.
2. Analyzer workers produce terms and append them to the log partition for that post's shard.
3. Every replica of the shard reads that partition into its memory segment. The post is searchable at that moment, before any flush.

*Latency budget*

| Step | Budget |
|---|---|
| Gateway and authentication | 10 ms |
| Parse, cache lookup, friend list | 15 ms |
| Shard fan-out with hedging | 60 ms |
| Merge | 5 ms |
| Optional rerank | 30 ms |
| Privacy check and post fetch | 40 ms |
| Slack | 40 ms |
| **Total** | **200 ms** |

**Deep dives:**

*1. Evaluating AND and OR*

Every node of the query tree is an iterator over sorted local ids. It has two methods: `next()` and `advance(target)`, which jumps to the first id that is at least `target`.

```text
AND(children), with children ordered from rarest to most common:
  d = first.next()
  loop:
    for c in the other children:
      x = c.advance(d)
      if x > d: d = first.advance(x); restart the loop
    emit d;  d = first.next()          # stop when any child is exhausted

OR(children), with a min-heap keyed by current id:
  d = heap.min()
  emit d once; move every child that sits on d
```

- **Nesting works without extra code:** An AND node can hold OR nodes, because both types expose the same two methods.
- **AND cost:** Let m be the shorter list and n the longer one. Skipping costs about O(m log(1 + n/m)), and a plain merge costs O(m + n). Skip data lets `advance` pass whole blocks without decoding them.
- **OR cost:** For P total postings and t terms, the cost is O(P log t).
- **Early stop:** With newest-first order, a shard stops after K matches. For one 1% word and K = 50, it needs only about 50 postings from that word's list. Those postings span about 50 / 0.01 = 5,000 local ids out of the 100M posts in the shard.
- **Two words at 1% each:** If the words are independent, 0.01% of posts match. The shard covers about 500,000 local ids to find 50 matches, but it touches only about 5,000 postings in each list.
- **Worst case:** Two common words that almost never occur together force a scan of both full lists. The term limit and the shard deadline bound this case.
- **Memory segment:** It is in arrival order, and an edited or late post can carry an old `created_at`. Early stopping would be wrong there. The shard therefore checks every match in this segment, which holds at most 50,000 posts, and keeps the newest K.
- **Several segments:** The shard then visits immutable segments from newest to oldest. It stops when it has K matches and the next segment's newest post is older than the Kth match. The header times make this check correct even when segments overlap in time.

*2. Sharding by document or by term*

| | By document (chosen) | By term |
|---|---|---|
| Where a list lives | Every shard holds a part of each list | One shard holds the whole list |
| Shards per query | All 100 | One per distinct term |
| AND and OR | Run fully inside each shard | Need lists or partial results moved between hosts |
| Hot words | Load spreads evenly | One shard becomes hot |
| Indexing one post | One shard | About 15 shards |
| Main weakness | Fan-out and tail latency | Network transfer and skew |

One number settles the choice. The full list for a 1% word is 100M postings x 2 bytes = 200 MB. Moving it over a 10 Gbps link takes about 160 ms, which uses most of the latency budget. Document sharding sends only a few hundred bytes to a few kilobytes per shard. Term sharding does win for single rare words, because one host can answer.

*3. Fan-out and the slowest shard*

A query is as slow as its slowest shard.

- If each shard answers within T with probability 0.99, then all 100 do so with probability 0.99^100 = 37%. About 63% of queries miss T.
- To have 95% of queries within T, each shard needs 0.95^(1/100) = 99.95% of its calls within T. The query p95 is therefore the shard p99.95.

Three measures control this:

1. **Hedged requests:** The broker sends a second copy to another replica when the first passes its own p95 time. This adds about 5% load. If 1% of first calls miss T and 5% of hedges also miss it, then 0.05% of shard calls miss T when the two are independent. The query miss rate becomes 1 - 0.9995^100 = 4.9%, which just meets a p95 target.
2. **Deadlines with partial results:** At 60 ms the broker answers with the shards it has and sets `complete: false`. Missing 1 of 100 shards hides about 1% of posts.
3. **Smaller requests per shard:** The broker first asks each shard for 10 results. It asks a shard again only when that shard has more matches and its last returned post is newer than the global Kth post. This rule keeps the answer exact.

*4. Freshness, edits and deletes*

- **Budget for 10 seconds:** Allow 2 s for the change stream, 2 s for analysis, 2 s for the log and 1 s for the apply step. The remaining 3 s is slack.
- **Memory segment (the memtable):** Term lists are append-only arrays. Readers stop at a published position, so they see new posts without locks.
- **Flush:** The shard flushes at 50,000 posts or after one hour. Freshness does not depend on the flush, because the memory segment is already searchable.
- **Merge:** Background merges join small neighboring segments, drop dead posts and keep the newest-first order. Their CPU and disk use is limited, because merges are a common cause of slow shard calls.
- **Edit:** An edit clears the live bit of the old copy and adds a new copy that keeps the original `created_at`. The replica applies an event only if its version is higher, so repeated and late events are harmless. A delete leaves a tombstone with its version, so that a late upsert cannot bring the post back.
- **Delete:** The index removes the post within seconds. The final fetch from the post store hides it even when the index is behind.

*5. Privacy*

- The shard filters early. It keeps a post if the audience is public, or if the audience is friends and the author is in the viewer's friend set.
- An average friend set of 300 ids takes 2.4 KB. Sending it to 100 shards at 10,000 QPS totals 2.4 GB/s, or about 38 MB/s for each of 64 hosts. Very large sets go as a Bloom filter.
- The broker makes the final decision with the privacy service, because friend data and audiences change. The check fails closed, so an error hides the post.
- Filtering can leave a page short. The broker asks the shards for more candidates and continues from the last position.

*6. Caches*

- **Result cache:** It holds the first page for hot queries for at most 3 seconds. This TTL adds to index delay, so it must fit inside the 3 s of freshness slack. The cache holds only public matches, and friend matches are computed for each viewer. A hit therefore skips the public part only, and a viewer with friends still causes a fan-out to every shard.
- **Per-shard cache:** The index already sits in memory, so this cache stores decoded blocks for the most common words.
- **Capacity rule:** The host count above assumes no cache hits. The service can therefore survive a cold cache at full peak load.

**Trade-offs:**

- **Newest first or relevance:** Newest-first order allows early stopping and is easy to explain. Relevance gives better results for vague queries, but it needs more CPU per shard.
- **More shards or fewer:** More shards shorten each scan and worsen the tail. Fewer shards do the reverse. I start with 100 and measure at 50 and 200.
- **Replicas that index for themselves:** Each replica repeats the indexing work, which is cheap at 12 posts per second. Copying finished segments saves CPU at high write rates, but it adds delay.
- **Partial results or errors:** Search users accept a slightly incomplete page. A legal or audit search would need complete results, so it should wait or fail.
- **Time tiers:** A small tier for the last 30 days (about 600M posts) could answer most newest-first queries with 6 shards. Rare words would need a second step into the old tier, which adds latency. I would add tiers after measuring how often the recent tier is enough.
- **Building or buying:** An existing engine is the sensible first choice for a small product. The interviewer wants the internals here.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One replica dies | The other two carry 1.5x load, near 75% CPU | Route around it. Restore from a snapshot and replay the log from its saved offset. |
| All replicas of a shard are down | About 1% of posts are missing | Return `complete: false` and page the on-call engineer. |
| Indexing falls behind | New posts are missing from results | Alert on lag, add analyzer workers and slow down backfills. |
| A broken event blocks a partition | One shard goes stale | Retry, move the event to a dead-letter queue and continue. |
| Expensive queries flood the system | All queries slow down | Apply term limits, rate limits, deadlines and load shedding. |
| The privacy service is down | Friend-only posts cannot be checked | Fail closed. Serve only results that a safe rule allows, or return an error. |
| An analyzer change ships | Old and new terms do not match | Build a second index from the post store, compare the two, then switch. |

*Metrics to watch*

- Query latency at p50, p95 and p99, with shard latency at p99.95 beside it.
- The share of answers with `complete: false`, and the hedge rate.
- Freshness, measured by a probe that writes a test post and searches for it until it appears.
- Lag per log partition, segment count and merge backlog.
- Index correctness, from a daily job that samples posts and checks that each one can be found by its own words.
- Privacy drops at the final check. A sudden rise means the index holds stale audiences.
- The rate of queries with no result.

**Follow-ups:**

1. **How do you rank?** Start with TF-IDF or BM25 as the baseline. I pick BM25, which rewards rare words and repeated words and corrects for post length. Combine it with recency, because old posts are rarely wanted. Each shard uses per-block score limits (Block-Max WAND) to skip blocks that cannot enter the top K. The broker then reranks about 500 candidates with a small learned model. Its features include BM25, age, engagement, and closeness between viewer and author. Train it on clicks with a correction for position bias. Measure NDCG offline, then run an A/B test on successful searches. Word statistics come from the shard, and they are close to global values because posts are hashed evenly.
2. **How fresh is fresh?** I promise 10 seconds at p95, inside the common range of 5 to 30 seconds. Strict real time would need the write to wait for the index, and that would tie posting to search health. For authors, the client can add their own newest post to the results at once.
3. **How large are the lists and the index?** The mean list has 1,500 postings, a 1% word has 100M, and one full copy takes 800 GB. The Scale section shows the steps.
4. **What does fan-out do to latency?** The query p95 becomes the shard p99.95 at 100 shards. Hedging, deadlines and fewer shards reduce the effect.
5. **How do you add NOT?** Run it as a filter: `a AND NOT b` walks the list for a and skips ids that b contains. Reject a query that has only NOT, because it matches nearly everything.
6. **How do you add phrases?** Store word positions in a separate stream. Find posts that contain all the words first, and then check positions only for those posts. This adds roughly one more stream the size of the postings.
7. **How do you grow past 10 billion posts?** The corpus gains about 7.3 billion posts a year, so each shard grows by about 73M. Build a 200-shard index from snapshots and the log, send it copied traffic, compare results, and then switch. Time tiers slow down this growth in the hot path.

**What a strong answer shows at each level:**

The reports do not state a level. This rubric is coaching advice written for this bank.

- **E4:** The candidate draws the inverted index, explains the merge of two sorted lists for AND and OR, and has a working path from a new post to a search result. They need some help with scale.
- **E5:** The candidate sets the scope alone, shows the size arithmetic, and argues for document sharding with a number. They explain skip data, the memory segment, deletes and tail latency without prompts.
- **E6:** The candidate finds the real risk, which is the slowest shard and the cost of common words. They connect result order, local id order and early stopping. They also cover privacy as a correctness rule, safe reindexing, overload and what to measure before spending more.

**Common mistakes:**

- The candidate names Elasticsearch and never explains the index.
- The candidate intersects lists at the broker, although each shard can do it locally.
- The candidate quotes the average list length and ignores common words.
- The candidate caches results without considering who may see them.
- The candidate spends 20 minutes on ranking after the interviewer said it was out of scope.
