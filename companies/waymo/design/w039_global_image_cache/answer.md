# w039 answer: Global service for small images

**Short version:** Cache image bytes under `(image_id, version)`, which never changes, and cache the small "current version" pointer for a short time. Each region keeps a full table of current versions, and it updates that table from the database change log. The database therefore sees updates and a few first reads, and it does not see user traffic.

All sizes and rates below are the assumptions listed in `question.md`. Say them aloud in the interview and invite the interviewer to change them.

**Clarify:**

Ask these questions first, and spend about five minutes on them.

1. How large are the images, and how many are there? I assume 20 KB on average and 50 million images.
2. How often do images change? I assume 50 updates per second.
3. How long may a reader see the old image? I assume 60 seconds.
4. Does the "one database" rule forbid read replicas? I assume that it does, and that caches are allowed.
5. During a database outage, is an old image better than an error? I assume that it is.
6. Must a writer see their own update at once? I assume that this is useful but optional, and I support it cheaply.
7. Are there urgent removals, such as a legal takedown? I assume that they are rare and need a faster path than the TTL.

**Goals:** Reads have a p99 near 50 ms and stay available when the database is down. Writes may take a few hundred milliseconds, and they may stop during a database outage.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Traffic out of the edge | 500,000/s x 20 KB | 10 GB/s, or 80 Gbps |
| Load per region | 500,000 / 5 | 100,000/s and 16 Gbps |
| Load per edge site | 500,000 / 50 | 10,000/s and 1.6 Gbps on average |
| Image bytes | 50 million x 20 KB | 1 TB |
| Edge hot set, taken as 5% of images | 2.5 million x 20 KB | 50 GB per site |
| Edge misses for bytes, at a 95% hit rate | 500,000 x 0.05 | 25,000/s in total, 5,000/s per region |
| First reads of a new version at the database | 50 updates/s x 5 regions | at most 250/s, or 5 MB/s |
| Version table per region | 50 million x 40 bytes | 2 GB raw, about 4 GB with hash table overhead |

These numbers lead to three conclusions.

- **The database cannot serve users:** 500,000 reads per second is 250 times its assumed safe rate of 2,000 per second.
- **A region can hold the whole catalog:** 1 TB fits on the SSDs of a few machines. A regional miss then happens mainly when an image is new or has just changed.
- **Version checks are the hidden load:** Suppose an edge site sees 40,000 different ids in a 20 second TTL window. It then makes 40,000 / 20 = 2,000 version checks per second. All 50 sites make 100,000 checks per second, which is far too many for the database. The regional version table answers them from memory.

The 95% hit rate and the 40,000 ids are guesses about how popular the top images are. I would replay real access logs to replace them.

**API:**

```
GET /v1/images/{image_id}
    If-None-Match: "v17"            optional
    ?min_version=18                 optional, for a writer who must see the new image
  200  bytes, ETag: "v18", Cache-Control: max-age=10
  304  the client copy is still current
  404  the image does not exist or was deleted
  503  no cached copy exists and the origin cannot be reached, with Retry-After

PUT /v1/images/{image_id}           authenticated
    Idempotency-Key: <key>
    If-Match: "v17"                 optional, prevents lost updates
  200  {"version": 18}
  412  another writer changed the image first
  503  the database is unavailable

DELETE /v1/images/{image_id}        authenticated, creates a deleted version

Internal calls
  resolve(image_id)                 -> version, deleted flag
  get_bytes(image_id, version)      -> bytes, actual version
  changes(after_position, limit)    -> ordered list of (image_id, version, deleted)
```

The public URL has no version, so links never need to change. The edge finds the version itself and returns the bytes in one response. If the pages that embed images are also ours, they can carry versioned URLs, and those can be cached for a year.

**Data model:**

The database holds three tables.

```
images         (image_id PK, version, content_type, size, sha256, deleted, updated_at)
image_bytes    (image_id, version, bytes)       PK (image_id, version)
image_changes  (position PK, image_id, version, deleted, committed_at)
```

One transaction writes the new bytes, raises the version and appends the change row. A reader can therefore never learn about a version whose bytes are missing. The previous version stays for one hour, and then a cleanup job removes it.

