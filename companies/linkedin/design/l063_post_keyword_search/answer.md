# l063: Post search with required and excluded keywords, design answer

**The answer in short:** Build an inverted index that maps each term to a sorted list of (post, count). Intersect the lists of the required terms, skip any post found in an excluded list, and keep the best K in a heap. Shard by post ID so that each shard can do all of this on its own. Feed the index from a change log, and check the post store before showing a result.

**Clarify:**

Ask these questions first, and state the default if the interviewer has no preference.

| Question | Default | Why it matters |
|---|---|---|
| Must a post contain all required keywords? | Yes, AND | OR needs a union, which touches many more posts. |
| Does "frequency" mean the raw count? | Yes, the sum of counts | BM25 would give a different order. |
| Is a keyword a whole word? | Yes | Substring search needs an n-gram index. |
| Which posts can the user see? | Public posts only | Private posts add a filter for each viewer. |
| How fresh must results be? | Changes within 5 s, deletions at once | This decides the update path. |
| Do we need an exact total count? | No | An exact count prevents early stopping. |

The design favors availability and a small delay for ordinary changes. It is strict for deletions and visibility changes, because showing a deleted post is worse than missing a new one.

**Scale:**

The corpus, traffic and latency figures come from the question. The post size, compression and CPU speeds are my estimates, and a load test must confirm them.

*Storage*

- Postings: 100M posts x 80 distinct terms = 8 billion postings.
- At about 2 bytes per compressed posting (ID gap plus count), that is 16 GB.
- Metadata: 100M x 32 bytes = 3.2 GB.
- Post text: 100M x 1 KB = 100 GB, which stays in the post store.

The whole index fits in the memory of one large server. We therefore shard for CPU, latency and failure isolation. Storage alone does not require it.

*Query work*

- Assume that an average query reads 2M postings and that one core decodes and scores about 200M postings per second. The cost is 10 ms of CPU.
- 10,000 queries/s x 10 ms = 100 cores of posting work.
- Assume 0.3 ms of fixed cost for each shard call. With 16 shards, 10,000 x 16 x 0.3 ms = 48 cores.
- The total is 148 busy cores. At 40% target use, we need about 370 cores.
- 16 shards x 3 replicas x 8 cores = 384 cores, which is 12 hosts with 32 cores each.
- If one of the three replicas of a shard fails, the load rises from about 39% to about 58%. The shard still has headroom.

*A bad query*

- A term in half of all posts has 50M postings, or about 3.1M per shard. A full scan takes about 16 ms on each shard.
- Five terms with 30M postings each give 150M postings, or 9.4M per shard. That takes about 47 ms, so it still fits the budget.

*Writes*

- 1,000 changes/s x 1 KB = 1 MB/s into the log.
- 1,000 changes/s / 16 shards = about 63 posts per shard per second.
- 1,000 x 80 = 80,000 new postings per second across the cluster.

Writes are light. The hard parts are correct edits and deletes, and tail latency across 16 shards.

**API:**

```text
POST /posts/search
{
  "required_terms": ["apple"],
  "excluded_terms": ["banana"],
  "page_size": 20,
  "cursor": null
}

200 OK
{
  "results": [
    {"post_id": 1, "score": 2, "post": {...}},
    {"post_id": 3, "score": 1, "post": {...}}
  ],
  "next_cursor": null,
  "partial": false
}
```

- The service normalizes the terms, removes repeats, and then checks for conflicts. A term on both lists returns an empty page without any shard call.
- It returns 400 for an empty required list, for too many terms (more than 20) or for a keyword that becomes several tokens.
- It returns 410 for an expired cursor, so the client restarts from page one.
- POST is used because the lists can be long. The call is still a safe read, so clients may retry it.

Posts are created, edited and deleted through the existing post service. Search never accepts writes from clients.

**Data model:**

*Post store (the source of truth), partitioned by post ID*

```text
post_id | author_id | text | version | visibility | deleted | updated_at
```

Every edit, deletion or visibility change adds 1 to `version`.

*Change event*

```text
{post_id, version, op: upsert | delete, visibility, text}
```

