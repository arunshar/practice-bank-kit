# g083 answer: Interactive map for more than 100 million points (45-minute design)

**Core idea:** The server pre-aggregates points into a tile pyramid keyed by zoom, x and y. The browser fetches only the tiles in view, renders them with WebGL, and gets live changes over SSE for just those tiles. Heavy decoding runs in a Web Worker, so the main thread only draws.

## Clarify

**Clarify:** I ask one question at a time and tie each answer to a design choice.

1. Who uses this, and what decision do they make? I assume an operator watching a live fleet or sensor network, so freshness of one to two seconds matters.
2. How are the points spread? Uneven spread forces adaptive aggregation, because a fixed grid would be empty at sea and overloaded in cities.
3. How many points are live, and how fast do they change? I assume 10 percent live and about 10,000 changes per second in total.
4. What must the user do at the deepest zoom? I assume clicking a pin shows its attributes.
5. What devices are in scope? I assume desktop browsers with WebGL2, and a degraded Canvas path for weak machines.

**Requirements:**

1. Pan and zoom at 60 frames per second, with new tiles visible within about 200 ms on a cache miss.
2. A heatmap at broad zoom and pins at the deepest zoom, with click-to-inspect on pins.
3. Live pin updates visible within about two seconds, and heatmap changes visible within about five seconds.
4. The client never downloads all 100 million raw points.
5. The map keeps working, with clear staleness markers, when the live stream or the tile server fails.

**Non-goals:** I leave out the base map, user authentication, editing of points, ad hoc analytic queries, and mobile apps.

## Scale

**Scale:** These are back-of-envelope numbers with the arithmetic shown.

1. **Raw size:** One point holds an 8-byte id, two 4-byte floats, a 2-byte category, a 4-byte value and an 8-byte timestamp, so about 30 bytes. Then 100,000,000 x 30 bytes = 3 GB raw. A browser cannot download or hold that, so aggregation on the server is required.
2. **Tiles per view:** A 1920 x 1080 view with 256-pixel tiles needs 8 x 5 = 40 tiles. With a one-tile border for smooth panning it needs about 10 x 7 = 70 tiles.
3. **Heatmap tile size:** I use a 64 x 64 grid of count cells per tile, which gives 4,096 cells. At 4 bytes each that is 16 KB raw, and sparse encoding plus gzip brings a typical tile to about 4 KB. Then 70 tiles x 4 KB = 280 KB per full view.
4. **Pin tile size:** A pin tile holds at most 2,000 points. Each point needs about 16 bytes on the wire (quantized x and y within the tile at 2 bytes each, a 4-byte id, and 8 bytes of attributes). So 2,000 x 16 = 32 KB, and the worst case is 70 x 32 KB = 2.2 MB, which is fine on a 10 Mbps link in under two seconds.
5. **Pyramid size:** Each point lands in one cell per zoom level. Zoom 12 alone has 4^12, about 16.8 million tiles, but most are empty. If 5 percent are non-empty, that gives 0.84 million tiles x 4 KB = 3.4 GB at zoom 12, and the coarser levels add about a third more. I precompute zoom 0 to 12 and build deeper tiles on demand from the raw index.
6. **Live traffic:** The whole dataset sees 10,000 changes per second. A viewport covers a small share of the world, so one client might see 1 percent of that, which is 100 changes per second. Batched every 500 ms with 16 bytes per change, the stream costs about 1.6 KB per second per client.
7. **Server load:** With 100,000 concurrent users and an average of 2 tile requests per second each, the edge sees 200,000 requests per second. Static coarse tiles are cacheable at a CDN. With a 95 percent hit rate the origin serves about 10,000 requests per second.
8. **Client memory:** A 300 MB overlay budget, with 200 MB for decoded tiles at about 30 KB each, holds about 6,600 tiles. That covers many zoom levels of recent browsing.
9. **GPU budget:** WebGL instanced drawing handles about one million pins at 60 frames per second on a current laptop GPU. A full view of pins is at most 70 x 2,000 = 140,000 points, so the GPU has a wide margin.

## API

**API:** The client uses two endpoints.

