# f074 answer: Web crawler at scale

**The answer in four sentences:** Part 1 is a graph search with a visited set. Part 2 is limited by the request rate that the site accepts, so 100 or so concurrent fetches are enough and the extra machines mainly protect against failure. Part 3 needs a durable state for each URL, a lease on each claim, and bounded retries. The crawl is finished when no URL is waiting or in progress, and that test is safe only if a page saves its new links before it becomes complete.

**A plan for 60 minutes:** Spend 5 minutes on the contract, 10 on the code for part 1, 5 on scale, 10 on the architecture, 20 on claims, retries and termination, and 10 on follow-ups.

**Numbers:** The source gives no scale beyond "millions". All numbers below are assumptions of this bank.

## **Clarify:**

I would ask these questions first, and I state the default that I use if the interviewer has no preference.

| Question | Default |
|---|---|
| What counts as the same site? | The hostname must be equal. Subdomains are out of scope. |
| When are two URLs the same? | They are the same after I drop the fragment and the default port and lowercase the host. |
| Does `parse_urls` return absolute links? | I do not rely on it. I resolve each link against its page. |
| How does `fetch_page` report a failure? | It raises an exception that tells me whether a retry can help. |
| How fast may I call this site? | 200 requests per second. |
| Do I return only URLs, or page text too? | I return both, plus the list of failed URLs. |
| Must the crawl survive a restart? | Yes, because it runs for many hours. |

**Functional requirements:**

- The crawler finds every URL on the site that it can reach from the start URL.
- It accepts one result per URL.
- It retries temporary failures and records permanent ones.
- It reports progress and says clearly when the crawl is finished.

**Quality requirements, in order:**

1. No discovered URL is lost, even when a worker or the database restarts.
2. The site is never called faster than the agreed rate.
3. The crawl finishes in under one day.

**Out of scope:** I leave out JavaScript rendering, ranking and regular revisits.

### Part 1 in code

```python
from collections import deque
from urllib.parse import urljoin, urlsplit, urlunsplit

DEFAULT_PORT = {"http": 80, "https": 443}

def canonical(link, base=""):
    """Return one standard spelling of a link, or None if it is unusable."""
    try:
        parts = urlsplit(urljoin(base, link.strip()))
        host, port = parts.hostname, parts.port
    except ValueError:
        return None
    if parts.scheme not in DEFAULT_PORT or not host:
        return None
    if ":" in host:
        host = f"[{host}]"          # IPv6 literal
    if port is not None and port != DEFAULT_PORT[parts.scheme]:
        host = f"{host}:{port}"
    return urlunsplit((parts.scheme, host, parts.path or "/", parts.query, ""))

def links_on_site(page_url, content, parse_urls, site):
    found = (canonical(link, page_url) for link in parse_urls(content))
    return [u for u in found if u and urlsplit(u).hostname == site]

def crawl_basic(start_url, fetch_page, parse_urls):
    start = canonical(start_url)
    if start is None:
        raise ValueError("start_url is not a usable web address")
    site = urlsplit(start).hostname
    seen, queue = {start}, deque([start])
    while queue:
        url = queue.popleft()
        for nxt in links_on_site(url, fetch_page(url), parse_urls, site):
            if nxt not in seen:
                seen.add(nxt)       # mark when queued, not when fetched
                queue.append(nxt)
    return seen
```

**Why it is correct:** A URL enters `seen` at the moment it enters the queue, so it enters the queue once. The queue is empty only after every found page was expanded.

**Cost:** With V pages and E links, the time is O(V + E) plus the fetch time, and the space is O(V). Fetch time dominates.

## **Scale:**

**Crawl time for 10 million pages:**

| Method | Arithmetic | Result |
|---|---|---|
| One fetch at a time | 10,000,000 x 0.5 s = 5,000,000 s | about 58 days |
| 16 threads | 16 / 0.5 s = 32 pages/s, and 10,000,000 / 32 = 312,500 s | about 3.6 days |
| The full agreed rate | 10,000,000 / 200 pages/s = 50,000 s | about 13.9 hours |

**Fetches in flight:** The number of open requests equals rate times latency. That is 200 x 0.5 = 100. If latency grows to 1 second, I need 200.

**Bandwidth:** 200 pages/s x 100 KB = 20 MB/s, or 160 Mbit/s.

**Parsing:** I assume 10 ms of CPU per page. Then 200 x 0.01 = 2 CPU cores are busy.

