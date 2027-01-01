# m088 answer: Distributed web crawler or flight price aggregator

The source gives 1 billion URLs per day, 10 KB per page and 10 TB of new content per day. All other volumes are assumptions from `question.md`. The main answer covers the general crawler. A later section covers the flight form.

**A plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the interface and data, 10 on the architecture, 15 on two deep dives, and 5 on failures. A candidate in a different reported design round (a Twitter-style prompt) was told that the discussion was broad and not narrowed down, so state early what you leave out.

## **Clarify:**

Ask these questions, and say the default you will use if the interviewer has no preference.

| Question | Default |
|---|---|
| Is this an open web crawl or a fixed list of sources? | It is an open web crawl. |
| How many pages per day? | It fetches 1 billion pages per day, as the source states. |
| Which content types are needed? | It stores HTML and metadata only. |
| How fresh must pages be? | Important pages take under one hour, and the average page takes about 50 days. |
| Who reads the output? | Internal teams read it in batches or as a stream of changes. |
| What limits apply to each site? | The crawler follows `robots.txt` and sends one request per second per host. |

**Functional requirements:**

1. Accept seed addresses and site maps.
2. Fetch pages, extract links and add new addresses.
3. Store content, and tell consumers when it changes.
4. Revisit pages on a schedule that fits how often they change.

**Quality requirements, in order:**

1. The crawler must never overload a site, even during a failure on our side.
2. It must not lose addresses or stored pages.
3. It must scale by adding machines.
4. It should spend its limited fetches on useful pages.

I choose politeness over throughput. If the system cannot tell whether a fetch is allowed, it waits.

## **Scale:**

**Fetch rate:**

- One day is 86,400 seconds.
- 1,000,000,000 / 86,400 is about 11,600 pages per second on average.
- The peak is twice that, or about 23,100 pages per second.

**Bandwidth:**

- The average is 11,600 x 10 KB, or about 116 MB per second. That is about 0.9 Gbps, and the peak is about 1.9 Gbps.
- The figure of 10 KB may describe compressed pages. If pages arrive without compression, they can be several times larger, so I ask and provision at least 10 Gbps.

**Fetchers:**

- An average fetch takes about 1 second, so the peak needs about 23,100 open fetches at a time.
- One asynchronous worker can hold about 1,000 open fetches. That gives 24 workers, and I run 60 across several zones for headroom.
- Parsing takes about 10 ms of CPU per page. At peak that is 23,100 x 0.01, or about 231 busy cores.

**Politeness limit:**

- At one request per second per host, a peak of 23,100 fetches per second needs at least 23,100 different hosts ready at every moment.
- That is the best case. Deep dive 2 starts the delay when a fetch finishes, so a host with a 1-second response gives one page every 2 seconds. The peak then needs about 46,300 active hosts.
- One host can give at most 86,400 pages per day. A site with 10 million pages needs at least 116 days at the default rate.
- Host diversity therefore limits the crawler before hardware does. This result drives the frontier design.

**Links and the seen test:**

- 1 billion pages x 50 links is 50 billion links per day. That is about 579,000 per second on average and 1,157,000 at peak.
- Only about 200 million are new, which is about 2,300 new addresses per second. About 99.6% of the lookups find a known address.
- A Bloom filter with 10 bits per address needs 50 billion x 10 / 8, or 62.5 GB. Its false positive rate is about 1%.

**Storage:**

- Content takes 1 billion x 10 KB, or 10 TB per day. That is 300 TB in 30 days.
- 90 days with erasure coding at 1.5x take 300 x 3 x 1.5, or about 1.35 PB.
- Address records take 50 billion x 200 bytes, or 10 TB. Three replicas take 30 TB.

**Frontier shards:** With 256 shards, each one sends about 90 fetches per second at peak and checks about 4,500 links per second at peak. Each shard holds about 244 MB of the Bloom filter.

**Rendering:** If 5% of pages need a browser, that is about 580 pages per second on average. At 5 seconds each, about 2,900 browsers are open on average and about 5,800 at peak. At an assumed 30 browsers per machine, the peak needs about 193 machines. Rendering costs far more per page than fetching, so it has its own pool and budget.

