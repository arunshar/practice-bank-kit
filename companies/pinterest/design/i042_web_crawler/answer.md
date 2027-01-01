# i042: Design a web crawler (45-minute answer)

Spend about 5 minutes on scope and scale, 10 on the main loop, 20 on deep dives and the rest on follow-ups. The report gives no numbers, so every number here comes from the Assumptions in `question.md`.

## Clarify

**Clarify:** I would ask these questions first, and I would state the default when the interviewer has no preference.

| Question | Default | Why it matters |
|---|---|---|
| Who uses the pages? | Search, link previews and content understanding | It decides what we store and how fresh it must be. |
| How many pages, and how fast? | 5 billion fetches in 30 days | It sets the size of every component. |
| Do we crawl once or keep pages fresh? | Keep them fresh | It adds a revisit schedule. |
| Is it HTML only? | Yes | Images add bandwidth, and JavaScript adds CPU. |
| How strict is politeness? | It is a hard rule | It decides how we shard. |

**Functional requirements:**

- The crawler takes seed URLs, downloads pages, extracts links and stores the content.
- It obeys robots.txt and limits the request rate for each host.
- It avoids fetching the same URL twice by accident, and it detects repeated content.
- It visits known pages again on a schedule.

**Non-functional requirements:** The system must scale by adding machines. It must survive the loss of a machine without losing its queue or overloading a site.

**Out of scope:** Ranking, search serving and login-protected pages are out of scope.

## Scale

**Scale:** A 30-day month has 2,592,000 seconds.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average fetch rate | 5 × 10^9 ÷ 2,592,000 s | about 1,930 pages/s |
| Planned peak at 2× | 1,930 × 2 | about 3,900 pages/s |
| Average download traffic | 1,930 × 25 KB × 8 | about 0.39 Gbit/s |
| Peak download traffic | 0.39 × 2 | about 0.8 Gbit/s |
| One compressed copy of the pages | 5 × 10^9 × 25 KB | about 125 TB |
| Storage with 3 replicas | 125 TB × 3 | about 375 TB |
| URL records at 200 bytes | 25 × 10^9 × 200 B | about 5 TB, or 15 TB with 3 replicas |
| Links found at 50 per page | 1,930 × 50 | about 96,000 links/s |
| Hosts active at peak | 3,900 × (0.5 s fetch + 1 s wait) | about 5,900 hosts |
| Open requests at peak | 3,900 × 0.5 s | about 1,950 |
| Crawl nodes at 500 pages/s each | 3,900 ÷ 500 | 8, so I plan 16 for failures and growth |

These numbers lead to three conclusions:

1. **Bandwidth:** This is not the hard part. Less than 1 Gbit/s is small for 16 machines.
2. **Links:** They are the busiest stream. The system handles about 50 link checks for every page that it fetches.
3. **Politeness:** It limits large sites. One host allows at most 2,592,000 ÷ 1.5 s, or about 1.7 million fetches a month. More machines cannot change that limit.

## API

**API:** Operators and other services use a small interface. Workers use internal calls.

```text
POST /v1/seeds              {urls[], source, priority}      -> {accepted, rejected[]}
GET  /v1/pages?url=...      -> {status, last_fetch, content_ref, canonical_url}
PUT  /v1/hosts/{host}/rule  {delay_ms, daily_budget, blocked}

Internal calls:
LeaseHost(worker_id)                 -> {host, urls[], robots, lease_until, token}
CompleteFetch(url, token, status, etag, last_modified, content_ref, links_ref)
Event PageStored {url, content_hash, content_ref, fetched_at, changed}
```

`LeaseHost` returns a batch for one host, not a single URL. The worker can then reuse one connection, one DNS answer and one copy of the robots rules. `PageStored` tells consumers about new content, so they do not poll the crawler.

## Data model

**Data model:** The key of each store follows its most common lookup.

| Store | Key | Main fields | Sharded by |
|---|---|---|---|
| URL table | site + URL hash | URL, status, depth, priority, next_fetch, etag, last_modified, content_hash, change history | site |
| Host table | scheme + host + port | robots rules, robots expiry, delay, next_allowed, error count, daily budget | site |
| Seen set | 64-bit URL hash | presence | site |
| Content index | 128-bit content hash | canonical URL, content_ref | content hash |
| Near-copy index | part of a 64-bit SimHash | full SimHash, page id | SimHash part |
| Page store | 128-bit hash of the raw HTML bytes | compressed HTML and headers | raw bytes hash |

