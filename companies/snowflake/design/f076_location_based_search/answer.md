# f076 answer: Location-based search

**Short version:** Each place gets a geohash, which turns a two-dimensional position into a sortable key. A search covers its circle with a few cells, reads the places in those cells, and then checks the exact distance. The index is split into geographic buckets, so most searches touch one bucket. Each region holds a full in-memory copy. A relational store is the source of truth, and a change log feeds the index within 60 seconds.

**How to use this page:** In a 60-minute round, spend about 5 minutes on scope, 5 on numbers and 15 on one end-to-end flow. Then offer deep dives 1 and 2, because the source tags this question with "geo index" and "search". The source gives no numbers, so every input here is an assumption from `question.md`. Rates per node need a benchmark.

## **Clarify:**

| Question | Assumed answer |
|---|---|
| Do the objects move? | No. They are places, and that choice allows a prebuilt index |
| How large is the service? | 500 million places and 100,000 searches per second |
| What is the latency target? | p99 below 200 ms and p50 below 50 ms at the gateway |
| Does the user give a radius, a map rectangle, or neither? | A radius up to 50 km, and the same index serves the other two |
| Which sort orders do we need? | Distance and best match |
| Do we need free text, or only categories? | Categories first, and short text on names |
| How fresh must an edit be? | 60 seconds in search, at once on the place page |
| Is a partial answer acceptable? | Yes, when the response says so |

**Say this aloud:** "The data is small and nearly static, and the read rate is high. I will build a read-optimized spatial index and replicate it. I will keep writes on a separate, simple path. If the objects move, the index changes, and I can cover that after the main design."

## **Scale:**

**Reads:**

```text
global peak            = 100,000 searches/s
largest region, 50%    =  50,000 searches/s
largest region fails   -> others carry 30k + 25k = 55k and 20k + 25k = 45k
another region fails   -> steer at most 10k to the largest: 50k + 10k = 60k
size every region for  =  60,000 searches/s
response               = 20 results x 300 B        = 6 KB
global egress          = 100,000 x 6 KB            = 600 MB/s = 4.8 Gbit/s
place pages            = 100,000 / 5               = 20,000 reads/s
```

**Writes:**

```text
place edits    = 1% x 500M / 86,400 s       =  58/s average, plan for 600/s
reviews        = 10M / 86,400 s             = 116/s average, plan for 1,200/s
read to write  = 100,000 peak / 174 average = about 570 to 1
```

**Search index, per copy:**

```text
search fields  = 500M x 100 B (id, cell, position, categories, rating, hours) =  50 GB
cell lists     = 500M x 3 cell levels x 3 categories x 8 B                    =  36 GB
name postings  = 500M x 28 B                                                 =  14 GB
result cards   = 500M x 300 B (name, address line, thumbnail key)            = 150 GB
total                                                                        = 250 GB
```

**Nodes per region:**

```text
bucket queries   = 60,000 searches x 1.2 buckets each   = 72,000/s
one node         = 16 cores / 4 ms CPU per query        = 4,000/s at 100% CPU
plan at 50% CPU  = 2,000/s per node                     -> 36 nodes
chosen           = 48 nodes over 3 zones, 3 copies of the index
memory per node  = 250 GB x 3 / 48                      = 15.6 GB
one zone lost    = 72,000 / 32 nodes                    = 2,250/s, about 56% CPU
```

**Source of truth:** The place records need 500M x 2 KB = 1 TB, or 3 TB with three copies. Reviews need about 500M x 20 x 500 B = 5 TB per copy.

**Lesson from the numbers:** The index fits in memory on a modest cluster. CPU per query decides the node count, so the design must limit how many places each search scores.

## **API:**

```text
POST /v1/places:search
     {lat, lng, radius_m | bbox | none, text?, category?, open_now?,
      min_rating?, price?, sort: distance|best, limit <= 50, cursor?}
  -> {results: [{place_id, name, lat, lng, distance_m, rating, review_count,
                 open_now, thumbnail}],
      next_cursor, partial: bool, radius_used_m}

GET   /v1/places/{place_id}          -> full record, with an ETag
POST  /v1/places                     Idempotency-Key header
PATCH /v1/places/{place_id}          If-Match: version, returns 412 on conflict
POST  /v1/places/{place_id}/reviews  Idempotency-Key header
```

