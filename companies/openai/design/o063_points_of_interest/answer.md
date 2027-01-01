# o063 answer: Points of interest search (Yelp-like)

**Short version:** Each place gets a geohash, which turns a two-dimensional position into a sortable key. A search covers its circle with a few cells, reads the places in those cells, and then checks the exact distance. The index is split into geographic buckets, so most searches touch one bucket. Each region holds a full in-memory copy. A relational store is the source of truth, and a change log feeds the index within 60 seconds.

**Two stages:** Start with the simple version in deep dive 1, which is a SQL table with geohash columns, read replicas and a cache. The source page expects that design. Then explain when it stops being enough, and move to the in-memory index that the rest of this page describes.

**Plan for the round:** The source suggests 5 minutes to clarify, 5 for the high-level design, 20 for the geographic index, 10 for scaling and 5 for updates. That makes 45 minutes. The index comes up in nearly every reported round and sharding in about a third, so spend practice time in that order. Mention the neighbor cells early, even if nobody asks. The source gives the 500 million places, the 100,000 queries per second, the 100 ms target and the 95% read share. The other inputs are assumptions from `question.md`, and rates per node need a benchmark.

## **Clarify:**

| Question | Assumed answer |
|---|---|
| What does "under 100 ms" mean? | p99 below 100 ms at the gateway |
| Must the nearest places be exact, or is close enough fine? | Exact for the distance sort |
| Is 100,000 per second the peak or the average? | It is the global peak for searches |
| Does the user give a radius, a map rectangle, or neither? | A radius up to 50 km, and the same index serves the other two |
| Which sort orders do we need? | Distance and best match |
| Do we need free text, or only categories? | Categories first, and short text on names |
| Do the places move? | No, and that choice allows a prebuilt index |
| How fresh must an edit be? | Normally 60 seconds in search, five minutes at most, and at once on the place page |
| Is a partial answer acceptable? | Yes, when the response says so |

**Say this aloud:** "The data is small and nearly static, and the read rate is high. I will build a read-optimized spatial index and replicate it. I will keep writes on a separate, simple path."

## **Scale:**

**Reads:**

```text
global peak            = 100,000 searches/s
largest region, 50%    =  50,000 searches/s
largest region fails   -> others carry 30k + 25k = 55k and 20k + 25k = 45k
size every region for  =  60,000 searches/s
response               = 20 results x 300 B        = 6 KB
global egress          = 100,000 x 6 KB            = 600 MB/s = 4.8 Gbit/s
place pages            = 100,000 / 5               = 20,000 reads/s
```

**Writes:**

```text
from the source    = 5% x 100,000           = 5,000/s, and this is the planning number
my own estimate    = place edits 1% x 500M / 86,400 s =  58/s average
                   + reviews 10M / 86,400 s           = 116/s average
                   = 174/s average
index updates      = 5,000/s x 3 copies / 48 nodes    = 313/s per node
```

The two figures differ by a factor of about 29. I would say so and plan for the larger one. There are still 20 searches for each write, so the design does not change.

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

**Latency budget at p99:** The gateway takes 5 ms and parsing with covering takes 5 ms. The bucket calls get a deadline of 60 ms. Merge and response take 10 ms. The total is 80 ms, which leaves 20 ms of slack below the 100 ms target. A bucket that misses the deadline is left out, and the response says `partial`.

**Write path:** The place service writes the record and an outbox row in one transaction. Change capture copies that row to the log. An index builder in each region applies it to every replica of the right bucket.

## **Deep dives:**

### 1. The simple version in SQL

```sql
CREATE TABLE places (
  place_id   BIGINT PRIMARY KEY,
  name       VARCHAR(255),
  latitude   DECIMAL(9,6),   -- six decimals are about 0.1 m
  longitude  DECIMAL(9,6),
  geohash_4  CHAR(4),        -- three lengths serve three zoom levels
  geohash_5  CHAR(5),
  geohash_6  CHAR(6),
  category   VARCHAR(50),
  rating     DECIMAL(2,1)
);
CREATE INDEX idx_gh6_category ON places (geohash_6, category);
CREATE INDEX idx_gh5_category ON places (geohash_5, category);
```

One search runs in four steps.

1. Compute the user's cell. The position (37.7749, -122.4194) gives `9q8yyk` at length 6.
2. Add the 8 cells around it. I would say this step without being asked.
3. Read the candidates from the index.
4. Compute the exact distance of each candidate, sort, and return the top K.

