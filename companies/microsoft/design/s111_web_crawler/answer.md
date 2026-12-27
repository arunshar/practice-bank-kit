# s111 answer: Distributed web crawler

The source gives the volume, the time limit and the politeness rate. The other numbers are assumptions from `question.md`.

**A plan for 30 minutes:** Spend 3 minutes on scope, 4 on scale, 3 on the interface and data, 7 on the diagram, 10 on politeness and deduplication, and 3 on failures. In a 45-minute round, give the extra time to recovery, traps and scaling.

**Say this first:** "The crawler is a loop. A frontier decides which URL may be fetched now. Fetchers save the raw HTML. Parsers read it, extract links and send new links back. I will shard the frontier by domain, so one owner controls the pace of each domain. A durable record of every URL lets the crawl continue after a failure."

## **Clarify:**

| Question | Default if the interviewer has no preference |
|---|---|
| Is this one pass or a continuous crawl? | It is one pass of 10 billion pages in 5 days. |
| Which content do we keep? | We keep raw HTML and metadata. |
| Do we render JavaScript? | We do not render it in this version. |
| Does the limit apply to a domain or to a host? | It applies to the registered domain, at 1 request per second. |
| Is content deduplication required? | It is optional. I include exact copies and leave near copies for later. |
| May a page be fetched twice after a crash? | Yes, if that is rare and the domain's pace still holds. |
| Who reads the output? | Batch jobs read the stored pages. Building a search index is out of scope. |

**Priority order:** Politeness comes first, durability of the crawl state comes second, and throughput comes third. If the system cannot tell whether a fetch is allowed, it waits.

## **Scale:**

**Fetch rate:**

- 5 days is 5 x 86,400, or 432,000 seconds.
- 10,000,000,000 / 432,000 is about 23,150 pages per second on average.
- With 1.5 times headroom for retries and slow periods, I size for about 35,000 pages per second.
- A rate of 3,000 pages per second would need about 39 days. Say this arithmetic aloud, because an error here changes every later number.

**Politeness:**

- One domain at 1 request per second gives at most 432,000 pages in 5 days.
- The average rate needs at least 23,150 domains that are ready at every moment.
- A slow domain waits longer than 1 second. If the typical gap is 2 seconds, the design peak needs about 70,000 active domains.
- 50 million domains with 200 pages each need 50,000,000 x 200 x 2 / 70,000, or about 286,000 seconds. That fits in 432,000 seconds only if the work is spread well.
- The number of ready domains can therefore limit the crawl before the hardware does.

**Bandwidth:**

- Without compression, the average is 23,150 x 100 KB, or 2.3 GB per second. That is about 18.5 Gbps, and the peak is about 28 Gbps.
- With compression, the average is about 0.58 GB per second, or 4.6 Gbps.

**Fetchers:**

- A node with a 10 Gbps link at 30% use moves 3 Gbps. That is about 3,750 uncompressed pages per second.
- Bandwidth alone then asks for about 7 nodes on average and 10 at peak.
- TLS handshakes, sockets and timeouts also cost CPU and memory. I plan 1,000 pages per second per node, which gives 35 nodes, and I run 45. I would load test one node to replace this guess.
- At 1 second per fetch, the peak holds about 35,000 open requests. Each of the 45 nodes holds about 780, which is easy for asynchronous I/O.

**Parsers:** At 10 ms of CPU per page, the peak needs 35,000 x 0.01, or 350 busy cores. I plan 500 cores and scale on queue lag.

**Links and the seen test:**

- 23,150 pages x 50 links is about 1.16 million links per second, and about 1.75 million at peak.
- 30 billion distinct URLs / 432,000 is about 69,000 new URLs per second.
- A Bloom filter at 0.1% false positives needs about 14.4 bits per URL. For 30 billion URLs that is 54 GB, or about 211 MB on each of 256 shards.

**Storage:**

- HTML takes 10 billion x 25 KB, or 250 TB. Erasure coding at 1.5 times makes it 375 TB.
- URL records take 30 billion x 200 bytes, or 6 TB. Three replicas take 18 TB.

