# g087: Web crawler at search scale (45-minute answer)

This answer follows the order a strong candidate would use in the room. Spend about 5 minutes on clarifying and scale, 10 minutes on the core loop and architecture, 20 minutes on deep dives, and the rest on follow-ups.

## Clarify

**Clarify:** I would confirm these requirements and non-goals before drawing anything.

Functional requirements:

- The crawler discovers URLs, fetches HTML, parses content and links, and writes parsed documents to storage for the indexer.
- It revisits known pages on a schedule so the index stays fresh, with a target of recrawling the full corpus in 24 hours.
- It obeys robots.txt and limits the request rate to every host.
- It removes duplicate URLs and duplicate content, including near copies.
- It detects and limits crawler traps.

Non-functional requirements:

- The corpus is tens of billions of pages, and I use 20 billion for the arithmetic.
- The system scales horizontally and survives node failures without losing frontier state or breaking politeness.
- Politeness is a hard constraint. A crawler that overloads a site is a production incident, even if the site is small.

Non-goals:

- JavaScript rendering is out of scope, as stated by the interviewer.
- Images, video and PDF files are out of scope.
- Ranking and index serving belong to other systems.
- Spam classification is a downstream concern, but I will mention where its signal feeds back into priority.

## Scale

**Scale:** These are back-of-envelope numbers with the arithmetic shown.

| Quantity | Arithmetic | Result |
|---|---|---|
| Fetch rate for a 24-hour recrawl | 20 × 10^9 pages ÷ 86,400 s | about 231,000 pages/s |
| Wire bandwidth at 25 KB gzip per page | 231,000 × 25 KB | about 5.8 GB/s, or 46 Gbit/s |
| Planned bandwidth with 1.5× headroom for retries and peaks | 46 × 1.5 | about 70 Gbit/s |
| Uncompressed bytes to parse at 100 KB per page | 231,000 × 100 KB | about 23 GB/s |
| Parser cores at 200 pages/s per core | 231,000 ÷ 200 | about 1,200 cores |
| Fetcher machines at 1,000 pages/s each, with 2× headroom | 231,000 ÷ 1,000 × 2 | about 460, so plan 500 |
| One compressed snapshot of the corpus | 20 × 10^9 × 25 KB | about 500 TB |
| Snapshot with 3 replicas | 500 TB × 3 | about 1.5 PB |
| Per-URL metadata at 200 bytes | 20 × 10^9 × 200 B | about 4 TB |
| Extracted links at 50 per page | 231,000 × 50 | about 11.6 million links/s |
| Bloom filter for 100 billion seen URLs at 0.1% false positives | 100 × 10^9 × 14.4 bits ÷ 8 | about 180 GB in total |
| SimHash fingerprints at 8 bytes, in 4 permuted tables | 20 × 10^9 × 8 B × 4 | about 640 GB |
| DNS lookups with no cache | one per fetch | about 231,000/s |
| DNS lookups with a host cache | 500 million hosts ÷ 86,400 s | about 5,800/s plus TTL refreshes |

The bits-per-element figure comes from the Bloom filter formula. For a false positive rate p, the optimal size is -ln(p) ÷ (ln 2)^2 bits per element. For p = 0.001 this is 6.91 ÷ 0.480, which gives 14.4 bits, with about 10 hash functions.

Politeness also sets a floor on parallelism. If the typical host allows about one request per second, the crawler needs at least 231,000 hosts active at the same moment. The heavy tail matters too. A host with 10 million pages and a 1-second delay can serve only 86,400 fetches per day, so a full crawl of that host takes about 116 days. Those hosts need a negotiated higher rate, a sitemap-driven schedule, or a longer cycle for low-value pages. I would state this limit openly, because the 24-hour target is not achievable for them under strict politeness.

## API

**API:** The crawler is mostly internal, so its interfaces are service calls and event streams.

- `SubmitUrls(urls[], source, priority_hint)` adds seeds or sitemap URLs to the frontier.
- `GetBatch(fetcher_id, max_urls)` returns URLs that are ready to fetch now, all owned by the fetcher's shard.
- `ReportFetch(url, status, etag, last_modified, content_ref, fetch_ms)` records the result and updates host timing.
- `GetRobots(scheme, host, port)` returns the cached robots policy, its expiry and its source copy.
- Event `DocumentCrawled{url, canonical_url, content_hash, simhash, storage_ref, fetched_at, changed}` goes to the indexer.
- Admin calls set per-host rate overrides, block lists, and trap rules.