- **Search uses POST:** URLs often end up in access logs, and a precise position is sensitive.
- **Validation:** Latitude lies in [-90, 90] and longitude in [-180, 180]. The service returns 400 for other values.
- **The server computes distance:** The client can update the shown distance while the user walks.

## **Data model:**

| Entity | Key | Main fields | Store |
|---|---|---|---|
| Place | `place_id` | name, address, position, time zone, status, version | relational, sharded by `place_id` |
| Category | `category_id` | parent, names per language | relational, cached everywhere |
| Hours | (`place_id`, weekday) | open and close minutes in local time | relational |
| Special hours | (`place_id`, date) | open and close, or closed | relational |
| Review | (`place_id`, `review_id`) | user, stars, text, time | relational or wide-column |
| Rating total | `place_id` | sum, count | updated from review events |
| Outbox | sequence number | `place_id`, version, change | same database as Place |
| Search entry | (`cell`, `place_id`) | filter fields, quality, version, result card | in-memory index |

**Quality score:** A place with one five-star review must not beat a place with 2,000 reviews. Use a smoothed average: (C x m + sum of stars) / (C + count). Here m is the global mean, and C is about 20 reviews. The index stores this value scaled to 0 to 1.

## **Architecture:**

```text
  client --> geo DNS / edge --> gateway (auth, rate limit)
                                   |
             +---------------------+---------------------+
             | search                                    | place page, edits
             v                                           v
      +--------------+    bucket map              +---------------+
      | Search svc   |<------------- etcd         | Place svc     |--> cache
      | parse, cover,|                            +------+--------+
      | merge, page  |                                   | one transaction
      +--+-----+-----+                                   v
         |     |                                  +---------------+
  result |     | 1 to 4 buckets                   | Place DB      |
  cache  |     v                                  | + outbox      |
         | +-------------------------+            +------+--------+
         | | Index nodes, in memory  |                   | change capture
         | | 256 geographic buckets  |                   v
         | | 3 replicas each         |<--- index  <--- change log <-- review totals
         | +-------------------------+     builder       |
                    ^                                    v
                    +------ nightly snapshot ----- object storage
```

**Read path:**

1. The gateway sends the request to the closest healthy region.
2. The search service maps the text to a category when it can. "Ramen" becomes a category, and "Joe's" stays a name query.
3. It covers the circle with cells and looks up the buckets that own them.
4. It asks one replica of each bucket for its top k. Each replica filters, computes exact distances and returns result cards.
5. It merges the lists, removes duplicates by `place_id` and returns one page with a cursor.

**Latency budget at p99:** The gateway takes 10 ms and parsing with covering takes 5 ms. The bucket calls get a deadline of 120 ms. Merge and response take 15 ms. The total is 150 ms, which leaves 50 ms of slack.

**Write path:** The place service writes the record and an outbox row in one transaction. Change capture copies that row to the log. An index builder in each region applies it to every replica of the right bucket.

## **Deep dives:**

### 1. Spatial index and exact search

**Why a normal index fails:** An index on latitude returns a band around the whole planet. A second index on longitude has the same fault, and intersecting the two bands is slow. We need one key that keeps close points mostly together.

**Geohash:** Halve the longitude range and then the latitude range, and write one bit for each choice. Repeat, and encode every five bits as one character. All places in a cell share a prefix, so a cell is one contiguous range of sorted keys.

| Length | Cell size at the equator | Radius it suits | Most cells that touch the bounding box at the equator |
|---|---|---|---|
| 4 | 39.1 x 19.5 km | 20 km, 50 km | 12, 28 |
| 5 | 4.89 x 4.89 km | 2 km, 5 km | 4, 16 |
| 6 | 1.22 x 0.61 km | 500 m | 6 |
| 7 | 153 x 153 m | dense areas | read cell by cell |

The width shrinks with the cosine of the latitude, so a cell is half as wide at 60 degrees. The box for 5 km then grows from 16 cells to at most 24. Dropping the corner cells that lie outside the circle lowers these counts, for example from 16 to at most 12. The index keeps ready lists at lengths 4, 5 and 6, and it reads length 7 cells from the sorted keys.

**Filter, then refine:**

