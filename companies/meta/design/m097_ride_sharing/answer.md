# m097 answer: Ride sharing system

**Short version:** Split the system by write rate. Driver positions arrive about 500,000 times per second, so they live in an in-memory geographic index that can be rebuilt in seconds. Assignments arrive about 1,300 times per second, so they live in a transactional database that guarantees one trip per driver. The index only suggests drivers, and the database decides.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 10 on the diagram, 15 on the index and matching, and 5 on failures.

The report gives only a title and keywords. Every number here is an assumption or is computed from one.

**Clarify:**

I would ask these questions and then state a default for each.

1. Does ride sharing mean on-demand rides or pooled rides? I assume one rider party per car, and I return to pooling at the end.
2. Does the system pick the driver, or does the rider? I assume the system picks and offers the trip to one driver at a time.
3. What matters most in a match? I assume low pickup time across all riders, with a limit on how long any rider waits.
4. Is the price fixed before the ride? I assume an upfront quote that holds for 5 minutes.
5. How fresh must locations be? I assume an update every 4 seconds, and I ignore a position older than 15 seconds.
6. What is out of scope? I leave out scheduled rides, onboarding, chat and ratings.

The strict rules are few, and I would write them on the board:

- A driver has at most one open offer or active trip.
- A trip has at most one assigned driver.
- A completed trip is charged exactly once in effect, even if messages repeat.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Ride requests, average | 25M / 86,400 s | about 290 per second |
| Ride requests, peak | 290 x 3 | about 870 per second |
| Driver offers, peak | 870 x 1.5 offers per request | about 1,300 per second |
| Quotes, peak | 870 x 3 quotes per request | about 2,600 per second |
| Location updates, peak | 2M drivers / 4 s | 500,000 per second |
| Location traffic, peak | 500,000 x 100 bytes | about 50 MB per second |
| Live index memory | 2M x 200 bytes | about 400 MB per copy |
| Cars in pickup or on a trip, average | 20M x 20 min / 1,440 min | about 278,000 |
| Cars in pickup or on a trip, peak | 278,000 x 3 | about 833,000 |
| Positions pushed to riders, peak | 833,000 / 4 s | about 208,000 per second |
| Open connections, peak | 2M drivers + about 1M active riders | about 3M |
| Travel time pairs, peak | 870 x 20 drivers x 1.5 rounds | about 26,000 per second |

**Sanity check:** At peak, 833,000 of the 2 million online drivers are busy, which is about 42 percent. The assumed demand and supply are therefore consistent with each other.

**What the numbers say:**

- The index fits in the memory of one machine. We shard it for the update rate and for fault isolation. At a planned 50,000 updates per second per shard, we need 10 primary shards. I would run 20 to leave headroom.
- Trip and offer writes are small enough for a sharded relational database. A separate distributed lock service is not needed.
- At 100,000 connections per gateway, 3 million connections need 30 gateways. I would run about 45 so that a lost zone does not overload the others.

**Storage:**

- A trip row and its events take about 2 KB, so 20M trips add 40 GB per day, or about 14.6 TB per year before copies.
- A 15-minute trip has 225 positions. At 32 bytes each, trip paths add 20M x 225 x 32 bytes = 144 GB per day, or about 53 TB per year. I would move them to object storage and delete precise paths after a set period.

**API:**

```text
POST /v1/quotes            {pickup, dropoff, product}
                           -> {quote_id, price_cents, currency, pickup_eta_s, expires_at}
POST /v1/trips             {quote_id, payment_method_id}   header: Idempotency-Key
                           -> {trip_id, state: "REQUESTED"}
GET  /v1/trips/{trip_id}   -> {state, version, driver, vehicle, eta_s, price_cents}
POST /v1/trips/{trip_id}/cancel     {reason}
POST /v1/offers/{offer_id}/accept   -> 200 {trip}  or 409 OFFER_EXPIRED
POST /v1/offers/{offer_id}/decline
POST /v1/trips/{trip_id}/events     {type: ARRIVED | STARTED | COMPLETED, event_id, expected_version}
PUT  /v1/drivers/me/status          {online: true | false}

Driver socket, up:    {seq, lat, lng, heading, speed, accuracy_m, device_time}
Driver socket, down:  offer, offer_canceled, trip_update
Rider socket, down:   trip_update, driver_position
```

