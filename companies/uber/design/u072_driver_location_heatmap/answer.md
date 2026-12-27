# u072 answer: Live driver location heatmap

**Short version:** Phones send positions to a durable log that is partitioned by driver. A stream job remembers the current cell of each driver. When a driver moves, the job subtracts one from the old cell and adds one to the new cell. A second stage holds the count of each cell and publishes small map tiles twice per second. At the end of every minute, it also writes a snapshot to a columnar store for replay. Raw messages go to object storage, so any result can be computed again.

The most common mistake is to add a driver to the new cell and leave them in the old one. The second is to let silent drivers stay forever.

## **Clarify:**

Ask these questions first, because the first two change the design:

1. **Who uses it?** An internal tool has few viewers and needs replay. A public map has millions of viewers and needs an edge cache.
2. **What does the count mean?** It can be drivers there now, or distinct drivers seen in the last N minutes. I choose "active now" for the live view and treat the distinct count as a separate metric.
3. **When does a driver stop counting?** I use an offline message, or 20 minutes without any message.
4. **Where should we go deep?** I offer three areas: the spatial index, the stream job, or history.
5. **Is the rider push in scope?** I keep it as a separate path, because it needs one driver's position and the heatmap needs only counts.

**Point to raise about the 20 minute rule:** A phone that dies stays on the map for up to 20 minutes. A shorter limit, such as 60 seconds, gives a truer picture of supply. I would return a second count of drivers heard from in the last 60 seconds if the operations team needs it.

## **Scale:**

**Ingest:**

- 1,000,000 drivers / 5 s = 200,000 messages per second. At one message every 4 s, the rate is 250,000. I plan for a peak of 400,000.
- 200,000 x 120 bytes = 24 MB/s, which is about 2.07 TB per day before compression.
- Three days in the log with three copies need 2.07 x 3 x 3 = about 18.7 TB.

**Cell changes are much rarer than messages:** An H3 resolution 8 cell covers about 0.74 km², and an average straight path across it is about 0.72 km. A driver at 30 km/h needs about 87 seconds to cross it. If all drivers move, that gives 1,000,000 / 87 = about 11,500 changes per second. At resolution 9 the figure is about 30,000. Most messages only refresh a timer, so the second stage sees far less traffic than the log.

**State:** 1,000,000 drivers x about 200 bytes = 200 MB. This fits in memory across a few workers.

**Reads for the public version:**

- A viewport at zoom 13 covers about 500 cells. With 5 million viewers and one refresh per second, separate cell lookups would reach 5,000,000 x 500 = 2.5 billion per second. One batched request per viewport still gives 5 million per second.
- I group cells into tiles, and a viewport needs about 6 tiles. A refresh every 5 seconds gives 5,000,000 x 6 / 5 = 6 million tile requests per second.
- At 0.5 KB per tile, that is 3 GB/s, or about 24 Gbit/s. A content delivery network (CDN) can serve this, because viewers of one city request the same tiles.

**History:** 100,000 active cells x 60 minutes = 6 million rows per hour. The source estimates 240 MB per hour compressed, which is 40 bytes per row. Ninety days hold about 13 billion rows and 518 GB. These figures cover one resolution, which I take as resolution 8. The coarser levels add about 17 percent, because each level has about one seventh as many cells when occupied areas are dense. Sparse areas shrink less. Resolution 9 can hold several times more occupied cells than resolution 8, so I keep its history for a shorter time.

**Rider push:** If 400,000 trips are active (my assumption), the path carries 400,000 / 4.5 = about 89,000 messages per second.

**Availability:** 99.9 percent allows about 43 minutes of downtime in a 30-day month.

## **API:**

```text
POST /v1/driver-locations                          driver app, batched, authenticated
  [{seq, event_ts, lat, lng, status}]              driver_id comes from the login token
  -> 202 after the log accepts the batch

GET  /v1/heatmap/tiles/{resolution}/{tile_id}      public, cached at the edge for 1 s
  -> {as_of, complete, cells: [[cell_id, count], ...]}

GET  /internal/heatmap/realtime?city_id=sf&zoom=9&bbox=minLng,minLat,maxLng,maxLat
  -> {as_of, resolution, cells: [{cell_id, count}]}

GET  /internal/heatmap/history?city_id=sf&zoom=9&start=...&end=...&step=1m
  -> {resolution, frames: [{minute_bucket, complete, cells: [{cell_id, count}]}]}

WS   /v1/trips/{trip_id}/driver-location           rider app, checked against the trip
```

