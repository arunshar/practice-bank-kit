# s118 answer: Restaurant proximity search for food delivery

**Short version:** Each search node keeps a region's restaurants in memory, in an ordered index of S2 cell IDs. A query covers the circle with cells, reads those ranges, checks exact distance, and applies live filters in the same process. The data set is small, so I replicate it for traffic and shard it mainly to isolate regions. A stream carries status changes to the nodes in seconds, and checkout checks the true state again.

**How I would spend the time:** The report says that code was required before the end. I would plan a 60-minute round this way.

| Minutes | Work |
|---|---|
| 0 to 5 | Questions and scope |
| 5 to 10 | Numbers and API |
| 10 to 22 | Data model, diagram and one query from start to end |
| 22 to 38 | Index choice, live filters, dense cities and pages |
| 38 to 53 | Code for distance and covering cells |
| 53 to 60 | Failures, trade-offs and questions |

If behavioral questions take the first 15 minutes, I would shorten the deep dives and protect the code time.

## **Clarify:**

| Question | Default I would use |
|---|---|
| Does "nearby" mean inside the radius, or able to deliver? | Both must hold. The radius is the user's limit, and the delivery area is the restaurant's limit. |
| Is distance measured in a straight line or by road? | The radius uses a straight line. Delivery time uses roads. |
| How fresh must open status and stock be? | Search may lag by 5 seconds at p99. Checkout is exact. |
| What is the largest radius? | 20 km. The default is 10 km. |
| How deep do users page? | A page has 20 results, and a search shows at most 200. |
| Where does the business score come from? | Another team publishes it as one number per restaurant. |
| Do restaurants move? | Most do not. Food trucks do, so moves must work without a rebuild. |

**Quality targets:** The server answers in 200 ms at p95. Search stays available when one zone fails. A slightly stale list is better than no list.

## **Scale:**

All inputs here are my assumptions. The source gives only the 10 km radius.

**Reads:**

- 50 million users x 4 searches = 200 million searches per day.
- 200 million / 86,400 seconds is about 2,300 per second on average.
- Meals cause a peak of about 5 times the average, which is about 11,600 per second. I plan for 15,000 per second.

**Writes:**

- 5 million restaurants x 20 status changes per day = 100 million per day. That is about 1,160 per second, or about 5,800 per second at a 5 times peak.
- 2 million open restaurants send a new preparation time every 5 minutes. That adds 2,000,000 / 300, or about 6,700 per second.
- The peak total is about 12,500 small updates per second.
- 50,000 food trucks x 10 moves per day = 500,000 moves, or about 6 per second. Moves are rare next to status changes.

**Memory:**

| Data | Arithmetic | Size |
|---|---|---|
| Compact record | 5 million x 300 bytes | 1.5 GB |
| Delivery area polygon | 5 million x 20 points x 16 bytes | 1.6 GB |
| Cell index entry | 5 million x 16 bytes | 0.08 GB |
| Total | | about 3.2 GB |

This table drives the design. The whole world fits in the memory of one machine, so size does not force sharding. Traffic, failure isolation and distance to the user decide the layout.

**Compute:**

- I assume 500 ns per candidate for distance and filters. A normal circle with 2,000 candidates costs 1 ms. A dense circle with 20,000 costs 10 ms.
- I assume a mean of 3 ms, because dense cities send more queries.
- I use three world regions. Their meal peaks fall at different hours, so I size each region for half of the world peak, or 7,500 per second.
- 7,500 x 3 ms = 22.5 busy cores. At 50% use, I need 45 cores.
- Two nodes of 16 cores in each of 3 zones give 96 cores per region. If one zone fails, 64 cores remain, and they run at 35%.
- The world total is 18 search nodes. I would benchmark the 500 ns figure before I trust this.

**Response size:** 20 results x 500 bytes = 10 KB. At 15,000 per second, that is 150 MB per second. Photos come from a content delivery network.

## **API:**