```sql
SELECT place_id, name, latitude, longitude, rating
  FROM places
 WHERE geohash_6 IN ('9q8yyj', '9q8yym', '9q8yyt',
                     '9q8yyh', '9q8yyk', '9q8yys',
                     '9q8yy5', '9q8yy7', '9q8yye')
   AND category = 'coffee';
```

**Use the index that matches the length:** A query on `geohash_5` cannot use the index on `(geohash_6, category)` as an equality search, because `geohash_5` is another column. It needs its own index, or it must ask for the range `geohash_6 LIKE '9q8yy%'`. The range then reads all categories in the cell. PostgreSQL uses an index for such a `LIKE` only with the C collation or a pattern operator class.

**Exact nearest K:** Nine cells do not prove that the answer is exact. Measure the distance from the user to the nearest edge of the three by three block. If the Kth result is no farther than that edge, no place outside the block can be closer. If it is farther, or if the block holds fewer than K places, repeat the search with the next shorter length. I tested this rule against a full scan on 300 synthetic cases on a flat plane, and it was exact each time. A search that stopped at the first block with 10 places was wrong in 85 of the 300 cases.

**Scaling it:** One primary takes the writes, and read replicas serve the searches. If one replica can serve 2,000 searches per second, which is a guess to benchmark, 100,000 searches need 50 replicas before any cache. Redis holds the results of popular searches, and a CDN serves map tiles and photos.

**When I would leave this version:** Two signs matter. Dense cells return tens of thousands of rows for a search that needs 20, and the replica count grows only to pay for that waste. The index nodes in the architecture above fix both with sorted lists for each cell.

### 2. Geohash in detail

**Why a normal index fails:** An index on latitude returns a band around the whole planet. A second index on longitude has the same fault, and intersecting the two bands is slow. We need one key that keeps close points mostly together.

**Encoding:** Halve the longitude range and then the latitude range, and write one bit for each choice. The bit is 1 for the upper half. Repeat, and encode every five bits as one character. The 32 characters are the ten digits and the letters without `a`, `i`, `l` and `o`.

```text
position (37.7749, -122.4194)
bit 1, longitude: -122.4 < 0    -> 0   range is now [-180, 0]
bit 2, latitude:    37.8 >= 0   -> 1   range is now [0, 90]
bit 3, longitude: -122.4 < -90  -> 0   range is now [-180, -90]
bit 4, latitude:    37.8 < 45   -> 0   range is now [0, 45]
bit 5, longitude: -122.4 >= -135 -> 1  range is now [-135, -90]
01001 = 9 -> the first character is "9", and six characters give "9q8yyk"
```

All places in a cell share a prefix, so a cell is one contiguous range of sorted keys.

| Length | Bits (longitude + latitude) | Cell size at the equator | Radius it suits | Most cells that touch the bounding box at the equator |
|---|---|---|---|---|
| 4 | 10 + 10 | 39.1 x 19.6 km | 20 km, 50 km | 12, 28 |
| 5 | 13 + 12 | 4.89 x 4.89 km | 2 km, 5 km | 4, 16 |
| 6 | 15 + 15 | 1.22 x 0.61 km | 500 m | 6 |
| 7 | 18 + 17 | 153 x 153 m | dense areas | read cell by cell |

An interviewer may expect the short form: length 5 is about 5 by 5 km, and length 6 is about 1.2 by 0.6 km. An odd length gives a square cell at the equator, because longitude gets one extra bit and its range is twice as long. An even length gives a cell that is twice as wide as it is high.

The width shrinks with the cosine of the latitude, so a cell is half as wide at 60 degrees. In San Francisco a length 5 cell is about 3.9 km wide. The box for 5 km then grows from 16 cells at the equator to at most 24 at 60 degrees. Dropping the corner cells that lie outside the circle lowers these counts, for example from 16 to at most 12. The index keeps ready lists at lengths 4, 5 and 6, and it reads length 7 cells from the sorted keys.

**Filter, then refine:**

1. Compute the bounding box of the circle, with the longitude width divided by cos(latitude).
2. List every cell that touches the box, and drop cells that lie fully outside the circle.
3. Read those cells and compute the exact great-circle distance for each candidate.
4. Keep the places inside the radius.

