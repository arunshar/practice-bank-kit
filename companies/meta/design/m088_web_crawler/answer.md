# m088 answer: Distributed web crawler or flight price aggregator

All volumes below are assumptions from `question.md`, because the source gives no numbers. The main answer covers the general crawler. A later section covers the flight form.

**A plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the interface and data, 10 on the architecture, 15 on two deep dives, and 5 on failures. A candidate in a different reported design round (a Twitter-style prompt) was told that the discussion was broad and not narrowed down, so state early what you leave out.

## **Clarify:**

Ask these questions, and say the default you will use if the interviewer has no preference.

| Question | Default |
|---|---|
| Is this an open web crawl or a fixed list of sources? | It is an open web crawl. |
| How many pages, and how often? | It fetches 10 billion pages every 30 days. |
| Which content types are needed? | It stores HTML and metadata only. |
| How fresh must pages be? | Important pages take under one hour, and the average page takes about a month. |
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

- 30 days is 2,592,000 seconds.
- 10,000,000,000 / 2,592,000 is about 3,860 pages per second on average.
- The peak is twice that, or about 7,700 pages per second.

**Bandwidth:**

- Compressed pages need 3,860 x 25 KB, or about 96 MB per second. That is about 0.8 Gbps.
- If no site compresses its pages, the average is 3,860 x 100 KB, or about 3.1 Gbps. The peak is about 6.2 Gbps, so I provision for that.

**Fetchers:**

- An average fetch takes about 1 second, so the peak needs about 7,700 open fetches at a time.
- One asynchronous worker can hold about 1,000 open fetches. That gives 8 workers, and I run 20 across several zones for headroom.
- Parsing takes about 10 ms of CPU per page. At peak that is 7,700 x 0.01, or about 77 busy cores.

**Politeness limit:**

- At one request per second per host, a peak of 7,700 fetches per second needs at least 7,700 different hosts ready at every moment.
- That is the best case. Deep dive 2 starts the delay when a fetch finishes, so a host with a 1-second response gives one page every 2 seconds. The peak then needs about 15,400 active hosts.
- One host can give at most 2,592,000 pages in 30 days. A site with 10 million pages cannot be fully crawled at the default rate.
- Host diversity therefore limits the crawler before hardware does. This result drives the frontier design.

**Links and the seen test:**

- 10 billion pages x 50 links is 500 billion links per month. That is about 193,000 per second on average and 386,000 at peak.
- Only about 5 billion are new, which is about 1,930 new addresses per second. About 99% of the lookups find a known address.
- A Bloom filter with 10 bits per address needs 50 billion x 10 / 8, or 62.5 GB. Its false positive rate is about 1%.

**Storage:**

- Content takes 10 billion x 25 KB, or 250 TB for each monthly crawl.
- Three crawls with erasure coding at 1.5x take 250 x 3 x 1.5, or about 1.1 PB.
- Address records take 50 billion x 200 bytes, or 10 TB. Three replicas take 30 TB.

**Frontier shards:** With 256 shards, each one sends about 30 fetches per second at peak and checks about 1,500 links per second. Each shard holds about 244 MB of the Bloom filter.

**Rendering:** If 5% of pages need a browser, that is 193 pages per second on average. At 5 seconds each, about 965 browsers are open on average and about 1,930 at peak. Rendering costs far more per page than fetching, so it has its own pool and budget.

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
| Content blobs, object store | content hash | compressed body, packed into large files | Large files avoid billions of small objects. |
| Event log | partition by host shard | fetched, parsed, changed | It separates stages and allows replay. |

**Memory for the due index:** One hour of work is 3,860 x 3,600, or about 13.9 million addresses. At 200 bytes each, that is about 2.8 GB across all shards. The rest stays on disk.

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

- **Front queues:** Each shard has several priority levels. The priority combines link importance, how often the page changes, and consumer requests. A weighted pick gives low levels some share, so they do not starve.
- **Back queues:** Each active host has one queue. A min-heap holds hosts by their next allowed time.
- **Dispatch:** The shard pops the earliest host, leases one address, and puts the host back after the result. The heap costs O(log H) per step for H active hosts.
- **Fair share:** Each host has a cap on waiting addresses in memory and a monthly page budget. One large site cannot fill a shard.

**Partition choice:** I partition by a hash of the host. One owner then controls the rate for that host without a distributed lock. The cost is skew, because a few hosts have a huge number of links. The dispatch rate for a large host is still low, so only its link checks are hot. I split the seen test for those hosts by URL hash, and I keep a single owner for dispatch.

### 2. Politeness and ownership

- **Published rules:** The crawler fetches `robots.txt` before any page and caches it for up to 24 hours. A normal "not found" reply means that no rules exist. A server error means that the crawler stops for that host until it can read the file.
- **Rate:** The next allowed time is the finish time plus the larger of the host delay and a multiple of the last response time. A slow site then gets less load.
- **Backoff:** A 429 or 503 reply lowers the rate, and a `Retry-After` header sets the earliest next time. The rate rises again slowly.
- **Shared addresses:** Thousands of small hosts can sit on one IP address. A second limiter by IP protects that server.
- **Identity:** The crawler sends a clear user agent with contact details, so a site owner can reach the team.

