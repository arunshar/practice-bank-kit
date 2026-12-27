# u073 answer: Nearby driver search service

**Short version:** Partition by city and keep only the latest position of each driver in memory. Index drivers by S2 cell, because a cell ID is computed from the position alone and needs no shared tree. A search lists every cell that touches the circle, and an exact distance check then removes the extra drivers. A durable log feeds both the live index and the history store.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 8 on the diagram, 17 on the index, borders, hot cities and map steadiness, and 5 on failures.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| How many drivers are online, and how often do they report? | 4 million drivers report every 4 seconds. |
| What radius and K do callers use? | The default is 2 km and 10 drivers. The limits are 10 km and 50 drivers. |
| Does nearest mean distance or travel time? | It means straight-line distance. Dispatch ranks the short list by travel time. |
| How old may a position be? | A driver who is silent for 15 seconds is left out. |
| Who decides that a driver is available? | The app reports the driver's intent, and the trip service reports assignments. |
| Who calls the search? | Dispatch needs raw accuracy. The rider's map needs steady pictures. |
| How long do we keep trajectories? | Full detail stays for 30 days. |

The last two callers have different needs, so they get different read paths.

**Scale:**

All inputs come from the Assumptions in `question.md`.

*Writes:* The rate is the number of online drivers divided by 4.

| Fleet | Reports per second |
|---|---|
| 100,000 | 25,000 |
| 1 million | 250,000 |
| 4 million | 1,000,000 |
| Largest city, 120,000 | 30,000 |

*Index changes:* A report always updates one record, but it rarely changes the cell. At 30 km/h a car moves about 33 m in 4 seconds. An S2 level 14 cell is about 563 m wide on average. With random directions, the chance of crossing a border per report is about 4 x 33 / (3.14 x 563) = 7.5 percent.

*Reads:*

- Dispatch sends 4,000 searches per second.
- Open maps would send 1,000,000 / 5 = 200,000 searches per second. This is 50 times the dispatch load, so I serve maps from a short cache.

*Memory:* At 200 bytes per driver, 4 million drivers need 800 MB per copy. Memory is not the limit. The update rate sets the number of nodes.

*Index nodes:* I plan for 50,000 updates per second on each node, and a load test must confirm that number. The minimum is 1,000,000 / 50,000 = 20 partitions. With 3 copies across zones, that is 60 nodes before spare capacity. The largest city needs 30,000 per second, so it still fits on one node.

*History:* If the daily average is half of the peak, we store 500,000 x 86,400 = 43.2 billion points per day. At 40 bytes each, that is about 1.7 TB per day before compression.

**API:**

| Call | Purpose | Notes |
|---|---|---|
| `POST /v1/drivers/me/location` | Reports position and status | It carries `lat`, `lng`, `captured_at`, `status`, `session` and `seq`. |
| `GET /v1/nearby-drivers?lat&lng&radius_m&limit` | Exact search for dispatch | It returns the driver ID, position, distance and age, with the nearest first. |
| `GET /v1/map/cars?lat&lng&radius_m` | Steady picture for riders | It returns temporary car tokens and smoothed positions, with no driver ID. |

- The driver ID comes from the login token, so one client cannot move another driver.
- In production, the app keeps a connection open and sends the same message over it. A new HTTPS request every 4 seconds wastes battery.
- `(session, seq)` makes a retry safe. The `session` number grows with each login, and `seq` grows with each message.
- The search returns `partial: true` when some data could not be read. The caller can then decide whether to retry.

**Data model:**

*Live state, in memory on each city partition*

```text
drivers: driver_id -> { lat, lng, cell, session, seq, received_at,
                        intent, assigned, status_version, product }
cells:   cell_id   -> set of AVAILABLE driver_ids
```

Only available drivers appear in `cells`. A busy driver keeps a record, so the driver returns to the index as soon as the trip ends.

*Durable data*

| Store | Key | Content |
|---|---|---|
| Location log (Kafka or similar) | city partition, then `driver_id` | Every accepted report, kept for some hours |
| Status topic, compacted | `driver_id` | The latest assignment state from the trip service |
| Trajectory store (columnar files in object storage) | date, city, hash of `driver_id` | Points sorted by driver and time |
| City map | `city_id` | Boundary, home region, partition list and cell level |

**Architecture:**

