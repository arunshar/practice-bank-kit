# u072: Live driver location heatmap

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Reported month:** May 2026 (last asked 15 May 2026) | **Mentions:** 1 for May to Oct 2026, and 4 in the six months before | **Difficulty:** hard

**Source:** a reported Uber interview (May 2026).

## Problem

Every active driver's phone sends its position to the backend every 4 to 5 seconds. Each message holds `driver_id`, `lat`, `lng` and `timestamp`. Design the service that receives these messages and turns them into a live map of driver density.

The service has two required jobs and one optional job:

1. It takes in the position messages from all active drivers.
2. It answers a heatmap query. The caller gives a map viewport and a window of the last N minutes, and the service returns the number of drivers in each map cell of that viewport.
3. It may also send a driver's live position to the rider who is matched with that driver.

You have 60 minutes. Reports say that recruiters often name this prompt in advance, so expect a deep discussion of your choices.

## Examples

The source gives two request shapes for the internal version:

```text
GET /internal/heatmap/realtime?city_id=sf&zoom=9&bbox=minLng,minLat,maxLng,maxLat
GET /internal/heatmap/history?city_id=sf&zoom=9&start=...&end=...&step=1m
```

Both calls return `{cell_id, count}` pairs for the cells in view. The history call groups the pairs by `minute_bucket`.

**Worked example (added by this bank):** One driver sends a position from cell A at 10:00. The driver is in cell B at 10:01 and is still there at 10:02. The query asks about the three minutes that end at 10:02.

| Meaning of the count | Cell A | Cell B |
|---|---|---|
| Drivers there now | 0 | 1 |
| Distinct drivers seen in the window | 1 | 1 |
| Sum of the three minute snapshots | 1 | 2 |

The last row counts the same driver twice in cell B, so it does not answer either question.

## Constraints

| Item | General version | Internal version |
|---|---|---|
| Active drivers at once | 1 million worldwide | 1 million worldwide |
| Heatmap viewers | more than 5 million | not stated |
| Update rate per driver | one every 4 to 5 seconds | one every 4 to 5 seconds |
| Freshness | p99 of 1 to 2 seconds from ingest to query | 5 to 10 seconds |
| Rider push | under 1 second | not part of it |
| Query latency | not stated separately | P95 under 1 second for common city requests |
| Availability | not stated | 99.9 percent |
| Skew | New York and San Francisco carry 10 times the traffic of an average city | same |

## Variants

1. **Internal operations tool:** The source says that this is often the real prompt. Operations staff need a live view that covers the last 20 minutes. They also need to replay the last hour in steps of one minute, move back and forth through time, and filter by city or region.
2. **Pipeline focus:** In the internal version, the interviewer often moves the talk away from the spatial index. The time then goes to storage, stream processing and history queries. Ask which part matters before you explain hexagons.
3. **Rider tracking:** The optional third job adds a live push of one driver's position to one matched rider.

## Follow-ups

1. Would you use Geohash or H3 for the cells, and why?
2. Would you store the counts in memory (Redis or KeyDB), compute them in a stream (Kafka and Flink), or keep them in a columnar store (Druid or Pinot)?
3. Should the rider app pull the driver's position, or should the server push it?
4. What happens to the counts when a driver crosses from one cell to another?
5. How do you store the data compactly when most cells hold no drivers?
6. How does old data expire, and how does a silent driver leave the map?
7. One city or one cell receives far more traffic than the others. What do you change?
8. The aggregation logic was wrong last week. How do you repair the history?

## Assumptions

The source leaves these points open. The answer uses the choices below.

1. **Meaning of the count:** The live view shows drivers who are active now, and each driver is in exactly one cell. A driver is active until they go offline or send nothing for 20 minutes. This follows the source, which returns the current count for the live view.
2. **Any other N:** Distinct drivers over the last N minutes is a separate metric with its own storage. The answer covers it as a deep dive, because the literal prompt can mean this.
3. **History:** A history frame shows the active count at the end of each minute.
4. **Main design:** One pipeline serves both versions. The general version adds an edge cache and stricter freshness.
5. **Freshness:** The clock starts when our gateway receives a message and stops when a new API read can return it. The 4 to 5 second gap between phone messages and the client refresh interval are extra.
6. **Peak:** The peak message rate is twice the average.
7. **Cells:** The service uses H3 behind an opaque `cell_id`. Resolution 8 matches zoom 13.
8. **Status:** Phones also send `status` and a sequence number. The server adds `city_id` and `received_ts`.
9. **Viewers:** An open map refreshes every 5 seconds.
10. **Privacy:** The heatmap returns counts only. Public viewers do not see small exact counts.
11. **Frequency:** The source is inconsistent. One field says that the frequency is medium, and the summary calls it the most asked design prompt at Uber.