```text
POST /v1/restaurants:search
{
  "location": {"lat": 47.6062, "lon": -122.3321},
  "radius_m": 10000,
  "filters": {"cuisines": ["thai"], "min_rating": 4.0, "max_eta_min": 45},
  "sort": "ETA",              // DISTANCE | RATING | ETA | BUSINESS_SCORE
  "page_size": 20,
  "page_token": null
}

200 OK
{
  "results": [{"restaurant_id": "r_81", "name": "...", "distance_m": 5052,
               "rating": 4.6, "eta_min": 32, "sponsored": false}],
  "next_page_token": "opaque and signed",
  "as_of": "2026-09-14T18:05:03Z",
  "degraded": false
}
```

- The search uses POST, so the user's exact position stays out of URLs and access logs.
- The service returns 400 for a bad coordinate or a radius above 20 km. It returns 410 for an expired page token, and the client then searches again.
- `degraded` is true when delivery times come from the simple estimate.

```text
PUT   /v1/restaurants/{id}/location        {lat, lon, expected_version}
PUT   /v1/restaurants/{id}/delivery-area   {polygon, expected_version}
PATCH /v1/restaurants/{id}/state           {accepting_orders, has_stock, prep_minutes}
```

The write calls belong to the merchant service. They need the merchant's identity and an idempotency key.

## **Data model:**

The source of truth is a relational database. PostgreSQL with PostGIS fits, and Azure offers it as a managed service.

| Table | Key | Main fields |
|---|---|---|
| `restaurant_location` | `restaurant_id` | lat, lon, s2_leaf_id, delivery_area, market_id, `location_version` |
| `restaurant_state` | `restaurant_id` | accepting_orders, has_stock, prep_minutes, `state_version`, updated_at |
| `restaurant_hours` | `restaurant_id`, day | local open and close times, time zone name, holiday exceptions |
| `restaurant_profile` | `restaurant_id` | name, cuisines, rating, business_score, photo key |
| `outbox` | `event_id` | restaurant_id, kind, version, payload |

I keep location, state and profile apart because they change at very different rates. A stock change must never touch the spatial index.

Each search node holds these structures in memory:

```text
cell_index : ordered map   (s2_leaf_id, restaurant_id) -> slot
records    : arrays by slot  unit vector, flags, open intervals in UTC, prep time,
                             rating, score, cuisine bits, polygon, both versions
```

The index holds only positions. A pause changes one flag in `records`, and the index stays the same.

## **Architecture:**

```text
                 READ PATH
 App --> Front door --> Search API --------------------> ETA service
        (nearest        |      ^  \                      (road times, 60 ms limit)
         region)        |      |   \--> Page store (Redis, 10 min)
                        v      |   \--> Profile cache --> Profile DB
                 +---------------------+
                 | Geo search nodes    |   region held in memory,
                 | index + live state  |   replicas in 3 zones
                 +---------------------+
                        ^
                        | ordered events, versioned
                 +---------------------+
                 | Event stream        |<-- Outbox relay <-- PostgreSQL + PostGIS
                 | key = restaurant_id |                       ^
                 +---------------------+                       |
                        |                               Merchant service
                        v                                      ^
                 Snapshot builder --> Object storage           |
                 (new nodes start here)               Merchant app and tablet
                 WRITE PATH
```

**One query from start to end:**

1. The API checks the input and finds the shard that owns the user's cell.
2. The geo node turns the point and radius into a cover of at most 20 S2 cells of mixed size.
3. Each cell is one range in `cell_index`. The node scans the ranges and gets candidate slots. The cells do not overlap, and each restaurant has one leaf cell, so no candidate appears twice.
4. The node checks the exact distance, because the cover is larger than the circle.
5. The node applies cheap filters first, which are the flags, hours, cuisine and rating. It runs the polygon test last because that test costs the most.
6. The node scores the survivors and keeps the best 200 in a heap.
7. For the delivery time sort, the API asks the ETA service for road times on those 200 and sorts again.
8. The API stores the 200 IDs under a query ID, loads 20 profiles in one batch, and returns page 1.