The first three stores are sharded by site, which means the registered domain. All politeness state for a site then sits in one place. The content index is sharded by the content hash and the page store by the raw bytes hash, because copies can appear on different sites.

**URL cleanup:** The system cleans each URL before it hashes it. It lowercases the scheme and host, resolves relative paths, and removes the fragment and default port. It also removes known tracking parameters. It keeps unknown parameters, because removing a meaningful one would hide a real page.

## Architecture

**Architecture:** The crawler is a loop. Each shard owns a group of sites, and each worker node runs many shards.

```text
 seeds, sitemaps                          revisit scheduler
        |                                         |
        v                                         v
 +-------------+    +----------+    +---------------------------+
 | URL cleanup |--->| seen set |--->| frontier                  |
 | and filters |new | (exact)  |    | priority queues           |
 +-------------+    +----------+    | -> one queue per host     |
        ^                           | -> heap on next_allowed   |
        |                           +---------------------------+
        |                                         | host lease
        |                                         v
        |                 robots, DNS ---> +-------------+
        |                 caches           |  fetchers   |---> public web
        |                                  +-------------+
        |                                         | raw page
        |                                         v
 +-------------+                           +-------------+
 | link router |<------- links ------------|   parsers   |
 | (by site)   |                           +-------------+
 +-------------+                                  | text, hashes
                                                  v
                     page store <--- content dedup ---> PageStored event

 Shard control: lease service, URL and host tables, frontier log
```

One URL moves through these steps:

1. The router sends the URL to the shard that owns its site.
2. The shard cleans the URL, applies trap rules and checks the seen set. It drops a known URL.
3. A new URL gets a row in the URL table and a place in the frontier.
4. A fetcher leases a host whose wait time has passed. It checks the robots rules and resolves the address.
5. The fetcher downloads the page with a size limit and a timeout. It sends the saved ETag when it has one.
6. The parser extracts text and links. The dedup step compares the content with stored pages.
7. The system writes the page, then updates the URL row together with the outgoing link batch and the `PageStored` event. It marks the work as complete last.

**Write order:** The order in step 7 matters. A crash before the last write causes a second fetch and loses no data. A hash of the raw HTML bytes is the key of the page store, so an identical second copy overwrites itself. The seen set absorbs links that are sent twice, and consumers ignore an event with a content hash that they already hold for that URL.

## Deep dives

**Deep dives:** I would offer these three and let the interviewer choose the order.

### Deep dive 1: the frontier and politeness

The frontier decides what to fetch next. It has two goals that conflict. It should fetch important pages first, and it must not send too many requests to one site. A single queue fails, because one large site can fill the front of it.

I use two levels:

- **Priority queues:** Three queues hold high, medium and low priority URLs. The selector takes from them with weights such as 6, 3 and 1, so low priority work still moves.
- **Host queues:** Each active host has its own queue. A heap orders the hosts by the earliest time of the next allowed request.

Only the head of the frontier stays in memory. The rest stays in the URL table, and each shard loads more when a host queue runs low. A cap on loaded URLs per host stops one site from using all the memory.

This trace assumes that each fetch takes 0.2 s:

| Time | Action | Next allowed time for that host |
|---|---|---|
| 0.0 s | Fetch a1, b1 and c1 | A at 1.2 s, B at 5.2 s, C at 0.7 s |
| 0.7 s | Fetch c2 | C at 1.4 s |
| 1.2 s | Fetch a2 | A at 2.4 s |
| 1.4 s | Fetch c3 | C at 2.1 s |
| 5.2 s | Fetch b2 | B at 10.4 s |

Host A uses the default wait of 1 s, and B asks for 5 s. Host C has a wait of 0.5 s, because its owner agreed to a faster rate and an operator set a rule for it. A and B have two waiting URLs each, and C has three. URL b2 has high priority, but it still waits. Priority chooses among hosts that are ready, and politeness decides which hosts are ready.

**Adaptive delay:** The delay grows when a site slows down or returns 429 or 503. The crawler obeys a Retry-After header. Many small hosts can share one server, so a small shared limiter also caps requests for IP addresses that serve many hosts. Shards ask it for permits in small batches, and they skip it for all other addresses.

**Robots rules:**

- A 200 response replaces the cached rules for up to 24 hours.
- A 404 response means that the site has no rules, so crawling is allowed.
- A 429, a 5xx or a timeout counts as a temporary failure. The crawler uses the last good copy for a limited time. It stops crawling the site when it has no copy.

Batching also saves robots requests. If the average host is active on five days a month, the cost is 50 million × 5 ÷ 2,592,000 s, or about 96 requests per second. Refreshing every host daily would cost about 580 per second, which is 30 percent of the page traffic.