```text
 Driver app                               Trip service
     | position, intent                        | assigned / free
     v                                         v
 +-------------------+                +------------------+
 | Location gateway  |                | Status topic     |
 | auth, validate,   |                | (compacted)      |
 | find city         |                +------------------+
 +-------------------+                         |
     |                                         |
     v                                         |
 +-------------------------------+             |
 | Location log, split by city   |             |
 +-------------------------------+             |
     |                  |                      |
     | live             | background           |
     v                  v                      |
 +------------------+  +-----------------+     |
 | City index nodes |  | History writer  |     |
 | 3 copies, memory |  | dedupe, compact |     |
 +------------------+  +-----------------+     |
     ^     ^    ^------------------------------+
     |     |                  |
     |     |                  v
     |     |           Trajectory store --> analytics, audits
     |     |
     |  +-------------------+
     |  | Map view service  | <--- Rider app
     |  | cache, smoothing  |
     |  +-------------------+
 +-------------------+
 | Search service    | <--- Dispatch
 | city router       |
 +-------------------+
```

*Update path*

1. The gateway checks the login, the coordinate range and the claimed time. It finds the city from the position.
2. It appends the report to the log. Reports of one driver stay in order inside one city partition.
3. Each index copy reads the log. It drops a report whose `(session, seq)` is not newer than the stored one.
4. It computes the new cell. If the cell or the availability changed, it moves the driver between sets in one step. One thread owns each partition, so a search never sees half of a move.
5. The history writer reads the same log at its own speed. A slow history store therefore cannot slow the live path.

*Search path*

1. The router finds the city and picks a healthy index copy.
2. The node lists the cells that touch the circle.
3. It reads the available drivers in those cells and drops any with a last report older than 15 seconds.
4. It computes the exact distance and drops anyone outside the radius.
5. A max-heap of size K keeps the nearest drivers. The node sorts them and returns them.

With n candidates, the last step costs O(n log K) time and O(K) space.

**Deep dives:**

**1. Which index:**

| Question | Uniform grid | Quadtree | Geohash or S2 |
|---|---|---|---|
| Uneven density | It is poor, because downtown cells overflow while rural cells stay empty. | It is good, because full squares split. | It is good if we mix cell levels. |
| Cost of a moving driver | It is low. | It is higher, because leaves split and merge as cars move. | It is low, because the ID comes from arithmetic. |
| Border handling | Neighbors come from simple arithmetic. | Neighbors have different sizes, so the search walks the tree. | The search uses a cell cover. Prefixes alone are not enough. |
| Partitioning | Cells can be hashed or grouped. | The tree must be cut and rebalanced. | A sorted range of IDs is a compact area. |

I choose S2. It is a fixed hierarchy of nearly square cells, so it gives most of the benefit of a quadtree without a shared tree that changes. Each parent cell contains its four children exactly, which makes it safe to split a busy cell.

Geohash is a fair second choice, and the reported candidate used it. Its cells are rectangles whose width shrinks away from the equator. An in-memory quadtree also works for one city, and it is attractive when points rarely move.

**2. Correct results at a cell border:**

The common answer is to read the center cell and its eight neighbors. That is correct only when one cell is at least as wide and as tall as the radius. The general rule for a square grid is:

```text
rings = ceil(radius / cell side)        (use the smaller side of a rectangle)
```

The rule covers the worst case, where the rider stands right on a border. This table shows a 2 km radius with Geohash at 40.75 degrees north:

| Geohash length | Cell width x height | Rings across x up | Cells in the block | Is 3 by 3 enough? |
|---|---|---|---|---|
| 5 | 3.70 x 4.89 km | 1 x 1 | 9 | yes |
| 6 | 0.93 x 0.61 km | 3 x 4 | 63 | no |

*The bank's example, at two cell sizes.* The rider is at (990, 500) and the radius is 800.

| | Cell side 1,000 m | Cell side 500 m |
|---|---|---|
| Rider's cell | (0, 0) | (1, 1) |
| Rings needed | ceil(800 / 1,000) = 1 | ceil(800 / 500) = 2 |
| Block | 9 cells | 25 cells |
| Cells that really touch the circle | 6 | 16 |
| Cell of driver E at (1600, 500) | (1, 0), inside ring 1 | (3, 1), in ring 2 |

Driver E is 610 m away, so E belongs in the answer. A fixed 3 by 3 search with 500 m cells never reads E's cell and loses E silently. Driver B is the opposite case. B's cell is read at both sizes, and the distance check removes B at 815 m.

The argument has two parts:

- **No driver is lost:** Every point in the circle lies in some cell. That cell touches the circle, so the cover includes it.
- **No extra driver stays:** The exact distance check runs on every candidate.

S2 has a library call that returns the cover of a circle. A 2 km circle touches about 55 cells at level 14 or 18 cells at level 13 on average. If we used H3 hexagons, the ring count would also come from the radius and the resolution.

*Stopping early.* Reading all cells wastes work downtown when K is 10. The node can visit cells in order of their smallest possible distance to the rider. It stops when it has K drivers and the next cell cannot hold anyone closer than the Kth one. Stopping as soon as K drivers are found is a bug, because the next cell may hold a closer driver.

**3. Busy cities and hot cells:**

I use three steps, in this order:

1. **Partition by city:** Small cities share a node, and a large city gets its own. The busiest city needs 30,000 updates per second, so it fits.
2. **Split a large city into zones:** If a city outgrows one node, each zone takes a compact range of S2 cells. A search then asks only the zones that its cover touches.
3. **Split a hot cell:** When a level 14 cell holds too many drivers, the node uses its level 15 children. Coarser cells serve quiet suburbs. A search handles both, because the cover is a set of ID ranges.

Splitting a city by a hash of `driver_id` would spread writes evenly. Every search would then have to ask all shards, so I would use it only for one extreme spot, such as an airport lot. Splitting by area keeps searches local, and its cost is uneven load.

I avoid a blind cap on candidates per cell. If the node reads only the first 100 drivers of a cell, it may miss the nearest one. Finer cells and the early stop limit the work and keep the answer exact.

If the write load exceeds capacity, the server asks parked drivers to report less often. The 15 second rule must then allow for the longer interval, or those drivers disappear. The log consumer can also keep only the newest waiting report of each driver, while the history writer still reads all of them.

**4. City borders:**

A search circle can cross a city boundary. The router compares the circle with the boundary and asks both cities when needed. It merges the lists, keeps the newest record for each driver, and returns the nearest K. These searches are rare, so the extra call is cheap overall.

A driver can also cross the boundary. The gateway remembers the last city and sends a removal to the old one. If that message is lost, the old record expires after 15 seconds. The merge uses `(session, seq)`, so a double entry causes no harm.

**5. Availability:**

A driver is searchable only when the app wants work and the trip service shows no assignment. The two sources write different fields, so a late GPS message cannot mark an assigned driver as free. `status_version` orders the assignment events.

Search results can still be a second old. Dispatch must claim the driver with a conditional write in the trip database before it sends an offer. The index suggests drivers, and the database decides. Question u071 covers that step.

**6. A steady map:**

The interviewer raised this point in the reported round. Shaking has two causes, and each needs its own fix.

- **A marker shakes** because GPS noise moves a parked car. The map service ignores moves under about 15 m when the speed is near zero. The app then slides the car between the last two points, so the picture runs about one refresh behind.
- **The set of cars changes** because two drivers near the cutoff swap places. The map service remembers which cars this rider sees. It keeps a shown car until it leaves 1.2 times the radius, becomes unavailable, or misses two refreshes. New cars fill only empty places.

Smoothing belongs to the map path only. Dispatch always reads raw positions, because a smoothed position is less accurate.

Riders in one area share a list of cars that is cached for 2 seconds per cell. This removes most of the 200,000 searches per second. The per-rider rules run on top of that shared list.

One mistake is easy to make here. If the index delays a cell change to save writes, a driver may be stored in the wrong cell. The cover must then grow by the size of that delay margin, or the search loses drivers. I always index the true cell, because only 7.5 percent of reports change it.

**7. History:**

The writer groups points into files by date, city and driver hash. It removes duplicates by `(driver_id, session, seq)`, so a replay is safe. Late points go to their capture date, and a daily job merges small files. An audit reads one driver and one time range, and that layout serves it directly.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Own index in memory | Updates are cheap, and one thread moves a driver safely. | We must build and operate it. | At one tenth of this load I would use Redis with one GEO key per zone. |
| Log before index | One write feeds three copies, recovery and history. | It adds some milliseconds, and a log outage stops fresh positions. | I would send reports directly to the index if freshness had to be far below 1 second. |
| Area shards | A search touches few nodes. | Load is uneven. | I would add a driver hash for one extreme spot. |
| Level 14 cells | Few drivers sit in each cell. | A 2 km circle needs about 55 lookups. | I would use coarser cells for quiet cities or large radii. |
| 15 second cutoff | Dead phones leave quickly. | A tunnel can hide a real driver. | I would tune it per city from the gaps between reports. |
| Cached map view | Most read load disappears. | Cars are a few seconds old. | I would shorten the cache if riders noticed. |

