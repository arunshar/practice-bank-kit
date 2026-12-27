# r019 answer: News aggregator in the style of Google News (60 minutes)

**Time plan:** Spend 6 minutes on clarifying, 6 on scale, 8 on the API and schemas, 10 on the diagram, 22 on deep dives, and 8 on failures and questions. Give the deep-dive time to ingestion, caching and personalization, because the reports name those as the graded areas.

**Main decisions in four sentences:** Workers lease crawl jobs from PostgreSQL and write articles idempotently. An online step assigns each article to a story cluster. Stories go into shared lists per topic and publisher, and no write touches millions of user feeds. Reads merge those lists into a ranked snapshot per user, and the cache keeps that snapshot.

## Clarify

**Clarify:** Ask these questions first, and state the default you will use if the interviewer has no preference.

| Question | Default |
|---|---|
| Is collection in scope, or do the articles already exist? | Collection is in scope. |
| Do we show full text? | No. We show a title, summary and link. |
| What can a user follow? | A user can follow topics and publishers. |
| Is one event one entry, or is one article one entry? | One event is one story entry. |
| How fresh must feeds be? | A fetched article is visible within 1 minute at P95. |
| How many users are active each day? | 20% of 10,000,000, which is 2,000,000. |
| Does removal have a deadline? | A takedown reaches every reader within 1 minute. |

**Functional requirements:** Collect articles, cluster them, manage follows, serve top stories, serve a personalized feed, redirect clicks, and take articles down.

**Non-functional requirements:** Feed reads take about 100 ms at P99. Feed serving is available 99.95% of the time. Ingestion may lag briefly, but it must not lose articles. Feeds may be eventually consistent.

## Scale

**Scale:** The first two rows use the given numbers. The other rows depend on the assumptions in `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Article writes | 5,000,000 / 86,400 | 58 per second on average |
| Articles per publisher | 5,000,000 / 50,000 | 100 per day on average |
| Burst writes | 58 x 10 | about 580 per second |
| Polls | 50,000 / 300 s (5-minute average interval) | 167 per second |
| Feed reads | 2,000,000 x 10 / 86,400 | 231 per second on average |
| Daily peak reads | 231 x 5 | about 1,200 per second |
| Provisioned reads | room for a breaking story, about 4x the daily peak | 5,000 per second |
| Shared list writes | 58 x (3 topics + 1 publisher) | 232 per second, 2,320 in a burst |

**The cost of pushing to every follower:**

- Publisher follows total 10,000,000 x 10 = 100,000,000. That is 2,000 followers per publisher on average.
- Pushing each article to them costs 5,000,000 x 2,000 = 10 billion writes per day, or about 116,000 per second.
- Topic follows total 10,000,000 x 20 = 200,000,000. That is 20,000 followers per topic on average.
- Pushing each topic tag costs 15,000,000 x 20,000 = 300 billion writes per day, or about 3.5 million per second.
- The shared lists need 232 writes per second. This gap decides the push or pull question.

**Cache memory:**

| Cached item | Arithmetic | Size |
|---|---|---|
| Topic lists | 10,000 x 1,000 entries x 100 B | 1 GB |
| Publisher lists | 50,000 x 200 entries x 100 B | 1 GB |
| Story cards for 3 days | 6,000,000 x 1 KB | 6 GB |
| User feed snapshots | 2,000,000 x 500 IDs x 16 B | 16 GB |
| Follows and profile | 2,000,000 x 2 KB | 4 GB |
| Seen-story filters | 2,000,000 x 1 KB | 2 GB |
| **Total** | one copy | **30 GB** |

One replica doubles that to 60 GB. I provision about 96 GB, because refreshes keep an old snapshot alive for a while. Six primary shards hold about 5 GB of data each. At 5,000 reads per second and about 25 key reads per request, the cache serves 125,000 key reads per second, or about 21,000 per shard.

**Queue partitions:** Assume that one consumer enriches 10 articles per second. A burst of 580 per second needs 58 consumers, so I use 64 partitions.

**Durable storage:**

- Article metadata takes 5,000,000 x 2 KB = 10 GB per day. Keeping 90 days in the main database takes 900 GB before indexes.
- Raw payloads take 5,000,000 x 100 KB = 500 GB per day. Keeping 7 days in object storage takes 3.5 TB.
- Extracted text takes 5,000,000 x 5 KB = 25 GB per day, or 750 GB for 30 days.
- Story vectors take 6,000,000 x 512 B = about 3 GB for a 3-day window, so they fit in memory.

**Conclusion:** The write rate is modest. The hard parts are fan-out, tail latency for users with many follows, and the quality of clustering and ranking.

## API

**API:** The feed endpoints return story cards, and the redirect endpoint is the only way out to a publisher.

```text
GET  /v1/top-stories?region=US&cursor=...&limit=20
GET  /v1/feed?cursor=...&limit=20                      (signed-in user)
     -> { stories: [StoryCard], next_cursor, newer_available }