*Index segment (immutable), many per shard*

```text
term dictionary:  term -> {document count, pointer to postings}
postings:         blocks of 128 (post_id gap, term_frequency)
block header:     {last_post_id, max_term_frequency}
live bitmap:      one bit per post, 0 = replaced or deleted
metadata:         post_id -> {version, visibility}
```

Posts inside a segment are sorted by post ID. The block header lets a reader skip 128 postings without decoding them. A very common term can use a bitmap for membership and keep its counts beside it.

*Shard manifest*

```text
{shard, generation, segment list, live bitmaps, log offset}
```

A generation is one fixed, readable state of the shard. Pagination depends on it.

**Architecture:**

```text
 WRITE PATH
 client -> post service -> post store --(change capture)--> change log
                              ^                          (keyed by post_id)
                              |                                 |
                              |                          shard indexer
                              |                       (one leader per shard)
                              |                                 |
                              |                      segments + manifest
                              |                         (object storage)
                              |                                 |
 READ PATH                    |                     +-----------+-----------+
 client -> gateway -> query coordinator ==fan out==>| shard 0 ... shard 15  |
                        |     |                     | 3 replicas each       |
                        |     +--- fetch and check  +-----------------------+
                        |          the final posts
                        +--- short-lived result cache
```

*Query path*

1. The coordinator normalizes the query with the same versioned tokenizer that the indexer uses.
2. It sends the query to one replica of each of the 16 shards.
3. Each shard returns its best K + 5 posts with scores and versions. The five extra posts cover late removals.
4. The coordinator merges the 16 lists by (score descending, post ID ascending).
5. It loads the top posts from the post store and drops any that are now deleted, hidden or no longer matching.
6. It returns the page and a cursor. If too many posts were dropped, it asks the shards for the next batch.

*Latency budget at P95*

| Step | Budget |
|---|---|
| Gateway and parsing | 10 ms |
| Shard fan-out, slowest shard | 100 ms |
| Merge | 5 ms |
| Load and check posts | 35 ms |
| Spare | 50 ms |
| Total | 200 ms |

**Deep dives:**

*1. Find the posts that contain a keyword*

A scan would read 100 GB for each query. The inverted index stores the answer in advance, so a lookup reads only the postings of the query terms.

For several required terms, start with the shortest list. For each candidate, move the other lists forward to that post ID. The block headers let each list jump over blocks that cannot hold the candidate. The number of candidates is at most the length of the shortest list.

The tokenizer must be identical at index time and query time. It fixes the rules for case and punctuation, and it uses a word segmenter for languages that do not put spaces between words. I avoid stemming because it can hide posts by mistake when a term is excluded. A stemmer that joins "organ" and "organic" would drop organic food posts from a query that excludes "organ".

*2. Apply the excluded keywords*

The logical result is `postings(apple) minus postings(banana)`. The shard never builds the list of all posts without "banana", because that list covers almost the whole corpus.

The shard walks the candidates in post ID order and moves an iterator on each excluded list along with them. A hit rejects the candidate. The cost depends on the number of candidates, so excluding a very common word stays cheap when the required term is rare.

The order of the checks also matters. The shard computes the score first and looks at the excluded lists only if the post would enter the heap. This is safe because exclusion can only remove a post.

*3. Rank by frequency*

`score(post) = sum of tf(term, post)` over the required terms. The count is stored in the posting, so the shard never reads the text.

Each shard keeps a heap of its best K posts. A post outside the top K of its own shard has K better posts in front of it, so it cannot be in the global top K. This holds only because every filter runs before the heap. Filtering after the heap could leave the page short.

The block headers also allow safe early skipping. Add the maximum counts of the current blocks. If that sum cannot beat the worst post in the heap, skip the whole range. Most posts use a word once or twice, so this should remove much of the work for common terms.