**Boundary problem:** Two places 13.8 m apart can have no shared prefix, as the example in `question.md` shows. A search on the user's own cell would miss one of them. The usual fix reads the user's cell and its 8 neighbors. That fix is safe only when the radius is no larger than the shorter side of the cell at that latitude. The cover above is the general form, because it comes from the circle and includes every cell that the circle touches.

**Finding a neighbor:** Take the center of the cell, add one cell width or height, and encode again. The longitude wraps at 180. Split a box that crosses longitude 180 into two boxes.

**Poles:** All meridians meet at a pole, so cells get very narrow. At 89 degrees a length 6 cell is only about 21 m wide, and 8 neighbors cover almost nothing in that direction. A row that touches the pole also has no neighbor beyond it. If the circle contains a pole, I use the full longitude range for those latitudes. Few places exist above 85 degrees, so scanning that whole band is cheap. A service that needs real work at the poles should use S2, whose cells stay nearly even there.

### 3. Quadtree and the exact nearest N

**Structure:** The root covers the world. A node that holds more than, for example, 100 places splits into four equal quadrants. Only leaves hold places. A dense city therefore gets small leaves, and a desert gets one large leaf.

**Size:** Suppose that leaves are half full on average. Then 500M / 50 = 10M leaves and about 3.3M inner nodes, because each split turns one leaf into four. At 64 bytes per node, the nodes take about 0.85 GB. The entries take 500M x 24 B = 12 GB. One machine can hold the whole tree, so sharding serves the load and not the memory.

**Exact nearest N:** The short form is to start at the user's leaf and widen to neighbor nodes when it holds too few points. The user's leaf alone is not enough even when it is full, because a closer place can sit just across its border. A priority queue makes the search exact.

```text
best = the N closest places so far, in a max-heap
queue = {(0, root)}, ordered by the smallest possible distance from the user to the node's box
while queue is not empty:
    take the node with the smallest distance d
    if best holds N places and d >= the worst distance in best: stop
    if the node is a leaf: compute the exact distance of each place and offer it to best
    else: add the four children with their box distances
```

The user's own leaf comes out first, because its box distance is 0. Every node that is still in the queue at the stop is at least as far away as the Nth result, so no unseen place can be closer. The bounding circle has the Nth distance as its radius, and it shrinks as better places arrive.

**Check:** I compared this search with a full scan on 300 synthetic cases with N = 10. Each tree held 20,000 places in clusters on a flat 100 km square, with at most 100 places per leaf. All 300 answers matched. A search opened 2.3 leaves and examined 111 places on average. Reading only the user's own leaf was wrong in 180 of the 300 cases.

**Making it faster:**

- Choose the leaf size by measurement. Large leaves mean more distance checks, and small leaves mean more steps through the tree.
- Store a count for each common category in each node. A search for coffee then skips a branch that has none.
- Build the tree in one pass from sorted keys, and store the leaves next to each other in memory.
- Replace the tree in place only for small changes, and build a new copy each night.

**Storing it in a database:** Give each node a path of digits from 0 to 3, one digit for each level. This path is often called a quadkey.

```text
node(path PRIMARY KEY, is_leaf, place_count)
place(place_id, full_path, ...)   with an index on full_path
children of "0231" are "02310", "02311", "02312", "02313"
places of node "0231" = every full_path that starts with "0231"
```

Each place stores its path at the deepest level. A split then adds four node rows and changes no place row. This form shows that a quadtree and a geohash index are close relatives: both are prefixes of interleaved bits. The quadtree adds a split rule that follows the density.

| | Geohash | Quadtree |
|---|---|---|
| Fit with SQL | Easy, one text column and a normal index | Needs its own code or a path column |
| Boundaries | Must read the neighbor cells | The search through the tree reaches them |
| Uneven density | Fixed cells | Cells follow the density |
| Updates | One row changes | A change can split or merge nodes |
| Sharding | Ranges of prefixes | Subtrees, with a map from subtree to server |
| Best use | A normal SQL backend | Exact nearest N and very uneven density |

### 4. Best 20 without scoring everything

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

**Check:** I compared this rule with a full scan on 300 random synthetic cases. Each case spread 4,000 places evenly over a 12 km square and used a 5 km radius with cells of 1 to 2 km. The top 10 matched every time. The rule examined 43 places on average, while the radius held 2,184. Real gains will be smaller, because filters reject many entries.

**Distance sort:** Lists by quality do not help here. Visit small cells in order of their minimum distance and scan each one fully. Stop when the next cell is farther than the kth result. The same loop serves "nearest K" with no radius, and it is the quadtree search of deep dive 3 on geohash cells.