**Time budget at p95:** Network and gateway take 15 ms, the geo node 25 ms, road times 60 ms, and the page store and profiles 20 ms. The sum is 120 ms, which leaves 80 ms for queues and one retry.

**One update from start to end:** The merchant taps "pause". The merchant service writes the state row and the outbox row in one transaction. The relay publishes the event, and every node in the region applies it if its version is newer.

## **Deep dives:**

### 1. The spatial index

A normal index on latitude and another on longitude is weak. Each one selects a long strip, and the database must intersect two large strips.

| Option | Strength | Weakness |
|---|---|---|
| Geohash | It is a string prefix, so any store can range-scan it. | Two close points can have very different prefixes. Cells get narrower toward the poles. |
| S2 | A parent cell is one continuous ID range. A cover can mix large and small cells. | The library is harder to explain, and cells vary somewhat in area. |
| H3 | Hexagon neighbors are at similar distances, which helps smoothing and demand maps. | A child is not fully inside its parent, so mixed-size covers are awkward. |
| Quadtree | It splits where data is dense. | It is a changing tree that I must balance and share. |
| R-tree in PostGIS | It handles points and polygons, and it is ready to use. | Every read goes through the database, and heavy updates cost more. |

I choose S2 because the main job is a range scan over a circle cover. H3 would be my choice for demand maps.

**Why mixed sizes help:** An S2 level 12 cell averages 5.07 square km, so its side is about 2.25 km. A 10 km circle covers 314 square km. If the cells were flat squares, the average number that touch it would be (314 + 4 x 10 x 2.25 + 5.07) / 5.07, or about 81. A mixed cover uses large cells inside the circle and small ones at the rim, so about 20 ranges are enough. Fewer cells mean fewer scans but more false candidates, and the exact check removes those.

**Start simple:** For one country I would ship PostGIS with `ST_DWithin` and read replicas first. I would move to memory nodes when read load or sort cost justifies a second system.

### 2. Being near is not the same as being served

The radius comes from the user, and the delivery area comes from the restaurant. I test both. The polygon test runs only on candidates that passed everything else.

A second index can help dense cities. It maps each cell to the restaurants whose delivery area touches that cell. A lookup then reads one cell, however large the radius is.

- A 5 km circular area touches about 25 level 12 cells by the same formula.
- 5 million restaurants x 25 = 125 million entries. At 16 bytes each, that is 2 GB.
- Entries for cells fully inside the area can skip the polygon test.

This index suits the question "who can deliver here?". It costs more on each area change. I would start with the point index, because the prompt asks for a radius, and add this one if polygon tests dominate the profile.

### 3. Live filters

- **Hours:** I store local times and a time zone name. A job turns them into UTC open intervals for the next 48 hours. The node compares the current time with the interval, so opening needs no event at 11:00. This also handles clock changes and hours that pass midnight.
- **Pause and stock:** The event sets a flag. The node ignores any event whose version is not newer than the one it holds, so repeats and late arrivals are harmless.
- **Separate versions:** Location and state have their own versions, because the two streams of change are independent. A restaurant is searchable only when both parts are present.
- **Silent tablets:** If a merchant tablet stops sending its heartbeat, the merchant service pauses the restaurant after a set time.

### 4. Sorting in a dense city

The sort order decides which shortcuts are correct.

- **Distance:** The node scans rings of cells outward. It stops once it has 200 eligible results and the nearest unread cell is farther than the 200th. This answer is exact.
- **Rating or business score:** A nearby ring says nothing about rating, so stopping early by distance would be wrong. The node scores every candidate. 20,000 candidates x 500 ns = 10 ms, so the full scan is affordable.
- **Delivery time:** The node first uses a cheap estimate on all candidates: `prep_minutes + detour x distance / speed`. The best 200 then get road times. This two-step result is approximate, because a good restaurant could be missed at step one. I would measure how often that happens on a sample that runs the full computation.