- An empty cell is left out of the response, and the client reads a missing cell as zero.
- `as_of` tells the viewer how old the data is. `complete` is false when part of the pipeline is behind.
- The server limits the viewport size and the time range, so one caller cannot request the whole world at the finest level.

**Zoom to resolution:** The number of cells in view should stay in the hundreds. These values assume the same screen that shows 500 cells at zoom 13.

| Map zoom | H3 resolution | Cells in view |
|---|---|---|
| 9 | 5 | about 370 |
| 10 | 6 | about 650 |
| 11 | 6 | about 160 |
| 12 | 7 | about 290 |
| 13 | 8 | 500 |
| 14 | 9 | about 870 |

## **Data model:**

| Record | Key | Fields | Store |
|---|---|---|---|
| DriverLocationEvent | `driver_id`, `seq` | `event_ts`, `received_ts`, `lat`, `lng`, `city_id`, `status` | log for 3 days, then object storage |
| DriverLatestState | `driver_id` | `last_event_ts`, `last_seq`, `current_cell_id`, `city_id`, `expires_at` | stream job state |
| RealtimeCellCount | `resolution`, `cell_id` | `active_driver_count`, `updated_at` | stream job state |
| Tile | `resolution`, `tile_id` | `as_of`, `version`, non-empty cells | Redis |
| HistoricalCellAggregate | `city_id`, `zoom_level`, `minute_bucket`, `cell_id` | `active_driver_count`, `run_id` | ClickHouse, Pinot or Druid |
| MinuteManifest | `city_id`, `minute_bucket` | `run_id`, `row_count`, `complete` | same columnar store |

```sql
CREATE TABLE heatmap_minute_aggregates (
  city_id              LowCardinality(String),
  zoom_level           UInt8,
  minute_bucket        DateTime,
  cell_id              UInt64,
  active_driver_count  UInt32,
  run_id               UInt32
)
PARTITION BY toDate(minute_bucket)
ORDER BY (city_id, zoom_level, minute_bucket, cell_id);
```

- The sort order puts one city, one level and one time range side by side on disk. A replay therefore reads one short range.
- `zoom_level` holds the H3 resolution from the table above, so map zooms 10 and 11 read the same rows.
- An H3 index fits in 64 bits, so an integer is smaller than a string.
- The manifest solves a quiet problem. No row can mean zero drivers, and it can also mean that the job failed. The manifest separates these two cases.

**Simpler version from the source:** Redis can hold the state directly with the keys `realtime:{city_id}:{zoom}:{cell_id}`, `driver:{driver_id}` and `expiry:{minute_bucket}`. A two hour time to live (TTL) removes forgotten keys. That TTL is only cleanup. The subtraction at 20 minutes keeps the count correct.

## **Architecture:**

```text
 driver app
     |  position every 4 to 5 s
     v
 API gateway: login, checks, city_id, received_ts
     |
     v
 Kafka topic, partitioned by driver_id ----> object storage (raw archive)
     |                       |
     |                       +----> rider push service --WebSocket--> matched rider
     v
 Stream job, stage A, keyed by driver_id
   latest cell, order check, 20 minute timer
     |  (old cell, -1) and (new cell, +1)
     v
 Stream job, stage B, keyed by cell
   count per cell at every resolution
     |                                 |
     | changed tiles, every 0.5 s      | snapshot, every minute
     v                                 v
 Redis tiles                     columnar store + manifest
     |                                 |
     v                                 v
 CDN / heatmap API              history API
     |                                 |
 public map and live view       replay in the internal tool
```

**Life of one message:**

1. The gateway checks the login and the coordinates. It adds `received_ts` and `city_id`, and then appends the message to the log.
2. Stage A loads the state of this driver. It drops the message if it is older than the last accepted one.
3. Stage A finds the cell. If the cell is the same, it only moves the timer.
4. If the cell changed, stage A sends one subtraction and one addition to stage B.
5. Stage B updates the counts and marks the tiles as changed. The next flush writes those tiles.

**Latency budget for the public version:**