Caches hold two kinds of entry.

| Entry | Key | Value | Lifetime |
|---|---|---|---|
| Pointer at the edge | `image_id` | version, deleted flag | 20 s, plus 10 s of serving stale while it refreshes. If no region answers, the edge may serve it for up to 24 hours. |
| Bytes at any tier | `(image_id, version)` | bytes | no expiry needed, removed by eviction |
| Pointer in the region | `image_id` | version, deleted flag | kept current by the change log |

**Architecture:**

```
 READ PATH                                         UPDATE PATH

 client cache (max-age 10 s)                       writer
     |  miss or recheck                               |  PUT
     v                                                v
 edge site x50                                     write API
   pointer cache  (TTL 20 s + 10 s)                   |
   byte cache     (id, version)                       |
     |  pointer expired, or bytes missing             |
     v                                                |
 regional tier x5                                     |
   version table  (all 50M ids, memory) <--+          |
   byte store     (full catalog, SSD)      |          |
     |  bytes missing                      |          |
     |  one fetch per key, rate limited    | poll     |
     |  tries another region first         | every 1s |
     v                                     |          v
 +---------------------------------------------------------+
 |  the single database: images, image_bytes, image_changes |
 +---------------------------------------------------------+
```

**Read path:**

1. The client uses its own copy for 10 seconds. After that it sends `If-None-Match`, and most answers are a short 304.
2. The edge looks up the pointer. A fresh pointer gives the version, and the edge returns the bytes from its cache.
3. If the pointer has expired, the edge asks the regional version table. If only the bytes are missing, it asks the regional byte store.
4. If the region lacks the bytes, one worker fetches them. It asks a peer region first and then the database.

**Update path:**

1. The writer sends a PUT, and the database commits the new version in one transaction.
2. Each region polls the change log every second and applies new rows to its version table.
3. Edge pointers expire within 30 seconds and pick up the new version.
4. The first request for the new version pulls the bytes. Each region also fetches new bytes in the background after it reads a change row, so an image that nobody has requested yet is still copied. Old bytes are soon no longer requested, so eviction removes them. No global purge is needed.

**Expected latency:** I assume 15 ms for an edge hit, 50 ms for a regional hit and 250 ms for a database read. With 95% edge hits and 99% regional hits, the mean is 0.95 x 15 + 0.0495 x 50 + 0.0005 x 250, which is about 17 ms. The p99 is a regional hit, so it is near 50 ms.

**Deep dives:**

**1. The staleness bound:** The layers add up, because each one can pick up an old answer just before the layer below it changes.

```
bound = client TTL + edge TTL + stale-while-refresh window + change-log delay
      = 10 s       + 20 s     + 10 s                       + up to 5 s
      = 45 s, which is inside the 60 s target
```

The refresh window must have an end. Without one, a rarely requested image could be served stale hours later, because nothing triggered a refresh in between. The edge can also send the standard `Age` header, and the client then subtracts the time already spent at the edge. That tightens the bound, but many client copies then arrive already expired, and rechecks go up. The bound holds only while regions can read the change log.

**2. The effect of the TTL:** An image with r requests per second at one edge site causes about r / (1 + r x T) pointer checks per second, where T is the TTL.

| TTL | Checks/s for a popular image, r = 1 | Checks/s for a rare image, r = 0.01 |
|---|---|---|
| 5 s | 0.167 | 0.0095 |
| 20 s | 0.048 | 0.0083 |
| 60 s | 0.016 | 0.0063 |
| 300 s | 0.003 | 0.0025 |

A longer TTL cuts checks sharply for popular images and does little for rare ones. In a design without the version table, those checks reach the database, so freshness costs database load directly. In this design they stop at the region. The TTL then trades freshness against edge-to-region traffic, and database load barely moves.

**3. Reading the change log without gaps:** Positions from a database sequence can commit out of order. Row 101 may become visible before row 100, and a simple poller would skip row 100 forever. I would read the database's commit-ordered log if it has one. Otherwise each poll reads again the rows from the last 30 seconds. Repeats are harmless, because a region applies a row only when its version is higher than the stored version. A slow background scan compares the table with the database and repairs any remaining difference.