## **API:**

The crawler is an internal service, so the interface is small.

```text
POST /v1/seeds
  {urls[], source, priority_hint}             -> {accepted, rejected[]}

GET  /v1/pages?url=...&at=<time, optional>
  -> {canonical_url, fetched_at, http_status, content_ref, content_hash}

GET  /v1/changes?cursor=...&limit=...
  -> {events: [{url_id, version, change_type, fetched_at}], next_cursor}

PUT  /v1/hosts/{host}/policy                  (operators only)
  {max_rps, max_parallel, blocked, reason}

POST /v1/recrawl
  {urls[], deadline, idempotency_key}         -> {request_id}
```

The internal calls between the frontier and the fetchers are more important:

```text
LeaseFetches(worker_id, capacity)
  -> [{task_id, url, ip_hint, etag, last_modified, attempt, epoch, start_before}]

CompleteFetch(task_id, attempt, epoch, outcome, retry_after?)
```

`start_before` is the last moment when the worker may start the request. A late worker drops the task. `epoch` is a number that grows each time a shard gets a new owner.

## **Data model:**

| Store | Key | Main fields | Reason |
|---|---|---|---|
| URL table, distributed key-value store | `(host_shard, host, url_hash)` | canonical URL, state, priority, `next_fetch_at`, change interval, ETag, last content hash, error count | Writes are heavy, and access is by key. |
| Due index, same store | `(host_shard, time_bucket, priority, url_hash)` | host, reference to the URL | A shard loads the work for the next hour with a range scan. |
| Host table | `host` | `robots.txt` body and expiry, rate, parallel limit, `next_allowed_at`, health | One owner reads and updates it. |
| Page versions | `(url_hash, fetched_at)` | status, headers, content hash, blob reference, duplicate group | It supports history and the latest version. |
| Content blobs, object store | content hash | compressed body, packed into large files | Large files avoid billions of small objects. Deep dive 8 defends this choice. |
| Policies, batch tasks | ids | host policies set by operators, task graphs, attempts | A relational database. The data is small and needs transactions. |
| Event log | partition by host shard | fetched, parsed, changed | It separates stages and allows replay. |

**Memory for the due index:** One hour of work is 11,600 x 3,600, or about 42 million addresses. At 200 bytes each, that is about 8.3 GB across all shards. The rest stays on disk.

**Write order:** A worker writes the blob first, then the page version, and then the event. A failure between steps can leave an unused blob, and a cleanup job removes it. A reader never sees a version that points to a missing blob.

## **Architecture:**

```text
 seeds, site maps
        |
        v
 +--------------+   new URLs    +---------------------------+
 | URL intake   |-------------->| Frontier shards (256)     |
 | normalize,   |               | front queues: priority    |
 | filter, seen |               | back queues: one per host |
 +--------------+               | heap: next allowed time   |
        ^                       +-------------+-------------+
        |                                     | leases
        | links                               v
        |                       +---------------------------+
        |                       | Fetchers                  |--> public web
        |                       | DNS cache, IP limiter     |
        |                       +-------------+-------------+
        |                                     | body
        |                                     v
        |                       +---------------------------+
        |                       | Object store + versions   |
        |                       +-------------+-------------+
        |                                     | "fetched" event
        |                                     v
        |                       +---------------------------+
        +-----------------------| Parse, dedupe, classify   |--> render pool
                                +-------------+-------------+
                                              | "changed" event
                                              v
                                 consumers, recrawl planner
```

**The path of one page:**

1. The frontier shard that owns the host picks the host when its next allowed time arrives.
2. The shard leases one address to a fetcher.
3. The fetcher checks the deadline and the IP limit, and then sends a conditional request.
4. The fetcher stores the body, records the version and emits an event.
5. The parser extracts links and computes hashes. It sends the page to the render pool if the HTML holds little text.
6. The intake service normalizes each link, tests whether it is known, and adds new ones to the right shard.
7. The planner sets the next visit time from the result.