```
GET /tiles/{layer}/{z}/{x}/{y}?filter={category_set}&v={version}
  -> 200 binary tile {header: z, x, y, version, kind: HEATMAP | PINS, count, body}
  -> headers: ETag, Cache-Control: max-age=60 for coarse tiles, max-age=5 for live tiles

GET /points/{id}
  -> 200 JSON with full attributes for click-to-inspect

GET /stream?session={id}&tiles={z/x/y,...}&since={checkpoint}    (SSE, text/event-stream)
  The server keeps the latest tile set per session. On a reconnect that set
  replaces the tile list in the URL, so the stream resumes the current view.
  event: delta   data: {tile, version, changes: [{id, op: UPSERT | DELETE, x, y, attrs}]}
  event: invalidate  data: {tile, version}      (aggregate changed, refetch)
  event: heartbeat   data: {checkpoint}          (every 5 s)
  id: {checkpoint}                               (the browser sends it back as Last-Event-ID)

POST /stream/subscription  {session, add: [...tiles], remove: [...tiles]}
```

I send subscription changes on a separate POST because an SSE connection is one-way and its URL is fixed once open.

## Data model

**Data model:** The store has three parts.

1. The raw point table holds id, lat, lon, category, value and updated_at. Its primary key is a quadkey followed by the point id, so a range scan returns all points in one tile. An S2 cell id would not line up with web map tiles.
2. The aggregate tile table holds one row per (layer, z, x, y, filter). The row holds a version number, the kind (heatmap or pins), and the binary body. Heatmap bodies hold counts and sums per cell, so the client can show density or an average value.
3. The change log is an append-only stream of point changes with a monotonic sequence number. The sequence number is the checkpoint that SSE clients resume from.

A tile stores pins when its point count is below 2,000, and it stores a heatmap otherwise. This rule adapts to density. A dense city block can stay a heatmap at zoom 16, while a rural tile shows pins at zoom 8. At zoom 20, the deepest level, a tile always shows pins. If such a tile would pass 2,000 markers, points that nearly overlap are drawn as one stacked marker with a count, and a click lists them.

## Architecture

**Architecture:** The system has an offline build path, a request path and a live path.

```
            Offline / batch                         Live
 raw points --> Tiler job (Spark) --> tile store   change producers
   (sharded       zoom 0..12          (object store    |
   by cell id)                         + KV index)      v
       ^                                  |        change log (sequence)
       |                                  |              |
       |   on-demand deep tiles           |              v
       +---------- Tile service <---------+      Live aggregator
                     |   ^                         - updates pins, marks
                     v   |                           heatmap tiles dirty
                    CDN (coarse tiles)             - bumps tile versions
                     |                                   |
                     v                                   v
  Browser --------- tile fetch                     SSE fan-out service
   main thread: map camera, WebGL draw  <-----     (per-tile topics)
   worker: fetch, decode, merge deltas, build GPU buffers
   SharedArrayBuffer ring for ready buffers
```

**Request path for a pan:**

1. The main thread computes the visible tile set from the camera and sends it to the worker.
2. The worker checks the LRU cache. On a hit it reuses the decoded buffer. On a miss it draws the nearest cached coarser tile at once, scaled up, and starts a fetch.
3. The CDN serves coarse tiles. Deep or live tiles go to the tile service, which reads the tile store or builds the tile from a range scan on the raw table.
4. The worker decodes the binary tile into typed arrays and writes them into a shared buffer. It posts a short "tile ready" message with the slot index.
5. The main thread uploads the buffer to the GPU on the next animation frame and swaps the coarse placeholder for the real tile.
6. The worker updates the SSE subscription to the new visible set, with a small delay so a fast pan does not churn subscriptions.

## Deep dives

### Deep dive 1: Zoom-level aggregation and drill-down

**Options:**

1. **Client-side clustering (as in Supercluster):** It is simple, but it needs the raw points in the browser, so it fails at 100 million.
2. **A fixed grid per zoom on the server:** It is easy, but it gives empty tiles at sea and overloaded tiles in cities.
3. **A tile pyramid with a density switch:** Each tile is a heatmap or a pin list depending on its count.

**Choice:** I pick option 3. The tiler is one pass over the raw data per zoom. It groups points by (z, x, y) and then by sub-cell, and it computes count and sum per cell. Coarser levels come from summing four child tiles, so the build costs about 4/3 of one level.

Drill-down works by tile identity. Clicking a heatmap cell zooms the camera into that cell's area, and the next zoom loads finer tiles. At the pin level a click calls GET /points/{id}. Aggregates must stay consistent across levels, so a parent count always equals the sum of its four children at the same version.

### Deep dive 2: Rendering stack and the threading model

**Options:**