**DNS:** Without a cache, the average is 23,150 lookups per second. First lookups for 50 million domains take only about 116 per second. If 70,000 active domains refresh every 5 minutes, that adds about 233 per second.

## **API:**

The crawler is an internal service, so the public interface is small.

```text
POST /v1/crawls                {seeds[], page_budget, deadline}  -> {crawl_id}
GET  /v1/crawls/{id}           -> {state, fetched, pending, failed}
POST /v1/crawls/{id}/pause     stops new leases at once
PUT  /v1/domains/{d}/policy    {min_gap_ms, page_budget, blocked, reason}
GET  /v1/pages?url=...         -> {status, fetched_at, content_hash, blob_ref}
```

Two internal calls carry the main contract:

```text
Lease(worker_id, capacity)
  -> [{url_id, url, attempt, epoch, start_before}]

Complete(url_id, attempt, epoch, outcome, http_status, blob_ref?, retry_after?)
```

`epoch` grows each time a frontier shard gets a new owner, so the shard can reject a late result. `start_before` is the last moment at which the worker may open the connection.

## **Data model:**

| Store | Key | Main fields | Why |
|---|---|---|---|
| URL table (key-value store) | `(domain, url_hash)` | URL, state, depth, priority, attempt, `next_try_at`, `last_fetched_at`, `content_hash`, `blob_ref` | It is the durable truth for the crawl and the exact answer to "have we seen this URL?" |
| Domain table | `domain` | minimum gap, `next_allowed_at`, page budget used, error streak, health | One shard owner reads and writes it. |
| Robots cache | `(scheme, host, port)` | parsed rules, fetched time, expiry, last good copy | The file is published for each host. |
| Content index | `content_hash` | first URL, blob reference, copy count | It finds exact copies across domains. |
| HTML blobs (object store) | pack file and offset | compressed pages in files of about 64 MB | Packing avoids 10 billion small objects. |
| Fetched log | partition | `url_id`, `blob_ref`, `fetched_at` | It separates fetchers from parsers and allows replay. |

**URL states:** A URL moves through `pending`, `leased`, `fetched` and `parsed`. It can also end as `failed`, `blocked` by robots, or `duplicate`.

**On Azure:** Blob Storage can hold the packs, Cosmos DB can hold the tables, Event Hubs can carry the log, and AKS can run the workers. I would name these only if the interviewer wants products.

## **Architecture:**

```text
   seeds
     |
     v
+-------------+  new URLs   +-------------------------------+
| URL intake  |------------>| Frontier, 256 domain shards   |
| normalize   |             |  - one queue per domain       |
| filter      |             |  - heap by next allowed time  |
| seen test   |             |  - robots rules, page budget  |
+-------------+             +---------------+---------------+
      ^                        lease |      ^ complete
      |                              v      |
      |                     +-------------------------------+
      |                     | Fetchers (network-bound)      |---> DNS cache
      |                     | stream GET with a size limit  |---> the web
      |                     +---------------+---------------+
      |                                     | 1. save raw HTML
      |                                     v
      |                     +-------------------------------+
      |                     | Object store (packed HTML)    |
      |                     +---------------+---------------+
      |                                     | 2. "fetched" event
      |  links                              v
      |                     +-------------------------------+
      +---------------------| Parsers (CPU-bound)           |
                            | content hash, text, links     |
                            +-------------------------------+

 URL table and domain table: durable state behind intake and frontier
```

**The path of one URL:**

1. Intake normalizes the URL, applies the filters, and tests whether it is known.
2. A new URL gets a `pending` row and joins the queue of its domain.
3. The shard pops the domain with the earliest allowed time, checks the robots rules, and leases one URL.
4. The fetcher resolves the name from its cache and streams the page.
5. The fetcher saves the HTML, writes the "fetched" event, and then reports completion. This order means that a crash can cause a repeat but cannot lose a page.
6. A parser reads the HTML, checks the content hash, extracts links and sends them to intake.