**Link checks:** 200 pages/s x 100 links = 20,000 checks per second. Only 200 per second are new on average, because 10 million URLs appear over 50,000 seconds. Most links are menu links that repeat on every page. I assume that a small cache in each worker answers 90% of the checks, so about 2,000 per second reach the database in batches.

**Storage:**

- The page text is 10,000,000 x 100 KB = 1 TB, or about 200 GB if it compresses five to one.
- The URL table is 10,000,000 x 300 bytes = 3 GB.
- An in-memory set in Python needs roughly 10,000,000 x 150 bytes = 1.5 GB. That fits, but a restart loses it.

**What the numbers say:** One machine can carry this load. The rate limit of the site decides the crawl time, so adding machines does not make it faster. I still run several workers, because a 14-hour job should survive the loss of one. Saying this early avoids a design that is too large.

## **API:**

**For the user:**

```text
StartCrawl(start_url, max_rate, max_urls, max_depth, idempotency_key) -> crawl_id
GetCrawl(crawl_id) -> {state, discovered, in_progress, done, failed, truncated}
ListUrls(crawl_id, state, cursor) -> [{url, state, body_ref, last_error}]
RetryFailed(crawl_id) -> count
CancelCrawl(crawl_id)
```

**Between the workers and the frontier:**

```text
Claim(crawl_id, worker_id, max_n)
  -> [{url, lease_no, start_before, lease_until}]
Complete(crawl_id, url, lease_no, body_ref, new_links[]) -> accepted | stale
Fail(crawl_id, url, lease_no, kind, retry_after?)        -> accepted | stale
Renew(crawl_id, url, lease_no)                           -> lease_until | stale
```

`lease_no` grows by one each time a URL is claimed. The server compares it on every write, so a late reply from an old worker is rejected.

## **Data model:**

I use one relational database for the crawl state. It holds the queue and the URL states in the same table, so one transaction can change both.

**Table `urls`, with primary key `(crawl_id, url_hash)`:**

| Field | Use |
|---|---|
| `url`, `depth` | The canonical URL and its distance from the start. |
| `state` | `DISCOVERED`, `IN_PROGRESS`, `DONE` or `FAILED`. |
| `not_before` | The earliest time of the next attempt. |
| `failures` | The number of failed attempts so far. |
| `lease_no`, `lease_until` | The number and end time of the current claim. |
| `body_ref`, `last_error` | The result or the reason for failure. |

`url_hash` is a SHA-256 hash of the canonical URL. A partial index on `(crawl_id, not_before)` covers only the rows in `DISCOVERED`, so a claim does not scan finished rows.

**Table `crawls`, with one row per crawl:** It holds the hostname, limits, crawl state, rate tokens, last refill time, breaker state and the `truncated` flag.

**Object store:** The page text goes under `crawl_id/url_hash/lease_no`. The lease number in the key stops a late worker from replacing an accepted body.

**States of one URL:**

```text
              claim                  complete
 DISCOVERED ---------> IN_PROGRESS ------------> DONE
     ^                   |     |
     |  temporary error  |     |  permanent error, or no attempts left
     +-- or lease ended -+     +---------------> FAILED (dead letters)
```

`DONE` and `FAILED` are final. A user can start a new pass over failed URLs with `RetryFailed`.

## **Architecture:**

```text
 user --> Crawl API --> +------------------------------------+
                        | Frontier service (stateless)       |
                        | claim, pacing, breaker, complete   |
                        +-----------------+------------------+
                                          | transactions
                                          v
                        +------------------------------------+
                        | Postgres with a standby            |
                        | crawls, urls (queue + state)       |
                        +------------------------------------+
                            ^ claim          ^ complete, fail
                            |                |
                        +---+----------------+---+     +----------+
                        | Workers, 3 x 64 slots  |---->| the site |
                        | fetch_page, parse_urls |     +----------+
                        | cache of seen links    |
                        +-----------+------------+
                                    | page text
                                    v
                            +--------------+
                            | Object store |
                            +--------------+

 Reaper: returns URLs with an ended lease.   Finisher: tests for the end.
```

**The path of one URL:**