## Data model

**Data model:** Each table is sharded by the key that its main access path uses.

| Store | Key | Fields | Shard by |
|---|---|---|---|
| URL table | hash(normalized URL) | URL, host, depth, first_seen, last_fetch, next_fetch, etag, last_modified, content_hash, simhash, change_count, fetch_count, priority, status | host |
| Host table | scheme + host + port | robots policy, robots expiry, last good robots copy, crawl delay, next allowed fetch time, error streak, page budget, trap flags | host |
| Seen-URL Bloom filter | hash(normalized URL) | bit array, one per shard | host |
| Exact seen set for important hosts | hash(normalized URL) | presence | host |
| Content checksum index | 128-bit content hash | canonical URL | content hash |
| SimHash index | 16-bit block of the fingerprint | full 64-bit fingerprint, URL | block value |
| Document store | content hash | compressed HTML, parsed text, headers | content hash |
| Frontier checkpoints | shard id + epoch | serialized front and back queue state | shard |

URL normalization comes first, because dedup quality depends on it. The normalizer lowercases the scheme and host, removes default ports and fragments, sorts query parameters, and strips known session and tracking parameters.

## Architecture

**Architecture:** The system is a loop. Each shard owns a set of hosts and runs its own frontier, robots cache, DNS cache and fetchers.

```
             seeds, sitemaps, admin
                       |
                       v
+------------------- crawl shard (owns hosts by consistent hash) -------------------+
|                                                                                    |
|  URL filter --> seen-URL check --> front queues F1 F2 F3 (priority)                |
|     ^           (Bloom or exact)          |                                        |
|     |                                     v  biased selector                       |
|     |                            back queues, one per host                         |
|     |                            + min-heap on next allowed time                   |
|     |                                     |                                        |
|     |        robots cache <---------------+---> DNS cache                          |
|     |        (host state)                 v                                        |
|     |                              fetchers (async HTTP,                           |
|     |                              conditional GET)                                |
|     |                                     |                                        |
|     |                                     v                                        |
|     |                              parser (links, text, canonical tag)             |
|     |                                     |                                        |
|     +-- links for own hosts --------------+                                        |
|                                           |                                        |
|  checkpoint log (frontier + host state) --> replicated storage                     |
+-------------------------------------------|----------------------------------------+
                                            |
          links for other hosts --> link router --> owning shard
                                            |
                                            v
                       content dedup (checksum, then SimHash)
                                            |
                                            v
                          document store --> DocumentCrawled event --> indexer
```

The request path for one URL runs in nine steps:

1. A link arrives at its owning shard, chosen by consistent hashing on the host.
2. The URL filter normalizes it, applies trap rules and drops blocked patterns.
3. The seen-URL check drops it if the URL is already known. Known URLs come back through the revisit scheduler.
4. The URL enters a front queue by priority class.
5. The back-queue router moves it into its host's back queue.
6. A fetcher pops the host whose next allowed time is earliest, checks the robots cache, resolves DNS from the local cache, and sends a conditional GET.
7. The parser extracts links, text and the canonical tag. Links for the same shard go straight to step 2, and the rest are batched to the link router.
8. Content dedup computes a checksum and a SimHash. An exact or near copy is recorded as an alias of the canonical URL, and new content goes to the document store.
9. The URL table records the result and the scheduler sets the next fetch time.

State is persisted in four places, which the interviewer asked to see marked. The URL and host tables live in a replicated key-value store. The frontier queues are checkpointed on a schedule with a write-ahead log between checkpoints. The Bloom filter is snapshotted with the checkpoint. Documents live in replicated blob storage.

## Deep dives

**Deep dives:** I would pick these three because they hold most of the difficulty.

### Deep dive 1: the two-level frontier and politeness

The frontier is a scheduler with two competing goals. It must send important URLs first, and it must never hit one host too often. A single FIFO queue fails both goals, because one large host fills the queue and the crawler then waits on that host's delay.

The design follows the classic two-level layout:

- **Front queues:** There are three priority classes, F1 high, F2 medium and F3 low. A prioritizer assigns each URL a class from its importance score and its predicted change probability. A biased selector pulls from F1, F2 and F3 with weights such as 6, 3 and 1, so low classes still make progress.
- **Back queues:** Each back queue holds URLs for exactly one host. A min-heap stores each host's next allowed fetch time. A fetcher thread pops the earliest host, fetches one URL, and pushes the host back with a new time equal to the finish time plus the host's delay.
- **Refill rule:** When a back queue empties, the router pulls URLs from the front queues. A URL for a host that already has a back queue is appended there. A URL for a new host gets the empty back queue. Each shard keeps about three back queues per fetcher thread so threads rarely sit idle.

Worked example with three hosts:

| Host | Robots delay | Queued URLs |
|---|---|---|
| A | 1 s | a1 (F1), a2 (F2), a3 (F3) |
| B | 5 s | b1 (F1), b2 (F1) |
| C | 0.5 s | c1 (F2), c2 (F3), c3 (F3) |

At time 0 all three hosts are ready, so the fetcher sends a1, b1 and c1. Assume each fetch takes 0.2 s. Host C is ready again at 0.7 s and sends c2. Host A is ready at 1.2 s and sends a2. Host C sends c3 at 1.4 s. Host B waits until 5.2 s for b2, even though b2 is high priority. This trace shows the core trade-off. Priority decides which URLs reach the back queues first, and the heap then picks the host with the earliest allowed time. Politeness always wins for a single host.

Two refinements matter at scale. The delay should adapt to the server, so a host that answers slowly or returns 429 or 503 gets a longer delay. Many sites also share one IP address, so politeness should cap requests per IP as well as per host.

**Robots.txt policy:** Robots rules are host state keyed by scheme, host and port, and the shard that owns the host also owns its robots entry. The cache entry holds the parsed rules, an expiry of 24 hours by default, and the last good copy. A 200 response replaces the entry. A 4xx response means "allow all". A 5xx response or a timeout keeps the last good copy, and with no good copy the host is treated as "disallow all" and retried with backoff. The fetcher checks robots before every request, so the check must be a local memory lookup.

### Deep dive 2: URL dedup and content dedup

**URL dedup:** Each shard keeps a Bloom filter over hashes of normalized URLs. A Bloom filter has no false negatives, but it has false positives. A false positive here means a new URL looks seen and is never fetched. At 0.1 percent, about one new URL in a thousand is silently skipped.

I would state this error budget and add three guards:

- Hosts on an important-domain list use an exact seen set, which is a sorted on-disk table with an in-memory index. The cost is more memory and disk for those hosts.
- Sitemap URLs and URLs with many inlinks bypass the Bloom filter and check the exact URL table.
- The filter is rebuilt from the URL table in the background, for example once a week, and it is made larger when the URL count grows, so it does not drift above its target rate. This needs a URL table row for every seen URL. The 100 billion seen URLs then take about 20 TB, which is more than the 4 TB estimated for the 20 billion corpus pages.

**Exact content dedup:** The parser computes a 128-bit hash of the normalized body text. A 64-bit hash is too short at this scale, because 20 billion documents would give about ten expected collisions by the birthday bound (n squared divided by 2 to the 65th power), and each collision would silently drop a real page. At 128 bits the expected count is effectively zero. A matching hash means the page is an exact copy, so the crawler records the URL as an alias of the canonical URL and stores nothing new.

**Near-duplicate dedup:** The parser also computes a 64-bit SimHash over weighted shingles of the text. Two pages count as near copies when their fingerprints differ in at most 3 bits. To find matches without comparing against 20 billion fingerprints, the fingerprint is split into 4 blocks of 16 bits. By the pigeonhole principle, two fingerprints within 3 bits must agree exactly on at least one block. The index therefore keeps 4 tables, each keyed by one block, and a lookup checks only the candidates that share a block. At this scale that is still a lot of work, because each 16-bit bucket holds about 300,000 fingerprints and one lookup compares about 1.2 million candidates. If that costs too much, I would split the fingerprint into 6 blocks and key 20 tables on every choice of 3 blocks. The keys are then about 32 bits long and a lookup compares only about 100 candidates, but the index grows from about 640 GB to about 3.2 TB of fingerprints.

This index is sharded by block value. Content dedup crosses hosts, so it cannot live inside the host shard. The same page at several URLs is resolved by the canonical tag first, then by the content match, and the shorter or more linked URL wins as canonical.

### Deep dive 3: host sharding, checkpoints and recovery

