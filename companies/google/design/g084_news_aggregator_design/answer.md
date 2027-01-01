# g084 answer: News Aggregator System Design (45 minutes)

**Time plan:** Spend 5 minutes on requirements, 5 on scale, 5 on API and data model, 10 on the architecture, 15 on deep dives, and 5 on failures and follow-ups.

## Clarify

**Functional requirements:**

- The system collects articles from RSS and Atom feeds, publisher sitemaps and pages, and partner push APIs.
- It parses each article, extracts title, body text, author, publish time, and image, and keeps the canonical URL and publisher.
- It detects exact and near-duplicate copies and groups articles about the same event into a story cluster.
- It assigns topics and a region to each article.
- It serves a paginated topic feed and a personalized "For you" feed.
- It handles article edits and retractions.

**Non-functional requirements:**

- Reads dominate, so the read path must be cheap and cacheable. The target is p99 feed latency under 200 ms.
- New articles appear in topic feeds within about 1 minute at p95.
- Feed serving targets 99.95% availability. Ingestion can tolerate short delays, but it must not lose articles.
- Ingestion is at-least-once, and every write is idempotent.

**Non-goals:** Hosting full article text, comments, translation, paid placement, and a full search engine are out of scope. I mention search only as an extension.

## Scale

**Ingestion:**

- 1,000,000 articles per day divided by 86,400 seconds is about 12 articles per second on average.
- A breaking-news peak at 10 times average gives about 120 articles per second.
- Polling 50,000 sources every 2 minutes on average gives 50,000 / 120 s, which is about 420 fetches per second. Conditional GET (ETag and If-Modified-Since) makes most of those fetches cheap 304 responses.

**Reads:**

- 10,000,000 DAU times 10 feed pages is 100,000,000 feed requests per day.
- 100,000,000 / 86,400 is about 1,160 requests per second on average. A peak factor of 3 gives about 3,500 requests per second, and a breaking-news spike might reach 10,000 per second.
- A page of 20 story cards at about 1 KB each is about 20 KB. At 3,500 requests per second that is about 70 MB per second of egress before compression.

**Storage:**

- Article metadata plus extracted text is about 10 KB, so 1,000,000 articles a day is about 10 GB a day, or about 3.65 TB a year.
- Raw HTML is about 100 KB per article, so 100 GB a day. Keeping 30 days for reparsing needs about 3 TB in blob storage.
- An article embedding of 256 float16 values is 512 bytes, so 30 days of articles is 30,000,000 times 512 bytes, or about 15 GB. That fits in memory on a few machines for nearest-neighbor search.
- User profiles at about 2 KB each for 10,000,000 users plus a long tail of 100,000,000 total accounts is about 200 GB.

**Conclusion:** The write rate is small. The hard parts are the read fan-out, freshness, and the quality of dedup, clustering, and ranking.

## API

```text
GET  /v1/feed/topic/{topic_id}?region=US&page_token=...&limit=20
     -> { stories: [StoryCard], next_page_token }

GET  /v1/feed/foryou?page_token=...&limit=20          (auth required)
     -> { stories: [StoryCard], next_page_token }

GET  /v1/story/{cluster_id}
     -> { cluster, articles: [ArticleSummary] }        (all sources for one story)

POST /v1/events                                        (batched client signals)
     body: [{ user_id, story_id, article_id, type: impression|click|dwell|hide, ts, value }]

PUT  /v1/users/{user_id}/follows                       { topics: [...], publishers: [...] }

POST /v1/partner/articles                              (partner push, idempotent by source_url)
     headers: Idempotency-Key
```

A StoryCard holds cluster_id, headline, lead article (publisher, url, snippet, image), source count, topics, and updated_at.

## Data model

```text
Source(source_id, publisher_id, type: rss|sitemap|api, url, poll_interval_s,
       etag, last_modified, health_state, error_count, next_poll_at)

Article(article_id = hash(canonical_url), source_id, publisher_id, canonical_url,
        title, snippet, body_text_ref, author, published_at, fetched_at,
        version, content_hash, simhash, language, region, topics[], 
        cluster_id, alternates[] (publisher_id, url), status: live|updated|retracted)

ArticleVersion(article_id, version, content_hash, fetched_at, diff_ref)

Cluster(cluster_id, headline, lead_article_id, article_ids[], topics[], region,
        first_seen_at, updated_at, size, centroid_embedding, score)

TopicFeedIndex(topic_id, region, bucket_hour) -> sorted set of (score, cluster_id)

UserProfile(user_id, follows, interest_vector, recent_clicks[], hidden_publishers[])

Event log: append-only, partitioned by day (impression, click, dwell, hide)
```

