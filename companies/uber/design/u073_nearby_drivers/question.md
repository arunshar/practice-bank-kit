# u073: Nearby driver search service

**Metadata:** kind system-design | topic spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | roles SWE | level not stated | round onsite system design, 45 minutes (round 3 of one loop) | reported Aug 2026 (last asked 16 Aug 2026) | mentions 1 | difficulty hard

**Source:** a reported Uber interview (Aug 2026). Two write-ups describe what appears to be the same round, and this page merges them.

## Problem

Design the service that answers one question: which available drivers are near this rider right now?

The service has two inputs:

- **Driver reports:** Each active driver's app sends a driver ID, latitude, longitude, timestamp and status about once every 4 seconds.
- **Searches:** A caller sends a center point, a radius and a maximum count K.

The service must do the following:

1. It returns up to K available drivers inside the radius, with the nearest one first.
2. It leaves out drivers who are on a trip or unavailable for any other reason.
3. It answers an ordinary search from the data of one city.
4. It serves the latest positions from a fast path, and it sends past trajectories to a separate store in the background. Analysts and auditors use that history.
5. It keeps the cars on the rider's map steady, so a small position change does not make them jump.

You must also choose a spatial index and defend it. The candidates are a uniform grid, a quadtree that adapts to density, and hierarchical cell IDs such as Geohash or S2.

You have 45 minutes. Cover the API, data model, index, sharding, update path, search path, storage, capacity, caching and failures.

## Examples

**Reported number:** With 4 million drivers online and one report every 4 seconds, the service receives about 1 million writes per second worldwide.

The source gives no example search. This bank made the one below. Positions are in meters on a flat map, the rider is at (990, 500), and the radius is 800.

| Driver | Position | Status | Age of last report | Distance | Can it be returned? |
|---|---|---|---|---|---|
| A | (1010, 500) | available | 2 s | 20 | yes |
| B | (1700, 900) | available | 3 s | 815 | no, it is outside the radius |
| C | (200, 500) | available | 5 s | 790 | yes |
| D | (990, 1290) | on a trip | 1 s | 790 | no, it is not available |
| E | (1600, 500) | available | 4 s | 610 | yes |
| F | (1100, 500) | available | 40 s | 110 | no, its last report is too old |

- With K = 10, the answer is A, E, C.
- With K = 2, the answer is A, E.

## Constraints

These points come from the reports:

- Each active driver reports about every 4 seconds.
- The service runs in many cities, and driver density is very uneven between and inside them.
- The number of online drivers is very large, writes are frequent, and searches need low latency.
- Searches that cross cities are rare.
- A position may be out of date for a short time. The search itself must be highly available.

The reports give no latency target, radius, K or search rate. The Assumptions section sets those values.

## Variants

1. **Service form:** One write-up describes a stand-alone proximity service. It stresses eligibility, city partitions and stable map results, and it does not mention K or the sort order.
2. **Trip request form:** The other write-up starts when a rider asks for a trip. It adds the limit K, the order by distance, and the audit use of past trajectories.

The matching and assignment step is a separate question in this bank, u071.

## Follow-ups

The reports name these points:

1. Two points can be close together and still lie in different Geohash cells. How do you keep the result correct at a cell border?
2. If every driver reports every 4 seconds, how large is the write load?
3. How do you handle the write load of a very busy city?
4. How do you partition by city?
5. How do you separate idle drivers from busy ones?
6. Driver positions fluctuate, so the markers shake on the map. Should you debounce the results, and where?

The source also suggests three practice tasks:

7. Compute the write rate for several fleet sizes.
8. Compare the three index choices on uneven density, update cost, border handling and partitioning.
9. Place a rider next to a cell border at two cell sizes. Work out which cells the search needs, and show that the exact distance filter loses no driver inside the radius.

This bank adds two likely ones:

10. What happens when an index node loses its memory?
11. How would the design change if nearest meant road travel time?

## Assumptions

The reports leave these points open. Every choice below is ours.

1. **Fleet:** Four million drivers are online at peak. This uses the reported example as the design target.
2. **Status mix:** 60 percent of online drivers are busy at peak, so 1.6 million are available.
3. **Largest city:** It holds 3 percent of the fleet, which is 120,000 drivers.
4. **Searches:** Dispatch sends 4,000 searches per second at peak. One million riders have the map open, and each map refreshes every 5 seconds.
5. **Radius and K:** The default radius is 2 km and the maximum is 10 km. K is 10 by default and 50 at most.
6. **Latency:** A search takes under 100 ms at p99 inside the region. A new report becomes searchable within 1 second at p99.
7. **Freshness:** A driver who has been silent for more than 15 seconds is left out. A driver may miss two reports in a row and stay visible, because the third one arrives after 12 seconds.
8. **Distance:** Nearest means straight-line distance on the Earth's surface, measured from each driver's last accepted position.
9. **Status authority:** The driver app says whether the driver wants work. The trip service says whether the driver has a trip. A driver is available only when both agree.
10. **City:** Each city is a service area with a fixed boundary. A search near a boundary may read two cities.
11. **Availability target:** The search path aims for 99.99 percent. Slightly old results are better than no results.
12. **History:** Full detail is kept for 30 days. Trip segments are kept longer under the audit policy.
13. **Out of scope:** Matching, offers, pricing and payment are left out. Dispatch calls this service and makes the final claim itself.