**Dense and empty areas:** Store a place count at every cell. Start with large cells in the heap, and split a cell into its children only when its count is high. This gives the adaptive behavior of a quadtree on top of geohash keys. A desert search reads a few large cells, and a Manhattan search reads many small ones.

**Strict filters:** At 3 am nearly every place fails "open now", so the loop could scan far. Each bucket query has a scan limit of 20,000 entries. When it reaches the limit, it returns what it has and sets `partial`.

### 5. Sharding, replicas and hot spots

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
- **Everyone searches Times Square:** These searches share a few cells, so a split cannot spread them. Most of them also ask for the same thing. The result cache answers the repeats, and one request fills a missing entry while the others wait for it. Extra replicas take the rest.
- **Consistent hashing:** The source names hashing with virtual nodes as a fix for dense cities. It hashes each short prefix to a point on a ring, so the many cells of a city spread over many servers. The cost is that neighbor cells then live on different servers, so one search calls more of them. It also cannot help when a single cell is hot. I prefer ranges that are split by load, and I would name hashing as the simpler choice.
- **Slow replica:** If a replica has not answered within the normal p95 time, send the same query to a second one. Cap these hedged calls at 5 percent of traffic, so that they cannot overload a slow cluster.

### 6. Freshness and correct updates

- **Order:** Every change carries the version of its place record. A replica ignores a change with an older version, so repeated and late messages are harmless.
- **Move between buckets:** The builder writes the new entry first and then a tombstone for the old one. For a short time both exist. The merge step keeps the higher version.
- **Owner edit:** An owner changes the opening hours through `PATCH /v1/places/{place_id}`. The write goes to the primary database, and the cached place page is replaced in the same request path. Search follows through the change log.
- **Chain with 500 locations:** The chain sends one job with 500 changes and a job ID. A background worker applies them one by one, and a repeated job skips the changes that are already done. The job has its own rate limit, so it does not delay single edits. The chain sees a result for each location, because 499 good changes must not wait for a bad one.
- **New places:** The source accepts a delay of five minutes for a new restaurant. My normal delay is 60 seconds, and the alert fires well before five minutes.
- **Closed places:** Closures use the same log with a high-priority topic. The place page also reads the primary data, so a user sees the closure there at once.
- **Ratings:** Review events update a sum and a count. The stream sends a new quality score only when the rounded rating changes, or every hour.
- **Rebuild:** A nightly job builds full bucket snapshots from the database. A new replica loads the snapshot and replays the log from the recorded offset. The job also counts entries that differ, and this finds silent drift.

### 7. Caching

- **Place pages:** A regional cache holds hot records, with the version in the key. The place service updates the cache after each edit.
- **Map tiles and photos:** A CDN serves them, because they are the same for all users.
- **Search results:** Raw coordinates almost never repeat, so they make a poor key. Snap the user to a length 7 cell and use the key (cell, radius step, category, filters, sort, 15-minute slot).
- **What to store:** Store about 200 candidates for a circle that is larger by the cell's half diagonal, about 110 m. Then compute exact distances for the real position. The order can differ slightly from an uncached search, so I use this path for broad category searches only.
- **Expiry:** Entries last 30 seconds. Cache age adds to pipeline delay, so the pipeline must apply a change within 30 seconds to meet the 60-second target.
- **Sizing:** The node count above ignores this cache. A cache failure therefore costs latency and does not cause an outage.

## **Trade-offs:**

| Option | Strength | Weakness | Use it when |
|---|---|---|---|
| Geohash | Simple keys, works in any ordered store | Cells vary in size, and boundaries need a cover | Static points with prefix ranges |
| Quadtree | Adapts to density, exact nearest N | Custom tree, harder to shard and update | One process owns the data |
| R-tree (PostGIS) | Exact shapes, rich queries, exact distance | Harder to scale to this read rate | Up to tens of millions of places, or polygons |
| S2 | Near-equal cells, no trouble at the poles | Needs a library and more explanation | A production build at world scale |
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

These answers match the list in `question.md`. The source reports the first nine, and the others were written for this bank.