### Deep dive 2: duplicate URLs and duplicate content

**Seen URLs:** The common suggestion is a Bloom filter, which is a compact set that can wrongly report a new item as seen. I would first check whether an exact set fits.

| Option | Arithmetic for 25 billion URLs | Memory | Error |
|---|---|---|---|
| Exact set of 64-bit hashes | 25 × 10^9 × 8 B ÷ 0.7 load | about 286 GB, or 18 GB per node | Practically none |
| Bloom filter at 0.1 percent | 25 × 10^9 × 14.4 bits ÷ 8 | about 45 GB, or 3 GB per node | About 1 new URL in 1,000 is skipped |

I choose the exact set, because 18 GB per node is affordable and no page is lost. The chance that a new URL matches an old hash by accident is about 25 × 10^9 ÷ 2^64, or roughly 1 in 700 million. The Bloom filter becomes the better choice at ten times this size. A small cache in each parser removes repeated links, such as menus, before they reach the network.

**Exact copies:** The parser hashes the cleaned text with a 128-bit hash. A match means that the new URL is another name for a stored page. Pages with empty or very short text skip this check, because many unrelated pages can share such a text. Pages that need JavaScript are one example. A 64-bit hash is too short here. With 5 billion pages, the expected number of accidental matches is n² ÷ 2^65, or about 0.7, and a match would hide a real page.

**Near copies:** Pages often differ only in a date or an advertisement. SimHash gives similar texts similar 64-bit values, and I treat a difference of at most 3 bits as a near copy.

The index must avoid comparing every pair. I split the 64 bits into 5 parts. Three changed bits can touch at most 3 parts, so at least 2 parts still match exactly. I build one table for each pair of parts, which gives 10 tables. Each key has at least 25 bits, so a lookup finds about 5 × 10^9 ÷ 2^25, or 150 candidates per table.

The simpler split into 4 parts of 16 bits also finds every match. It returns about 76,000 candidates per table, which is too slow at this size. The cost of 10 tables with 16 bytes per entry is about 800 GB on disk.

A near copy keeps its own URL row and points to a main page. I do not delete it, because the match can be wrong and the page can change later. Very short pages skip this step, because their SimHash values are not reliable.

### Deep dive 3: distribution and recovery

**Sharding:** I create 1,024 shards and map each site to one shard by hash. A lease service maps shards to the 16 nodes. This gives 64 shards per node, and a failed node's shards spread across the others.

Sharding by site keeps the wait time, robots rules and queue on one node. The crawler then needs no lock across machines for most requests. The limiter for shared IP addresses is the one exception. The cost is uneven load, because a few sites are very large. Politeness already limits the fetch rate of a large site. If its storage is too large, I split its URL rows by path and keep one owner for its request rate.

**Node failure:** Each shard has an owner with a lease and a token that increases with every new owner.

1. The old owner stops sending requests when it cannot renew its lease. It stops before the lease ends, so that clock differences are safe.
2. The new owner waits until the lease has ended. It loads the URL rows, the host rows and the frontier log.
3. The new owner waits one full delay before its first request to each host. A restart then causes no burst.
4. The tables reject writes that carry an old token.

The token protects our tables, but it cannot stop an old worker from calling a public site. That is why the old owner must stop itself.

**Backpressure:** Each stage has a queue with a limit. When parsers fall behind, fetchers stop taking leases. When the link router falls behind, it writes batches to disk. The crawl slows down and no work is lost.

### Short note on revisits

**Revisits:** The scheduler gives each page a next fetch time. A simple rule halves the interval after a change and grows it by half after no change, within limits of 1 hour and 90 days.

A better version estimates a change rate λ for each page. The chance that the page changed after time t is 1 − e^(−λt). The score multiplies that chance by the importance of the page. Pages that change on every visit need a cap, because we can never keep them fresh. I would start with the simple rule and compare the two on past data.

### Short note on traps

**Traps:** No single test finds every trap, so I combine limits.

- Each host has a daily budget, and each URL has limits on length and depth.
- The crawler replaces numbers and dates in a URL with a placeholder to get a pattern. It caps each pattern and lowers the cap when most of its pages are near copies.
- Redirect chains stop after 5 steps. Each step passes through the same host queue and robots check.

## Trade-offs

**Trade-offs:** These choices have real alternatives.