- The server reads the user from the login token and never from the request body.
- The trip refers to a `quote_id`, so the client cannot send its own price.
- The socket delivers updates quickly, but it can lose them. After a reconnect, the phone calls `GET` for the trip and trusts that answer.

**Data model:**

| Data | Partition key | Main fields | Store |
|---|---|---|---|
| trips | market_id | trip_id, rider_id, driver_id, idempotency_key, state, version, quote_id, pickup, dropoff, timestamps | relational database |
| driver_sessions | market_id | driver_id, state, current_offer_id, current_trip_id, offer_expires_at, version | same shard as trips |
| offers | market_id | offer_id, trip_id, driver_id, state, expires_at | same shard as trips |
| outbox | market_id | event_id, trip_id, type, payload, published_at | same shard as trips |
| quotes | market_id | quote_id, rider_id, price_cents, surge, route summary, expires_at | relational, short retention |
| payments and ledger | trip_id | idempotency key, amount, state, processor reference | separate relational database |
| live positions | market_id, then map cell | driver_id, lat, lng, seq, server_time, product | memory, about 15 seconds |
| trip paths | trip_id | compressed positions | log, then object storage |

Trips, offers and driver sessions share one partition key on purpose. One local transaction can then change all three. A trip ID contains its market, so a lookup by ID goes to one shard.

Three unique indexes act as a second guard. The first allows a single active trip per `driver_id`, and the second allows a single active trip per `rider_id`. The third covers `rider_id` and `idempotency_key`, so a repeated request returns the first trip. Each index works inside one market shard. That is enough for drivers, because a driver belongs to one market at a time. A rider could still open trips in two markets, so a separate check by `rider_id` is needed if the product forbids that.

**Trip states:**

```text
REQUESTED --> MATCHED --> ARRIVED --> IN_PROGRESS --> COMPLETED
    |            |           |
    |            +-----------+--> CANCELED (rider or driver)
    +--> CANCELED (rider)
    +--> NO_DRIVER (search time ended)

MATCHED --> REQUESTED   when the driver cancels before pickup and we search again
```

Every change checks the current state and version. Payment has its own states, so a card failure never blocks the end of a trip.

**Architecture:**

```text
 Driver phone                                     Rider phone
     | socket                                         | HTTPS + socket
     v                                                v
+-----------------------------------------------------------+
|        Gateways (login, limits, connection registry)      |
+-----------------------------------------------------------+
     | positions                 | quotes, trips       ^
     v                           v                     | push
+----------------+      +----------------+      +--------------+
| Location       |      | Trip service   |      | Push service |
| service        |      | Quote service  |      +--------------+
| (memory index  |      +----------------+             ^
|  by market)    |         |           |               |
+----------------+         v           v               |
   |        ^         +---------+  +---------------------------+
   |        |         | Pricing |  | Trip database, by market  |
   |        |nearby   +---------+  | trips, offers, sessions,  |
   |        |              ^       | outbox                    |
   |   +------------+      |       +---------------------------+
   |   | Matcher,   |      |            ^            |
   |   | per market |------|------------+            | outbox
   |   +------------+      |    reserve driver       v
   |        |              |                  +-------------+
   |        v              |                  | Event log   |--> payments
   |   +-------------+     |                  +-------------+--> analytics
   |   | ETA service |     |                         ^
   |   +-------------+     +---- supply, demand -----|
   +------------- sampled positions, trip paths -----+
```

**Path of a request:**