```python
END = 1 << 62

def search_segment(required, excluded, live, heap, k, after=None):
    """Heap keys are (score, -post_id), so a larger key is a better post.

    Past the end of a list, seek returns END and block_at returns a block
    with max_tf 0 and last_id END.
    """
    lists = sorted(required, key=lambda p: p.doc_count)
    lead = lists[0]
    pid = lead.seek(0)                      # first post ID >= argument, or END
    while pid != END:
        blocks = [p.block_at(pid) for p in lists]        # reads headers only
        bound = sum(b.max_tf for b in blocks)
        if len(heap) == k and (bound, -pid) <= heap[0]:
            pid = lead.seek(min(b.last_id for b in blocks) + 1)
            continue
        ahead = next((q for p in lists[1:] if (q := p.seek(pid)) != pid), pid)
        if ahead != pid:                    # some list has no entry for pid
            pid = lead.seek(ahead)
            continue
        key = (sum(p.tf() for p in lists), -pid)
        wanted = len(heap) < k or key > heap[0]
        on_page = after is None or key < after
        if (wanted and on_page and live(pid)
                and not any(x.seek(pid) == pid for x in excluded)):
            heappush(heap, key)
            if len(heap) > k:
                heappop(heap)
        pid = lead.seek(pid + 1)
```

The bound includes the post ID, so ties stay exact. Every later post in the range has a higher ID, so it cannot win a tie that the current ID would lose. The same heap is reused across the segments of a shard.

*4. Edits and deletions*

- **No dual write:** The log is filled by change capture from the post store. The post service never writes to the store and the index separately, so the two cannot drift apart after a crash.
- **Order:** The log is keyed by post ID, so changes to one post arrive in order.
- **Idempotence:** The indexer keeps the latest version of each post and ignores any event with the same or a lower version. A deletion keeps its version for longer than the log retention, so a replayed event cannot bring the post back.
- **Edit:** Segments never change. The indexer writes the new version into a new segment and clears the live bit of the old version. Both changes appear in the same generation, so a query sees exactly one version.
- **Refresh and merge:** The indexer publishes a generation every second. Background merges join small segments and remove dead posts, with a limit on disk and CPU use.

The delay budget is about 0.5 s for the log, 1 s for the refresh, 1.5 s to copy segments and 2 s for the result cache. The total is 5 s.

*5. Never show a deleted or changed post by mistake*

The index is always a little behind, so the coordinator checks the post store before it answers.

- A deleted or hidden post is dropped.
- If the stored version is newer than the indexed version, the coordinator runs the match again on the current text. An edit may have added "banana" two seconds ago. The post is dropped if it no longer matches.
- If it still matches, it keeps its indexed score and position. The order then stays the same across pages.

With 25 posts per query, this is 10,000 x 25 = 250,000 post reads per second at peak. A cache in front of the store carries most of them. A deletion is confirmed to the user only after the store commits and the cache entry is invalidated.

The result cache holds only post IDs, scores and versions, so every cache hit still goes through this check. A short denylist of recent deletions and privacy changes can also be pushed to the shards. It saves wasted candidates, but the store check gives the guarantee.

*6. Pagination*

An offset makes every shard produce all the earlier pages again. It also repeats or skips posts when the index changes. The cursor therefore holds the last score, the last post ID, a hash of the query, and the generation number of each shard. The service signs it so that clients cannot alter it.

The next page asks each shard for posts with a key below the cursor in the same generation. This needs one detail that is easy to miss. If every replica built its own segments, a generation number would mean something different on each replica. One leader per shard builds the segments and all replicas copy them, so any replica can serve the cursor. Old generations stay for five minutes and share most of their segments.

*7. Tail latency*

The query waits for the slowest of 16 shards. To meet P95 for the whole fan-out, each shard call must meet its target 0.95^(1/16) = 99.7% of the time, if the shards are independent. The coordinator sends a second request to another replica when the first is slower than the usual P95. It caps these extra requests at about 5% of traffic so that they cannot cause an overload.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Sharding key | Post ID | Term | One edit touches one shard, and all matching is local. The cost is 160,000 shard calls per second. |
| Posting order | Post ID with block maxima | Highest count first | Count order is ideal for one term, but intersection needs ID order. |
| Replication | Copy segments from a leader | Index on every replica | It saves CPU and makes cursors portable. It adds about a second of delay. |
| Freshness | 1 s refresh | Index inside the write request | Posting stays fast and does not depend on search. |
| Ranking | Raw count | BM25 | The question asks for frequency. Raw counts favor long posts and keyword stuffing, so I would raise this. |
| Build or buy | Lucene-based engine | Custom engine | An engine already has segments, skipping and merging. I explain the internals because the interviewer asks about them. |