1. SVG gives one DOM node per point. It handles about 10,000 elements before layout and paint stall, so it fails here.
2. Canvas 2D draws in immediate mode on the CPU. It handles about 100,000 simple marks per frame, and it suits a fallback path.
3. WebGL or WebGL2 draws on the GPU. Heatmap tiles become textures with a color ramp in a fragment shader, and pins use instanced drawing from one vertex buffer per tile.

**Libraries:** Chart.js targets business charts and has no tiling or map projection, so it does not fit. D3 is good for scales, projections and small SVG overlays, but its SVG output does not scale to this size. deck.gl is a WebGL layer library with tile layers, heatmap layers, instancing and picking built in, and it integrates with Google Maps. I choose deck.gl over a custom WebGL engine because it saves months of work, and I keep D3 only for legends and scales.

**Threading:** The main thread owns the camera, input and the WebGL draw call. A Web Worker owns fetch, decompression, decode, delta merges and buffer layout. The worker writes vertex data into a SharedArrayBuffer ring of fixed slots, and Atomics flags mark a slot as ready. This avoids copying large arrays between threads. SharedArrayBuffer needs cross-origin isolation (COOP and COEP headers). If those headers are not possible, the fallback is to post transferable ArrayBuffers, which move ownership without a copy.

**Render cycle:** The map draws on requestAnimationFrame only when something changed, such as the camera, a new tile or a delta batch. Live deltas apply once per frame at most, and the GPU upload uses bufferSubData on the changed range only. Picking uses a hidden color-id pass so a click maps to a point id without a CPU search.

### Deep dive 3: Live updates, caching and fallback

**SSE design:** The fan-out service holds per-tile topics. Each client subscribes only to visible tiles plus the border. The server batches changes per tile and flushes every 500 ms, so a client gets at most two messages per second per tile. Pin tiles get row-level deltas. Heatmap tiles get an invalidate event, and the client refetches them at most once every five seconds, because a density map does not need every change.

**Backpressure:** If a client falls behind, the server drops its queued deltas for that tile and sends one invalidate event. The client then refetches the tile, which costs one request and replaces many deltas. The worker also caps how many deltas it applies per frame.

**Reconnect:** Every event carries a sequence id. On reconnect the browser sends Last-Event-ID, and the server replays from the change log if that checkpoint is still within a ten-minute retention window. If it is older, the server tells the client to refetch the visible tiles.

**Cache:** The worker keeps an LRU cache keyed by (layer, z, x, y, filter, version) with a byte budget of about 200 MB. When a tile is missing, the client draws the nearest cached ancestor scaled up, and it can also draw cached children scaled down. Each tile records the time of its last update, and a tile older than its freshness limit gets a faint hatch overlay so the user can see staleness.

## Trade-offs

**Trade-offs:**

1. **Freshness against cost:** A 500 ms flush keeps updates visible within about one second. A busy tile with 100 changes per second then sends 2 messages per second instead of 100, which is a 50-fold reduction.
2. **Consistency against availability:** During a partition I keep serving cached or stale tiles with a staleness marker. Under the CAP framing this design chooses availability, and the tile version numbers make the staleness visible.
3. **Precompute against on-demand:** Precomputing zoom 0 to 12 makes coarse views fast and CDN-cacheable. Deeper zooms are built on demand because most deep tiles are never viewed.
4. **deck.gl against a custom WebGL engine:** deck.gl is faster to build with, but a custom engine gives tighter memory control. I would switch only if profiling showed the library was the bottleneck.
5. **SharedArrayBuffer against transferables:** Shared memory avoids copies but requires cross-origin isolation, which can break third-party embeds. I use shared memory when the page can be cross-origin isolated, and transferables are the fallback when it cannot.

## Failure modes and monitoring

**Failure modes:**

1. The SSE stream drops. The client retries with exponential backoff and jitter, keeps showing cached tiles, shows a "live paused" badge, and polls tile versions every 30 seconds as a fallback.
2. The tile service is slow or down. The CDN serves stale coarse tiles, and the client draws ancestor tiles scaled up.
3. A hot tile overloads one shard. Hot tiles such as a busy port get replicated and cached at the edge with a short time to live.
4. The live aggregator lags. Tile versions stop rising, and the staleness overlay shows it to users while an alert fires.
5. The client runs out of GPU memory or loses the WebGL context. The renderer listens for context loss, rebuilds buffers from the cache, and drops to Canvas 2D if WebGL fails again.
6. A weak machine drops frames. The client lowers the pin threshold, skips border tiles, and lowers the heatmap grid resolution.