**Why two worker pools:** Fetchers wait on the network, and parsers use CPU. Separate pools scale on their own signals. A parser bug also costs nothing at the web side, because the raw HTML is stored and the event can run again.

## **Deep dives:**

### 1. Politeness and the frontier

The frontier answers two questions. It decides which URL is the most useful, and it decides which domain may be contacted now.

- **One owner:** I hash the registered domain to one of 256 shards. One process owns each shard, so it controls the pace without a distributed lock.
- **Timing:** Each shard keeps a min-heap of domains by `next_allowed_at`. The gap is the largest of 1 second, the published crawl delay, and twice the last response time.
- **One at a time:** A domain has at most one open request. A slow server therefore gets less load.
- **Fairness:** Each domain has its own queue and a page budget. A domain with a million links waits in its own queue and does not block others.
- **Backoff:** A 429 or 503 reply increases the gap, and a `Retry-After` header sets the earliest next time.
- **Shared servers:** Many small domains can share one IP address, so I would add a second limit by IP.

**Robots rules:** The crawler reads `robots.txt` before the first page of a host and caches it for at most 24 hours. The file request uses the same domain budget. A 4xx reply means that no rules apply, except that 429 means the crawler must slow down and wait. A 5xx reply or a timeout keeps the last good copy, and with no copy the host waits. `Crawl-delay` is a common extension that is not in the robots standard (RFC 9309), but the problem requires it.

**Is a Redis lock enough?** The simple form is `SET domain:<d> 1 NX PX 1000`, and a fetcher may proceed only if the call succeeds. It is a fair answer in a 30-minute round, and 35,000 calls per second fit a small Redis cluster. I would name three weaknesses:

1. The lock spaces the starts of requests. A page that takes 5 seconds can still have several requests open at once.
2. A worker that fails to get the lock must put the URL back, so a busy domain causes wasted work.
3. A Redis failover can lose a recent lock, which allows one early request.

The domain-sharded frontier avoids all three, because a URL leaves the queue only when its domain is ready. The price is an ownership protocol, which deep dive 3 covers.

**Is a plain queue enough?** SQS gives a visibility timeout and a dead-letter queue, but it has no built-in way to pace each domain at its own rate. A Kafka partition is read in order, so one waiting domain blocks the ones behind it. I use a log for the "fetched" events and a scheduler for the frontier.

### 2. Deduplication

**URL level:**

- Intake lowercases the scheme and host, drops the fragment and default port, resolves relative paths, and removes known tracking parameters.
- The parser first removes repeats within a page. It then sends links in batches to the shard that owns their domain.
- The shard tests a Bloom filter. "Not present" is always right, so the shard inserts the row with a conditional write and then sets the bits.
- "Present" can be wrong for about 0.1% of new URLs. That is about 30 million of 30 billion, and I accept it for ordinary links. Seeds skip the filter and use the table.
- The filter matters at this level. A table lookup for every link would mean about 1.16 million reads per second.

**Content level:**

- The parser computes SHA-256 over the canonical HTML and does a conditional insert in the content index.
- If the hash exists and its first URL is a different one, the URL becomes a `duplicate` that points to the first copy. Its links get a low priority.
- If the first URL is this same URL, the parser is replaying an earlier event and continues as normal. Without this check, a parser that crashed after the insert would mark a unique page as a copy of itself.
- The load is one check per page, or about 23,150 per second. An exact index of 10 billion entries at 48 bytes is 480 GB before replicas, so it fits across shards.

**A trap in the common answer:** Some notes put a Bloom filter at 1% on the content hash and say that an error only misses a duplicate. The error goes the other way. A false positive marks a new page as a copy, so the crawler drops a unique page. At 10 billion pages, 1% could cost up to about 100 million pages. If I use a filter here, I confirm each "present" answer in the exact index.

**Near copies:** A 64-bit SimHash groups pages that differ only in small ways. I would run it as a batch job after the crawl.

### 3. Recovery without a restart