1. The rider asks for a quote. The quote service gets a route, a travel time and the current surge, and it stores the price.
2. The rider confirms. The trip service checks the quote and writes one `REQUESTED` trip and its outbox event under the idempotency key. The payment service places the card hold in parallel, because a card processor can take longer than the 150 ms budget. A declined hold cancels the trip.
3. The matcher for that market picks up the trip. It asks the location service for nearby drivers and the ETA service for road travel times.
4. The matcher reserves the chosen driver in the database, and the push service sends the offer.
5. The driver accepts. One transaction marks the offer accepted, assigns the driver and moves the trip to `MATCHED`.
6. Trip events move the state forward. The rider sees the car through position pushes.
7. `COMPLETED` writes an outbox event, and the payment service captures the charge.

**Latency from request to first offer:**

| Step | Budget |
|---|---|
| Accept and store the request | 150 ms |
| Wait for the matching batch | up to 2,000 ms |
| Find nearby drivers | 50 ms |
| Get travel times | 200 ms |
| Solve and reserve | 150 ms |
| Push the offer | 300 ms |
| **Total** | **about 2.9 s, against a target of 5 s** |

**Deep dives:**

**1. Geographic index:**

I would use a grid of fixed hexagonal cells, such as H3 at resolution 8. One cell covers about 0.74 square km on average. Each shard keeps two maps in memory:

```text
cell_id   -> set of driver_id
driver_id -> {cell_id, lat, lng, seq, server_time, product}
```

An update replaces the driver's position. The driver moves between cell sets only when the cell changes, so most updates touch one record.

A search starts with the pickup cell and its 6 neighbors. That is 7 cells, or about 5 square km. If it finds too few drivers, it adds the next ring, which gives 19 cells and about 14 square km. In a city with 25 free drivers per square km, the first search already returns about 130 drivers. The matcher keeps the 20 closest and sends only those to the ETA service.

The code drops an update whose `seq` is lower than the stored one, because messages can arrive out of order. The search also checks `server_time`, so a phone that went silent disappears after 15 seconds without a cleanup job.

| Option | Strength | Weakness here |
|---|---|---|
| Hexagonal grid | Neighbors are at similar distances, and updates are cheap. | Busy and quiet areas need different search sizes. |
| Geohash | It is simple, and many stores support its prefixes. | Nearby points can fall across a cell edge, so a search must read 9 cells. |
| Quadtree | Cell size adapts to density. | Splits and merges are harder under 500,000 updates per second. |
| R-tree | It works well for shapes and mostly fixed data. | Constant movement causes costly tree updates. |
| Spatial database index | It is durable and rich in queries. | We would pay for durable writes of data that expires in seconds. |

**2. One driver, one trip:**

The index can be a few seconds old, and two matchers can run during a failover. The database therefore makes the decision with a conditional update:

```sql
-- Reserve the driver, in one transaction with the offer insert.
UPDATE driver_sessions
   SET state = 'OFFERED', current_offer_id = :offer,
       offer_expires_at = now() + interval '12 seconds', version = version + 1
 WHERE market_id = :m AND driver_id = :d
   AND (state = 'AVAILABLE'
        OR (state = 'OFFERED' AND offer_expires_at < now()));
-- Zero rows changed means that another match won. Try the next driver.
```

The same transaction first locks the trip row and closes any expired offer for that trip. It then checks that the trip is still `REQUESTED` and has no other open offer. A partial unique index on `offers(trip_id)` for open offers enforces that rule.

An accept runs a second transaction. It locks the trip row first and the driver row second. It checks that the trip is still `REQUESTED`, that `current_offer_id` matches and that the offer has not expired. Every transaction that touches both rows uses this same lock order, which prevents deadlocks.

The offer ID stops a late accept from an older offer. A repeated accept of the winning offer returns the same trip, so a retry is safe. An expired offer needs no timer for safety, because the next reservation can take over the driver. A sweeper still closes expired offers quickly, so the trip can move to the next driver.

If a rider cancels while a driver accepts, both transactions need the trip row. One commits first. If the cancel wins, the driver sees that the offer is gone. If the accept wins, the cancel then applies to a matched trip, and the cancellation fee rules decide the cost.