Sharding by term deserves one number. A term with 1M postings at 2 bytes is 2 MB. Moving one such list per query at 10,000 queries/s is 20 GB/s of network traffic. A single edit would also touch up to 80 term shards.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| One replica fails | The coordinator uses another replica. The other two have capacity for the load. |
| All replicas of a shard fail | The response sets `partial: true`, or the call fails if the client asked for complete results. A partial page is never shown as the true top K. |
| The indexer leader fails | A new leader takes a lease and continues from the log offset in the last manifest. A conditional write on the manifest stops the old leader from publishing. |
| The log is delayed | Search keeps working on older data, and the store check still blocks deleted posts. |
| The index is damaged | Rebuild from a store snapshot, then replay the log from the snapshot time. At 5,000 posts per second per core, 100M posts need 20,000 core-seconds, or about 5 minutes on 64 cores. |
| The post store is slow | The service returns an error. It does not show posts that it could not check. |
| One query is very expensive | Each shard enforces a deadline and a limit on postings read, and the gateway limits each user. |
| A poison event stops a partition | After a few retries, the event moves to a side queue and raises an alert. |

Monitor these signals:

- P50, P95 and P99 latency, for the whole query and for each shard
- Age of the newest indexed event on each shard, with an alert above 10 s
- Rate of posts dropped by the store check, because a rise means that the index is stale
- Postings read per query, blocks skipped, segment count and merge backlog
- Partial responses, second requests and expired cursors
- Load and size differences between shards

Two correctness checks run all the time. A probe writes a test post, searches for it, edits it, deletes it and times each step. A daily job compares post versions between the store and the index and repairs the differences.

**Follow-ups:**

The report lists no follow-ups beyond the three deep dives. These answers cover the practice questions in `question.md`.

1. **Exact phrase:** Store token positions. Intersect the terms as before, then check that the positions are next to each other. At about 1.5 bytes per token, positions add 100M x 120 x 1.5 = 18 GB, so the index about doubles. Excluded phrases use the same check.
2. **Better ranking:** Confirm the change with the product owner. BM25 adds length and term rarity. Freshness and engagement fit a second stage that reorders a few hundred candidates. Block bounds must match the new score, or skipping becomes wrong.
3. **Posts for connections only:** Index the visibility and the author ID. The shard keeps a post if it is public or if its author is in the viewer's connection set. The filter runs before the heap. The store check confirms permission again, and the cache key includes the viewer.
4. **10 billion posts:** The postings grow to about 1.6 TB. Split shards by hash range, and move old posts to a cheaper tier. Pure frequency ranking still needs every tier, so ask whether a default time window is acceptable.
5. **Find my own new post:** Read the author's latest posts straight from the store, match them in memory, and merge them into the author's own results.
6. **Only excluded keywords:** The result is nearly the whole corpus, and every score is zero. The service rejects the query. If the product needs it, require another filter such as an author or a date.
7. **New tokenizer:** Build a second index with the new tokenizer version from the store and the log. Compare results on copied traffic, move traffic over in steps, and keep the old index for rollback. The query tokenizer switches together with the index.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate builds the inverted index, stores the counts, and explains AND and NOT on sorted lists. The candidate also shards the index and uses a heap for the top K.
- **Senior:** The candidate gives numbers, chooses sharding by post ID with a reason, and explains why local top K is correct. Edits, deletions, versions, cursors and delay are covered without prompting. This is the level in the report, and the three deep-dive questions are the minimum.
- **Staff:** The candidate connects the whole system, from the post store and log to search and privacy. The candidate finds the portable cursor problem, checks stale matches at read time, and plans rebuilds, tokenizer changes and cost. The candidate also questions whether raw frequency is the right product ranking. Candidate reports say that a design that stays inside one service caps the candidate at Senior.