**Monitoring:**

1. Client metrics include frame time at p50 and p95, tile load latency, cache hit rate, dropped frames and JS heap size.
2. Server metrics include tile p99 latency, CDN hit rate, SSE connection count, events per second, and the lag between the change log head and the newest event sent.
3. A freshness check compares a canary point's real update time with its time on a synthetic client's screen.
4. Correctness checks confirm that each parent tile's count equals the sum of its children at the same version.

## Follow-ups

**"Why do you need that?" on each requirement:**

1. Server aggregation exists because 3 GB of raw data cannot reach or fit in a browser.
2. WebGL exists because a full view can hold 140,000 pins, which SVG and Canvas cannot redraw at 60 frames per second.
3. The worker exists because decoding 2 MB of tiles on the main thread would block input for tens of milliseconds and cause visible stutter.
4. SSE exists because updates flow one way from server to client. SSE runs over plain HTTP, reconnects on its own, and supports Last-Event-ID. WebSockets would add two-way complexity that this design does not need.
5. The LRU cache exists because users pan back and forth, and a refetch of the same tiles wastes bandwidth and time.
6. If the interviewer argues that a feature is not needed, I agree when the assumption changes. For example, if no points are live, I drop SSE and the live aggregator entirely.

**Changed constraints:** I name the change, say which components it touches, and keep the rest. Some examples follow.

1. "Data grows to 10 billion points." The client side stays the same because it only sees tiles. The tiler needs more shards and a longer build, and I precompute fewer zoom levels.
2. "Users are on phones." I lower the pin threshold, shrink the cache budget to about 50 MB, and use smaller tiles over a slower link. The server side does not change.
3. "Each user sees only their own points." CDN caching for shared tiles stops working, so I add per-tenant tile keys and expect a much lower hit rate.
4. "Updates must show within 100 ms." I shorten the flush interval, move to WebSockets if I also need client acknowledgement, and accept higher fan-out cost.
5. An irrelevant addition, such as "the points are colored by a brand palette," changes only a shader uniform. I say so in one sentence and move on.

**What happens when live data stops:** The map stays usable with cached tiles. A badge tells the user that live data is paused, and the staleness overlay grows as tiles age. On recovery the client replays from its checkpoint or refetches the visible tiles.

**How a stale tile is shown:** The tile draws normally with a light hatch and a "last updated" time in its tooltip.

## If the round turns to ML (topic ML system design)

**Framing:** The core of this question is systems and rendering. An ML angle appears if the interviewer asks which points deserve attention, so I would frame a model that scores each live point for anomaly and highlights high scores on the map.

**Labels:** Labels come from analyst confirmations of flagged points, plus known incidents. Unlabeled points get weak labels from rules.

**Features:** Features include speed, heading change, gap length since the last report, distance from usual routes, and local density from the same tile aggregates.

**Model and baseline:** The baseline is a rule-based threshold on speed and gap length. The model is a gradient-boosted tree first, and a sequence model over each point's recent track if the baseline plateaus.

**Metrics:** Offline I track precision at the top k flagged points and recall on confirmed incidents. Online I track analyst confirmation rate and time to review.

**Serving and latency:** Scoring runs in the live aggregator on each change, and it must add under 50 ms. Scores travel as an attribute in the SSE delta.

**Feedback loops:** Analysts only review what the map highlights, which biases the next training set. I keep a small random sample of unflagged points for review to measure missed cases.

**Fairness and safety:** I check that alert rates do not differ sharply by region or category without a real cause. I also make sure that a model failure falls back to plain rendering and never hides points.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:**

1. The candidate drives clarification from a nearly empty prompt and ties each requirement to a need.
2. The candidate shows the arithmetic that rules out sending raw points, and sizes tiles, views and the live stream.
3. The candidate designs a tile pyramid with a density switch, and explains drill-down and cross-level consistency.
4. The candidate defends WebGL with concrete element counts, and picks a library for stated reasons.
5. The candidate keeps the main thread free with a worker and explains the shared-buffer handoff and its isolation cost.
6. The candidate gives SSE batching, backpressure and checkpoint replay, and describes what the user sees when data is stale.
7. When constraints change, the candidate states the impact on specific components and keeps the rest of the design stable. An L5 answer also brings in monitoring, a freshness canary, and the availability choice under partition.