1. `StartCrawl` inserts the crawl row and the start URL in one transaction. A new crawl is therefore never empty.
2. A worker with free slots calls `Claim`. The frontier takes rate tokens, picks waiting URLs and marks them `IN_PROGRESS`.
3. The worker calls `fetch_page`, and it stores the text in the object store.
4. The worker calls `parse_urls`, resolves the links, and drops other hostnames and repeats. A link enters the worker's cache only after a `Complete` call that contained it was accepted. If it entered earlier and that call failed, later pages would drop a link that no table row holds.
5. The worker calls `Complete`. One transaction inserts the new links and marks the page `DONE`.
6. The finisher checks whether any URL is still waiting or in progress.

Three workers with 64 slots give 192 slots. If one stops, 128 remain, and the crawl needs about 100.

Fetch and parse run in the same worker here because parsing needs only 2 cores. If parsing becomes heavy, I split it into a second stage that reads the stored text.

## **Deep dives:**

### 1. Concurrency on one machine

This version adds threads and retries to part 1. Only the main thread changes the shared state, so it needs no lock.

```python
import heapq
import random
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

class TemporaryError(Exception):
    """A failure that may pass: a timeout, a 5xx reply or a short block."""

RETRYABLE = (TemporaryError, TimeoutError, ConnectionError)

def crawl(start_url, fetch_page, parse_urls,
          max_workers=16, max_attempts=5, base_delay=0.2):
    start = canonical(start_url)
    if start is None:
        raise ValueError("start_url is not a usable web address")
    site = urlsplit(start).hostname

    def visit(url):
        return links_on_site(url, fetch_page(url), parse_urls, site)

    seen, done, failed = {start}, set(), {}
    ready = deque([(start, 1)])     # (url, attempt number)
    delayed = []                    # heap of (due time, url, attempt number)
    active = {}                     # future -> (url, attempt number)
    with ThreadPoolExecutor(max_workers) as pool:
        while ready or delayed or active:
            now = time.monotonic()
            while delayed and delayed[0][0] <= now:
                _, url, attempt = heapq.heappop(delayed)
                ready.append((url, attempt))
            while ready and len(active) < max_workers:
                url, attempt = ready.popleft()
                active[pool.submit(visit, url)] = (url, attempt)
            pause = max(0.0, delayed[0][0] - now) if delayed else None
            if not active:
                time.sleep(pause)   # only delayed work is left
                continue
            finished, _ = wait(active, timeout=pause,
                               return_when=FIRST_COMPLETED)
            for future in finished:
                url, attempt = active.pop(future)
                try:
                    links = future.result()
                except RETRYABLE as error:
                    if attempt == max_attempts:
                        failed[url] = error
                    else:
                        delay = base_delay * 2 ** (attempt - 1)
                        delay *= random.uniform(0.5, 1.5)
                        heapq.heappush(
                            delayed,
                            (time.monotonic() + delay, url, attempt + 1))
                    continue
                except Exception as error:
                    failed[url] = error     # a retry cannot help
                    continue
                done.add(url)
                for nxt in links:
                    if nxt not in seen:
                        seen.add(nxt)
                        ready.append((nxt, 1))
    return done, failed
```

**Cost:** The time is O(V + E) plus the fetch time. The space is O(V) for the visited set and the waiting URLs, plus O(max_workers) for the active tasks and their pages.

A simpler version submits every new URL to the pool at once. I avoid four problems that it has:

- **Slow waiting:** `wait` looks at every future that it receives. With a million submitted URLs, each loop would touch a million futures. Here it sees at most `max_workers` of them.
- **Lost crawl:** `future.result()` raises the error of the worker. Without a handler, one bad page ends the crawl.
- **Blocked threads:** A thread that sleeps during backoff cannot fetch. Here a delayed URL waits in a heap, and its thread does other work.
- **Useless retries:** Catching every exception and trying again wastes requests on a 404 or a bad URL. Here only the listed types are retried.

**Threads or async I/O:** Network waiting releases the Python interpreter lock, so threads work well for 100 fetches. Async I/O costs less memory for thousands of open requests, but `fetch_page` would have to be an async function.

**A limit of threads:** Python cannot stop a stuck thread. The timeout must therefore live inside `fetch_page`. If I cannot trust the helper, I run it in a process that I can kill.

### 2. Claims, leases and the moment of completion

**Two workers find the same URL:** Each one inserts the row with "do nothing on conflict". The primary key lets one insert win. The visited set of part 1 is now the primary key of the table.

**Claiming is atomic:**