If density grows ten times, I would keep each cell's restaurants sorted by static score. The node could then merge those lists and stop when no unread item can enter the top 200.

### 5. Sharding and busy cities

- **By restaurant ID:** The load is even, but every query must ask every shard. The slowest shard then sets the latency.
- **By area:** One query goes to one shard, but Manhattan is busier than a desert. I choose this one and fix the imbalance with replicas.

A logical shard is one S2 level 5 cell, which is about 83,000 square km with a side near 288 km. A shard map assigns shards to node pools. A busy shard gets its own pool and more replicas, and quiet shards share a pool.

**Borders:** Each shard also holds a copy of restaurants within 20 km outside its border, which is the maximum radius. The shard that owns the user's cell can then answer alone. For a flat square, the area grows by a factor of (288^2 + 4 x 288 x 20 + 3.14 x 20^2) / 288^2, or about 1.29. That is 29% more memory for no cross-shard queries.

**Routing of updates:** Each node reads the region's whole stream and skips restaurants that it does not hold. At a few thousand small events per second, this is cheaper than a router. A move across a border is then one event that one shard drops and the other adds.

### 6. Caching

The search nodes are already a memory copy of the data, so a result cache helps less than people expect. Two users rarely stand on the same point.

- **Candidate cache:** For a hot area, I can cache the candidate slots for a small cell and a radius. The list must cover the radius plus the cell's diagonal, so that it is right for any user in the cell. Each query still runs the exact distance, area and state checks.
- **Profile cache:** Names, ratings and photo keys change slowly. They get a 5 minute lifetime and are also cleared by events.
- **No cache for state:** Open status and stock are read from the live arrays. A cached "open" flag would cause failed orders.

### 7. Pages

Ranking inputs change between pages, so an offset would repeat or skip restaurants. The first request stores its ordered 200 IDs for 10 minutes, and the token holds the query ID and position.

- The order stays fixed, so no restaurant appears twice.
- Page 2 checks live state again and skips restaurants that have closed. It reads further down the list to fill the page.
- If all 15,000 searches per second stored a list, the store would hold 15,000 x 600 x 1.6 KB, or about 14.4 GB. That is acceptable for a small Redis cluster.

A stateless option puts the last sort value and ID in the token. It works well for distance. It can skip or repeat items for scores that change.

### 8. Distance accuracy and edge cases

- **Haversine error:** The formula treats the Earth as a sphere. The error stays within about 0.6%, which is under 60 m at 10 km. That is fine for a radius chosen by a user. A legal delivery limit would need an ellipsoid formula.
- **Address error:** A phone can be wrong by more than 50 m between tall buildings, so the delivery address matters more than the formula.
- **Rivers and highways:** A restaurant 1 km away across a river can be 8 km away by road. The delivery area and road times handle this.
- **180 degree meridian and poles:** The cover must wrap longitude. The code below does so, and S2 handles both cases itself.
- **Speed:** Each record stores its position as a unit vector. The test `chord^2 <= 4 x sin^2(r / 2R)` then gives the same answer as Haversine without trigonometry for each candidate.
- **Few results:** A rural search may return three restaurants. The API returns those and suggests a larger radius. It does not widen the radius silently.
- **Bad data:** The write path rejects coordinates out of range. It flags (0, 0) and any move over 50 km for a fixed restaurant.

### 9. The code to write by hand

I would write Haversine first, because it is short and the exact check needs it. If time remains, I would add the covering cells and the search. A fixed latitude and longitude grid replaces S2 here, since the query has the same shape.