| Choice | Alternative | Reason |
|---|---|---|
| Shard by site | Shard by URL hash | A URL hash balances load better, but each request then needs a shared rate limiter. |
| Exact seen set | Bloom filter | The exact set fits in memory today and loses no pages. |
| May fetch twice after a failure | Try to fetch exactly once | An outside site cannot join our transaction, so a safe repeat is simpler. |
| Store the full HTML | Store only the text | Full HTML uses more space, but we can parse it again without another visit. |
| Strict politeness | Faster coverage | Harm to a site can lead to blocks and complaints, so large sites get a longer cycle. |
| Custom frontier over a table | A plain message queue | A queue is easy to run, but it cannot hold a separate wait time for millions of hosts. |

## Failure modes and monitoring

**Failure modes and monitoring:** I would watch the health of the crawler and its effect on other sites.

| Failure | Mitigation | Signal |
|---|---|---|
| A worker node dies | Lease expiry, new owner and log replay | Shards without an owner, pages/s per shard |
| We overload a site | Adaptive delay and a block switch for each host | 429 and 503 rate by host, complaints |
| DNS is slow | Local cache, host batches and a second resolver | DNS latency and cache hit rate |
| A trap uses the budget | Host and pattern caps | Near-copy rate for each pattern |
| A parser bug drops links | Gradual release and replay from stored HTML | Links per page compared with last week |
| A page crashes the parser | Size limit, timeout and a queue for failed pages | Parser failures by reason |
| The link router falls behind | Disk buffer and backpressure | Age of the oldest batch |

**Main dashboard:** It shows pages per second, success rate, the share of 304 responses, the age of important pages, and new useful pages per 1,000 fetches. The last metric shows whether the crawl is useful, because a trapped crawler can still have a high fetch rate.

**Alerts:** An alert goes to the on-call engineer when any host exceeds its request limit. That event is a bug even when every other graph looks normal.

## Follow-ups

**Follow-ups:** Short answers to the practice questions follow.

1. **Next URL and large sites:** The two-level frontier picks by priority among the hosts that are ready. A cap on loaded URLs and a daily budget limit each large site.
2. **Politeness after a failure:** The old owner stops before its lease ends. The new owner waits for the lease to end, and then waits one full delay for each host.
3. **Seen URLs and copies:** URL cleanup plus an exact set handles repeated URLs. A 128-bit hash handles exact copies, and SimHash handles near copies.
4. **Traps:** Limits on hosts, depth and URL patterns bound the damage. The near-copy rate helps to find the bad pattern.
5. **Revisit time:** The interval adapts to observed changes and page importance. ETag and Last-Modified make an unchanged visit cheap when the site supports them.
6. **Ten times the volume:** The average becomes about 19,300 pages/s and 3.9 Gbit/s, and the plan grows to about 160 nodes. An exact seen set would need about 2.9 TB of memory. I would move to a Bloom filter of about 450 GB and keep exact checks for important sites.
7. **Daily visits to every page:** The rate becomes 5 × 10^9 ÷ 86,400 s, or about 57,900 pages/s. Politeness allows only about 57,600 fetches a day for one host, so larger hosts cannot meet the goal. I would use sitemaps, or ask those sites for a data feed or a higher rate.
8. **JavaScript pages:** I would render only pages whose plain HTML has little text. If 5 percent need it and each takes 5 CPU seconds, the average need is 1,930 × 0.05 × 5, or about 480 cores. The renderer is a separate pool, so slow pages cannot block the main crawl.
9. **Images and product data:** The parser sends image URLs to a second fetch pool with its own budget. The same politeness owner approves those requests. One billion images a month at 200 KB is 200 TB and about 0.6 Gbit/s. Product fields come from structured data in the page, and each value keeps its source and fetch time.
10. **Hostile pages:** The fetcher blocks private and internal addresses after DNS resolution and after every redirect. It connects to the address that it checked, so a changed DNS answer cannot get past the check. Parsers run in a sandbox with limits on size, time and decompressed bytes.

## What a strong answer shows at each level

**What a strong answer shows at each level:** The report has no level tag, so this guide is the bank's own judgment.

- **Mid level:** The candidate draws the full loop, estimates the fetch rate and explains robots rules, per-host waits and URL dedup. The design has no single machine that holds the whole queue.
- **Senior:** The candidate explains why sharding by site makes politeness simple. The candidate covers node failure, write order and traps without prompts, and uses the arithmetic to choose between an exact set and a Bloom filter.
- **Staff:** The candidate connects the crawl budget to product value and defines a metric for useful pages. The candidate also covers cost, the effect on site owners, safe rollout and what must change at ten times the volume.

**Common weak answer:** The candidate lists a queue, workers and a database, and then stays general. Working through one failure or one trace with numbers fixes this.