## **Deep dives:**

### 1. URL frontier

The frontier answers two separate questions. The first is which page matters most, and the second is which host may be contacted now.

- **Front queues:** Each shard has several priority levels. The priority combines link importance, how often the page changes, and consumer requests. A weighted pick gives low levels some share, so they do not starve. This matches the source, which wants a priority queue per domain plus a global rank by importance.
- **Importance:** The source suggests a light form of PageRank. A full link graph has about 50 billion x 50 = 2.5 trillion links, so I compute the rank on the graph of hosts once per day. A page then starts from the rank of its host and gains from its own links.
- **Back queues:** Each active host has one queue. A min-heap holds hosts by their next allowed time.
- **Dispatch:** The shard pops the earliest host, leases one address, and puts the host back after the result. The heap costs O(log H) per step for H active hosts.
- **Fair share:** Each host has a cap on waiting addresses in memory and a daily page budget. One large site cannot fill a shard.

**Partition choice:** I partition by a hash of the host. One owner then controls the rate for that host without a distributed lock. The cost is skew, because a few hosts have a huge number of links. The dispatch rate for a large host is still low, so only its link checks are hot. I split the seen test for those hosts by URL hash, and I keep a single owner for dispatch.

**Hot shards:** The source expects this part from E5 and above. Suppose one host receives 5% of all links. That is about 29,000 checks per second, while an average shard has about 2,300. The load is about 13 times too high for one shard.

1. **Detect it:** I track checks per second, queue age and memory for each shard and for its largest hosts.
2. **Split the seen test:** The checks for this host go to 16 sub-shards by URL hash, which gives about 1,800 checks per second each.
3. **Remove repeats early:** Most links to a large host are the same menu and footer links. Each parser keeps a small cache of addresses that it saw recently and sends only the others.
4. **Move small shards:** There are more shards than machines, for example 256 shards on 32 machines. A busy machine gives away whole shards, and the lease rules of deep dive 2 keep politeness safe during the move.
5. **Keep the limit in one place:** Dispatch for the host stays with one owner, because one request per second is easy for it.

**The E4 version:** One master holds the frontier in a database, and a pool of workers asks it for work. It is a correct first design, and the source accepts it at E4. Workers can ask for 100 addresses per call, so leasing is not the first limit. The link checks are the limit, because I do not expect one database to handle 579,000 of them per second. I would also name the single point of failure and the next step, which is to split the master by host.

### 2. Politeness and ownership

- **Published rules:** The crawler fetches `robots.txt` before any page and caches it for up to 24 hours. A normal "not found" reply means that no rules exist. A server error means that the crawler stops for that host until it can read the file.
- **Rate:** The next allowed time is the finish time plus the larger of the host delay and a multiple of the last response time. A slow site then gets less load.
- **Backoff:** After a 429 or 503 reply, the whole host waits. The wait doubles with each further failure, from 1 second up to a limit such as 1 hour, with some random variation. A `Retry-After` header sets the earliest next time. The rate rises again slowly.
- **Shared addresses:** Thousands of small hosts can sit on one IP address. A second limiter by IP protects that server.
- **Identity:** The crawler sends a clear user agent with contact details, so a site owner can reach the team.

**Which errors to retry:**

| Result | Treatment |
|---|---|
| 429 or 503 | Back off for the whole host, and then try again |
| Timeout, DNS failure, other 5xx | Put the address in a retry queue with growing delay, up to 5 attempts |
| 404 or 410 | Mark the page as gone and do not retry. A later sighting can bring it back after a long interval. |
| Bad address, unsupported type, or 5 failed attempts | Move the task to a dead-letter queue with the reason, so a person or a job can inspect it |
| Blocked by `robots.txt` | Do not fetch, and check again when the cached rules expire |

**What happens when an owner fails:** A shard owner holds a lease from a coordination service. A new owner takes a higher epoch and rejects results with an old one. That protects our own data, but it cannot recall a request that an old worker already plans to send. I handle that with time:

1. Every task has a `start_before` deadline that falls before the end of the shard lease.
2. The worker checks the deadline just before it connects, with a margin for clock error.
3. The new owner waits until the old lease and the longest fetch timeout have passed.

The host sees a short pause, and it does not see double load.

### 3. Deduplication at three levels

**Same address:** The intake service lowercases the host, removes the fragment and default port, resolves relative paths, and drops known tracking parameters. It keeps the order of unknown parameters, because changing them can change the page. Learned rules for one host can drop more. If a page names its canonical address, I record it as a hint, and I check that the two pages really match before I join them.

**The seen test:** A Bloom filter gives two answers.

- "Not present" is always correct, so the service does a conditional insert in the URL table. That insert is the final authority when two parsers find the same link. The service sets the filter bits only after the insert succeeds, so a failure between the two steps cannot hide the address.
- "Present" can be wrong. About 1% of the new addresses get this answer by mistake, which is about 2 million of the 200 million new ones each day. That is only about 0.004% of all "present" answers. For ordinary links I accept that loss, because checking every positive would send almost all 579,000 lookups per second to the table.

A lost address would stay lost if the filter never changed. A monthly job rebuilds the filter from the URL table with a new hash seed, so a later sighting can succeed. Seeds, site maps and recrawl requests skip the filter and use the exact table.

**Same content:** I keep two hashes. A SHA-256 hash of the raw body is the blob key, so identical bodies share storage. A second hash covers the normalized HTML, without scripts, comments, extra spaces and session values. It finds the same page with small technical differences, and it is the check that the source describes. The source names SHA-1 for it. I use SHA-256, because attackers can build two different inputs with the same SHA-1 value, and the extra cost is small.

**Almost the same content:** A 64-bit SimHash of the main text gives similar pages similar bits. I call two pages near duplicates when at most 3 bits differ. To find them, I split the 64 bits into 6 blocks. At most 3 blocks can differ, so at least 3 must match exactly. There are 20 ways to choose 3 of 6 blocks, which gives 20 tables with a key of about 32 bits. With 50 billion pages, a key has about 50 billion / 4.3 billion, or 11.6 candidates. The 20 tables give about 233 comparisons per page. I run this as a batch job, because a delay of some hours is fine.

### 4. DAG scheduling

The work has two shapes, and one scheduler does not fit both.

**Work for each page:** Its graph is small and fixed.

```text
robots ok -> fetch -> store -> parse -+-> extract links -> intake
                                      +-> hash and compare -> changed event
                                      +-> render (only if needed) -> parse again
```

I run this graph as event consumers. Each stage reads an event, writes its result under a key made from `(task_id, stage, code_version)`, and then commits its position in the log. A repeated event writes the same key, so a retry is safe. A central workflow record for each stage would add several writes per page at 23,100 pages per second.

**Batch work:** The monthly filter rebuild, link importance scores and near duplicate job have large inputs and real dependencies. A DAG scheduler fits them.

- It stores each task with its state, attempt count and number of unfinished parents.
- When a task succeeds, one transaction marks it done and lowers the count of each child. A task that is already done does not lower the count again.
- A child with a count of zero becomes ready.
- Workers hold leases and send heartbeats. An expired lease returns the task to ready with a new attempt number.
- The scheduler rejects a graph with a cycle when the graph is submitted.
- A failed task retries with growing delay. After the limit, only its descendants are blocked.

### 5. When to visit again

- Each address starts with an interval from its page type and host.
- If the page changed, I halve the interval. If it did not change, I multiply the interval by 1.5. Limits apply at both ends.
- "Changed" means that the main text changed. A new advertisement or clock does not count.
- Conditional requests with an ETag or a modified time can return a short 304 reply, which saves bandwidth. They still use one request from the host budget.
- When a host has more due pages than budget, the planner ranks them by importance x chance of change since the last visit.
- A page that changes on every visit can waste the budget. I cap its share and prefer the site map or a feed when one exists.

### 6. Traps and unsafe content

