# o063: Points of interest search (Yelp-like)

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Mentions:** 1

**Frequency label:** low

**Tags:** location, geohash, scaling, sharding (the card hides three more tags)

**Source:** a reported OpenAI interview (month not shown)

**How complete this is:** Only a short summary card was available, and its last sentence is cut off. The card lists no linked discussions. Everything marked as written for this bank is ours.

## Problem

Design the backend of a service that helps people find places close to them. A place can be a restaurant, a shop or another business. A user supplies a position, and the service answers with matching places around it.

The service covers the whole world, and reads far outnumber writes. Your design must explain how it finds nearby places quickly and how it spreads the data and the load over many machines.

## Examples

The source gives no examples. The case below was written for this bank to fix the expected behavior.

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

**Boundary case:** The points (51.5, -0.0001) and (51.5, 0.0001) are 13.8 m apart. Their geohashes are `gcpuzzr` and `u10hbp2`, which share no prefix. A search from one point must still find the other.

## Constraints

**From the source:**

- The service holds 500 million places worldwide.
- It serves 100,000 queries per second, and the traffic is read-heavy.
- It has a latency target, but the card cuts off before the number.

## Variants

The source reports no variants. These practice variants were written for this bank:

1. **Map view:** The client sends a rectangle in place of a center and a radius.
2. **Nearest k:** The user gives no radius and wants the 20 closest pharmacies, even in a rural area.
3. **Moving objects:** The items are drivers or friends whose positions change every few seconds.
4. **Tool for an assistant:** A chat model calls the search as a tool, for example for "a quiet cafe near the station that is open until 10".

## Follow-ups

The source reports no follow-ups. These practice follow-ups were written for this bank:

1. Why did you choose geohash over a quadtree, an R-tree, S2 or H3?
2. What happens when two close places sit on different sides of a cell boundary?
3. How do you handle Manhattan and a desert with the same index?
4. Do you shard by location or by place id? What happens to a hot shard?
5. How do you return the best 20 without scoring every place in the radius?
6. How does "open now" work across time zones and holidays?
7. How soon does a closed business disappear from results?
8. How do you paginate while the data changes?
9. What do you do when a whole region fails?
10. How do you protect the location history of users?

## Assumptions

1. **Latency:** The number is cut off. We choose a p99 below 200 ms and a p50 below 50 ms, measured at the regional gateway. The mobile network is not included.
2. **Traffic figure:** The 100,000 queries per second are global peak searches. Requests for a place page come on top, at one for every five searches.
3. **Main operation:** The search takes a position, a radius up to 50 km, an optional category or short text, filters and a sort order. A page holds 20 results.
4. **Sort orders:** The service offers "distance" and "best match". Best match combines distance with a stored quality score. A learned personal ranker is out of scope.
5. **Places are static:** A place rarely moves. About 1 percent of places have an edit on a given day.
6. **Reviews:** Users can write reviews, about 10 million per day. Search needs only the average rating and the count.
7. **Freshness:** An ordinary edit is visible in search within 60 seconds. A stale result inside that window is acceptable.
8. **Consistency:** The owner sees an edit on the place page at once. Search is eventually consistent.
9. **Availability:** The target for search is 99.99 percent. A partial result is better than an error, and the response says when it is partial.
10. **Regions:** Three regions each hold the full world. The largest takes 50 percent of the traffic, and the other two take 30 and 20 percent.
11. **Out of scope:** Photo processing, ads, bookings, routing and review fraud are left out. A CDN serves photos.