| Step | Worst planned time |
|---|---|
| Gateway and log | 150 ms |
| Stage A and the shuffle | 150 ms |
| Wait for the flush | 500 ms |
| Build and store the tile | 100 ms |
| Edge cache age | 1,000 ms |
| **Total** | **1,900 ms** |

This meets the 2 second limit with little room. A 5 second window in the stream job would break the target by itself. The internal version allows 5 to 10 seconds, so it can flush every 2 to 5 seconds and skip the CDN.

## **Deep dives:**

### 1. Counting each driver once

```python
def on_event(state, event, emit, set_timer):
    if state.last_key and (event.event_ts, event.seq) <= state.last_key:
        return                                   # duplicate or late message
    state.last_key = (event.event_ts, event.seq)
    new_cell = None if event.status == "offline" else to_cell(event.lat, event.lng)
    if new_cell != state.cell:
        if state.cell is not None:
            emit(state.cell, -1)
        if new_cell is not None:
            emit(new_cell, +1)
        state.cell = new_cell
    if new_cell is not None:
        state.expires_at = event.event_ts + TWENTY_MINUTES
        set_timer(state.expires_at)

def on_timer(state, fired_at, emit):
    if state.cell is not None and fired_at >= state.expires_at:
        emit(state.cell, -1)
        state.cell = None
```

- **Invariant:** The sum of all cell counts at one resolution equals the number of active drivers. This check runs all the time in production.
- **Old timers:** A timer from an earlier message can still fire. The comparison with `expires_at` makes it harmless.
- **Bad phone clocks:** A phone with a clock set to next year would block all its later messages. The gateway replaces `event_ts` with `received_ts` when the phone time is more than 30 seconds ahead.
- **The two changes are not atomic:** For a moment, the driver is in no cell or in two cells. The next flush corrects the picture, and a heatmap can accept that.
- **Movement on a border:** GPS noise can move a parked driver between two cells. The counts stay correct, but the traffic grows. The job can wait for two messages in the new cell before it switches, at the cost of one more update of delay.

### 2. Which key partitions the log

The simple outline partitions the log by a hash of the resolution 8 cell. A driver who crosses a border then moves to another partition. The worker for the new cell does not know the old cell, so it cannot subtract. Message order for that driver is also lost.

I partition by `driver_id`. Each driver has one ordered stream and one owner of the state. Drivers also spread evenly, so New York does not overload a partition. Stage B then groups the changes by cell inside the stream job.

The cell key still works for a simpler metric, where each short window counts unique drivers and keeps no state between windows. That approach double counts drivers who cross a border inside a window.

### 3. Live view, and distinct drivers over N minutes

**Live view:** The read returns the current count. It never adds minute buckets, because a driver who stays for 20 minutes would count 20 times.

**Distinct drivers over N minutes:** Minute counts cannot answer this, because they hold no identities. I store the set of drivers for each cell and minute, and a query takes the union of the sets.

- An average active cell holds 1,000,000 / 100,000 = 10 drivers. A small integer ID needs 4 bytes, so an exact set is about 40 bytes plus overhead. Compressed bitmaps handle this well.
- One hour holds at least 1,000,000 x 60 x 4 = 240 MB of IDs. Drivers who visit several cells in one minute add more.
- For very large cells, a HyperLogLog sketch with 1,024 registers has a standard error of about 3.25 percent and also supports unions.
- These sets contain driver identities, so they need tighter access and a shorter retention than counts.

### 4. Geohash or H3

| Point | Geohash | H3 |
|---|---|---|
| Shape | rectangle | hexagon, with 12 pentagons at each level |
| Neighbors | 4 share an edge and 4 share only a corner, at different distances | 6 at nearly equal distances |
| Size over the globe | cells get narrower away from the equator | area varies much less |
| Levels | exact prefixes and exact nesting | about 7 children per parent, and the shapes nest only approximately |
| Tools | supported in most databases | needs a library |

I choose H3. Equal neighbor distances matter for smoothing and for color comparison between cells. The reports say that interviewers notice when a candidate names H3 and may ask how they know it, so prepare one honest sentence. I keep `cell_id` opaque, so S2 or an internal grid can replace it.

**Detail that shows real knowledge:** The outline of an H3 parent does not match the outline of its children exactly. A driver near an edge can map to one parent from coordinates and to a different parent through the child cell. I always take the parent of the finest cell. The counts then add up at every zoom level.