**4. Protecting the database from a stampede:** Five controls work together.

- **One fetch per key:** Consistent hashing gives each key an owner node in the region. The owner takes a short lease, fetches once, and gives the result to every waiter.
- **Stale answers during a fill:** If the edge holds the previous version, it returns that one while the new bytes load, within the 10 second window.
- **Spread expiry:** Each TTL is shortened by a random amount of up to 10%, so the staleness bound still holds and entries that were loaded together do not expire together.
- **Peers first:** A cold region copies from another region. Copying 1 TB at 10 Gbps takes about 800 seconds. Loading 50 million images from the database at 300 per second would take about 46 hours. The very first load has no peer to copy from. The five regions can split it and share the results, which takes about 9 hours at 1,500 per second.
- **A fixed budget:** Each region may send at most 300 image reads per second to the database. Five regions use 1,500 of the 2,000, and the rest is kept for writes and change-log polls.

If all edges were flushed at once, each region would face up to 100,000 requests per second and 2 GB/s. I size the regional tier for that case. Twelve nodes would each serve about 8,300 requests per second and 170 MB/s. With two copies of each image, a node stores about 170 GB.

**5. Races between versions:** An edge may ask for v17 after the region has moved to v18. If v17 is gone, the region returns v18 and names the actual version. The reverse case occurs when the database fails before the region has fetched v18. The region then returns v17 and names it. The edge stores bytes only under the version that the response names. Pointers never move backward, so a slow, late response cannot restore an old image.

**6. Hot images:** One image may take 100,000 requests per second. Every edge server keeps the hottest images in its own memory. Each site makes one pointer check per TTL window for that image, so all 50 sites together send only about 50 / 20 = 2.5 checks per second.

**7. Urgent removal:** A takedown should not wait 45 seconds. The write API also sends a purge message to all edges, and each edge marks the pointer as deleted. The message carries the deleted version number, so an older answer from a region cannot bring the image back. The TTL remains as the backup if a message is lost. Client copies can still live for 10 seconds.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Invalidation | Versioned keys and short pointer TTL | Purge every edge on every update | A lost purge leaves an old image with no time limit. A TTL always ends. |
| Version source | Regional table fed by the change log | Ask the database when a pointer expires | The table removes about 100,000 checks per second from the database. It costs 4 GB of memory per region. |
| Change delivery | Regions poll every second | A message broker | Five small queries per second are cheap, and there is one less system to run. A broker becomes useful with many more consumers. |
| Regional bytes | Full catalog on SSD | Hot subset in memory | 1 TB is affordable, and reads survive a database outage. For 1 PB, I would keep only the hot subset. |
| Edge | Commercial CDN if it can run the pointer logic | Our own edge sites | Buying is faster. The fallback is a plain CDN with a 20 second TTL and ETag checks. |
| Consistency | Bounded staleness | Every read checks the database | A strict check adds a long trip to each read and makes reads depend on one machine. |

**Why staleness helps:** Permission to be a few seconds old lets the edge answer without asking anyone. This gives low latency, and it also lets reads continue when the layer behind the edge is broken.

**Failure modes and monitoring:**

| Failure | What the system does | What the user sees |
|---|---|---|
| Client cache is empty or cleared | The request goes to the edge as a normal read. | A slightly slower first load. |
| Edge server | The site's load balancer removes it, and neighbors take its keys. | At most one retried request. |
| Edge site | Anycast or DNS sends users to the next nearest site. That site warms from the region. | Slightly slower images for a few minutes. |
| Regional node | The second copy of its images answers. | No visible change. |
| Whole regional tier | Edges first serve what they hold, and send misses to another region. The other four regions go from 5,000 to 6,250 byte misses per second each. | Cached images are normal. Misses take perhaps 100 ms longer. |
| Database | Regions keep serving their full copy. PUT returns 503 with Retry-After. Version tables stop moving. | Images still load, and recent changes do not appear. Writers see a clear error. |
| Database and one region together | Edges serve stale entries for up to 24 hours and use other regions. | Most images load. An image that no cache holds shows a placeholder. |
| Change log stuck | The region measures its delay, raises an alert, and copies newer versions from a peer region if one is ahead. | Old images for longer than 45 seconds. |
| Bad image uploaded | The writer uploads the earlier image again as a new version. | The bad image disappears within the staleness bound. |