**A fetcher dies:** Its leases expire after about 60 seconds, and the shard gives the URLs to other workers with a higher attempt number. Duplicate results are harmless, because the table keeps one row for each URL.

**A frontier owner dies:** The URL table and domain table hold the durable state. A new owner takes the shard lease with a higher epoch and loads the domains that are due soon.

**Politeness during the change:** An epoch rejects late results, but it cannot recall a request that an old worker is about to send. Three rules close the gap:

1. `start_before` always falls before the end of the owner's lease.
2. The worker checks it just before it connects, with a margin for clock error.
3. The new owner waits for the old lease and the longest fetch timeout to pass.

The domain sees a short pause and never sees double load.

**DNS fails:** DNS can limit the whole crawl, because every new domain needs a lookup and a slow resolver holds connections open.

- Each fetcher node has a local cache, and several resolvers stand behind it with failover.
- A short negative cache stops repeated lookups for a missing name.
- A resolver error parks the whole domain. It does not use up the attempts of each URL.
- During an outage, the crawler can use a recently expired address for a short time.

### 4. Bad pages, bad URLs and repeated failures

**Traps:** Calendars and page numbers can create endless URLs. I limit depth, URL length and repeated path parts. I also turn URLs into templates such as `/cal/{year}/{month}`, and I lower the priority of a template that gives mostly duplicates. The page budget is the final guard.

**Large files:** A HEAD request before each GET would reveal the size, but it uses a second request from a budget of 1 per second. I send one GET, read the headers, and stop the stream if the type is wrong or the body passes 2 MB.

**Retries:** Timeouts and 5xx replies retry with growing delays and random jitter, for example 1 minute, 10 minutes, 1 hour and 6 hours. A 404 or 410 does not retry. After 5 attempts the URL moves to a dead-letter state.

**Human review:** If 1% of 10 billion pages fail, the dead-letter set has 100 million rows. People cannot read them one by one. I group them by domain and error type, and a person reviews the largest groups.

**Safety:** The fetcher rejects private and link-local addresses after it resolves a name, and it checks again after each redirect. Parsers run in a sandbox with limits on time and expanded size.

### 5. For the MLE version of the role

The source tags MLE as well as SWE. The crawl itself is a systems problem, so I would raise machine learning only where it helps.

- **Framing:** Predict the value of a URL before fetching it, and use the score as its priority.
- **Labels:** A fetched page is useful if it is unique, has enough text and passes a quality check.
- **Features:** The model uses domain history, depth, URL template, inlink count and anchor text.
- **Baseline:** The baseline is breadth-first order with a page budget for each domain.
- **Model:** A small gradient-boosted tree scores new URLs in batches.
- **Offline metric:** I measure the share of useful pages in the top part of the ranking, on domains held out from training.
- **Online metric:** I measure useful pages per 1,000 fetches in a test on a share of domains.
- **Serving:** Intake attaches the score when it inserts the row. If the scorer fails, the baseline order applies.
- **Feedback loop:** The crawler sees labels only for pages it fetched, so I reserve about 5% of fetches for random exploration.
- **Safety:** The score can never change the robots rules or the pace of a domain.

## **Trade-offs:**

| Choice | Alternative | Why I choose it | Cost |
|---|---|---|---|
| Shard the frontier by domain | Shard by URL hash with a Redis lock | One owner sets the pace, and no worker waits on a lock. | Large domains make some shards uneven. |
| Separate fetchers and parsers | One worker does both | Each pool scales alone, and parsing can run again. | It adds a log and more storage traffic. |
| Bloom filter for URLs | Exact lookup for every link | It removes about a million reads per second. | It skips about 0.1% of new URLs. |
| Exact index for content | Bloom filter alone | It never drops a unique page by mistake. | It needs hundreds of gigabytes. |
| At-least-once with idempotent writes | Exactly-once processing | It is simpler, and repeats do not harm our data. | A few pages are fetched twice. |
| One GET with a size limit | HEAD and then GET | It saves half of the domain's budget. | It wastes a few bytes on wrong types. |
| Strict pace for each domain | Faster crawl of large domains | We must not harm a site. | A domain gives at most 432,000 pages in 5 days. |