```sql
WITH picked AS (
  SELECT crawl_id, url_hash FROM urls
  WHERE crawl_id = :crawl AND state = 'DISCOVERED' AND not_before <= now()
  ORDER BY not_before
  LIMIT :permits
  FOR UPDATE SKIP LOCKED
)
UPDATE urls u
SET state = 'IN_PROGRESS', lease_no = u.lease_no + 1,
    lease_until = now() + interval '60 seconds'
FROM picked p
WHERE u.crawl_id = p.crawl_id AND u.url_hash = p.url_hash
RETURNING u.url, u.lease_no, u.lease_until;
```

`SKIP LOCKED` lets a second claim skip rows that the first one holds. The lease uses the database clock, so worker clocks do not matter.

**Completion follows a fixed order:**

1. Write the page text to the object store.
2. Open a transaction and mark the page `DONE`, but only if it is still `IN_PROGRESS` with the same `lease_no`.
3. If no row changed, roll back and return `stale`.
4. Insert the new links in the same transaction, and commit.

**Why the order matters:** Suppose the page became `DONE` first and the worker died before it saved the links. No one would fetch that page again, so its links would be lost without any error. With one transaction, the links and the new state appear together.

**A worker dies after a claim:** Its lease ends after 60 seconds. The reaper adds one to `failures` and returns the URL to `DISCOVERED`. The next claim gets a higher `lease_no`. If the first worker was only slow, its `Complete` call carries the old number and is rejected.

**What "once" means here:** The site can see two requests for that URL, but the crawler accepts one result. I say this openly, because a crash between the request and the commit cannot be hidden from the site.

### 3. Failures and retries

| Kind | Examples | Action |
|---|---|---|
| Temporary, one page | timeout, reset connection, 500, 502, 503, 504 | Retry with backoff. |
| Temporary, whole site | 429, a temporary block, many 5xx replies | Slow down or pause the site, and obey `Retry-After`. |
| Permanent | 404, 410, invalid URL, redirect to another hostname | Mark `FAILED` at once. |
| Parse error | `parse_urls` raises on this text | Fetch once more in case the text was cut off, and then mark `FAILED`. |
| Our own fault | the object store or database is down | Stop claiming. Do not add to `failures`. |

This table describes the durable design. The one-machine code is simpler, and it treats a parse error as permanent.

**Backoff:** The one-machine code waits 0.2, 0.4, 0.8 and 1.6 seconds before attempts 2 to 5. That is only 3 seconds in total, and a site restart often takes longer. The durable version waits 2, 8, 32 and 128 seconds, or 170 seconds in total. Each wait is multiplied by a random factor from 0.5 to 1.5, so the URLs do not return together. The wait is stored in `not_before`, so it uses no thread and survives a restart.

**Circuit breaker:** If more than half of at least 50 calls fail within 30 seconds, `Claim` returns nothing for one minute. A single probe to the start URL then tests the site. If the probe works, the rate starts low and grows again. The breaker matters because the crawl would otherwise spend 200 failed requests per second during an outage. At 5 attempts per URL, that uses up about 40 good URLs per second, so a one-hour outage could mark up to 144,000 good pages as `FAILED`.

**Dead letters:** A URL with 5 failures becomes `FAILED` and keeps its last error. An operator reads the errors by kind, fixes the cause and calls `RetryFailed`.

**Cost of retries:** The complexity stays O(V + E), because the number of attempts has a fixed limit. The delay does change. If 2% of 10 million pages need one more request, that is 200,000 requests, or 1,000 seconds at 200 per second.

### 4. Pacing and backpressure

**One limit for the site:** If each worker had its own limiter, the total rate would grow with the number of workers. I keep one token bucket in the `crawls` row. `Claim` locks that row, refills the tokens, and claims at most that many URLs. With batches of 20, this lock is taken only 10 times per second.

**Late starts:** A worker could claim 20 URLs, freeze, and send them later in a burst. Each claim has a `start_before` time that is 5 seconds away. The worker returns an unstarted URL after that time, and this does not count as a failure.

**Adaptive rate:** On a 429 reply the rate is cut in half, and it grows back slowly. The agreed 200 per second is the upper bound.

**Backpressure:** Workers pull work only when a slot is free. If parsing or storage slows down, slots stay busy and fewer URLs are claimed. The waiting URLs sit in a table on disk, so memory does not grow.

### 5. Knowing that the crawl is finished

An empty queue is not enough, because a page in progress can still add links. The rule is that no URL is `DISCOVERED` and no URL is `IN_PROGRESS`. URLs that wait for a retry count as `DISCOVERED`.