I reject writes during a database outage. A queue would hide the error, but it would accept updates that the source of truth has not stored, and it could reorder them. If the product needs queued writes, the API should return 202 and make clear that the update is pending.

An unreachable origin must produce a 503 and never a 404. A cached false 404 would make a real image vanish. True 404 answers come from the version table, so random ids cannot reach the database.

**Recovery:** After an outage, each region reads the change log from its last position. The fill budget stays in force, and it rises in steps while database latency stays normal.

**Metrics and alerts:**

- The main user metrics are availability and p50, p99 latency by region.
- Each tier reports its hit rate for bytes and for pointers separately.
- The database reports image reads per second against the 1,500 budget, and the alert fires at 70%.
- Each region reports its change-log delay. The alert fires at 5 seconds.
- A probe updates a test image every minute and measures how long each region takes to show it. This checks the 60 second promise directly.
- A counter tracks stale answers that were served because of an error.

I would test these paths on purpose. A regular drill blocks the database from the regional tier and confirms that reads continue.

**Follow-ups:**

These answers match the numbers in `question.md`.

1. **Longest staleness:** It is the sum of the TTLs, the refresh window and the change-log delay. Here it is 45 seconds in a healthy system.
2. **Longer or shorter TTL:** A longer TTL means older images and fewer checks. In a simple design the checks reach the database, and here they stop at the region. The table in deep dive 2 gives the numbers.
3. **Value of brief staleness:** The edge can answer without asking another layer. Reads are therefore fast, and the database sees almost none of them.
4. **Cold edge or flushed cache:** One fetch per key, peer copies and the fixed fill budget protect the database. Deep dive 4 explains each control.
5. **One failure per layer:** An edge failure sends users to the next site, and they see a small delay. A regional failure sends misses to another region. A database failure stops writes, and cached images still load.
6. **Three minute explanation:** Trace one read from client to region on the diagram, then trace one update from commit to TTL expiry. End with the bound of 45 seconds and with what happens when the database is down.

**Extra practice questions:** These were written for this bank and are not reported.

1. **A stricter target, such as 5 seconds:** I push the change log to the edges as well. At 50 updates per second and 40 bytes each, a site receives 2 KB/s. The TTL stays as a backup, and the client TTL drops to about 1 second.
2. **Updates grow 100 times to 5,000 per second:** First reads of new versions could reach 25,000 per second, which breaks the budget. I send all fills through one region, so each version is read from the database at most once. That still leaves up to 5,000 reads per second. I would also have the write API place the new bytes in that region's cache after the commit.
3. **Images grow to 5 MB:** Bandwidth becomes the main cost, and the database is a poor home for the bytes. I would raise the fixed constraint with the interviewer and suggest object storage.
4. **A writer must see the new image at once:** The PUT returns version 18, and the client asks with `min_version=18`. An edge with an older pointer asks the region, and the region may ask the database within its budget.
5. **Private images:** The edge checks a signed URL with an expiry time before it reads the cache. The signature is not part of the cache key.

**What a strong answer shows at each level:**

The source does not state a level. These bands are coaching judgment.

- **L3 to L4:** The candidate names the cache layers, does the traffic arithmetic, uses a TTL, and explains one failure per layer. They need some prompts about stampedes.
- **L5:** The candidate separates the version pointer from the bytes without being asked. They give a staleness formula with a number, protect the database with a fetch lease and a budget, and state that reads survive an outage while writes stop.
- **L6 and above:** The candidate sees that version checks can overload the database even with a high byte hit rate, and fixes it. They cover change-log ordering, cold region recovery and compound failures, and they say which guesses to measure first.

**Common mistakes:** Candidates often add database replicas after being told that the database is fixed. Others quote one TTL as the staleness bound and forget that layers add up. A third mistake is to give a hit rate without saying what the remaining misses do to the database.