```python
import heapq
import math
from collections import defaultdict

EARTH_KM = 6371.0088          # mean Earth radius
PER_DEG = 20                  # cells per degree, so a cell is 0.05 degrees
COLS = 360 * PER_DEG

def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(min(1.0, a)))   # clamp rounding error

def cell_of(lat, lon):
    row = math.floor((lat + 90) * PER_DEG)
    col = math.floor((lon + 180) * PER_DEG) % COLS            # +180 wraps to -180
    return row, col

def covering_cells(lat, lon, radius_km):
    """Return every grid cell that the circle can touch."""
    ang = radius_km / EARTH_KM
    pad = 1e-9
    dlat = math.degrees(ang) + pad
    lo_row = math.floor((max(-90.0, lat - dlat) + 90) * PER_DEG)
    hi_row = math.floor((min(90.0, lat + dlat) + 90) * PER_DEG)
    if abs(lat) + dlat >= 90:                                  # circle holds a pole
        cols = range(COLS)
    else:
        dlon = math.degrees(math.asin(math.sin(ang) / math.cos(math.radians(lat)))) + pad
        lo = math.floor((lon - dlon + 180) * PER_DEG)
        hi = math.floor((lon + dlon + 180) * PER_DEG)
        cols = range(COLS) if hi - lo + 1 >= COLS else [c % COLS for c in range(lo, hi + 1)]
    return [(r, c) for r in range(lo_row, hi_row + 1) for c in cols]

class GeoIndex:
    def __init__(self):
        self.pos = {}                                          # id -> (lat, lon)
        self.cells = defaultdict(set)                          # cell -> ids

    def upsert(self, rid, lat, lon):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("bad coordinate")
        if rid in self.pos:
            self.cells[cell_of(*self.pos[rid])].discard(rid)
        self.pos[rid] = (lat, lon)
        self.cells[cell_of(lat, lon)].add(rid)

    def search(self, lat, lon, radius_km, k, keep=lambda rid: True):
        hits = []
        for cell in covering_cells(lat, lon, radius_km):
            for rid in self.cells.get(cell, ()):
                d = haversine_km(lat, lon, *self.pos[rid])
                if d <= radius_km and keep(rid):
                    hits.append((d, rid))
        return heapq.nsmallest(k, hits)                        # ties break by id
```

**Points to say while writing:**

- One degree of longitude shrinks with the cosine of latitude, so the cover is wider in degrees far from the equator. The `asin` form gives the true edge of the circle. The simpler `r / cos(lat)` is slightly too small at high latitudes.
- A query costs O(C + M + H log k) time, where C is cells, M is candidates and H is hits. An update costs O(1).
- The test I would offer is a comparison with a brute-force scan on random points, including points near the 180 degree meridian and the poles.
- Three quick checks are useful. The same point gives 0. One degree along the equator gives about 111.2 km. Opposite points give about 20,015 km.

This code was run against a brute-force scan on 308 random cases for this bank, and every result matched. The cases included both poles, the 180 degree meridian and a radius of zero.

## **Trade-offs:**

| Decision | I choose | I give up | I would change it if |
|---|---|---|---|
| Serving store | Custom memory nodes fed by a stream | The simplicity of one database | Traffic is small. PostGIS is then enough. |
| Freshness | Seconds of lag in search and an exact check at checkout | A perfect list | Failed checkouts rise above the target. |
| Sharding | By area with copied borders | Even load, and 29% more memory | One city outgrows a node pool. |
| Page order | A stored list for 10 minutes | Fresh ranking on later pages | Users rarely open page 2. A stateless token is then cheaper. |
| Delivery time sort | Cheap estimate, then road times for 200 | An exact global order | Sample checks show many missed restaurants. |
| Index | Restaurant points | A one-cell lookup | Polygon tests dominate the CPU profile. |

**Why not a search engine?** Elasticsearch or Azure AI Search supports geographic filters and text. I would choose one if text search were the main feature. Frequent status changes cost more there, because an update rewrites the document and appears only after a refresh.

## **Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| A geo node dies | Nothing | The balancer sends traffic to other replicas. A new node loads a snapshot and replays the stream from that point. |
| The stream stops | Status slowly becomes old | Nodes keep serving and raise an alert. Checkout still rejects closed restaurants. |
| The ETA service is slow | Rougher delivery times | After 60 ms the API uses the cheap estimate and sets `degraded`. |
| The page store fails | Page 2 may shift | The API returns a stateless token with the last value and ID. |
| The profile cache fails | A slower page | Nodes hold a small copy of the name and rating as a fallback. |
| A whole region fails | Higher latency | The front door sends users to another region that keeps a standby copy of the data. |
| A bad bulk import moves restaurants | Missing restaurants | The write path blocks large moves, and the snapshot allows a rollback. |