**Why this is safe:** Only a page in progress can add links, and it adds them in the same transaction that ends its progress. A single query therefore cannot see zero active pages while links are still missing. Once the count is zero, no one can add work, so it stays zero.

**The final state has three values:**

- `COMPLETE` means that every found URL is `DONE`.
- `COMPLETE_WITH_FAILURES` means that some URLs are `FAILED`, so parts of the site may be unknown.
- `TRUNCATED` means that a limit on URLs or depth stopped the crawl.

### 6. More than one database

A crawl of 10 million URLs does not need this step. I explain it because the interviewer will ask how the design grows.

**Split by URL hash for one site:** All URLs share one hostname, so splitting by hostname would put everything on one shard. A hash of the URL spreads the rows evenly. Each shard gets a fixed part of the site rate, such as 50 per second for each of 4 shards.

**Links now cross shards:** One transaction no longer covers the page and its links. The worker first inserts the links into their shards and waits for every reply. It marks the page `DONE` last. A crash in between causes a repeat, and the repeat is harmless because the inserts ignore existing rows.

**Finishing needs more care:** Reading shard A and then shard B can miss a link that moves from B to A in between. Each shard keeps two counts that only grow, which are URLs discovered and URLs in a final state. The finisher reads all final counts first. It then reads all discovered counts. If the two sums are equal, there was a moment between the two reads with no active URL, so the crawl is finished.

### 7. Endless sites

A calendar page can link to the next month forever, so "every reachable URL" may have no end. I set a limit on URLs and on depth, and I group URLs by path pattern to find a pattern that keeps growing. When a limit is reached, the crawl ends as `TRUNCATED`. It must not claim to be complete.

### 8. The four traces

| Case | State changes |
|---|---|
| Two workers find the same URL | The first insert creates `DISCOVERED`. The second insert changes nothing. One claim follows. |
| A fetch times out | `DISCOVERED`, `IN_PROGRESS` with lease 1, `DISCOVERED` with 1 failure and a later `not_before`, `IN_PROGRESS` with lease 2, `DONE`. |
| A worker dies after a claim | `IN_PROGRESS` with lease 1, the lease ends, `DISCOVERED` with 1 failure, `IN_PROGRESS` with lease 2, `DONE`. A late reply with lease 1 is rejected. |
| Retries run out | The fifth failure moves `IN_PROGRESS` to `FAILED`. The crawl can end, and its state is `COMPLETE_WITH_FAILURES`. |

### 9. The general crawler from the phone screen

First I agree on the contract: seeds, scope, page count, freshness, output and failure behavior. The states, leases and completion order stay the same. The following parts change.

| Topic | One site | Many sites |
|---|---|---|
| Limit on speed | the rate of one site | the number of sites that are ready now |
| Partition key | URL hash | hostname, so one shard owns the pace of each site |
| Frontier | one waiting list | one queue per host, plus a heap on the next allowed time |
| Site rules | one robots file | a cache of robots files and DNS answers |
| Duplicates | exact key | exact key, a Bloom filter in front of it, and content hashes |
| End of the crawl | no active URL | a page budget or a time limit |

**Example numbers:** For 1 billion pages in 30 days, the average is 1,000,000,000 / 2,592,000 s, or about 386 pages per second. I plan for twice that, about 772 per second and 77 MB/s at 100 KB each. If each site allows one request per second, at least 772 sites must be ready at every moment. A state table with 10 billion known URLs at 200 bytes is 2 TB, so it needs shards.

## **Trade-offs:**

| Decision | I choose | I give up | When I would change it |
|---|---|---|---|
| Queue and state | one database table | very high queue throughput | Claims reach many thousands per second. |
| Coordination | one shared rate row per site | some speed, because claims take turns | One site allows a much higher rate, so I split the rate by shard. |
| Dedup | exact primary key | more storage than a Bloom filter | Known URLs reach tens of billions. A filter then goes in front of the exact table. |
| Retry timing | long waits in the database | quick recovery from a very short error | Errors are mostly shorter than one second. |
| Fetch and parse | one worker | separate scaling | Parsing uses more CPU than fetching can hide. |
| Order | breadth-first, roughly | an exact level order | The user needs exact distances from the start. |

**Throughput against control:** The shared rate row is the clearest example. Independent workers would claim faster, but no one could then promise the site a total rate. At 200 requests per second, the lock costs almost nothing, so I choose control.