1. Compute the bounding box of the circle, with the longitude width divided by cos(latitude).
2. List every cell that touches the box, and drop cells that lie fully outside the circle.
3. Read those cells and compute the exact great-circle distance for each candidate.
4. Keep the places inside the radius.

**Boundary problem:** Two places 13.8 m apart can have no shared prefix. The two points in the boundary case of `question.md` have the geohashes `gcpuzzr` and `u10hbp2`. A search on the user's own cell would miss one of them. The cover fixes this, because it comes from the circle and includes every cell that the circle touches. The common rule of nine cells is safe only when the radius is no larger than the cell's shorter side.

**Edge of the map:** Split a box that crosses longitude 180 into two boxes. Near a pole, treat the longitude range as the full circle.

### 2. Best 20 without scoring everything

A radius of 5 km covers 78.5 square km. At 2,000 places per square km, that is 157,000 candidates. Scoring all of them breaks the 4 ms CPU budget.

**Best match:** Each cell keeps one list per category, sorted by quality. The score rises with quality and falls with distance, so each cell has a simple upper bound.

```text
score(p)      = 0.6 * quality(p) + 0.4 * (1 - distance(p) / radius)
bound(c, j)   = 0.6 * quality(list_c[j]) + 0.4 * (1 - min_distance(c) / radius)

heap = {(bound(c, 0), c, 0) for each covered cell c with a non-empty list}
while heap is not empty:
    take the entry (c, j) with the highest bound
    if top-k is full and bound < worst score in top-k: stop
    p = list_c[j]
    if p passes the filters and distance(p) <= radius: offer p to top-k
    push (c, j + 1) if the list has more
```

**Why it is exact:** No unseen place in a cell can beat the bound of that cell's next entry. When the highest bound is below the current kth score, no unseen place can enter the list.

**Check:** A small script compared this rule with a full scan on 300 random synthetic cases. Each case spread 4,000 places evenly over a 12 km square and used a 5 km radius with cells of 1 to 2 km. The top 10 matched every time. The rule examined about 50 places on average, while the radius held about 2,178. Real gains will be smaller, because filters reject many entries.

**Distance sort:** Lists by quality do not help here. Visit small cells in order of their minimum distance and scan each one fully. Stop when the next cell is farther than the kth result. The same loop serves "nearest k" with no radius.

**Dense and empty areas:** Store a place count at every cell. Start with large cells in the heap, and split a cell into its children only when its count is high. This gives the adaptive behavior of a quadtree on top of geohash keys. A desert search reads a few large cells, and a Manhattan search reads many small ones.

**Strict filters:** At 3 am nearly every place fails "open now", so the loop could scan far. Each bucket query has a scan limit of 20,000 entries. When it reaches the limit, it returns what it has and sets `partial`.

### 3. Sharding, replicas and hot spots

| Choice | Buckets per search | Balance | Effect |
|---|---|---|---|
| By hash of `place_id` | all of them | even | Tail latency grows with fan-out |
| By country or city | about 1 | poor | Large cities overload one shard |
| By geohash range, split by load | about 1.2 | good after splitting | Needs a bucket map and rebalancing |

I choose geohash ranges. With hash sharding over 16 shards, 1 - 0.99^16 = 14.9 percent of searches would hit at least one shard at its p99. The fleet would also do about 16 calls per search.

- **Many small buckets:** Split the key space into 256 ranges with similar load. A bucket averages 2 million places and about 1 GB. A node holds 16 bucket replicas.
- **Split points:** Weigh a bucket by queries and by places. An ocean and a desert may share a bucket, while Manhattan gets several.
- **Bucket map:** etcd stores the map from key range to nodes, with a version. Search services watch it and keep a local copy, so etcd is not on the request path.
- **Hot bucket:** The average bucket gets 72,000 / 256 = 281 queries per second. When a big event overloads one, the controller adds replicas. Copying 1 GB takes seconds. A split helps when the load comes from several cells, and replicas help when it comes from one.
- **Slow replica:** If a replica has not answered within the normal p95 time, send the same query to a second one. Cap these hedged calls at 5 percent of traffic, so that they cannot overload a slow cluster.

### 4. Freshness and correct updates