**Storage choices:** Article and Cluster live in a wide-column store such as Bigtable, keyed by article_id and cluster_id. Raw HTML goes to blob storage. Topic feed indexes live in an in-memory sorted-set store such as Redis, rebuilt from Bigtable if lost. Events go to a log and then to a warehouse for training.

## Architecture

```text
             +-------------+     +-----------------+
 Scheduler ->| Fetch queue |---->| Fetchers (pool) |--- raw HTML ---> Blob store
 (per source |  (by domain)|     | politeness, 304 |
  next_poll) +-------------+     +--------+--------+
 Partner push --------------------------->|
                                          v
                                 +----------------+
                                 | Parse/Extract  |  title, text, time, canonical URL
                                 +-------+--------+
                                         v
                                 +----------------+   exact: content_hash
                                 | Dedup          |   near: SimHash + LSH
                                 +-------+--------+   update: same URL, new hash
                                         v
                                 +----------------+   topic classifier, NER,
                                 | Enrich         |   embedding, language, region
                                 +-------+--------+
                                         v
                                 +----------------+   ANN over recent centroids
                                 | Cluster        |   (48 h window)
                                 +-------+--------+
                                         v
                          Article/Cluster store (Bigtable)
                                         |
                    change stream ------>+------> Feed indexer
                                                   (topic sorted sets, Redis)
                                                         |
 Client -> CDN/edge cache -> Feed API ----------+--------+
                                 |              |
                                 v              v
                         Candidate gen     Ranking service
                         (follows, topic,  (light model on
                          ANN on interest) ~500 candidates)
                                 |
 Client events -> Event log -> stream features + training pipeline
```

**Write path:** The scheduler emits due sources into a fetch queue that is partitioned by domain, so one worker owns each domain and can respect its crawl rate. Fetchers use conditional GET and write raw HTML to blob storage. Each stage passes a message keyed by canonical URL through a durable queue such as Pub/Sub. Every stage is idempotent, so a redelivered message only repeats a no-op write.

**Read path for a topic feed:** The client calls the Feed API through a CDN. Anonymous topic pages are cached at the edge for 30 seconds. On a miss, the Feed API reads the top cluster_ids from the Redis sorted set, fetches StoryCards from a cluster cache, and returns a page with a cursor.

**Read path for "For you":** The Feed API generates about 500 candidates from followed topics, followed publishers, and nearest neighbors of the user's interest vector over recent clusters. A ranking service scores them, applies diversity rules, and returns the first page. The ranked list is cached per user for a few minutes so later pages come from the same snapshot.

## Deep dives

### 1. Dedup, updates, and story clustering

**Options for exact duplicates:** Normalize the URL (strip tracking parameters, resolve redirects, read the rel=canonical tag) and key the article by hash(canonical_url). Also compute a hash of the normalized body text, so syndicated copies at different URLs collapse.

**Options for near duplicates:** SimHash over word shingles with a Hamming threshold (for example 3 of 64 bits) catches wire copies with small edits. MinHash with LSH bands is an alternative with tunable recall. I pick SimHash because it is a single 64-bit value per article and lookups are fast with a table split into bit blocks.

**Updates:** If the canonical URL exists but the content hash changed, the system writes a new ArticleVersion, bumps the version, and emits an update event. It does not create a new article. To find edits and retractions, the scheduler also rechecks recent article URLs with conditional GET. Articles now shown in feeds are rechecked every few minutes, and older ones less often. A retraction (404, 410, or a partner delete call) sets status to retracted and removes the article from every index.

**Story clustering options:**

- Option A: Agglomerative clustering in batch every few minutes. It is accurate but too slow for the 1-minute target.
- Option B: Online assignment. Each new article's embedding is compared by approximate nearest neighbor search (ScaNN or HNSW) with centroids of clusters active in the last 48 hours. If the best cosine similarity is above a threshold and the named entities overlap, the article joins that cluster. Otherwise it starts a new one.
- Choice: Option B online, plus a batch job every 15 minutes that merges clusters that drifted together and splits clusters that grew incoherent. The batch job keeps cluster_id stable by keeping the older id on merges.

**Lead article choice:** The cluster's lead article is the one with the best mix of source authority, freshness, and originality, so wire copies do not lead.

