# g083: Large-scale interactive map visualization for more than 100 million points

**Metadata:** kind system-design, topic ML system design, roles Frontend and SWE, level Senior, round onsite system design with the hiring manager, reported Aug 2026 (seen May to Aug 2026), mentions 1. Source is a reported Google interview (Aug 2026).

## Problem

The interviewer opened with a very short prompt. You must design a way to show more than 100 million geographic points on an interactive web map, and then the interviewer handed the whole discussion to you.

The intended shape is a slippy map in the style of Google Maps. At broad zoom levels the map shows the points as an aggregated heatmap. At the deepest zoom level the map shows each point as its own pin, and the user can inspect it.

Each point has a latitude, a longitude and a few attributes. Users pan and zoom freely, and they inspect data at every zoom level. Some of the points change continuously, and the server pushes those changes to the browser over Server-Sent Events (SSE).

The browser must never download all 100 million raw points. The target is smooth interaction on a typical modern desktop browser.

### What the design must cover

1. The mapping from zoom level to data resolution, so that each zoom shows the right level of aggregation.
2. Live updates over an SSE API, including how often the client refreshes.
3. Caching in the browser, and fallback across zoom levels when a tile is stale or missing.
4. Client limits on hardware, memory, threads and network bandwidth.
5. A defended choice of rendering stack (SVG, Canvas or WebGL), and the trade-offs among Chart.js, deck.gl and D3.
6. The render cycle, the split between the main thread and Web Workers, shared-memory buffers, the update path, and what the map does when the live stream stops.

### Expanded practice scope

1. Data partitioning, spatial indexing, transport and update flow between server and browser.
2. Aggregation by zoom level, with drill-down from an aggregate cell to single points.
3. An LRU tile cache in the browser with zoom-level fallback.
4. Web Workers, SharedArrayBuffer, thread messaging, and keeping heavy work off the main thread.
5. SSE update frequency, batching, backpressure and recovery after a reconnect.
6. Graceful degradation, and the trade-offs among freshness, consistency and availability.

## Examples as data

These numbers are stated choices for practice. The report gave only the 100 million point count.

| Item | Value |
|---|---|
| Total points | 100,000,000 |
| Fields per point | id, lat, lon, category, value, updated_at |
| Viewport | 1920 x 1080 pixels, which needs 40 visible tiles of 256 x 256 pixels and about 70 with a one-tile border |
| Zoom range | 0 (whole world) to 20 (street level) |
| Live update rate | about 10,000 point changes per second across the whole dataset |
| Pin threshold | a tile switches from heatmap to pins when it holds fewer than 2,000 points |

**Example interaction:** A user starts at zoom 3 over North America and sees a heatmap. The user zooms to zoom 9 over one city, and the heatmap gets finer. At zoom 16 one block holds 800 points, so that tile switches to pins, and clicking a pin shows its attributes. A live update moves one point, and its pin shifts within about one second.

## Variants

1. The original six-word prompt with no requirements at all, where the candidate must drive every clarification.
2. The Google Maps heatmap-to-pins framing with the six required topics listed above.
3. The expanded practice version that adds partitioning, indexing, backpressure and graceful degradation.
4. A likely data-only variant (not in the report) where all points are static, so the SSE path drops out and the question becomes tiling and rendering.

## Follow-ups

1. The interviewer may ask "why do you need that?" about every requirement you state. You must tie each capability to a concrete need.
2. The interviewer may change constraints in the middle of the discussion, and some additions may be irrelevant on purpose. You must state the impact of each change and say which parts of the design change and which stay, without quietly redrawing everything.
3. Implied follow-ups from the required topics: what happens when the live stream stops, how a stale tile is shown, how drill-down from an aggregate to single points works, and why WebGL over SVG or Canvas.

## Hints from the record

- The opening has almost no requirements, so the candidate must drive clarification one question at a time and tie each capability to a concrete need.
- The expected shape pre-aggregates points on the server into a tile pyramid by zoom level, so the client never receives raw data. Heatmap tiles render as textures, and final-zoom pins use WebGL instancing.
- A Web Worker decodes and diffs SSE updates, so the main thread receives only buffers that are ready to draw.
- The cache is keyed by tile and zoom, and a missing or stale tile falls back to the nearest coarser zoom.
- When the stream drops, the client reconnects from a checkpoint, so missed updates replay without a full reload.
- The hiring manager had a distributed-systems background, and the candidate felt the manager did not fully understand frontend work. No time was left for the candidate's questions. The candidate called this manager harder than usual but said the questions are consistent across candidates.
- The candidate's own plan touched on the CAP theorem for live data, error recovery, and hardware and network requirements.

## Preparation advice from the record

- Sketch the data path that turns raw GIS points into heatmap tiles and pins as zoom changes.
- Compare SVG, Canvas and WebGL for the render cycle, and justify one stack under client and network limits.
- Walk through zoom-fallback caching, live SSE refresh, worker and shared-memory coordination, and failure recovery as one flow.

## Assumptions

**Assumptions:**

1. The map base layer (roads, labels) comes from an existing map service. The design covers only the data overlay.
2. Points are unevenly spread. Dense cities can hold millions of points in a few square kilometers.
3. About 10 percent of the points are live, and the whole dataset changes at about 10,000 updates per second.
4. Freshness of about one to two seconds is good enough for live points. The product is a monitoring view and it does not need trading-grade latency.
5. The audience is up to 100,000 concurrent users who see the same shared dataset. Per-user private data is out of scope.
6. Clients run a current desktop Chrome, Firefox, Safari or Edge with WebGL2. A Canvas 2D fallback serves old or low-end machines.
7. The client has a memory budget of about 300 MB for the overlay and a network link of at least 10 Mbps.
8. Filtering is limited to a small fixed set of categories. Arbitrary ad hoc queries over all attributes are out of scope.
9. Eventual consistency between tiles is acceptable. A heatmap cell may lag its pins by up to about five seconds.
10. The source may be incomplete, so the preparation list may be incomplete too. This bank entry treats the known list as the full scope.