- **Endless pages:** Calendars and filters can create unlimited addresses. I limit depth, address length, repeated path parts and pages per host. If most new pages under one path are duplicates, that path loses priority.
- **Private networks:** A public name can point to an internal address. The fetcher resolves the name, rejects private and link-local ranges, and connects to the address it checked. It repeats the check after each redirect.
- **Hostile bodies:** The fetcher limits the time, the compressed size and the expanded size. Parsers and browsers run in a sandbox without access to internal services.

### 7. Pages that need JavaScript

The source reports this follow-up, and the expected core is a pool of headless browser workers on more machines. A headless browser is a real browser without a window.

1. **Detect first:** The parser sends a page to the browser pool when the HTML has little text, holds an empty root element, or comes from a host that needed rendering before. The result of this test is stored per host and path, so later visits skip the plain attempt.
2. **Separate pool:** The browser workers have their own queue and their own machines, because one page holds memory and CPU for seconds. A slow pool then cannot block the plain fetchers. The estimate above gives about 193 machines at peak for 5% of pages. If every page needed a browser, it would be about 3,860 machines.
3. **Politeness:** One page can trigger many requests for scripts and data. Shared script files come from a cache, and images, fonts and video are blocked. The requests that still reach the host count against its budget. A page with 5 of them uses at least 5 seconds of budget at the default rate, so hosts that need rendering are crawled more slowly.
4. **When is the page done:** I wait until the network is quiet for a short time, with a hard limit such as 15 seconds. I store the final HTML and mark it as rendered.
5. **Safety:** Each page runs in a fresh browser profile inside a sandbox, without access to internal networks.
6. **Priority:** When the pool is full, important pages go first, and the others keep their plain HTML version.

### 8. Storing the HTML: HBase, Cassandra or an object store

The source puts the HTML in HBase or Cassandra, large blobs in an object store and metadata in a relational database. It expects a defense of HBase against Cassandra, with write amplification and availability as the two sides. Write amplification is the number of bytes written to disk for each byte of new data.

| Point | HBase | Cassandra |
|---|---|---|
| Ownership of a row | One server owns each key range | Several replicas accept writes, with no single owner |
| When a server fails | Its ranges are unavailable until another server takes them over | Writes continue while enough replicas answer |
| Consistency | Strong for one row, with an atomic check before a write | Chosen per request. A conditional insert needs extra round trips. |
| Access by range | Keys are sorted, so a scan over one host is natural | Good inside one partition, and poor across partitions |
| Write amplification | Both write a log first and later merge sorted files, so each byte is rewritten several times. The merge settings matter more than the product. | Same |

**My choice:** I use an HBase-style store for the URL table and the page versions. The seen test needs an atomic insert, and the planner scans by host. A short outage of one key range is acceptable, because a crawler can wait. If the store had to accept writes in several regions during a network split, I would take Cassandra.

**Why the bodies stay out of it:** Suppose the store keeps 3 replicas and merging rewrites each byte 5 times. Then 10 TB of new HTML per day becomes 10 x 3 x 5 = 150 TB of disk writes per day, or about 1.7 GB per second. Packed files in an object store cost 10 x 1.5 = 15 TB, because they are written once. The store then holds only the version records. At 300 bytes each, these are 0.3 TB per day, or 4.5 TB of disk writes.

**When I would put the HTML in the wide-column store:** A page of 10 KB is small enough for it, and a single system is simpler to run. Consumers that read many single pages at random also get them with one lookup. At a smaller scale I would accept the extra writes.

### 9. The flight price form

**The scale is different:**

- 50,000 routes x 330 dates is 16.5 million route-date keys.
- With 10 sources each, one sweep needs 165 million source queries.
- An hourly sweep would need about 45,800 requests per second.
- The quota is 200 sources x 10, or 2,000 requests per second. That gives 172.8 million requests per day, so one full sweep takes about 23 hours.

An hourly refresh of everything is impossible by a factor of about 23. The quota must go to the keys that users care about.

| Tier | Share of source queries | Refresh | Requests per second |
|---|---|---|---|
| Hot | 1%, or 1.65 million | 1 hour | 458 |
| Warm | 10%, or 16.5 million | 6 hours | 764 |
| Cold | 89%, or 146.85 million | 72 hours | 567 |
| Total | 165 million | | 1,789 |