1. **Encoding?** Halve longitude and latitude in turn, write one bit per step and map each five bits to one of 32 characters. Deep dive 2 works through the first character of San Francisco.
2. **Cell sizes?** Length 5 is about 5 by 5 km, and length 6 is about 1.2 by 0.6 km, both at the equator. I use length 6 for a walk of up to 600 m and length 5 for a few kilometers.
3. **Boundaries?** I read the user's cell and its 8 neighbors, or the full cover of the circle for a larger radius. Then the exact distance check removes the extras. No result depends on a shared prefix.
4. **Poles?** Cells become narrow strips, and the 8 neighbors no longer cover the circle. I scan the whole band near the pole, or I use S2.
5. **Geohash or quadtree?** Geohash is simple and works in SQL, but its cells ignore the density. A quadtree adapts and gives exact neighbors, but it needs custom code and careful updates. I choose geohash here, because the places are static points and I need sortable keys for range sharding.
6. **Exact nearest N?** Search the tree with a priority queue ordered by box distance. Stop when the next box is at least as far as the Nth place. Category counts and a good leaf size make it faster.
7. **Quadtree in a database?** Store each node under its path of digits, and store the full path with each place. A node is then a prefix range.
8. **Sharding and Times Square?** Location ranges keep a search on about one bucket. Hot buckets get more replicas first, and they are split when several cells share the load. The result cache absorbs repeated searches.
9. **Owner edits and chains?** One edit goes to the primary, replaces the cached page and reaches search through the change log. A chain sends one background job with a result for each location.
10. **R-tree, S2 or H3?** I use an R-tree in PostGIS for shapes and medium data. S2 is my choice if we need even cells or good behavior near the poles. H3 suits maps of demand and movement.
11. **Dense and empty areas?** Counts per cell decide when to split a cell. Buckets are split by load, so both cases get a fair share of a node.
12. **Best 20?** Sorted lists per cell with an upper bound allow an exact early stop, as deep dive 4 shows.
13. **Open now?** Store hours in local time with a time zone name. Convert the current instant to that zone and check special dates before the weekly hours. A place that closes at 2 am has an interval that crosses midnight, so check yesterday's interval too. Fixed UTC offsets fail when daylight saving time changes.
14. **Closed businesses?** Search normally drops them within 60 seconds. The place page shows the closure at once.
15. **Pagination?** The cursor holds the query hash, the original position, the last sort key and the last `place_id`. An offset would repeat or skip places when the data changes. A score can still change between pages, so the client removes repeats by `place_id`.
16. **Region failure?** Health checks move traffic to the other regions, which already hold the full index. Writes wait for the database to fail over, and reads continue.
17. **Location privacy?** Use the precise position only to answer the request. Logs keep a length 5 cell, about 5 km wide, with a short retention. Location history needs clear consent and a way to delete it.

**When the topic is announced in advance:** The bar for completeness is higher. I would bring the numbers, the failure table and the simple version with its limits. I would also name the basics aloud: a load balancer in front of several service instances, a replica that is promoted when the primary dies, and copies in several regions.

**Practice variants:**

- **Map view:** Cover the rectangle directly. When the map is zoomed out, return counts per cell and a few top places, because 100,000 pins are useless.
- **Moving objects:** Positions change every few seconds, so prebuilt sorted lists are wasteful. Keep the latest position per object in memory with a short expiry, and move the object between cell sets when it changes cell.
- **Tool for an assistant:** The model fills a typed request, and the server validates it. Results carry a `place_id` and a time stamp, so the answer can cite real places. "Quiet" is not a stored fact, so the model must say when it infers it from reviews. Review text is untrusted input and must never be treated as an instruction. One question may cause several calls, so set a limit per conversation.

## **What a strong answer shows at each level:**

The page has no level tag, so these bars are our own view.

- **Mid level:** The candidate picks a spatial index and explains why two plain indexes fail. The candidate handles cell boundaries, separates reads from writes and reaches a working design.
- **Senior:** The candidate links the numbers to the node count and compares shard keys by fan-out. The candidate explains early stopping, freshness, hot areas and one zone failure without being asked.
- **Staff:** The candidate questions the need for a custom index and gives a path that starts with a managed engine. The candidate sets a cost and an error budget, plans for region loss and data drift, and decides which parts not to build.

**Common mistakes:** The source names four: saying "an index" without the geohash length, forgetting the 8 neighbors, ignoring hot shards, and not knowing how geohash works inside. Other weak answers hash by `place_id` without mentioning fan-out. Some spend the time on review features and never explain the search. Others treat 500 million rows as big data, although the whole index fits in 250 GB.
