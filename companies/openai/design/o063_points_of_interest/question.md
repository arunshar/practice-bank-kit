# o063: Points of interest search (Yelp-like)

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, length not shown | **Last asked:** Oct 2025 | **Mentions:** 1 | **Difficulty:** untagged

**Frequency label:** low

**Tags:** location, geohash, scaling, sharding, caching, schema design, database

**Source:** a reported OpenAI interview (Oct 2025)

**How complete this is:** The full source page gives the scale, the latency target, eight reported forms of the prompt and the topics that come up. It lists no linked discussions, so the mention count of 1 is a floor. Everything marked as written for this bank is ours.

## Problem

Design the backend of a service that helps people find places close to them, in the style of Google Maps or Yelp. A place can be a restaurant, a shop or another business. A user supplies a position, and the service answers with the closest matching places.

Users live all over the world, and reads far outnumber writes. Your design must explain how it stores the places, how it finds nearby ones quickly, and how it spreads the data and the load over many machines.

## Examples

**From the source:** A user at latitude 37.77, longitude -122.41 is in the geohash cell `9q8yy`.

The case below was written for this bank to fix the expected behavior.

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
- It serves 100,000 queries per second, and the traffic is read-heavy. The source puts the mix at about 95% reads and 5% writes.
- An answer takes less than 100 milliseconds.
- Updates may be visible late. It is acceptable that a new restaurant does not appear for five minutes.

## Variants

**Reported forms of the prompt:**

1. **Basic search:** Store the places of a map app and find them quickly for many users at once.
2. **Nearest K:** Return exactly the K closest places, such as the 10 closest coffee shops. Explain the geohash index in detail, and cover a user who stands near a cell boundary.
3. **Index and sharding:** Explain how you build the location index and how you split it across servers.
4. **Updates and freshness:** The product is a review site. The focus is on changes to restaurant data, such as opening hours.
5. **Full design, announced in advance:** The candidate gets the topic before the interview. The interviewer then expects a more complete design and more fault tolerance.
6. **Geohash against quadtree:** Design a `get_poi` feature, explain both indexes and compare their strengths and weaknesses.
7. **Quadtree:** Build a quadtree that returns the exact nearest N points, and make it faster.
8. **Index internals:** Answer very detailed questions about geohash or quadtree.

**How often each topic comes up, as the page describes it:**

| Topic | Share of the reported rounds |
|---|---|
| Geographic index | nearly every round |
| Sharding | about a third |
| Updates and freshness | a minority |
| Caching | a minority |
| Cell boundaries | a minority, but a candidate who never mentions them can fail |

**Practice variants written for this bank:**

9. **Map view:** The client sends a rectangle in place of a center and a radius.
10. **Moving objects:** The items are drivers or friends whose positions change every few seconds.
11. **Tool for an assistant:** A chat model calls the search as a tool, for example for "a quiet cafe near the station that is open until 10".

## Follow-ups

**Reported probes:**

1. How does geohash turn a position into a string, and how does its base32 text work?
2. How large is a cell at lengths 5 and 6, and which length do you use?
3. What happens when the closest place sits on the other side of a cell boundary?
4. What happens near the North Pole and the South Pole?
5. What are the strengths and weaknesses of geohash and of a quadtree?
6. How does a quadtree return the exact nearest N points, and how do you make it faster?
7. How do you store a quadtree in a database?
8. How do you shard the index? What happens when everyone searches around Times Square at once?
9. How does an owner change opening hours, and how does a chain update 500 locations?

**Probes written for this bank:**

10. When would you pick an R-tree, S2 or H3?
11. How do you handle Manhattan and a desert with the same index?
12. How do you return the best 20 without scoring every place in the radius?
13. How does "open now" work across time zones and holidays?
14. How soon does a closed business disappear from results?
15. How do you paginate while the data changes?
16. What do you do when a whole region fails?
17. How do you protect the location history of users?

## Assumptions

1. **Latency:** The source says under 100 ms and names no percentile. We read it as a p99 below 100 ms, measured at the regional gateway. The mobile network is not included.
2. **Traffic figure:** We size the search path for 100,000 searches per second at the global peak. Requests for a place page come on top, at one for every five searches. We size the write path for 5,000 writes per second, which is 5% of the source's traffic figure.
3. **Main operation:** The search takes a position, a radius up to 50 km, an optional category or short text, filters and a sort order. A page holds 20 results.
4. **Sort orders:** The service offers "distance" and "best match". Best match combines distance with a stored quality score. A learned personal ranker is out of scope.
5. **Places are static:** A place rarely moves. Our own estimate is that about 1 percent of places have an edit on a given day, which is far below the 5% write share.
6. **Reviews:** Users can write reviews, about 10 million per day. Search needs only the average rating and the count.
7. **Freshness:** An ordinary edit is normally visible in search within 60 seconds. Five minutes is the limit, because the source accepts that delay.
8. **Consistency:** The owner sees an edit on the place page at once. Search is eventually consistent.
9. **Availability:** The target for search is 99.99 percent. A partial result is better than an error, and the response says when it is partial.
10. **Regions:** Three regions each hold the full world. The largest takes 50 percent of the traffic, and the other two take 30 and 20 percent.
11. **Out of scope:** Photo processing, ads, bookings, routing and review fraud are left out. A CDN serves photos.