### 5. Reading a viewport

1. The API maps the zoom to a resolution.
2. It turns the viewport into a list of tiles. A tile is a parent cell three levels up, so it holds up to 7 x 7 x 7 = 343 cells.
3. It reads those tiles in one batch. It never scans Redis keys and never searches by bounding box.
4. It removes cells outside the viewport and returns the rest.

One tile usually has few occupied cells. I store pairs of a position inside the tile (2 bytes) and a small variable-length count. This is the answer to the follow-up on empty cells. A bitmap of occupied positions followed by the counts is better when a tile is nearly full.

### 6. Hot cities and hot cells

- **Ingest:** Partitioning by driver already spreads a busy city.
- **Counting:** Assume that 2,000 drivers wait at one airport. They send about 450 messages per second, but they rarely change cells, so stage B sees almost nothing. Stage A can also combine its changes for one cell before it sends them.
- **Split keys:** If one cell is still too hot, use `cell_id` plus a random part from 0 to N, and add the parts later. The source suggests that the reader adds them. I add them in a final step of the stream job, because reads are far more common than writes.
- **Reads:** Popular tiles are the real hot spot. The edge cache and request merging send at most one request per tile per second from each cache region to the origin.

### 7. Expiry

- **Timer expiry:** The job subtracts the driver when 20 minutes pass. I choose this because the product rule names that limit.
- **Lazy expiry:** The job corrects the state at the driver's next message. A driver who never returns stays on the map, so this is wrong here.
- **Which clock:** Timers follow the time in the log, so a replay gives the same result. A partition with no traffic would stop that clock. The gateway therefore writes a small tick to every partition each second.
- **When our intake breaks:** If a region cannot reach us, its drivers have not left. After 20 minutes, a correct timer would still empty the city. The job pauses expiry for a region when its message rate drops suddenly, and the map shows a stale label.
- **Stored data:** Old date partitions are dropped in the columnar store, and object storage has its own retention rule.

### 8. History and replay

A one hour replay for a city with 2,000 occupied cells reads 2,000 x 60 = 120,000 rows. This is a small range scan, so P95 under 1 second is realistic. The client loads all 60 frames once, and moving through time then needs no more requests. A finished minute does not change in normal operation, so the server can cache it under its `run_id`.

A history query never reads raw messages. One hour of raw data is 720 million messages.

### 9. Last week's aggregation was wrong

1. Fix the logic and give the new run its own `run_id`.
2. Read recent data from the log and older data from object storage. The same code runs in both cases, because all decisions use event time.
3. Start 20 minutes before the first broken minute. Without this, the job does not know which drivers were already active.
4. Write into a new table. Compare totals and a sample of cells with the old table.
5. Switch the partitions to the new run, and keep the old ones until the check passes.

One week holds 200,000 x 604,800 = about 121 billion messages. At 2 million messages per second, ten times the live rate, the job needs about 17 hours. It runs on separate workers, so it does not slow the live path.

### 10. Rider push

A second consumer reads the same log. It keeps a map from `driver_id` to the active trip, and it sends the newest position to the server that holds the rider's connection. A per-driver pub/sub channel connects the two.

- **Push or pull:** I push over a WebSocket. Polling once per second would send several empty replies for each new position. If the connection fails, the app polls every few seconds.
- **Slow phones:** The server keeps only the newest position for each rider and drops older ones.
- **Smooth movement:** The app moves the car icon between points. Under 1 second is the delivery time, and the gap between positions is still 4 to 5 seconds. Matched drivers can send every 1 to 2 seconds if the battery cost is acceptable.
- **Access:** The rider can subscribe only during their own trip. The channel closes when the trip ends.

## **Trade-offs:**

| Decision | Choice | Alternative | Why |
|---|---|---|---|
| Log key | `driver_id` | cell | A driver's order and previous cell stay in one place |
| Count storage | stream state, published to Redis | Redis counters with increments | A repeated increment is wrong, but writing the full count again is safe |
| Live store | Redis tiles | columnar store | Live reads are small and constant, and the data changes twice per second |
| History store | columnar store | Redis | History needs range scans, filters and cheap storage |
| Delivery to viewers | cached tiles and polling | one stream per viewer | Millions of viewers share the same tiles |
| Zoom levels | counted ahead of time | added up on read | The extra writes are small, and reads stay simple |
| Accuracy | exact current counts | sketches | One state record per driver is cheap |