**What happens when an owner fails:** A shard owner holds a lease from a coordination service. A new owner takes a higher epoch and rejects results with an old one. That protects our own data, but it cannot recall a request that an old worker already plans to send. I handle that with time:

1. Every task has a `start_before` deadline that falls before the end of the shard lease.
2. The worker checks the deadline just before it connects, with a margin for clock error.
3. The new owner waits until the old lease and the longest fetch timeout have passed.

The host sees a short pause, and it does not see double load.

### 3. Deduplication at three levels

**Same address:** The intake service lowercases the host, removes the fragment and default port, resolves relative paths, and drops known tracking parameters. It keeps the order of unknown parameters, because changing them can change the page. Learned rules for one host can drop more.

**The seen test:** A Bloom filter gives two answers.

- "Not present" is always correct, so the service does a conditional insert in the URL table. That insert is the final authority when two parsers find the same link. The service sets the filter bits only after the insert succeeds, so a failure between the two steps cannot hide the address.
- "Present" can be wrong. About 1% of the new addresses get this answer by mistake, which is about 50 million of the 5 billion new ones each month. That is only about 0.01% of all "present" answers. For ordinary links I accept that loss, because checking every positive would send almost all 193,000 lookups per second to the table.

A lost address would stay lost if the filter never changed. A monthly job rebuilds the filter from the URL table with a new hash seed, so a later sighting can succeed. Seeds, site maps and recrawl requests skip the filter and use the exact table.

**Same content:** A SHA-256 hash of the body finds exact copies. The blob key is that hash, so copies share storage.

**Almost the same content:** A 64-bit SimHash of the main text gives similar pages similar bits. I call two pages near duplicates when at most 3 bits differ. To find them, I split the 64 bits into 6 blocks. At most 3 blocks can differ, so at least 3 must match exactly. There are 20 ways to choose 3 of 6 blocks, which gives 20 tables with a key of about 32 bits. With 10 billion pages, a key has about 10 billion / 4.3 billion, or 2.3 candidates. I run this as a batch job, because a delay of some hours is fine.

### 4. DAG scheduling

The work has two shapes, and one scheduler does not fit both.

**Work for each page:** Its graph is small and fixed.

```text
robots ok -> fetch -> store -> parse -+-> extract links -> intake
                                      +-> hash and compare -> changed event
                                      +-> render (only if needed) -> parse again
```

I run this graph as event consumers. Each stage reads an event, writes its result under a key made from `(task_id, stage, code_version)`, and then commits its position in the log. A repeated event writes the same key, so a retry is safe. A central workflow record for each stage would add several writes per page at 7,700 pages per second.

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

### 7. The flight price form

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
| Output | Page versions | Normalized offers with an age |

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

1. **How do you stop one site from filling the frontier?** Each host has a cap in memory and a page budget. Extra addresses stay in the URL table with lower priority.
2. **What happens to politeness when an owner fails?** The new owner waits until the old lease and the longest fetch timeout end. Workers also refuse tasks after `start_before`.
3. **How do you find duplicates?** Address rules and a Bloom filter handle addresses. SHA-256 handles exact copies, and SimHash handles near copies.
4. **How do you retry one stage?** Each stage has its own event and an idempotent output key. The parser can run again from the stored body.
5. **When do you visit a page again?** The interval adapts to observed changes, and importance decides when the host budget is too small.
6. **How do you handle traps and JavaScript?** Limits by host and path stop traps. A detector sends only pages with little text to the browser pool.
7. **How do you handle a price that is out of date?** Show its age, refresh popular keys more often, and check the price live at click.
8. **What changes at ten times the volume?** The average becomes about 38,600 pages per second, and the Bloom filter becomes 625 GB if known addresses also grow by ten times. Fetchers, shards and storage grow by adding machines. Politeness does not scale that way, so the crawler needs more hosts, site feeds or agreed higher rates. I would also place fetchers in regions close to the sites, with one owning region for each host.

## **What a strong answer shows at each level:**

The source does not state a level for this question. These bars are the judgment of this bank.

- **E4:** The candidate draws a working loop of frontier, fetcher, parser and store. They respect `robots.txt`, limit each host and avoid repeated addresses. They can estimate the page rate with some help.
- **E5:** The candidate leads the discussion and narrows the scope early. They partition by host and explain the reason. They handle retries with idempotent writes, make revisits adaptive and compute the scale without help. They also cover monitoring and live operation without a prompt.
- **E6 and above:** The candidate sees that politeness and quotas limit the system before hardware does. They explain why a new epoch cannot recall a request that already left, and they fix it with deadlines. They connect cost to useful fetches, plan safe releases, and move easily between the open crawl and the fare form.

**Common mistakes:**

- The candidate uses one global queue, so a single slow site blocks the others.
- The candidate puts a rate limiter in each fetcher, so the total rate grows with the number of fetchers.
- The candidate treats a Bloom filter as exact.
- The candidate promises fresh prices for every route without checking the quota.