- **Order:** Every change carries the version of its place record. A replica ignores a change with an older version, so repeated and late messages are harmless.
- **Move between buckets:** The builder writes the new entry first and then a tombstone for the old one. For a short time both exist. The merge step keeps the higher version.
- **Closed places:** Closures use the same log with a high-priority topic. The place service also updates the place-page cache with each edit, so a user sees the closure there at once.
- **Ratings:** Review events update a sum and a count. The stream sends a new quality score only when the rounded rating changes, or every hour.
- **Rebuild:** A nightly job builds full bucket snapshots from the database. A new replica loads the snapshot and replays the log from the recorded offset. The job also counts entries that differ, and this finds silent drift.

### 5. If the objects move

Ask about this early, because the answer changes the index. Assume 2 million objects that each report every 5 seconds.

```text
position writes  = 2M / 5 s              = 400,000/s
live state       = 2M x 100 B            = 200 MB
one node         = 100,000 writes/s at 100% CPU (assumed, must be measured)
plan at 50% CPU  = 400,000 / 50,000      = 8 primaries, plus 8 replicas
```

- **Index:** Keep one map from object to its latest position, and one set of object ids per cell. Sorted quality lists are wasteful here, because they would change all the time.
- **Update:** Overwrite the position on every report. Touch the cell sets only when the object enters a new cell, which is much rarer.
- **Ordering:** Each report has a sequence number per object. The node drops a report that is older than the stored one.
- **Expiry:** An object with no report for 30 seconds is left out of results.
- **Search:** The cover and the exact distance check stay the same. An object may have moved since its last report, so the distance is only as good as that report.
- **Durability:** The live state needs no database write. After a crash, one report cycle fills a node again. A log keeps the history for analysis.

### 6. Caching

- **Place pages:** A regional cache holds hot records under the key `place_id`, with the version stored beside the record. The place service updates the cache after each edit, and the cache refuses a version that is older than the one it holds.
- **Search results:** Raw coordinates almost never repeat, so they make a poor key. Snap the user to a length 7 cell and use the key (cell, radius step, category, filters, sort, 15-minute slot).
- **What to store:** Store about 200 candidates for a circle that is larger by the cell's half diagonal, about 110 m. Then compute exact distances for the real position. The order can differ slightly from an uncached search, so I use this path for broad category searches only.
- **Expiry:** Entries last 30 seconds. Cache age adds to pipeline delay, so the pipeline must apply a change within 30 seconds to meet the 60-second target.
- **Sizing:** The node count above ignores this cache. A cache failure therefore costs latency and does not cause an outage.

## **Trade-offs:**

| Option | Strength | Weakness | Use it when |
|---|---|---|---|
| Geohash | Simple keys, works in any ordered store | Cells vary in size, and boundaries need a cover | Static points with prefix ranges |
| Quadtree | Adapts to density | Custom tree in memory, harder to shard and update | One process owns the data |
| R-tree (PostGIS) | Exact shapes, rich queries, exact distance | Harder to scale to this read rate | Up to tens of millions of places, or polygons |
| S2 | Cells of more even size than geohash (within about a factor of two at one level), no trouble at the poles | Needs a library and more explanation | A production build at world scale |
| H3 | Hexagons with even neighbor distances | Children do not nest exactly in parents | Heat maps and movement analysis |

- **Own index or a search engine:** A managed search engine has geo filters, text search and replicas. A small team should start there. I would build a custom index only after a benchmark shows that cost or tail latency is a problem.
- **Full world in each region:** This costs 250 GB x 3 copies x 3 regions = 2.25 TB of memory. It buys simple failover, and it lets a user in Paris plan a trip to Tokyo from the closest region.
- **Result cards in the index:** They cost 150 GB per copy. Without them, 100,000 searches per second would cause 2 million card reads per second on another store.
- **Eventual consistency:** A search can show a place that closed 40 seconds ago. That is a small cost for a read path that never waits for a write.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One index node dies | Its buckets lose one of three replicas | Route to the others and rebuild from the snapshot |
| Every replica of a bucket is down | One area has no results | Try another region, then return `partial` |
| One zone is lost | One third of the capacity is gone | The rest run at about 56 percent CPU |
| One region is lost | Traffic moves to two regions | Each region is sized for 60,000 searches per second |
| The change log stops | Results get older | Keep serving, and alert on age |
| A bad edit hides many places | Results look empty but healthy | Alert on count per bucket, and roll back to the last snapshot |
| Traffic exceeds capacity | Queues grow | Limit the radius, then shed bot and background traffic first |