About 211 requests per second remain for live checks. This is an average across sources, so the planner must apply the budget separately to each source. Round trips multiply the keys, so I fetch them only for popular pairs or on demand.

**What changes in the design:**

| Part | General crawler | Flight prices |
|---|---|---|
| Work item | A URL from a link | `(source, origin, destination, date, cabin, travelers)` |
| Discovery | Links and site maps | A known catalog of routes |
| Priority | Link importance and change | Search demand, price movement and days to departure |
| Politeness key | Host and IP | The contract quota of each source |
| Parser | General HTML | One tested adapter for each source |
| Duplicate check | Hash of the normalized HTML | Hash of the price snapshot, which is the set of offers for one query |
| Output | Page versions | Normalized offers with an age |

**Not only a crawler:** Partner feeds and airline interfaces deliver many fares without any page fetch. They enter the same pipeline after the fetch stage. Crawled pages fill the gaps where no agreement exists and the site allows it.

**Snapshots:** After normalizing, the service hashes the sorted offers of one query. If the hash equals the last one, only the time of the last check changes. If it differs, the service stores a new snapshot and sends a change event.

**Pipeline:** The DAG is fetch, validate, normalize, match, store, and then notify. Normalizing converts airport codes, time zones, taxes and bag rules. Matching groups offers by carrier, flight number, departure date and cabin. A codeshare flight needs the operating carrier and its flight number, because one plane is sold under several numbers.

**Storage:** The current offers live in a key-value store by `(origin, destination, date)`. With 5 offers of 300 bytes for each source query, the data is 165 million x 1.5 KB, or about 248 GB before replicas. A price is an integer in the smallest unit of its currency, with the currency code. History keeps only changes and goes to column files.

**Read path:** A search reads stored offers at once and shows the age of each one. If a popular result is old, the service requests a refresh and joins it with any identical request in progress. The page then updates. When the user clicks an offer, the service does a live check with a short timeout. If the price changed, the user sees the new price before leaving. If the check fails, the page says that the price is not confirmed.

**Bad data:** An adapter can break and return a fare of 1 USD. The validator compares each fare with recent history and other sources, and it holds back extreme values. If many fares from one source fail, the service pauses that adapter and keeps the last good offers with their age.

## **Trade-offs:**

| Choice | Alternative | Why I choose it | Cost |
|---|---|---|---|
| Partition the frontier by host | Partition by URL hash | One owner enforces the rate without a lock. | Large hosts create skew. |
| Accept a few Bloom filter mistakes | Check every positive in the table | It removes almost all lookups. | About 1% of new links are missed until a later sighting. |
| At-least-once stages with idempotent writes | Exactly-once processing | It is simpler, and a repeat is harmless inside our system. | A page is sometimes fetched twice. |
| Events for page work | A workflow engine for each page | It has far fewer writes. | Tracing one page needs a shared task id. |
| Bodies in packed object files | Bodies in HBase or Cassandra | They are written once, so there is no merge cost. | A read needs the index first and then the file. |
| Render only when needed | Render every page | Rendering all pages would need about 20 times as many browsers. | The detector sometimes misses a page. |
| Tiered refresh for fares | One interval for all | Quotas make a uniform hourly refresh impossible. | Rare routes show older prices. |

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| A fetcher stops | Its leases expire, and the frontier sends the tasks to other workers. |
| A frontier owner stops | A new owner waits out the old lease and reloads the due index. |
| Parsers fall behind | The event log holds the backlog. The frontier slows down when the lag passes a limit. |
| DNS is slow | Workers use cached answers within their lifetime. Affected hosts are delayed, and others continue. |
| The object store rejects writes | Fetching stops, because a body we cannot store wastes the budget of the site. |
| One page crashes the parser | After 3 attempts the event moves to a dead-letter queue with its blob reference. |
| A bad parser is released | Bodies are stored, so we fix the code and replay events without fetching again. |
| A bad rate setting is released | Policy changes go to a small share of hosts first. A global stop switch exists. |
| A region is lost | Host shards move to another region after their leases expire. |