**3. Matching:**

The baseline takes each request in order and offers it to the driver with the lowest travel time. It is fast and easy to explain, but it can be poor when requests compete. In the bank's example, greedy matching costs 12 minutes in total and joint matching costs 6.

I would collect requests in each market for up to 2 seconds and solve them together:

- Each request has edges to at most 20 drivers.
- The edge cost is pickup travel time, plus a penalty for a likely decline, minus a bonus that grows with the rider's waiting time.
- Each request gets at most one driver, and each driver gets at most one request. The solver first matches as many requests as it can, and then it picks the lowest total cost. Minimizing cost alone would favor leaving riders unmatched.

Size is not a problem. If one metro area has 10 percent of peak demand, it gets 87 requests per second. A 2-second batch then has about 174 requests and 3,480 edges.

In a quiet area there is nothing to combine, so the matcher sends the offer at once. The waiting bonus protects riders at the edge of town, who could otherwise lose every round.

Road travel time matters more than straight-line distance. A driver across a river may be 500 meters away and 15 minutes from the pickup. For this reason, distance only selects the shortlist, and the ETA service ranks it.

One matcher leads each market through a lease. The lease reduces wasted work. Safety comes from the database checks, so two leaders during a failover cause retries and never a double assignment.

**4. Hot areas:**

A stadium can put thousands of requests into one cell. I would take four steps:

1. Split a large market into zones of coarser cells, so several index shards share its updates. A search near a border asks both shards and removes duplicates by `driver_id`, and it keeps the highest `seq`.
2. Cap the shortlist at 20 drivers, so dense cells do not raise the ETA load.
3. Limit how often one rider can refresh a quote, and cache route times between cells for a short time.
4. For airports, use a first-in, first-out driver queue inside a geofence. Distance has little meaning when all drivers wait in one lot.

**5. Price:**

The price is `surge x (base + per_km x distance + per_min x time)`. I store integer cents to avoid rounding errors. For example, a base of $2.50, 10 km at $1.00 and 20 minutes at $0.25 give $17.50. With a surge of 1.2, the quote is $21.00.

Surge comes from open requests and free drivers in a larger cell over the last few minutes. I smooth it over time and across neighbors, so the price does not jump at a cell edge. It has a cap, and an operator can turn it off during an emergency.

The quote stores its surge value. A later change in surge affects new quotes only, so the rider pays the price that was shown.

**6. Payment:**

The trip update and its outbox event commit together. The payment worker may read the event twice, so it sends the card processor a fixed key such as `trip_id:capture`. A failed capture is retried and then becomes a debt on the rider's account. The driver's earnings are recorded in a ledger with balanced entries. A daily job compares the ledger with the processor's records.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Positions in memory | Updates are cheap and fast. | A crash loses the current index. | I would add durability only if a feature needed exact live positions after a crash. |
| Batching up to 2 seconds | Total pickup time is lower in busy areas. | Each rider waits a little longer. | I would shrink the window where few requests overlap. |
| One offer at a time | Drivers rarely lose a trip after accepting. | A slow driver delays the rider. | I would offer to several drivers when acceptance is low. |
| Sharding by market | Matching and assignment stay local. | Markets have uneven sizes. | I would split the largest markets into zones or give them their own database shard. |
| Sockets for both phones | Offers and positions arrive quickly. | Gateways hold state and must handle reconnects. | I would use push messages and polling where sockets fail. |
| Refuse to assign during a database outage | No driver gets two riders. | New matches stop in that market. | I would keep this choice, because wrong assignments are worse. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Index node dies | Nearby drivers vanish from the search. | A warm copy receives the same updates and takes over. An empty node refills within about 4 seconds, because every driver reports again. |
| Matcher dies | Requests wait. | The lease expires, and another worker reads `REQUESTED` trips from the database. |
| Trip database primary dies | Matches and trip changes stop in one market. | A synchronous copy in another zone takes over. Phones keep trip events and send them again. |
| ETA service is slow | Matching misses its budget. | Use distance times a local speed estimate, and mark the match as degraded. |
| Gateway dies | About 100,000 phones reconnect together. | Clients wait a random time before they retry, and gateways limit new connections. |
| Offer push is lost | The driver never sees the offer. | Send it by a second push channel. The offer expires after 12 seconds in any case. |
| Card processor is down | Charges cannot complete. | End the trip normally, and keep capture requests in the queue. |
| Driver loses signal on a trip | The rider sees an old position. | Show the time of the last position. The phone stores points and uploads them later. |

