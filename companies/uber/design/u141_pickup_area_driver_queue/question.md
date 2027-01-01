# u141: Live driver queue for each pickup area

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design, length not stated | **Reported month:** Jan 2026 | **Mentions:** 1 (reported frequency: single report) | **Difficulty:** not stated

**Source:** a reported Uber interview (Jan 2026). The source is a long design guide, so most of the numbers below come from it. This file marks the parts that this bank added.

## Problem

Drivers wait for riders in special places, such as the staging lot of an airport. Each place has a boundary on the map, and each place has its own waiting line.

Design an internal service that keeps this line for every pickup area in real time. Other internal systems, such as dispatch and airport operations, read it.

**Required functions:**

1. Detect each arrival in a configured pickup area, and detect each exit from it.
2. Keep one ordered queue for each area. An eligible driver inside the area has exactly one position in it.
3. Return the current queue of an area, its length and the next few drivers.
4. Remove a driver soon after the driver leaves the area, goes offline, accepts a trip or becomes ineligible for another reason.
5. Keep members and order correct when events are repeated, late or in the wrong order.

**First version:** There is one queue for each area, the order is first in and first out, and a driver is in one queue at most. Priority levels, limits on the size of an area and manual changes can come later.

**Difference from similar questions:** The heatmap (u072) counts drivers, and matching (u071) picks the best driver for a rider. Here the hard part is a correct and fair order while drivers move.

## Examples

**From the source, a read of the queue:** `GET /internal/pickup-areas/{area_id}/queue?limit=20`

```json
{
  "area_id": "sfo_t1_staging",
  "queue_version": 1842201,
  "generated_at": "2026-03-12T10:30:02Z",
  "queue_length": 137,
  "drivers": [
    {"driver_id": "drv_101", "position": 1, "joined_at": "2026-03-12T10:11:02Z"},
    {"driver_id": "drv_202", "position": 2, "joined_at": "2026-03-12T10:11:19Z"}
  ]
}
```

**From the source, one location event:**

```json
{
  "event_id": "evt_123", "driver_id": "drv_101", "event_ts": "2026-03-12T10:29:58Z",
  "lat": 37.6165, "lng": -122.3862, "availability_status": "available"
}
```

**From the source, an optional reservation of the first driver:** `POST /internal/pickup-areas/{area_id}/reserve-next-driver`

```json
{
  "area_id": "sfo_t1_staging", "queue_version": 1842202,
  "driver_id": "drv_101", "reservation_expires_at": "2026-03-12T10:30:10Z"
}
```

**Case to trace:** A driver leaves area A and comes back a minute later. The message about the first exit is delayed, and it arrives after the driver has joined again. What does the queue show?

**Made for this bank, GPS noise:** A driver is parked close to the boundary. The position arrives every 4 seconds. The first 7 points fall in, in, in, out, in, out, in. Should this driver lose the place in the line?

## Constraints

These targets come from the source:

| Requirement | Target |
|---|---|
| Scale | 100,000 online drivers near 10,000 managed areas worldwide |
| Changes | 20,000 membership and status events per second at peak |
| Read delay | Under 100 ms at P95 |
| Freshness | A change is visible within 1 to 3 seconds |
| Correctness | No driver appears twice, the order is stable, and removals are quick |
| Availability | 99.9% or more |

The source also gives these planning inputs:

- A driver creates 2 events per minute that matter for the queue, which is about 3,333 per second in total.
- Bursts in busy places reach 10 times the average. The source plans for 20,000 to 30,000 events per second with retries.
- Internal systems make 5,000 queue reads per second. Most ask for the length and the first 10 to 50 drivers.
- One membership record takes about 200 bytes.

## Variants

1. **Reservation (reported, optional):** A dispatch system reserves the first driver for a few seconds.
2. **Later features (named in the source):** These are priority levels, a limit on the number of waiting drivers and manual changes by staff.
3. **Bank practice variant:** Each area keeps one queue for each product, such as standard cars and large cars.

## Follow-ups

These topics come from the deeper sections of the source:

1. How do you handle repeated, late and reordered events?
2. A driver stands at the boundary, and the GPS position jumps. How do you keep the line fair?
3. Which data structure holds the queue, and why?
4. Do you split the work by driver or by area?
5. How do you answer "what is the position of this driver?" quickly?
6. Two systems want the first driver at the same moment. What happens?
7. How do you recover the queues after a failure, or after a change of the rules?

These are likely ones, added by this bank:

8. A phone stops sending events. When does the driver leave the queue?
9. The event pipeline stops for two minutes. Do you remove everybody?
10. Staff change the boundary of an area while drivers are waiting. What happens to them?
11. How do you stop a driver who fakes the GPS position?

## Assumptions

- **Order (source default):** The order follows the time of qualified entry. A driver qualifies when they are available and have clearly entered the area.
- **Removal (source default):** A driver leaves the queue after leaving the area, going offline, accepting a trip, being removed by staff or becoming ineligible.
- **One queue for each driver (source default):** A driver is in one queue at most, even if areas overlap.
- **Read size (source default):** A read returns the metadata and the first drivers. A full export exists, but it is rare.
- **Raw positions (mine):** A phone sends its position every 4 seconds. The 2 events per minute above are only the ones that can change a queue.
- **Return after a short trip (mine):** A driver who leaves the area clearly and returns starts at the end of the line.
- **Reservation time (mine):** It lasts 8 seconds, as in the sample response.