**The main idea about storage:** No single store fits all three access patterns. Current state, minute scans and raw recovery each get their own store.

**When I would build less:** The internal tool could start with one stream job, one Redis instance with a replica, and one columnar cluster. The count data is small, so the first version does not need a CDN or many shards.

## **Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Stream worker dies | The live map freezes for a short time | Restore the last checkpoint and replay the log |
| Job writes the same tile twice | Nothing | Tiles hold full counts and a version, so an older version never replaces a newer one |
| Redis is lost | Live reads fail or show old edge copies | Use a replica, and let stage B write every tile again from its state |
| Columnar store is down | Replay fails, and the live view works | Keep snapshots in a log topic and load them later |
| Log is unavailable in one region | New positions stop | The phone keeps the newest position and retries with random delays |
| Bad deployment changes the counts | The map looks wrong | Run the new job beside the old one and compare totals before the switch |

**Catch-up time:** Suppose that the job is down for 60 seconds and the last checkpoint is 30 seconds old. It must replay 90 x 200,000 = 18 million messages. A job that handles 600,000 per second gains 400,000 per second on live traffic, so it catches up in 45 seconds.

**Metrics to watch:**

- the age of the newest tile per city, measured by test drivers that send known positions
- the log delay per partition
- the difference between the sum of all cells and the number of active driver records
- the number of negative counts, which must be zero
- the rate of late, duplicate and future-dated messages
- expired drivers per minute per city, because a jump suggests a network failure
- edge cache hit rate, P95 query latency and missing minutes in the manifest

**Privacy and safety:** A raw position trail can identify a person. Raw data has short retention, encryption and logged access. Public tiles hide or round cells with very few drivers, because a count of one in an empty area shows where one driver is. Limits on message rate and on impossible speed reduce fake positions.

## **Follow-ups:**

**Geohash or H3?** I use H3 because its neighbors are at nearly equal distances and its levels support zoom. Geohash is a fair choice when the database already supports it. The rest of the design does not change.

**Redis, Flink or Druid?** They do different jobs. The stream job computes, Redis serves the current tiles, and the columnar store serves history.

**Push or pull for riders?** The server pushes to a matched rider, because one person needs one fresh position. Heatmap viewers poll cached tiles, because many people need the same data.

**What if a driver crosses a cell border?** The driver's worker subtracts from the old cell and adds to the new one. The state per driver makes this possible.

**How do you store mostly empty cells?** I store only occupied cells. A missing cell means zero when the tile or minute is marked complete.

**How does old data expire?** A timer removes silent drivers from the count. A TTL only cleans up unused keys. History expires by dropping date partitions.

**What if one city is too hot?** Partition by driver, combine changes before the shuffle, and cache tiles. Split a cell key only if measurements still show one hot worker.

**What if last week was wrong?** Replay the archive into a new version, include 20 extra minutes at the start, compare, and then switch.

**What if N can be any value?** Store a set of drivers per cell and minute, and take unions. Counts alone cannot answer it.

**What changes with several regions?** Each region runs its own pipeline for its cities. A global view reads the coarse tiles from every region. A driver near a regional border belongs to the region of their current `city_id`, and a move between regions sends an offline message to the old one.

## **What a strong answer shows at each level:**

- **Mid level (SDE II):** The candidate draws ingest, aggregate and serve in a few minutes and gets 200,000 messages per second. They turn the viewport into cells and explain why a moving driver needs a subtraction.
- **Senior (L5):** The candidate asks what the count means before drawing. They partition by driver, choose timer expiry, separate live and history storage, and explain retries that do not double count. They also lead the discussion without waiting for prompts.
- **Staff (L6):** The candidate questions the 20 minute rule and separates "no drivers" from "no data". They plan the repair of old data, protect driver privacy and scale the design down for an internal tool. They also give a latency budget and a safe way to change the counting logic.

**Plan for the 60 minute round:** Use 7 minutes for questions, 5 for arithmetic and 3 for the diagram. Use 25 minutes for per-driver counting, expiry and history. Use 10 for hot spots and failures, and keep 10 for new requirements.