**Metrics to watch:**

- **Politeness:** The team tracks requests per host against the limit, 429 and 503 rates, and complaints. Any breach of a limit pages the on-call engineer.
- **Freshness:** The team tracks the age of due pages at the 50th and 95th percentile, split by priority.
- **Useful work:** The team tracks the share of fetches that gave new or changed content. A high fetch rate with a low useful share means that the crawler is wasting its budget.
- **Frontier:** The team tracks ready hosts, waiting addresses per shard and the most loaded shard. Too few ready hosts explains low throughput better than CPU does.
- **Pipeline:** The team tracks event lag, dead-letter count and parse errors by host.
- **Flight prices:** The team tracks how often the price at click differs from the shown price, by source and age.

**Alert example:** Page the on-call engineer when the oldest high-priority page is more than 2 hours late for 15 minutes. Open a ticket when the useful share falls by a fifth in one week.

## **Follow-ups:**

1. **How do you crawl pages that need JavaScript?** A test sends only the pages that need it to a separate pool of headless browsers on more machines. Their extra requests count against the host budget, and a hard time limit ends each page. Deep dive 7 has the numbers.
2. **HBase or Cassandra for the HTML?** I keep the bodies in packed object files, because both stores rewrite data during merges. For the URL table and the version records I choose the HBase style, because I need an atomic insert and scans by host, and I can accept a short outage of one range. I would choose Cassandra if writes had to continue in every region.
3. **How do you stop one site from filling the frontier?** Each host has a cap in memory and a page budget. Extra addresses stay in the URL table with lower priority.
4. **What happens to politeness when an owner fails?** The new owner waits until the old lease and the longest fetch timeout end. Workers also refuse tasks after `start_before`.
5. **How do you find duplicates?** Address rules, canonical hints and a Bloom filter handle addresses. One hash of the raw body and one of the normalized HTML handle exact copies, and SimHash handles near copies.
6. **How do you retry one stage?** Each stage has its own event and an idempotent output key. The parser can run again from the stored body.
7. **When do you visit a page again?** The interval adapts to observed changes, and importance decides when the host budget is too small.
8. **How do you handle traps?** Limits on depth, address length and pages per host stop endless paths. A path that gives mostly duplicates loses priority.
9. **How do you handle a price that is out of date?** Show its age, refresh popular keys more often, and check the price live at click.
10. **What changes at ten times the volume?** The average becomes about 116,000 pages per second, and the Bloom filter becomes 625 GB if known addresses also grow by ten times. Fetchers, shards and storage grow by adding machines. Politeness does not scale that way, so the crawler needs more hosts, site feeds or agreed higher rates. I would also place fetchers in regions close to the sites, with one owning region for each host.

## **What a strong answer shows at each level:**

The source gives one hint. E4 can pass with one master and a pool of workers, and E5 and above need shards with explicit handling of hot shards. The rest of these bars is the judgment of this bank.

- **E4:** The candidate draws a working loop of frontier, fetcher, parser and store. They respect `robots.txt`, limit each host and avoid repeated addresses. They can estimate the page rate with some help.
- **E5:** The candidate leads the discussion and narrows the scope early. They partition by host, explain the reason and say what they do with a hot shard. They handle retries with idempotent writes, make revisits adaptive and compute the scale without help. They also cover monitoring and live operation without a prompt.
- **E6 and above:** The candidate sees that politeness and quotas limit the system before hardware does. They explain why a new epoch cannot recall a request that already left, and they fix it with deadlines. They connect cost to useful fetches, plan safe releases, and move easily between the open crawl and the fare form.

**Common mistakes:**

- The candidate uses one global queue, so a single slow site blocks the others.
- The candidate puts a rate limiter in each fetcher, so the total rate grows with the number of fetchers.
- The candidate treats a Bloom filter as exact.
- The candidate treats the flight form as a plain web crawler and forgets partner feeds and quotas.
- The candidate promises fresh prices for every route without checking the quota.