### 2. Feed generation, ranking, and pagination

**Fan-out choice:** Fan-out on write (precomputing every user's feed) is wasteful because 1,000,000 articles a day times millions of interested users is huge, and most precomputed feeds are never read. Fan-out on read for 10,000,000 users is cheap because topic indexes are shared. I use shared topic indexes on write and personalized ranking on read, with a short per-user cache.

**Topic feed score:** score = freshness decay times cluster importance. Importance grows with source count, source authority, and click velocity. The score is recomputed when the cluster changes and on a periodic sweep, because freshness decays.

**Personalized ranking as an ML problem:**

- Problem framing: Rank candidate story clusters for a user to maximize long-term satisfied reading. The proxy is the probability of a click followed by a dwell above 30 seconds, with a penalty for hides.
- Labels: A positive label is a click with dwell above 30 seconds. A negative label is an impression with no click, and a hide is a strong negative. Dwell is capped to avoid rewarding long pages.
- Features: User features include topic affinities, publisher affinities, recent clicks, and region. Item features include topics, entities, cluster size, source authority, age, and click velocity. Cross features include user-topic affinity times item topic and whether the user follows the publisher. Context features include time of day and device.
- Baseline: Rank followed topics by freshness times importance. This needs no model and gives a fair comparison point.
- Model: A two-tower retrieval model for candidates (user tower and story tower, dot product, trained with sampled softmax) feeds a gradient-boosted tree or small deep ranker on about 500 candidates. Trees are a good first choice because features are tabular and fresh clusters have little history.
- Cold start: New users get regional top stories plus onboarding topic picks. New clusters have no click history, so content features and source authority carry them, and a small exploration slot gives them impressions.
- Offline metrics: I measure NDCG@10 and AUC on a time-split holdout. A random split leaks future news, so I split by time.
- Online metrics: I track daily active readers, satisfied clicks per session, dwell, hide rate, and return rate after 7 days. Guardrails are feed latency and source diversity per page.
- Serving and latency: Candidate generation takes about 20 ms (ANN plus follow lookups). The ranker scores 500 candidates in about 30 ms. Feature fetches from an online feature store take about 20 ms. Total is under 100 ms, inside the 200 ms budget.
- Feedback loops: The model learns from what it chose to show, which narrows interests over time. I log the rank position and use position-debiasing, keep about 5% exploration traffic, and cap stories per topic and per publisher on each page.
- Fairness and safety checks: Diversity rules keep one publisher from dominating. A misinformation and low-quality classifier plus a publisher trust list can demote content. Sensitive topics such as health and elections rely on authoritative sources. Retracted articles leave every index within minutes.

**Pagination:** Offset pagination breaks when new stories arrive at the top, because items shift and the reader sees repeats. I use a cursor. Topic scores change over time, so a score cursor could skip or repeat stories. On a first-page cache miss, the Feed API saves the topic's top 500 cluster_ids under a snapshot id for 10 minutes, and the cursor holds that snapshot id and an offset. Readers who receive the same cached first page share one snapshot. For personalized feeds the first request stores the ranked list of cluster_ids for that session (about 500 ids, 4 KB) in a cache for 10 minutes, and the cursor is the session id plus offset. New stories appear at the top as a "new stories" banner, so the scroll stays stable.

### 3. Ingestion freshness and politeness

**Adaptive polling:** Each source's poll interval adapts to its publish rate. A source that published in the last poll interval gets polled more often, down to 30 seconds for large outlets. A quiet source backs off up to 30 minutes. WebSub (push for RSS) and partner push skip polling entirely where available.

**Politeness:** The fetch queue is partitioned by domain, and each domain has a token bucket that respects robots.txt and its crawl delay.

**Freshness budget:** The 1-minute target runs from discovery (the fetch) to feed visibility. Fetch and parse take about 2 s, dedup and enrichment take about 1 s, clustering takes about 1 s, and the indexer takes about 1 s. That is about 5 s, plus queue time during spikes, so the pipeline stays well under the target. Discovery delay is a separate number. It is up to 30 s for top sources and up to 30 minutes for quiet ones, and push sources skip it.

## Trade-offs

- Online clustering is fast but can split one story into two clusters. The periodic batch merge fixes that at the cost of a short-lived duplicate story card.
- Edge caching of topic pages for 30 seconds cuts most read load. It adds at most 30 seconds to a pipeline of about 5 seconds, so the 1-minute target still holds.
- Shared topic indexes plus read-time ranking cost more compute per request than precomputed feeds, but they avoid writing billions of feed entries that nobody reads.
- Bigtable gives high write throughput and simple key lookups. It does not offer rich queries, so search would need a separate inverted index.
- Eventual consistency between the article store and the feed index is acceptable. Retractions use a priority path so they propagate within minutes.
- A stronger ranking model may raise clicks, but it can also lower diversity. Page-level diversity caps are the guardrail.

## Failure modes and monitoring

- **Source outage:** The fetcher retries with exponential backoff and jitter, opens a per-source circuit breaker after repeated errors, and marks the source unhealthy. Existing articles stay live. An alert fires only for high-value sources.
- **Parser breakage:** A publisher redesign can make extraction return empty text. Each source tracks its extraction success rate, and a sharp drop triggers an alert and a fallback to a generic extractor.
- **Queue backlog:** Monitor consumer lag per stage. Autoscale workers on lag, and shed low-priority work (reparsing, low-authority sources) first.
- **Redis feed index loss:** Rebuild from Bigtable by scanning recent clusters. Meanwhile, serve the last CDN copy or a precomputed "top stories" snapshot.
- **Ranking service failure:** Fall back to the non-personalized topic ranking, so readers still get a feed.
- **Region failure:** Run the Feed API and caches in several regions behind global load balancing. The article store replicates across regions.

**Key metrics:** Track fetch success rate per source, publish-to-visible latency at p50 and p95, dedup rate, cluster count per hour, feed latency at p99, cache hit rate, error rate, ranking model calibration, and click-through drift.

## Follow-ups

**1. Source outage:** The circuit breaker stops wasted fetches, and the poll interval backs off. Nothing already ingested is lost. When the source recovers, conditional GET and sitemap lastmod let the fetcher catch up on missed items. Stories about the same event still appear, because other publishers fill the cluster.

**2. Duplicate deliveries:** Article ids are hash(canonical_url), and every stage writes with that key, so a redelivered message is a no-op. Partner pushes carry an Idempotency-Key. Content hash and SimHash catch the same text at different URLs. The copy is stored as an alternate URL of the original article, so it does not count as a separate source on the story card.

**3. Breaking-news spike:** On the write side, the queue absorbs the burst, and workers autoscale on lag. The breaking cluster gets a fast path in which clustering and indexing run before slower enrichment. On the read side, a hot topic page is a single cache key, so the CDN serves it. Request coalescing makes only one backend request per key refill. The Feed API can also pin the breaking cluster to the top of affected feeds without re-ranking each request.

**4. Edits and retractions:** A changed content hash at the same URL creates a new version and an update event. The cluster's headline and snippet refresh if this article is the lead. A retraction travels on a high-priority queue, removes the article from indexes, purges related CDN keys, and marks the cluster for re-evaluation. If the cluster loses its lead article, a new lead is chosen.

**5. Pagination on a changing feed:** I use cursors tied to a snapshot. Topic feeds page by offset through a saved snapshot of ranked cluster_ids. Personalized feeds page through a cached ranked list for the session. Readers get a "new stories" banner, and they do not see shifted items.

**6. Consistency:** Article identity and version writes need per-key atomicity, which a single-row write in Bigtable gives. Retractions need fast, reliable propagation. Feed contents, counts, and click velocity can be eventually consistent. User follows should be read-your-writes for that user, so I read follows from the primary for that user's next request after a change.

**7. Ranking and measurement:** I start with the freshness-times-importance baseline. Next comes a two-tower retrieval step plus a tree ranker trained on satisfied clicks. I measure NDCG@10 offline on a time split, then run an A/B test on satisfied clicks per session, 7-day return rate, and hide rate. Latency and diversity act as guardrails.

## What a strong L4/L5 answer shows

- The candidate does the arithmetic and concludes that writes are small and reads plus quality are the hard parts.
- The candidate makes every ingestion stage idempotent and keys articles by a normalized canonical URL.
- The candidate separates exact dedup, near-duplicate detection, updates, and story clustering, and names concrete methods such as SimHash and ANN over centroids.
- The candidate rejects full fan-out on write for good reasons and uses shared topic indexes with read-time ranking.
- The candidate uses cursor pagination with snapshots and explains why offsets fail.
- The candidate plans degradation: a breaker per source, a non-personalized fallback, and CDN caching for spikes.
- An L5 answer also covers the ranking loop: labels, baseline, offline and online metrics, feedback-loop bias, and diversity guardrails.