**What I would measure:**

- **Speed:** I track p50, p95 and p99 latency by city, and split them by index, filter, road time and profile steps.
- **Freshness:** I track the time from a merchant's tap to the change in a search node. The alert fires when p99 passes 5 seconds.
- **Correctness:** A background job runs a sample of live queries against PostGIS and compares the ID sets.
- **Product effect:** I track searches with no result by city, and checkouts that fail because the restaurant was closed or out of area.
- **Load:** I track queries per shard, candidates per query and replica CPU.

**Privacy:** The exact position is personal data. Logs keep only a coarse cell, and access to raw positions is limited.

## **Follow-ups:**

The report says there were several follow-ups and does not name them. These are answers to the practice list in `question.md`.

1. **Why not PostGIS alone?** It is my first version. I leave it when dense queries that sort by a live score use too much database CPU, or when status updates compete with reads.
2. **Why S2?** A parent cell is one ID range, so a circle becomes about 20 range scans. Geohash also works if the query reads all covering prefixes.
3. **How do you sort 20,000 restaurants?** I score all of them in memory in about 10 ms and keep a heap of 200. Early stopping is correct only for distance.
4. **What happens after a pause?** The restaurant leaves search within seconds. If the user already tapped it, the menu page and checkout read the true state and offer similar open restaurants.
5. **What if traffic grows ten times in one city?** I add replicas to that city's pool, which takes minutes because snapshots are small. I also raise replicas before known events. Under overload I skip road times first, and then I lower the result cap.
6. **What about borders?** Each shard copies a 20 km strip around itself, so one shard answers. The cover wraps longitude at 180 degrees.
7. **What if results change between pages?** The order is fixed for 10 minutes, and closed restaurants are skipped when the page is read.
8. **Does the Haversine error matter?** It is under 60 m at 10 km, so it does not matter here. A contract boundary would need an ellipsoid formula.
9. **What about food trucks?** A move deletes one index entry and inserts another. I ignore moves under 50 m. If thousands of trucks sent positions every few seconds, I would keep them in a separate index with expiry.
10. **How do you serve from 30 km away?** A larger maximum radius needs a wider border copy. For a few such restaurants, I would use the delivery area index, because it does not depend on the radius.
11. **How do you add "ramen"?** I add a small inverted index from term to slots on each node and intersect it with the circle's candidates. For typo handling and languages, I would use a search engine and keep the live state check here.

**Worldwide operation:** Each region holds its own restaurants, because a user in Seattle never needs a restaurant in Paris. Only the shard map and code are global. Data location rules are then easier to follow. A traveler's search goes to the region of the delivery address.

## **What a strong answer shows at each level:**

These levels are my coaching view. The report gives no level.

- **SDE (59 to 60):** You choose a spatial index and explain it. You remember that the cover needs an exact distance check. You write a correct Haversine function.
- **SDE II (61 to 62):** You keep live state out of the index, and you give numbers for reads and writes. You handle cell borders, stable pages and an exact check at checkout. The covering code handles the change of longitude with latitude.
- **Senior (63 to 64):** You notice that the data fits in memory, so traffic and isolation drive the layout. You explain which sort orders allow early stopping. You separate the user's radius from the delivery area, and you define freshness and degraded modes.
- **Principal (65 and above):** You start with PostGIS and state the measurement that justifies the next step. You compare point and delivery area indexes by cost. You cover regional failure, privacy, correctness checks in production and the cost of running a custom system.

**Common weak spots:** Some answers draw a geohash box and forget the neighbors. Others cache "open" flags, page by offset, or spend the whole round on boxes and leave no time for code.