**Service metrics:** Track p50, p95 and p99 latency by region and radius step. Also track errors, partial responses, buckets per search and entries scanned per search.

**Data metrics:** Track the age of the newest applied change per bucket, the count of places per bucket and the drift found by the nightly job.

**Quality metrics:** Track the share of searches with zero results, by cell and category. Send synthetic searches with known answers every minute, and include points on a cell boundary and at longitude 180.

**Security:** Limit each account and device, because scrapers will walk the grid to copy the data. Watch for clients that cover cells in a regular pattern.

## **Follow-ups:**

These answers match the practice list in `question.md`.

1. **Why geohash?** The places are static points, and we need sortable keys for range sharding. Geohash gives both with little code. S2 is my choice if we need more even cells or good behavior near the poles.
2. **Boundaries?** The cover comes from the circle, and the exact distance check removes the extras. No result depends on a shared prefix.
3. **Dense and empty areas?** Counts per cell decide when to split a cell. Buckets are split by load, so both cases get a fair share of a node.
4. **Shard key and hot shards?** Location ranges keep a search on about one bucket. Hot buckets get more replicas first, and they are split when several cells share the load.
5. **Best 20?** Sorted lists per cell with an upper bound allow an exact early stop, as deep dive 2 shows.
6. **Open now?** Store hours in local time with a time zone name. Convert the current instant to that zone and check special dates before the weekly hours. A place that closes at 2 am has an interval that crosses midnight, so check yesterday's interval too. Fixed UTC offsets fail when daylight saving time changes.
7. **Closed businesses?** Search drops them within 60 seconds. The place page shows the closure at once.
8. **Pagination?** The cursor holds the query hash, the original position, the last sort key and the last `place_id`. An offset would repeat or skip places when the data changes. A score can still change between pages, so the client removes repeats by `place_id`.
9. **Region failure?** Health checks move traffic to the other regions, which already hold the full index. Writes wait for the database to fail over, and reads continue.
10. **Location privacy?** Use the precise position only to answer the request. Logs keep a length 5 cell, about 5 km wide, with a short retention. Location history needs clear consent and a way to delete it.
11. **Moving objects?** The writes now dominate, so the index becomes a map of live positions with one id set per cell. Deep dive 5 gives the numbers.
12. **Inside a warehouse?** A plain join compares every event with every store, which is far too much work. Compute a cell id for each event and store it as a column. Expand each store into the cells that its 2 km circle touches. Join on the cell id, and then apply the exact distance check. A store covers each cell once, so an event and a store meet at most once and the join makes no duplicate pairs. If the table is clustered by cell id, the engine can use the minimum and maximum of each partition to skip most of the data. A dense city cell causes skew, so split it into smaller cells or spread its rows over several workers. This is a batch query that takes seconds or minutes, so it does not replace the serving index.

**Practice variants:**

- **Nearest k:** Visit cells in order of minimum distance, as deep dive 2 describes. Stop at a maximum distance of 50 km, and report the radius that was used.
- **Map view:** Cover the rectangle directly. When the map is zoomed out, return counts per cell and a few top places, because 100,000 pins are useless.
- **Moving objects:** See deep dive 5.
- **Analytic form:** See answer 12.

## **What a strong answer shows at each level:**

The source has no level tag, so these bars are our own view.

- **Mid level:** The candidate picks a spatial index and explains why two plain indexes fail. The candidate handles cell boundaries, separates reads from writes and reaches a working design.
- **Senior:** The candidate links the numbers to the node count and compares shard keys by fan-out. The candidate explains early stopping, freshness, hot areas and one zone failure without being asked.
- **Staff:** The candidate questions the need for a custom index and gives a path that starts with a managed engine. The candidate sets a cost and an error budget, plans for region loss and data drift, and separates the serving index from the analytic copy. The candidate also decides which parts not to build.

**Common mistakes:** Weak answers never ask whether the objects move. They read only the user's own cell. They hash by `place_id` without mentioning fan-out. Some spend the time on review features and never explain the search. Others treat 500 million rows as big data, although the whole index fits in 250 GB.