*The Redis version:* Redis GEO stores a set of points under one key, and one key lives on one shard. Members do not expire one by one, and the key cannot filter by status. I would keep only available drivers in the key, add a sorted set of last-seen times, and check freshness after the search.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| An index copy dies | The router uses another copy in a different zone. |
| All copies of a city lose memory | A new node loads the status topic and replays the last 15 seconds of the log. Older positions would be ignored anyway. In the largest city this is 30,000 x 15 = 450,000 reports. |
| The log is unavailable | Searches continue on the last positions for a short time. The router can raise the freshness limit to 60 seconds and mark the results as stale. |
| An index copy falls behind | The router drops it when its lag passes 2 seconds. |
| The status topic is late | A busy driver may appear in results. The claim in dispatch rejects that driver. |
| Phones resend after a network loss | The sequence check ignores old reports. Phones reconnect with a random delay. |
| The history store is down | The log keeps the data, and the writer catches up later. |
| A region is lost | Each city moves to its backup region. Drivers report again within 4 seconds, so positions need no copy between regions. The status topic does need a copy, because a phone report cannot prove that a driver has no trip. |

I would watch these signals for each city:

- **Correctness:** A background check compares sampled searches with a full scan of the same copy. The missed-driver count must be zero.
- **Freshness:** I track the age of returned positions and the delay from report to index at p50 and p99.
- **Search:** I track latency, errors, cells read, candidates read and the share of empty answers.
- **Load:** I track updates per partition, the largest cell and consumer lag.
- **Use:** I track the share of returned drivers whom dispatch fails to claim. A rise means that status is stale.
- **Map:** I track how often cars appear and disappear per minute on one screen.

A sudden fall in reports from one city pages the team, because it usually means a gateway or app fault.

**Privacy:** Riders receive temporary tokens that change each session, so nobody can follow one driver. Access to trajectories is limited and logged, and old detail is deleted on schedule.

**Follow-ups:**

1. **How do you handle Geohash borders?** I read every cell that touches the circle and then check the exact distance. The center and eight neighbors are enough only when each side of a cell is at least the radius.
2. **How large is the write load?** It is the driver count divided by 4. Four million drivers give 1 million writes per second. Each one updates memory, and about 7.5 percent of the reports from moving cars change a cell.
3. **How do you handle a very busy city?** It gets its own node first. It is then split into zones by cell range, and hot cells split into their children.
4. **How do you partition by city?** The gateway and the router use the same city map. A search near a boundary asks both cities and merges the results.
5. **How do you separate idle and busy drivers?** The cell sets hold only available drivers. The trip service controls the assignment field, and dispatch checks again when it claims.
6. **Should you debounce?** Yes, on the map path only. The server keeps the set of cars stable, and the app animates between points. Dispatch reads raw positions.
7. **How does the write rate change with the fleet?** It is linear. A fleet of 100,000 needs 25,000 per second, and 1 million needs 250,000.
8. **How do the indexes compare?** A grid is simplest, a quadtree adapts best, and S2 is the balance I choose for moving points.
9. **What happens beside a border at two cell sizes?** The 1,000 m grid needs one ring and the 500 m grid needs two. Both return A, E and C after the distance check.
10. **What if an index node loses its memory?** Another copy serves the searches. The new node replays 15 seconds of the log and loads the status topic.
11. **What if nearest means road travel time?** I ask this service for a larger short list, such as 50 drivers, and send it to a routing service. A short straight line can hide a river, so the list must be larger than the final K.

**What a strong answer shows at each level:**

The source states no level. This table is the bank's own judgment.

| Level | What the answer shows |
|---|---|
| L4 (SDE II) | The candidate computes the write rate, keeps live positions in memory, picks an index and handles neighbor cells. The history path is separate. |
| L5 (Senior) | The candidate also derives the ring count from the radius, filters by exact distance and freshness, and partitions by city with a plan for borders. They explain why the index cannot make the final claim. |
| L6 (Staff) | The candidate leads the round. They separate the dispatch and map reads, show why recovery needs only 15 seconds of data, measure missed drivers in production, and discuss cost and rollout by city. |

Common weak answers treat 3 by 3 as a rule for every radius, write each GPS report to a disk database, or smooth the positions that dispatch uses.