**Health metrics:**

- **Rider outcome:** I would track the share of requests that become trips, the time to match, the pickup time error and cancellations.
- **Driver outcome:** I would track the acceptance rate, idle time and how evenly offers are spread.
- **System:** I would track location age at p99, index searches with no result, reservation conflicts, outbox delay and reconnect rate.
- **Correctness:** A regular check looks for drivers with two active trips, completed trips without a payment record and trips that stay in one state too long. Any double assignment pages the on-call engineer.

I would show each metric by market, because a global average can hide one broken city. A new matching rule should be tested by switching a whole market between versions over time. A test split by rider is biased, because both groups compete for the same drivers.

**Privacy and safety:** Precise location is sensitive. Riders see a driver's position only during their own trip, and exact paths have a short retention period. Staff access is logged.

**Follow-ups:**

1. **Which index?** I choose a hexagonal grid in memory, because positions change constantly and expire in seconds. Geohash is a fair answer too, if the search also reads the neighboring cells.
2. **How do you avoid two riders for one driver?** A conditional update reserves the driver, and a unique index backs it up. The geographic index never decides.
3. **What if accept and cancel happen together?** Both need the same trip row. The first commit wins, and the other caller sees the new state.
4. **What about a stadium?** I split the market into zones, cap the shortlist, limit quote refreshes and use a queue at fixed pickup areas.
5. **What if surge changes after the quote?** The stored quote wins until it expires after 5 minutes.
6. **What if an index node is lost?** The warm copy takes over. Trips are safe, because the database holds them.
7. **How do you add pooled rides?** A car then holds an ordered list of stops and a count of free seats. The matcher tests where a new pickup and dropoff fit in that list, and it rejects any plan that delays a current rider beyond a limit. The rule of one active trip per driver becomes a seat check on a route plan, under the same version check.
8. **How do you detect false GPS?** I check whether the speed and turns are physically possible, and I compare the path with the road network and the phone's motion sensors. A suspicious driver goes to review and may stop receiving offers. A weak signal between tall buildings can look similar, so one bad point should not block anyone.
9. **How do you run in several regions?** Each market has one home region that accepts its writes. A second region receives a delayed copy. During a regional failure, an operator or a guarded rule moves the market. The last few seconds of writes may be missing, so phones send their recent trip events again and a repair job compares both sides. The old region must be blocked from writing before the new one starts.
10. **How does the m095 version change this?** Many offers can be open for one trip, and an accept becomes a bid. The rider's choice reserves the driver for a short time, and the driver's confirmation completes the match. The driver row still needs the same conditional update, because one driver may bid on several trips.

**What a strong answer shows at each level:**

The source does not state a level. This table is the bank's own judgment.

| Level | What the answer shows |
|---|---|
| E4 | The candidate gives a working request path, a sensible index and a clear trip state machine. Some help is needed on races. |
| E5 | The candidate separates positions from trip state without help and supports it with arithmetic. The answer handles late accepts, cancels, retries and hot areas. |
| E6 | The candidate leads the discussion toward matching quality and assignment safety. The answer covers batching, failover with two matchers, fair experiments and degraded modes. |
| E7 | The answer also covers regional ownership, cost, market rules, how other products reuse dispatch, and a staged rollout with exit tests. |

A common weak answer draws a geohash box and never explains how the assignment stays unique. Another weak answer puts every GPS update into the trip database.