**A separate message queue:** A managed queue gives leases and dead letters for free. The state table would then be a second system, and a crash between the two writes could lose a URL. I would need an outbox table to repair that. One database avoids the problem at this size.

## **Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| A worker stops | Its leases end in 60 seconds, and other workers take the URLs. |
| A page crashes every worker | Each crash counts as a failure, so the URL becomes `FAILED` after 5 attempts. |
| The database fails over | Claims stop for a short time. The standby has every committed state because replication is synchronous. |
| The object store is down | `Complete` is never called without a stored body. Workers stop claiming. |
| The site is down | The breaker opens, and attempts are not wasted. |
| The site blocks us | The crawl pauses and alerts a person. It does not switch addresses to get around the block. |
| A worker dies after storing a body | The body has no owner. A cleanup job deletes it later. |
| `StartCrawl` is sent twice | The idempotency key returns the first `crawl_id`. |

**Metrics to watch:**

- **Progress:** I track URLs by state, new URLs per minute, and the estimated time left.
- **Oldest work:** I track the age of the oldest URL that is ready but not claimed. This shows a stuck frontier better than queue length does.
- **Site health:** I track request rate against the limit, latency at the 95th percentile, and replies by status.
- **Leases:** I track ended leases and stale replies. A rise means that workers crash or that the lease is too short.
- **Failures:** I track failed URLs by kind and path pattern.

**Alerts:** An alert goes to the on-call engineer if the rate exceeds the limit at any time, or if a running crawl finishes no page for 10 minutes while the breaker is closed.

## **Follow-ups:**

1. **How do threads avoid duplicate work?** One thread owns the visited set, or a lock covers the check and the insert as one step. Across machines, the primary key does this job.
2. **How do you split work across machines?** Workers share one frontier first. When the database is the limit, I split one site by URL hash and many sites by hostname.
3. **Which errors do you retry?** I retry timeouts, 5xx replies and blocks. I do not retry invalid or missing URLs. The limit is 5 attempts with growing random waits.
4. **What if the whole site fails?** The breaker stops claims, and a probe tests the site. URLs that use up their attempts become dead letters.
5. **Do retries change the complexity?** They do not, because the number of attempts is fixed. They add delay and use part of the site rate. The space also stays O(V), because each URL has at most one waiting entry.
6. **When is a URL complete?** It is complete when its text is stored and its links are saved in the same transaction as the state change.
7. **What if a worker dies after a claim?** The lease ends, the URL returns to the frontier, and the lease number blocks a late reply.
8. **How do you slow down?** One token bucket per site limits claims, and workers pull only when they have a free slot.
9. **One coordinator or partitions?** One shared store is easier to reason about and gives an exact rate and a simple end test. Partitions add capacity, but links cross shards and the end test needs two rounds of counts.
10. **How do you tell finished from idle?** A finished crawl has no waiting and no active URL. An idle crawl still has rows with a future `not_before` or an open breaker.
11. **How would you add regular revisits?** I would keep the ETag and a content hash, set a next visit time for each URL, and use conditional requests.
12. **What if the site is ten times larger?** At 200 requests per second, 100 million pages take 500,000 seconds, or about 5.8 days. More machines do not help. I would ask for a higher rate, a site map or a data export.

## **What a strong answer shows at each level:**

The source does not state a level. These bars are the judgment of this bank.

- **Mid-level:** The candidate writes part 1 correctly, marks URLs when they are queued, and adds a bounded pool. They retry temporary errors with backoff and random waits. They can draw a frontier, workers and a store.
- **Senior:** The candidate computes the crawl time and sees that the site rate is the limit. They define the URL states, make claims atomic, use leases with a lease number, and explain why links are saved with the state change. They give a correct rule for the end of the crawl.
- **Staff and above:** The candidate rejects a cluster that the numbers do not justify, and they name the point where that changes. They handle links that cross shards and the end test that follows. They separate site failures from page failures, and they report partial results honestly.

**Common mistakes:**

- The candidate marks a URL as visited when it is fetched, so many copies enter the queue.
- The candidate ends the crawl when the queue is empty while pages are still in progress.
- The candidate marks a page complete before its links are saved.
- The candidate splits a one-site crawl by hostname, which puts all the work on one shard.
- The candidate gives each worker its own rate limiter.
- The candidate promises exactly one request per URL.