GET  /v1/stories/{cluster_id}                          (every publisher's version)
GET  /v1/search?q=...&topic=...&publisher=...&from=...&cursor=...

PUT    /v1/me/follows/{topic|publisher}/{id}           (idempotent)
DELETE /v1/me/follows/{topic|publisher}/{id}

GET  /v1/r/{article_id}?imp={impression_id}            -> 302 to the publisher
POST /v1/events                                        (impressions, hides, each with event_id)

POST /internal/articles                                (partner push, Idempotency-Key)
POST /internal/takedowns   { article_id | cluster_id, reason, actor }

StoryCard = { cluster_id, headline, summary, image_url, source_count, updated_at,
              lead: { article_id, publisher }, why: ["Weather", "P3"] }
```

The redirect takes an article ID and never takes a URL. A URL parameter would let an attacker use our domain to send people anywhere. The server reads the user ID from the session, so a client cannot ask for another user's feed.

## Data model

**Data model:** I choose one store per kind of data and can defend each choice.

| Data | Store | Reason |
|---|---|---|
| Users, follows, publishers, crawl jobs, article metadata, clusters | PostgreSQL | It gives transactions, unique keys and joins, and the write rate is low. |
| Raw payloads and extracted text | Object storage, keyed by article and version | Items are large, never change, and are read by key. A document store also fits. |
| Lists, snapshots, cards | Redis | It offers sorted sets and sub-millisecond reads, and all of it can be rebuilt. |
| Free text | OpenSearch | It provides an inverted index with relevance scoring. |
| Events between stages, clicks | Durable partitioned log | It allows replay and independent consumers. |
| Click counts and training data | Columnar warehouse | It handles large scans and aggregates. |

```sql
publisher(publisher_id PK, name, home_domain, quality_score, is_hot, status)

source(source_id PK, publisher_id FK, kind, endpoint, poll_interval_s,
       next_run_at, lease_until, lease_token, cursor, etag,
       fail_count, state)
  INDEX (next_run_at) WHERE state = 'active'

article_url(url_hash PK, article_id, published_day)  -- hash partitioned, global uniqueness

article(article_id, published_day, publisher_id, canonical_url, title, summary,
        content_hash, simhash, language, published_at, fetched_at,
        version, cluster_id, status, payload_ref)
  PRIMARY KEY (published_day, article_id)            -- range partitioned by day
  INDEX (publisher_id, published_at DESC)
  INDEX (cluster_id)
  INDEX (content_hash)

article_topic(topic_id, published_day, article_id, confidence)
  PRIMARY KEY (topic_id, published_day, article_id)

story_cluster(cluster_id PK, headline, lead_article_id, first_seen_at,
              last_major_update_at, publisher_count, importance,
              version, status, merged_into)
  INDEX (last_major_update_at)

topic(topic_id PK, name, parent_id)

subscription(user_id, target_type, target_id, created_at)
  PRIMARY KEY (user_id, target_type, target_id)      -- hash partitioned by user_id
  INDEX (target_type, target_id)                     -- follower counts

outbox(event_id PK, kind, entity_id, version, created_at, sent_at)

click_event(event_id, user_id, article_id, cluster_id, publisher_id, ts)   -- log and warehouse
click_count(publisher_id, minute, salt, clicks)  PRIMARY KEY (publisher_id, minute, salt)
```

**Why `article_url` is separate:** PostgreSQL requires a unique key on a partitioned table to include the partition column. A unique URL inside `article` would therefore hold only within one day. The small `article_url` table makes the URL unique across all days, and it also gives the article ID and its day. The article ID starts with the same day, so the redirect endpoint can find the right partition from the ID alone. The day is fixed at the first insert, so a later edit never moves the row.

**Redis keys:**

```text
topic:{topic_id}         sorted set of cluster_id, at most 1,000 entries and 72 hours
publisher:{publisher_id} sorted set of cluster_id, at most 200 entries
top:{region}             sorted set of cluster_id
card:{cluster_id}        rendered StoryCard
feed:{user_id}:{snap}    immutable ranked list of up to 500 cluster_ids
latest:{user_id}         current snapshot ID, build time and follow version
```

## Architecture

**Architecture:** The write path ends at shared lists, and the read path starts from them.

```text
 WRITE PATH
 source table --lease--> Fetch workers --raw--> Object storage
 (PostgreSQL)            (per-domain limits)
 Partner push ---------------->|
                               v
                        Normalize + upsert ----> PostgreSQL (article + outbox)
                                                      |
                                                 outbox relay
                                                      v
                                               Durable log (64 partitions)
                                                      |
                                    Enrich: text, entities, topics, vector
                                                      v
                              Cluster: candidates -> score -> join or create
                                                      |
                               +----------------------+------------------+
                               v                      v                  v
                         Redis lists, cards      OpenSearch         Merge/split job

 READ PATH
 Client -> CDN (top stories only) -> Feed API --> latest snapshot in Redis --+
                                        |  miss                              |
                                        +-> follows -> topic/publisher lists |
                                        |   -> merge by cluster -> rank -----+
                                        +-> hot slot merge -> blocklist filter
                                        +-> hydrate cards -> response

 FEEDBACK
 Redirect + events -> Durable log -> per-publisher counts, user affinity, training data
```

**One article, end to end:** A worker leases a source and fetches it. The worker saves the raw payload and upserts the article with an outbox row. The relay publishes an event, and the enricher adds topics, entities and a vector. The clusterer joins the article to a story and updates that story. An indexer then writes the story to the topic lists, the publisher list, the card cache and the search index.

**One feed read, end to end:** The API reads the user's latest snapshot. On the first page it merges the hot slot, which is a short shared list of the biggest breaking stories. A large story can then appear before the snapshot is rebuilt. The API then drops blocked stories, takes 20 IDs, loads 20 cards in one batch, and returns them with a cursor.

## Deep dives

**Deep dives:** The first three match the graded areas. Clustering and ranking follow, because most follow-ups lead there.

### 1. Ingestion pipeline

**Scheduling:** The `source` table is the schedule. A worker claims due rows in one short transaction and makes the network call after the transaction ends.

```sql
UPDATE source SET lease_until = now() + interval '2 minutes',
                  lease_token = lease_token + 1
WHERE source_id IN (
  SELECT source_id FROM source
  WHERE state = 'active' AND next_run_at <= now()
    AND (lease_until IS NULL OR lease_until < now())
  ORDER BY next_run_at LIMIT 50
  FOR UPDATE SKIP LOCKED)
RETURNING source_id, endpoint, cursor, etag, lease_token;
```

`SKIP LOCKED` lets many workers claim different rows without waiting. If a worker dies, its lease expires and another worker takes the source. The final update checks `lease_token`, so a slow worker cannot overwrite the cursor of its successor. At 167 claims per second, one database handles this easily.

**Poll interval:** The interval follows each source's publishing rate. It ranges from 30 seconds for a large outlet to 1 hour for a quiet blog. An empty poll lengthens the interval, and a poll with many new items shortens it. Jitter keeps sources from firing together. Push sources need only a slow backup poll that finds missed messages.

**When a poll stops:** The worker pages from newest to oldest. It stops at the first of these events:

- A whole page is already known and is older than the saved cursor minus a 10-minute overlap.
- The API reports no more pages.
- The run reaches its page or time budget. It then saves a resume point and schedules the rest.

One known article is a poor stopping rule, because APIs may return items out of order. The overlap picks up articles that a publisher released late with an earlier timestamp.

**Failures:**

| Result | Action |
|---|---|
| 304 Not Modified | Save the poll time. No other work is needed. |
| 429 rate limited | Wait for `Retry-After`, and lower that domain's token rate. |
| Timeout or 5xx | Retry with exponential backoff and jitter, up to 1 hour. |
| Repeated failure | Open a circuit breaker and send one probe per interval. |
| 401 or 403 | Pause the source and alert, because retries will not fix access. |
| Unparseable payload | Send it to a dead-letter queue with its raw payload reference. |

The cursor moves only after the articles commit. A crash between those steps repeats some work and loses nothing.

**Idempotency:** The worker normalizes the URL by removing tracking parameters and following the canonical link. It inserts the URL hash with `ON CONFLICT DO NOTHING` and then reads the article ID. A known URL with a new content hash is an edit, so the article version increases. The article and its outbox row commit together, so an article can never be saved without its event. Consumers keep the highest version applied, and they ignore older versions.

**Backpressure:** During a burst the log holds the backlog. Clustering and list updates run first, while search indexing and image work may wait.

### 2. Caching strategy

**Layers:**

| Layer | Contents | Lifetime | Update rule |
|---|---|---|---|
| CDN | Top stories per region | 30 seconds | Expiry, plus purge on takedown |
| API process memory | Hot cards, hot slot, blocklist | 5 to 10 seconds for cards | Pub/sub for the blocklist |
| Redis shared lists | Cluster IDs per topic and publisher | 72 hours, capped length | The indexer writes them |
| Redis cards | Rendered story cards | 3 days | Overwritten on a new cluster version |
| Redis snapshots | Ranked IDs per active user | 30 minutes after last use | Rebuilt in the background |

**Why lists hold IDs:** A story can appear in thousands of lists and snapshots. When the headline changes, the system rewrites one card. Lists and snapshots stay as they are.

**Why the cache is separate from the database:** A read needs data from as many as 300 topic lists within 100 ms. PostgreSQL could answer with indexed queries, but each one would compete with ingestion and touch many pages. Redis returns the same IDs from memory. The cost is one more system and some staleness, and every cached value can be rebuilt from PostgreSQL.

**Refresh rule:** A snapshot younger than 5 minutes is served as it is. One that is 5 to 10 minutes old is served at once, and a background refresh starts. An older one is rebuilt before the reply, which is the miss path. A new visit therefore never starts from a feed that is more than 10 minutes old. Refreshing every daily user every 5 minutes would need 2,000,000 / 300 = 6,667 builds per second all day. Refreshing on read needs at most one build per read, which is about 1,200 per second at the daily peak.

**Stampedes:** Only one request rebuilds a key, and the others receive the old value. Expiry times carry jitter.

**Latency budget for P99:**

| Step | Snapshot hit | Snapshot miss |
|---|---|---|
| Gateway and session | 10 ms | 10 ms |
| Snapshot or follows | 5 ms | 5 ms |
| Shared lists, one pipelined call per shard | none | 15 ms |
| Merge and rank | 5 ms | 25 ms |
| Blocklist and card hydration | 10 ms | 10 ms |
| **Sum** | **30 ms** | **65 ms** |

A user with 300 topics needs 6 parallel calls, because the topics are grouped by shard. Without grouping, the read would make 300 calls and wait for the slowest one. These figures are design budgets, so a load test must confirm them.

### 3. Personalization at scale

**Push or pull:** I compare three options.

| Option | Write cost | Read cost | Result |
|---|---|---|---|
| Push every story to each follower | Millions of writes per second for topics | Lowest | Rejected, since most copies would never be read. |
| Pull from shared lists on every read | 232 writes per second | Up to 300 lists per read | Correct, but wasteful for repeat reads. |
| Pull, then cache a snapshot per active user | 232 writes per second plus rebuilds | One list for most reads | Chosen. |

**Building a snapshot:**

1. Read the user's follows and affinity weights.
2. Read the top 50 stories from each followed topic and publisher list. For 300 topics this gives up to 15,000 entries.
3. Merge them in a hash map keyed by `cluster_id`. Keep the best list score and record every matching follow.
4. Score the merged stories with the cheap formula, and keep the best 500.
5. Run the heavier ranker on those 500, apply the diversity rules, and store the ordered IDs.

**After a follow change:** The write increases the user's follow version. The next read sees that the snapshot has an older version and rebuilds it at once. The rebuild reads follows from the primary database, so the user sees the change.

**Inactive users:** They have no snapshot and cost nothing. Their first visit uses the miss path, which also fits the budget.

### 4. Story clustering

**Path:** Each article goes through six steps.

1. **Duplicate check:** A matching content hash or a close SimHash marks a wire copy. It joins the original's cluster directly.
2. **Extraction:** The enricher produces a vector from the title and opening text, plus named entities and event time.
3. **Candidate lookup:** An approximate nearest neighbor index returns the closest 50 clusters active in the last 72 hours. An entity index adds clusters that share rare names.
4. **Scoring:** The score combines vector similarity, entity overlap and time closeness.
5. **Decision:** The article joins the best cluster above a threshold, or it starts a new cluster.
6. **Update:** The cluster's vector, publisher count, lead article, card and lists are refreshed.

**Worked score:** Take weights of 0.60, 0.25 and 0.15, and a threshold of 0.70. An article has similarity 0.82, entity overlap 0.50 and time closeness 0.90. Its score is 0.492 + 0.125 + 0.135 = 0.752, so it joins. The weights and the threshold here are examples, and real values come from labeled pairs.

**Repair:** Two workers may see the first two articles of an event at the same moment and create two clusters. A job every few minutes merges close clusters. The older ID survives, and the other row gets `merged_into`. Reads follow that pointer, so old snapshots still work. The same job splits a cluster whose articles have drifted apart.

**Concurrent updates:** Each cluster row has a version. A worker updates the row only if the version is unchanged, and it retries otherwise.

### 5. Ranking

**Baseline score:** Importance falls by half every H hours. Taking the base-2 logarithm turns the product into a sum.

```text
importance x 2^(-(now - t) / H)
log2 of that  =  log2(importance) + t / H - now / H
stored score  =  log2(importance) + t / H          (now / H is the same for every story)
user score    =  stored score + topic affinity + publisher affinity
```

The stored score does not depend on the current time. A sorted set therefore stays in order with no periodic rescoring. The system rewrites a score only when importance or `t` changes.

**Example with H = 6 hours:** Story X has importance 8 and is 12 hours old, so it scores 3 - 2 = 1.0. Story Y has importance 3 and is 1 hour old, so it scores 1.58 - 0.17 = 1.42. Story Y ranks first.

**Importance:** It grows with the number of independent publishers, their quality, and the recent click rate. Wire copies of one text count once. The time `t` is the last major update, such as a new independent source. A trivial edit cannot push an old story back to the top.

**Diversity:** A greedy pass builds the page. It allows at most 2 lead articles per publisher and 5 stories per topic in each block of 20. The limits relax when a user follows too few topics or publishers to fill the page.

### 6. The ranker as an ML system

- **Framing:** Rank 500 candidate stories for one user at one moment. The goal is satisfied reading over time.
- **Label problem:** Readers leave for the publisher's site, so the service cannot see full reading time. A click with no return within 30 seconds is the positive label. A fast return is a weak negative, and a hide is a strong negative. An impression that was seen and not clicked is a normal negative.
- **Features:** User features are follows, decayed topic and publisher affinities, region and language. Story features are age, publisher count, quality, topics, entities and click rate. Cross features are the affinity for the story's topics and a flag for a followed publisher. Context features are time of day and device.
- **Baseline and model:** The baseline is the formula above, and it is also the fallback. The first model is a gradient-boosted tree ranker on the 500 candidates. A two-tower retrieval model comes later, to add stories outside the user's follows.
- **Offline metrics:** Use NDCG@10 and recall at 500 on a time-based split. A random split would leak later news into training.
- **Online metrics:** Run an A/B test on satisfied clicks per user and 7-day return rate. Guardrails are hide rate, publisher diversity and P99 latency.
- **Serving:** The ranker runs inside the snapshot build, so most reads never wait for it. If it exceeds 25 ms, the API uses the baseline order.
- **Feedback loops:** The model trains on what it chose to show. Log the position and score of every impression, correct for position bias, and keep about 5% of slots for exploration.
- **Safety:** Publisher quality limits low-trust sources. Click rate alone cannot move a story from an unknown publisher into top stories. People review sensitive stories before they are promoted.

## Trade-offs

**Trade-offs:** State each choice with the case where the opposite would win.

| Decision | Gain | Cost | Choose the opposite when |
|---|---|---|---|
| Shared lists and pull | Few writes, no wasted feeds | More read work on a miss | Follower counts are small and reads far exceed writes. |
| Snapshot per active user | Fast reads and stable pages | Up to 10 minutes of staleness | Every reader must see an update within seconds. |
| PostgreSQL for metadata | Transactions and unique keys | Sharding is manual at a larger scale | Writes grow by 50 times, where a wide-column store fits better. |
| Online clustering plus repair | Stories appear in seconds | Short-lived split stories | Quality matters more than freshness, as in a daily digest. |
| Database table as scheduler | Few parts, easy to inspect | Polling load on the database | Millions of sources exist. |
| Redirect through our server | Accurate counts, last takedown check | One extra hop for the reader | Click data has no use. |

## Failure modes and monitoring

**Failure modes and monitoring:** Each main component has a detection signal and a recovery path.

| Component | Failure | Detection | Recovery |
|---|---|---|---|
| Fetch workers | Crash during a poll | Expired leases increase | The lease ends, and another worker repeats the poll. |
| Publisher API | Outage or rate limit | Error rate per source, open breakers | Back off, then catch up from the cursor. Old stories stay live. |
| Parser | Site redesign gives empty text | Extraction success falls per source | Use a generic parser, then replay raw payloads after the fix. |
| Durable log | Backlog | Age of the oldest message per stage | Add consumers up to the partition count, and delay low-priority work. |
| Clustering job | Down or slow | Unclustered article count, stage lag | Publish articles as single-item clusters and merge them later. |
| Clustering job | Bad threshold merges unrelated news | Cluster size and similarity alarms | Roll back the version and rerun clustering for the window. |
| Feed cache | One shard lost | Hit rate falls, P99 rises | Promote the replica, limit rebuilds, and serve top stories meanwhile. |
| Feed store | PostgreSQL primary lost | Failed health checks, replica lag | Fail over. Cached feeds continue, while ingestion pauses and resumes from cursors. |
| Ranker | Slow or wrong output | Timeout rate, score drift | Use the baseline formula. |
| Region | Full outage | External probes | Route readers to another region with replicated data. |

**Service goals to watch:** Track feed P99 for hits and misses separately, fetch-to-visible delay at P50 and P95, and publish-to-fetch delay per source tier. Also track cache hit rate, takedown completion time, duplicate stories per page, and blank feed rate.

**Silent source check:** A broken source may return a valid empty page. Compare each source's article count with its own normal count for that hour, and alert on a large drop.

**Degraded order:** Serve a fresh snapshot first, then a stale snapshot, then regional top stories from the CDN. A reader should never get an empty page.

## Follow-ups

**Follow-ups:** The numbers match the list in `question.md`.

**1. Push or pull:** I use pull with a cached snapshot. Full push needs about 3.5 million writes per second for topics, against 232 for shared lists. Push suits small follower counts. A useful hybrid pushes stories from small publishers into the inboxes of active followers and pulls everything else.

**2. Popular publishers:** In my design a popular publisher adds no write cost, because each story enters one publisher list. The risk moves to a hot read key, so API servers keep hot lists in memory for a few seconds.

If the interviewer requires push, flag a publisher when it has more than 10,000 active followers. Remove the flag below 8,000, so that it does not flip back and forth. Recompute the count every hour. The path is then as follows:

1. A story arrives, and the worker checks `is_hot`.
2. For a hot publisher the worker skips the per-follower writes and puts the story in a shared hot slot.
3. On a read, the API merges the user's precomputed feed with the hot slots of followed publishers.
4. It removes repeats by `cluster_id`, ranks, and responds.

During a flag change, write to the hot slot before stopping the push. The merge removes the overlap.

**3. Search index:** Index one document per article with title, summary, private body text, entities, topic IDs, publisher ID, publish time, cluster ID and status. Create one index per day, so expiry deletes a whole index. A day holds about 25 GB of text, so one primary shard with one replica is a fair start. Rank by text relevance with a title boost, multiplied by a freshness decay. Collapse results on `cluster_id`, so one story appears once. Updates arrive through the log, and a full rebuild reads from PostgreSQL and object storage.

**4. Caching:** The cache holds IDs in lists, one card per story, and one snapshot per active user. The CDN holds only public top stories. Personalized responses are marked private, so a shared cache never stores them.

**5. Clustering accuracy:** Build a set of article pairs that people have labeled as same event or different event. Include hard cases, such as two storms in one week. Report pairwise precision and recall, plus B-cubed scores, which weigh every article equally. I set the threshold for higher precision, because a wrong merge hides a story while a missed merge only shows a repeat. In production, sample clusters for review each week, and watch merge and split rates.

**6. Personalization after clustering:** The unit of ranking is the story, and the user's taste picks the lead article. A story matches if any of its articles matches a follow. If the user follows a publisher in the cluster, that version leads the card. The importance score stays global, and only the affinity part differs by user. Clustering therefore runs once for everyone.

**7. Pagination:** Offsets on a live list cause repeats and gaps. The first page fixes a snapshot, and the signed cursor holds the snapshot ID and position. A refresh creates a new snapshot, while the old one lives for 30 minutes. If the old one has expired, the API builds a new one and skips stories in the user's seen filter. New stories appear behind a "newer stories" button. When a filter removes blocked stories, the API reads further so that the page still has 20.

**8. Repeats across topics:** The merge map is keyed by `cluster_id`, so a story that matches five topics becomes one entry with five reasons. This also covers one article in several categories. After a cluster merge, the API resolves `merged_into` before it removes repeats. A story does not get five times the score. It gets the best single score plus a small capped bonus.

**9. Faster than cached topic IDs:** Take these steps in order, and measure after each one.

1. Cache the merged and ranked list per active user. This removes the many-list merge from most reads.
2. Cache rendered cards and load all 20 in one batch, so there is no database read.
3. Keep the hottest cards in API memory. A few stories receive most reads.
4. Refresh in the background, so an active reader rarely waits for a rebuild.
5. Build the first snapshot shortly before a user's usual visit time.
6. For users with hundreds of topics, read the 50 topics with the highest affinity first and fill in the rest during the refresh.

**10. Fake article removal:** The key idea is to filter at read time. Editing 2,000,000 snapshots would be slow and could miss some.

1. An authorized reviewer calls the takedown endpoint. One transaction sets `status = 'blocked'` and writes an outbox row and an audit record.
2. The article ID and its cluster ID go to a small blocklist, which is pushed to the memory of every API server.
3. Each read checks the blocklist before it returns cards. A card that still leads with the blocked article is skipped until step 4 rewrites it. Every feed is covered at once.
4. If the cluster has other valid articles, the system chooses a new lead and rewrites the card. If it has none, the cluster is blocked.
5. The system purges CDN pages, deletes the search document, and removes list entries in the background.
6. The redirect endpoint checks the blocklist too, so an old page on a phone cannot open the article through us.
7. The content hash and SimHash go on a watch list. Exact copies are blocked, and near copies go to review.

API servers also poll the blocklist version every 10 seconds, in case a pushed message is lost. A server whose list is over 25 seconds old leaves the load balancer. The CDN lifetime is 30 seconds, so the worst case is about 55 seconds even if a purge fails.

**11. Clicks per publisher:** The redirect emits an event with a unique ID and returns the 302 without waiting for the count. Assuming 5 clicks per daily user, 10,000,000 clicks per day is about 116 per second. A stream job removes repeated event IDs and counts clicks per publisher per minute. A very popular publisher is split over 16 salted keys, and reads add them up. The job writes the total for each window with an upsert, so a retry does not double the count. It accepts events up to 5 minutes late. A daily batch recount from the raw log corrects the rest and filters bots. The top publishers come from a small heap over the totals of about 50,000 publishers.

**12. Cold start:** A new user picks a few topics and sees regional top stories mixed with them. After several clicks the affinities take over. A new story has no clicks, so publisher quality, publisher count and topic match carry its score. Exploration slots gather its first impressions.

**Variant answers:**

- **Metadata only:** Drop raw page storage and cluster on title plus summary. Expect lower recall, because there is less text. Polling, stopping, outages and rate limits are covered in deep dive 1. The caps of 1,000 entries and 72 hours bound each feed, and older rows leave through daily partitions after 90 days.
- **Topic ID ingestion:** Store the mapping in `article_topic`, whose primary key starts with `topic_id` and day. That key serves a query for recent articles in a topic directly. The leases, retries and lists stay the same.
- **Staff classifier screen:** Treat the classifier as a remote dependency with a timeout, batches and a version. Store the version with each label, so a new classifier can relabel recent articles from the log. If the classifier is down, hold articles in the log and use the publisher's own category for a while. Drop labels below a confidence limit, and lead with the case of 300 followed topics.
- **Articles already exist:** Start at clustering. For trending stories, compare the click and publisher rate in the last hour with the story's or topic's usual rate. A raw count would always favor large topics.

## What a strong answer shows at each level

**What a strong answer shows at each level:** These bars are coaching judgment. The reports do not publish a rubric.

- **SWE II:** The candidate draws a working path from ingestion to feed. The answer has correct schemas, removes repeated URLs, explains push against pull, and uses a cache and a cursor.
- **Senior:** The candidate uses arithmetic to choose pull. The answer covers leases, idempotent writes, the outbox, cluster-level merging, snapshot pages and the takedown path. Failure modes come up without a prompt.
- **Staff:** The candidate leads the hour and settles scope early. The answer handles 300 topics within a latency budget, repairs clusters over time, and defines quality metrics for clustering and ranking. It also gives a plan for launch, backfill and growth, and it says when each decision should be reversed.
- **EM:** The candidate shows the same technical grasp at less depth. The answer adds a staged delivery plan, team ownership by component, service goals, publisher relations, and an incident process for false news.

**Common mistakes:**

- The candidate treats each URL as a separate story.
- The candidate says that either kind of database would work and does not choose.
- The candidate pushes every story to every follower without computing the cost.
- The candidate tries to edit every user's feed to remove one article.