**Sharding:** Hosts map to shards with consistent hashing and virtual nodes. One shard then owns all of a host's politeness state, robots entry, DNS entry and back queue. No cross-node lock is needed for politeness, which is the main reason to shard by host. Very large hosts can be split by URL path prefix, with one shard still acting as the rate-limit owner.

**Link routing:** About 11.6 million links per second leave the parsers. Most links point to the same host, so the parser dedups them locally first. The rest are batched, compressed and sent to the owning shard. If a target shard falls behind, the router applies backpressure by spilling batches to disk.

**Checkpoints:** Each shard writes a frontier checkpoint every few minutes to replicated storage, with a write-ahead log of queue changes between checkpoints. The checkpoint holds front queues, back queues, the host heap and a Bloom filter snapshot.

**Recovery:** A coordination service such as a lease store tracks shard ownership. When a node's lease expires, its virtual nodes move to their successors on the ring. The new owner loads the last checkpoint and replays the log. Some URLs may be fetched twice after recovery, which is acceptable because fetches are idempotent and content dedup absorbs the copy. The new owner must not reset host delays to zero, because a burst after recovery would break politeness. So host timing state is part of the checkpoint, and the new owner starts each host at its last recorded delay.

### Short note on traps

**Traps:** Trap detection combines limits and patterns. Each host has a depth cap from the seed, a daily page budget, and a cap on distinct URLs per path template. The URL filter turns each URL into a template by replacing numbers, dates and IDs with placeholders. A template that produces thousands of URLs with near-duplicate content, such as a calendar that links to every future month, is flagged and throttled. Very long URLs and repeated path segments like `/a/b/a/b/a/b` are dropped outright.

## ML framing for the revisit scheduler

The record files this question under ML system design. The ML part is the scheduler that decides which known pages to revisit and how often.

- **Problem framing:** For each page, predict the probability that it changed since the last fetch, and combine it with importance to rank revisits under a fixed fetch budget.
- **Labels:** Each revisit yields a label. The label is "changed" when the content hash differs and the SimHash distance is above 3 bits, so trivial changes like timestamps do not count.
- **Features:** The model uses change history, time since last fetch, page type, URL depth, host-level change rate, sitemap lastmod, inlink count, link-based importance, and query traffic to the page.
- **Baseline:** The first baseline is a fixed interval per priority tier. The second is a per-page Poisson model, where the change probability after time t is 1 − e^(−λt) and λ is estimated from history. The estimator needs a bias correction, because the crawler sees only whether a page changed between visits, not how many times.
- **Model choice:** A gradient-boosted tree model predicts the change probability, because it handles mixed features well and trains cheaply every day.
- **Offline metrics:** These are log loss and AUC on change prediction, plus a replay simulation of freshness under a fixed budget.
- **Online metrics:** These are the fraction of indexed pages that are fresh, mean staleness weighted by query traffic, the unchanged-fetch rate, the 304 rate, and the delay from a URL's first link to its first fetch.
- **Serving and latency:** Scores are computed in a daily batch and written to the URL table, so latency is not a concern. Breaking news hosts get a fast path driven by feeds and sitemaps.
- **Feedback loop:** The crawler only sees labels for pages it chooses to fetch, so the data is biased toward pages it already fetches often. I would reserve about 5 percent of the budget for random exploration.
- **Fairness and safety checks:** The scheduler must not starve small or new sites, so each host gets a minimum revisit floor. Robots rules and per-host limits stay hard constraints that the model cannot override.

## Trade-offs

**Trade-offs:** These are the main choices and why I made them.

- **Host sharding versus URL-hash sharding:** URL-hash sharding balances load better, but it spreads one host across many nodes and needs a distributed rate limiter. Host sharding keeps politeness local, and I fix hot hosts with path-prefix splits.
- **Bloom filter versus exact set:** The Bloom filter uses about 14.4 bits per URL. That is about 4 to 5 times less than an exact set of 64-bit URL hashes and far less than a set of full URL strings, but it drops some new URLs. I use exact sets for important hosts and accept the 0.1 percent loss elsewhere.
- **Freshness versus coverage:** Every fetch spent on a revisit is a fetch not spent on a new URL. The scheduler splits the budget explicitly, for example 70 percent revisits and 30 percent discovery, and tunes it from online metrics.
- **Strict politeness versus the 24-hour target:** Strict per-host delays make the target impossible for the largest hosts. I keep politeness strict and give those hosts longer cycles for low-value pages.
- **Store full HTML versus parsed text only:** Full HTML costs more storage but lets the indexer reparse without refetching. I store full HTML compressed and keep one older version.

