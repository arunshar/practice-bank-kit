# f076: Location-based search

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Jul 2026 (two reports) | **Mentions:** 2 | **Difficulty:** untagged

**Tags:** geo index, search

**Source:** a reported Snowflake interview (Jul 2026). The answer is adapted from entry o063 in the openai bank.

**How complete this is:** The source is one row in a trend guide. It gives the title, two keywords (geo index and search) and a count of two mentions. It gives no problem text. Everything below follows the standard form of this problem, and this bank supplies the details.

## Problem

Design the backend of a service that finds things near a position. A caller sends a location, and the service answers with the matching places around it.

The standard form has these parts:

1. The caller gives a point and either a radius or the number of results it wants.
2. The caller can add filters, for example a category, a minimum rating or "open now".
3. The service returns a ranked list, ordered by distance or by a score that mixes distance with quality.
4. Places are added, edited and closed while searches continue.

The two keywords point at the core of the round. You must choose a geographic index and defend it, and you must show how a search uses it correctly and quickly. Then explain how the data and the load spread over many machines.

## Examples

The source shows no examples. This bank wrote the cases below to fix the expected behavior.

**Request:** The user stands at latitude 37.7749, longitude -122.4194. The user wants open restaurants within 1,000 m.

| Place | Latitude | Longitude | Distance | Open now | Quality (0 to 1) |
|---|---|---|---|---|---|
| A | 37.7760 | -122.4180 | 173 m | yes | 0.9 |
| B | 37.7749 | -122.4100 | 826 m | yes | 0.8 |
| C | 37.7790 | -122.4194 | 456 m | no | 0.9 |
| D | 37.8100 | -122.4194 | 3,903 m | yes | 1.0 |
| E | 37.7740 | -122.4200 | 113 m | yes | 0.3 |

| Check | Expected result |
|---|---|
| Eligible places | A, B and E. C is closed, and D is outside the radius. |
| Sort by distance | E, A, B |
| Sort by best match, with score = 0.6 x quality + 0.4 x (1 - distance / radius) | A (0.871), B (0.550), E (0.535) |

**Boundary case:** The points (51.5, -0.0001) and (51.5, 0.0001) are 13.8 m apart. They lie on opposite sides of the prime meridian. A search from one point must still find the other.

## Constraints

The source states no constraints. This bank sets the following practice scale:

- The service holds 500 million places worldwide.
- It serves 100,000 searches per second at the global peak, and reads far outnumber writes.
- The p99 latency of a search stays below 200 ms at the regional gateway.
- An ordinary edit appears in search within 60 seconds.

In a real round, ask for these numbers or propose them aloud before you design.

## Variants

The source reports no variants. This bank adds these for practice:

1. **Map view:** The client sends a rectangle in place of a center and a radius.
2. **Nearest k:** The user gives no radius and wants the 20 closest pharmacies, even in a rural area.
3. **Moving objects:** The items are drivers or friends whose positions change every few seconds. The source does not say whether the items move, so prepare this one well.
4. **Analytic form:** The positions sit in a large warehouse table. An analyst wants every event within 2 km of any of 10,000 stores.

## Follow-ups

The source reports no follow-ups. This bank adds these for practice:

1. Which geographic index did you choose, and why do you prefer it to the other options?
2. What happens when two close places sit on different sides of a cell boundary?
3. How do you handle Manhattan and a desert with the same index?
4. Do you shard by location or by place id? What happens to a hot shard?
5. How do you return the best 20 without scoring every place in the radius?
6. How does "open now" work across time zones and holidays?
7. How soon does a closed business disappear from results?
8. How do you paginate while the data changes?
9. What do you do when a whole region fails?
10. How do you protect the location history of users?
11. What changes if the objects move every few seconds?
12. How would you run this search as a join inside a data warehouse?

## Assumptions

Each point below is open in the source. The choice is ours.

1. **Static or moving:** The items are places that rarely move. About 1 percent of places have an edit on a given day. Moving objects are a variant.
2. **Scale:** There are 500 million places and 100,000 searches per second at the global peak. Requests for a place page come on top, at one for every five searches.
3. **Latency:** The p99 is below 200 ms and the p50 is below 50 ms, measured at the regional gateway. The mobile network is not included.
4. **Main operation:** A search takes a position, a radius up to 50 km, an optional category or short text, filters and a sort order. A page holds 20 results.
5. **Sort orders:** The service offers "distance" and "best match". Best match combines distance with a stored quality score. A learned personal ranker is out of scope.
6. **Distance:** Distance means the great-circle distance. Road travel time is out of scope.
7. **Reviews:** Users write about 10 million reviews per day. Search needs only the average rating and the count.
8. **Freshness and consistency:** An ordinary edit is visible in search within 60 seconds. The owner sees an edit on the place page at once.
9. **Availability:** The target for search is 99.99 percent. A partial result is better than an error, and the response says when it is partial.
10. **Regions:** Three regions each hold the full world. They normally take 50, 30 and 20 percent of the traffic.
11. **Out of scope:** Photo processing, ads, bookings, routing and review fraud are left out. A CDN serves photos.
12. **Round:** The source does not name the round. Plan for 60 minutes, which is the usual length of a design round in the Snowflake reports.