**What I leave out in 30 minutes:** I leave out near copies, browser rendering, the ranking model and several regions. I name them so the interviewer can choose one.

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| A fetcher stops | Its leases expire, and other workers take the URLs. |
| A frontier owner stops | A new owner waits out the old lease and loads state from the tables. |
| Parsers fall behind | The log holds the backlog. The frontier slows down if the lag threatens the retention time. |
| DNS is slow or down | Cached names continue, affected domains are parked, and other resolvers take over. |
| The object store rejects writes | Leasing stops, because a page we cannot save wastes the site's budget. |
| One page crashes the parser | After 3 attempts the event goes to a dead-letter queue, and the HTML stays stored. |
| A bad parser is released | We fix the code and replay events without fetching again. |
| Few domains are ready late in the crawl | We discover new domains earlier and rank them higher. More machines would not help. |
| A bad pace setting is released | Changes go to a few domains first, and a pause switch stops all leases. |

**Metrics to watch:**

- **Progress:** The team compares pages fetched with the 5-day plan. The plan needs about 2 billion pages per day.
- **Politeness:** The team tracks the smallest gap per domain and the rate of 429 and 503 replies. Any gap below the limit pages the on-call engineer.
- **Frontier:** The team tracks ready domains, pending URLs and the busiest shard. Too few ready domains explains a slow crawl better than CPU does.
- **Useful work:** The team tracks the share of fetches that gave a unique page. A sudden fall often means a trap.
- **Pipeline:** The team tracks parser lag, DNS latency, DNS cache hits, retry counts and dead-letter counts by error type.

## **Follow-ups:**

1. **Why do you separate fetchers from parsers?** One waits on the network and the other uses CPU, so they need different machine counts. A parser crash also cannot lose a page that is already stored.
2. **Is a Redis lock enough for politeness?** It works for a first version. It spaces only the starts of requests, wastes work on busy domains, and can fail during a failover. A frontier with one owner per domain fixes these problems.
3. **What does a Bloom filter error cost?** For URLs, it skips a new URL. For content, it drops a unique page. I accept the first at 0.1%, and I confirm the second in an exact index.
4. **How many pages per second and how many machines?** The average is about 23,150 and the design peak is about 35,000. Bandwidth alone needs about 10 nodes at peak. I plan 45 because of connection costs and spare capacity.
5. **Why is DNS a hidden bottleneck?** Each new domain needs a lookup, and a slow answer holds a connection slot. Caches, several resolvers and parking by domain keep the rest of the crawl moving.
6. **How do you escape traps?** I use limits on depth and length, URL templates, duplicate rates and a page budget for each domain.
7. **What happens to a URL that keeps failing?** It retries with growing delays, and after 5 attempts it moves to a dead-letter state. People review groups of failures.
8. **How do you stop one domain from starving others?** Each domain has its own queue, and the heap picks domains by allowed time. A waiting domain takes no worker.
9. **How do you keep pages fresh?** I store the ETag and the modified time, and I send conditional requests. The interval halves after a real change and grows by half after no change. Revisits share the domain budget with new pages, so I rank both by value.

## **What a strong answer shows at each level:**

The source does not tag a level. These bars are the judgment of this bank.

- **SDE II:** The candidate draws the four stages in order: frontier, fetcher, blob store and parser. The candidate keeps a pace for each domain, removes duplicate URLs, and retries failures with a limit.
- **Senior:** The candidate gets about 23,150 pages per second from the prompt and sizes the parts from it. The candidate shards by domain, explains the limits of a Redis lock, and states what a Bloom filter error costs. The crawl continues after any worker fails.
- **Principal:** The candidate sees that ready domains limit the crawl and plans discovery around that fact. The candidate protects politeness during an ownership change, plans safe rollout and a stop switch, and says which parts to build first.

**Common mistakes:** Candidates often use one global queue, skip the arithmetic, or treat 1 request per second as a global limit. Others spend the whole slot on storage and never reach politeness.