## Failure modes and monitoring

**Failure modes and monitoring:** These are the failures I would plan for and the signals I would watch.

| Failure | Effect | Mitigation | Signal |
|---|---|---|---|
| Fetcher node dies | Its hosts stop being crawled | Lease expiry, ring reassignment, checkpoint replay | Shard heartbeat, pages/s per shard |
| Burst after recovery | A site gets overloaded | Host delays are part of the checkpoint | Per-host request rate, 429 and 503 rates |
| DNS resolver overload | Fetches stall or time out | Local DNS cache per shard, TTL floor, negative cache | DNS latency, cache hit rate |
| Trap host | Budget wasted on junk URLs | Depth and volume caps, template detection | URLs per template, duplicate rate per host |
| Robots fetch fails | Crawler may violate rules | Keep last good copy, disallow when none exists | Robots error rate by host |
| Bloom filter fills up | False positive rate rises | Rebuild from the URL table | Estimated fill ratio |
| Link router backlog | Discovery slows | Disk spill, backpressure to parsers | Router queue depth |
| Hot host or hot shard | Uneven load | Path-prefix split, virtual nodes | Per-shard CPU and queue length |

Top-level dashboards show pages/s, bandwidth, the fraction of the corpus recrawled in the last 24 hours, freshness, and the 304 rate.

## Follow-ups

**Follow-ups:** These are strong answers to each follow-up in the record.

1. **Bottleneck for a 24-hour recrawl:** The fetch rate is about 231,000 pages/s, which needs about 46 Gbit/s on the wire and about 70 Gbit/s with headroom. The first real bottleneck is network bandwidth, so I would plan egress per data center and place fetchers near the regions they crawl. The second is DNS, because 231,000 lookups per second would overload any resolver and add tens of milliseconds to each fetch. A dedicated DNS cache on each shard, keyed by host and sharded the same way as the frontier, cuts lookups to about 5,800 per second plus refreshes. The third limit is politeness, which caps how fast the largest hosts can be crawled no matter how much hardware the crawler has.
2. **How DNS caching, sharding and backpressure interact:** Host sharding puts the DNS entry, robots entry and politeness state on the same node, so the cache hit rate stays high and no lookup crosses the network. Backpressure flows backward through the loop. When parsers fall behind, fetchers slow down, then the frontier stops refilling back queues, then the link router spills to disk. If DNS latency rises, the fetcher has fewer ready hosts, which reduces load on the resolver instead of adding retries.
3. **Bloom filter error budget:** At 0.1 percent false positives, about 1 new URL in 1,000 is skipped. For 1 billion new URLs a day, that is about 1 million skipped pages. I would accept this for ordinary hosts and use an exact seen set for important domains and for sitemap URLs. I would also measure the real rate by sampling skipped URLs and checking them against the exact URL table.
4. **Avoiding unchanged downloads:** Each URL row stores the ETag and Last-Modified values from the last fetch. A revisit sends If-None-Match and If-Modified-Since headers, and a 304 response costs only a few hundred bytes. If half of revisits return 304, average wire traffic drops by about half, from 46 Gbit/s to about 23 Gbit/s. For origins without these headers, the content hash still detects that nothing changed, so the indexer gets no duplicate event.
5. **Where state is persisted:** URL and host tables live in a replicated key-value store. The frontier has periodic checkpoints and a write-ahead log. The Bloom filter is snapshotted with each checkpoint. Documents live in replicated blob storage keyed by content hash.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:** The candidate shows these behaviors.

- The candidate treats the frontier as a scheduler with two goals and walks through a concrete politeness trace.
- The candidate does the 24-hour arithmetic out loud and names bandwidth, DNS and per-host politeness as separate limits.
- The candidate admits the Bloom filter's false positive cost, gives a number, and offers an exact fallback.
- The candidate explains why host sharding makes politeness local and why content dedup must be sharded by fingerprint.
- The candidate keeps host timing in the checkpoint so recovery never causes a burst.
- An L5 candidate also frames revisit scheduling as a budgeted prediction problem with labels, a baseline and online freshness metrics.
