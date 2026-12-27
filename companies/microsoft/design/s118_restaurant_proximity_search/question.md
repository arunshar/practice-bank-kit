# s118: Restaurant proximity search for food delivery

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 3 of 5, design followed by hand-written code | **Difficulty:** untagged | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026). The trend guide counts the topic once, with the keywords geo search and indexing. The candidate reported passing the loop.

## Problem

Design the search service behind a food delivery app. The caller sends a user location and a search radius. The service returns restaurants inside that radius that can deliver to the user.

The user can filter the results. The results can be ordered by distance, rating, expected delivery time or a business score.

Your design should cover these areas:

1. **Storage and index:** Say how you store locations and how you index them in space.
2. **Radius lookup:** Say how you find the candidates in the circle without scanning every restaurant.
3. **Changing filters:** Handle open or closed status, the delivery area, and stock or availability.
4. **Load:** Handle many reads together with frequent updates to restaurant location or availability.
5. **Growth:** Explain sharding, caching, very busy cities and worldwide operation.
6. **Correctness:** Explain how accurate the distance is, which edge cases matter, and how pages work.
7. **Interfaces:** Give the main APIs, the data model and the path of one query.
8. **Code:** Pick one core function that you can write by hand. Two suggestions are listing the grid cells that cover a circle and computing great-circle distance.

## Examples

The source gives one data point, which is a radius of 10 km. It gives no sample input or output.

The case below was constructed for this bank. The user is at (47.6062, -122.3321), the radius is 10 km, and the order is by distance.

| Restaurant | Position | Distance (km) | State | Returned? |
|---|---|---|---|---|
| A | (47.6150, -122.3400) | 1.14 | closed | No, because it is closed |
| B | (47.6700, -122.3800) | 7.95 | open, but its delivery area excludes the user | No, because it cannot serve the user |
| C | (47.6100, -122.2000) | 9.91 | open and serves the user | Yes, third |
| D | (47.5400, -122.3900) | 8.55 | open and serves the user | Yes, second |
| E | (47.6500, -122.3500) | 5.05 | open and serves the user | Yes, first |

The result is `[E, D, C]`. Restaurant B shows that being inside the radius is not the same as being able to deliver.

## Constraints

- The example radius is 10 km, and the radius is an input.
- Reads are heavy, and location and availability change often. The source gives no numbers for either.
- The design must work in very dense cities and across the world.
- The candidate had to hand-write part of the design before the round ended, so the design talk must leave time for code.
- The source gives no latency target, restaurant count or freshness target. Ask about each one.

## Variants

The source shows no variant. The bank has no second report of this question.

## Follow-ups

**Reported:** The interviewer asked several follow-up questions, but the report does not list them. The candidate also had to hand-code parts of the design, and the report does not name the parts.

**Practice follow-ups written for this bank:**

1. Why not run one PostGIS query and stop there?
2. Why do you choose S2 cells over geohash, H3, a quadtree or an R-tree?
3. How do you sort by rating or delivery time when the circle holds 20,000 restaurants?
4. A restaurant pauses orders. When does it leave the results, and what if the user already tapped it?
5. A city gets ten times its normal traffic at dinner. What do you do?
6. What happens when the user stands next to a shard border or the 180 degree meridian?
7. Results change between page 1 and page 2. What does the user see?
8. How far off is the Haversine distance, and does it matter?
9. Food trucks move all day. What changes?
10. How would you support a customer who can be served from 30 km away?
11. How do you add text search, such as "ramen"?

## Assumptions

The source leaves these points open. This entry makes the following choices.

1. **Eligible:** A restaurant is returned when it is inside the radius, its delivery area contains the user, it is open now, it accepts orders, and it has something to sell.
2. **Location:** The search uses the delivery address. Phone GPS is only the first guess.
3. **Radius:** The default is 10 km and the maximum is 20 km. A distance equal to the radius counts as inside.
4. **Distance:** The radius uses straight-line distance over the Earth's surface. Delivery time uses roads.
5. **Size:** There are 5 million restaurants worldwide and 50 million daily users, with 4 searches per user per day.
6. **Latency:** The server target is 200 ms at p95.
7. **Freshness:** A status change should reach search within 5 seconds at p99. Checkout checks the true state again.
8. **Stock:** Search needs only one flag that says whether the restaurant has something to sell. Item-level stock belongs to the menu service.
9. **Results:** A page has 20 restaurants, and one search shows at most 200.
10. **Business score:** Another team supplies the score as a number. Training a ranking model is out of scope.
11. **Out of scope:** Ordering, payment, courier dispatch and menu text search are other services.
