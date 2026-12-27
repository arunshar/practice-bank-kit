# u082: Restaurant listing data flow for food delivery

**Kind:** system-design | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** SDE2 | **Round:** onsite system design | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Uber interview (Sep 2026). A trend guide also counts two mentions of an Uber Eats design with no stated prompt, in Sep and Jun 2026. The Sep one probably matches this report. The Jun one is unknown, so the count here stays at 1.

## Problem

Design the data flow behind the restaurant lists in Uber Eats. A customer lands on the home screen or runs a search, and the system returns restaurants that can serve that customer's location. The customer's filters and the ranking rules decide which restaurants appear and in what order.

The difficulty is that much of what a list shows keeps changing:

- whether the restaurant is available
- the estimated delivery time
- the delivery fee
- which items are in stock
- the rating

Your design should cover these topics:

1. **Components and flow:** Follow a request from the client through the gateway, restaurant retrieval and ranking, and show where the live state is combined with it.
2. **Retrieval:** Find candidates near the customer efficiently, and filter them by properties such as open status, type of food and price level.
3. **Live updates:** Carry changes in store status, menu and stock, fee and delivery time to the lists. A change must not force every list to be rebuilt.
4. **List behavior:** Define caching, pagination with cursors, fallbacks, and what eventual consistency means to the customer.
5. **Hard conditions:** Handle many concurrent users, crowded areas, failed services, and events that arrive late, twice or in the wrong order.
6. **Interfaces and operations:** Give the main APIs, data models, capacity estimates, metrics and alerts.

## Examples

The report gives no example data. This bank made the three small cases below to fix the expected behavior.

**Case 1: which stores appear**

A customer in map cell U asks for the home list with no filter.

| Store | Delivers to U | State | In the list |
|---|---|---|---|
| A | yes | open, 25 min | yes |
| B | yes | closed | no |
| C | no, although it is only 1 km away | open | no |
| D | yes | open, but it has paused new orders | no |
| E | yes, although it is 6 km away | open, 40 min | yes |

**Case 2: events in the wrong order**

The status events for store A arrive in this order.

| Arrival | Event | Stored state after it |
|---|---|---|
| 1 | version 7, open | open, version 7 |
| 2 | version 9, closed | closed, version 9 |
| 3 | version 8, open (late) | closed, version 9 |
| 4 | version 9, closed (duplicate) | closed, version 9 |

**Case 3: a change between two pages**

The ranked order is A, B, C, D, E, and the page size is 2. Page 1 shows A and B. Store C then closes. Page 2 shows D and E. No store appears twice, and no open store is skipped.

## Constraints

The report gives no numbers. The values below are this bank's choices, so ask for the real ones in the room.

| Item | Value |
|---|---|
| Active stores | 1 million |
| Daily users | 40 million, each making 5 list requests |
| Peak load | 5 times the daily average |
| Orders | 10 million per day |
| Delivery area of a store | about an 8 km radius |
| List response time at the server | 200 ms at p95, 400 ms at p99 |
| Freshness of open or closed status | 5 seconds at p99 |
| Freshness of fee inputs and delivery time inputs | 30 seconds and 60 seconds at p99 |
| Freshness of ratings | 1 hour |
| Availability of the list | 99.95% |

## Variants

1. **Uber Eats design with no stated prompt:** The trend guide gives only the keywords "Uber Eats" and "marketplace". If the prompt is that open, ask whether the interviewer wants listing, ordering or dispatch before you draw anything.
2. **Search and ranking as an ML design:** This is a separate question in the bank, u084. Here the ranker is one component with a simple rule-based baseline.

## Follow-ups

The first six restate the discussion points in the report.

1. Which components does a list request pass through, and where is live state joined?
2. How do you retrieve nearby candidates efficiently and filter by cuisine, price and open status?
3. How does a change in status, stock, fee or delivery time reach users without a full refresh of every list?
4. How do caching, cursor pagination, fallbacks and eventual consistency behave?
5. What happens with high load, crowded areas, bad event order and failed services?
6. What are the APIs, data models, capacity estimates, metrics and alerts?

This bank adds six likely ones.

7. Why do you not store a delivery time for every pair of store and customer area?
8. A chain changes its menu in 10,000 stores at once. What happens?
9. The fee in the list differs from the fee at checkout. Is that a bug?
10. How do you rebuild the live state after a processor bug wrote wrong values?
11. How do you know that a shown store was really open?
12. What changes at ten times the traffic?

## Assumptions

Each choice below is ours, because the prompt leaves the point open.

1. **Scope:** We build the listing path. Cart, checkout, payment, dispatch and the map of a live order are separate systems.
2. **Nearby:** A store is nearby when its delivery area contains the customer's address. Plain distance is not the test.
3. **Inventory:** The list needs store availability and a set of sold-out items. Full menus are served by a menu service.
4. **Consistency:** Lists are eventually consistent. Checkout asks the owner systems again, and its answer is final.
5. **Delivery time and fee:** The list shows estimates. A pricing service gives the binding fee at checkout.
6. **Unknown status:** We hide a store when its availability is too old to trust. For other fields we show a cautious value.
7. **Ranking:** A weighted rule is the baseline. A learned model can replace it behind the same interface.
8. **Order stability:** The order of a list stays fixed while the customer scrolls. Values on the cards may change.
9. **Source systems:** Merchant, menu, order, courier, pricing and rating systems exist, and each can publish its changes.
10. **Traffic shape:** All peaks happen together in our arithmetic. Real peaks follow time zones, so this estimate is cautious.
