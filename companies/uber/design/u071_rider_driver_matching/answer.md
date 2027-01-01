# u071 answer: Rider to driver matching and the core ride system

**Short version:** Split the system by how wrong the data is allowed to be. Driver positions arrive 2 million times per second and may be a few seconds old, so they go through a log into an in-memory index. Assignments arrive about 3,200 times per second and must never be wrong, so they live in a transactional database. The index only suggests drivers, and the database decides.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 7 on the API and data, 10 on the diagram, 25 on the index, assignment and partitions, and 8 on failures and questions. Lead the discussion, because waiting for prompts looks passive.

The reports give only the update rate as a rough number. Every other number here is an assumption or is computed from one.

**Clarify:**

| Question | Default if the interviewer leaves it open |
|---|---|
| How many drivers are online at peak, and how often do they report? | 8 million drivers report every 4 seconds. |
| How many cities do we serve, and may a city have one home region? | We serve hundreds of metro markets, and each has one home region. |
| What is the target for the first offer? | It is under 5 seconds at p95. |
| Does the system choose the driver, or does the driver choose the trip? | The system offers the trip to one driver at a time. |
| How old may a position be? | It reaches the index within 2 seconds, and we ignore it after 15 seconds. |
| During a partition, do we prefer a refused ride or a possible double booking? | We prefer to refuse new matches in the affected market. |
| Are price and payment in scope? | They are external services. |

I would write two rules on the board and return to them often:

- A driver has at most one open reservation or active trip.
- A trip has at most one assigned driver.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Location updates, peak | 8M / 4 s | 2M per second |
| Location traffic, peak | 2M x 100 bytes | 200 MB per second |
| Log write traffic with 3 copies | 200 MB x 3 | 600 MB per second |
| Live index memory | 8M x 200 bytes | 1.6 GB per copy |
| Ride requests, average | 60M / 86,400 s | about 700 per second |
| Ride requests, peak | 700 x 3 | about 2,100 per second |
| Driver offers, peak | 2,100 x 1.5 offers per request | about 3,200 per second |
| Travel time pairs, peak | 3,200 x 20 drivers | about 64,000 per second |
| Trip events, peak | 50M / 86,400 x 3 (peak) x 3 events | about 5,200 per second |
| Database transactions, peak | 3,200 reserves + 2,100 accepts + 5,200 events | about 10,500 per second |
| Drivers in pickup or on a trip, peak | 50M x 20 min / 1,440 min x 3 | about 2.1M |
| Positions pushed to riders, peak | 2.1M / 4 s | about 520,000 per second |
| Open connections, peak | 8M drivers + about 4M riders | about 12M |

**Sanity check:** About 2.1 million of 8 million online drivers are busy at peak, which is 26 percent. Supply therefore covers the assumed demand.

**What the numbers say:**

- **Index:** The update rate sets its size. Its memory fits on one machine. At a planned 50,000 updates per second per shard, we need 40 primary shards. I would run 80 to leave room for uneven load.
- **Assignments:** This traffic is small. About 10,500 transactions per second fit a sharded relational database, so I do not need to weaken consistency to reach this scale.
- **Separation:** Position updates outnumber transactions by about 190 to 1. They must never share a database.
- **Gateways:** Connections set their number. At 100,000 connections each, 12 million need 120 gateways. I would run about 180, so a lost zone does not overload the rest.

**Long-term storage:**

- Trip rows and events take about 2 KB, so 50M trips add 100 GB per day, or about 36.5 TB per year before copies.
- A 15-minute trip has 225 positions. At 32 bytes each, trip paths add 50M x 225 x 32 bytes = 360 GB per day, or about 131 TB per year. They go to object storage and expire after a set period.

**API:**

```text
POST /v1/trips                       {pickup, dropoff, product, quote_id}
     header: Idempotency-Key         -> {trip_id, state: "REQUESTED"}
GET  /v1/trips/{trip_id}             -> {state, version, driver, vehicle, eta_s}
POST /v1/trips/{trip_id}/cancel      {reason}
POST /v1/offers/{reservation_id}/accept    -> 200 {trip} or 409 OFFER_EXPIRED
POST /v1/offers/{reservation_id}/decline
POST /v1/trips/{trip_id}/events      {type: ARRIVED | STARTED | COMPLETED, event_id, expected_version}
PUT  /v1/drivers/me/status           {online: true | false}

Driver socket, up:    {session, seq, lat, lng, heading, speed, accuracy_m, device_time}
Driver socket, down:  offer, offer_canceled, trip_update
Rider socket, down:   trip_update, driver_position

Internal:
  nearby(lat, lng, product, limit)   -> [{driver_id, lat, lng, age_s}]
  reserve(driver_id, trip_id, reservation_id, ttl) -> OK or CONFLICT
```

- The server reads the user from the login token and never from the request body.
- The socket is fast but can lose messages. After a reconnect, the phone calls `GET` for the trip and trusts that answer.

**Data model:**

| Data | Partition key | Main fields | Store | Consistency |
|---|---|---|---|---|
| trips (active) | market_id | trip_id, rider_id, driver_id, idempotency_key, state, version, pickup, dropoff | sharded relational database | strong |
| driver_state | market_id | driver_id, state, reservation_id, reserved_until, trip_id, version | same shard as trips | strong |
| reservations | market_id | reservation_id, trip_id, driver_id, state, expires_at | same shard as trips | strong |
| outbox | market_id | event_id, trip_id, type, payload | same shard as trips | strong |
| live positions | market_id and zone | driver_id, cell, lat, lng, session, seq, server_time, product | memory, 15 seconds | eventual |
| trip history | rider_id or driver_id, then time | final trip record | wide-column store | eventual |
| trip paths | trip_id | compressed positions | object storage | eventual |

- **Active trips and driver state** need a transaction over two or three rows, unique indexes and conditional updates. A relational database gives all three.
- **Trip history** is large, rarely changes and is read by one key. A wide-column store fits it, and the outbox feeds it.
- **Live positions** expire in seconds, so a durable write would waste money.

Trips, reservations and driver state share a partition key, so one local transaction can change all of them. A trip ID contains its market, so a lookup by ID goes to one shard. Partial unique indexes act as a second guard. They allow one open trip per `driver_id` and one open reservation per `trip_id`. A normal unique index on `(rider_id, idempotency_key)` makes a repeated request return the first trip.

**State changes:**

```text
Trip:    REQUESTED --> MATCHED --> ARRIVED --> IN_PROGRESS --> COMPLETED
             |            |           |
             |            +-----------+--> CANCELED
             +--> CANCELED (rider) or NO_DRIVER (search time ended)
         MATCHED --> REQUESTED   when the driver cancels and we search again

Driver:  AVAILABLE --> RESERVED --> ON_TRIP --> AVAILABLE
                          |
                          +--> AVAILABLE   on decline, expiry or trip cancel
```

| Event | Trip | Driver |
|---|---|---|
| Rider sends the request | becomes `REQUESTED` | no change |
| Matcher reserves a driver | stays `REQUESTED` | `AVAILABLE` to `RESERVED` |
| Driver accepts | `REQUESTED` to `MATCHED` | `RESERVED` to `ON_TRIP` |
| Driver reaches the pickup | `MATCHED` to `ARRIVED` | stays `ON_TRIP` |
| Trip starts | `ARRIVED` to `IN_PROGRESS` | stays `ON_TRIP` |
| Trip ends | `IN_PROGRESS` to `COMPLETED` | `ON_TRIP` to `AVAILABLE` |

`ON_TRIP` begins at the accept, so a driver on the way to a pickup cannot be reserved again.

**Architecture:**

```text
 Driver phone                                        Rider phone
      | socket                                            | HTTPS + socket
      v                                                   v
+--------------------------------------------------------------------+
|      Regional gateways (login, limits, connection registry)        |
+--------------------------------------------------------------------+
      | positions                    | requests, accepts      ^ push
      v                              v                        |
+-------------+             +-------------------+     +--------------+
| Ingestion:  |             | Dispatch service  |     | Notification |
| check,      |             | trip state +      |     | service      |
| compress    |             | driver state      |     +--------------+
+-------------+             +-------------------+             ^
      |                        |          ^                   |
      v                        v          | reserve           |
+-------------+       +---------------+   |                   |
| Position log|       | Trip database |   |                   |
| by market   |       | by market,    |---|--- outbox ---> Event log
| and zone    |       | 3 zones       |   |                   |
+-------------+       +---------------+   |                   v
   |       |                              |             trip history,
   |       |                      +----------------+    payments,
   |       v                      | Matcher,       |    analytics
   |   +-----------+    nearby    | one leader per |
   |   | Location  |<-------------| market         |
   |   | index     |              +----------------+
   |   | (memory)  |                      |
   |   +-----------+                      v
   v                                 ETA service
 object storage
 (trip paths)
```

**Path of a location update:**

1. The phone sends a position every 4 seconds with a session and a sequence number.
2. Ingestion checks the login, the range of the values and the speed. It drops broken points and groups the rest into small compressed batches.
3. It writes the batch to the log, partitioned by market and zone.
4. The index shard for that zone reads the log and replaces the driver's entry in memory.
5. A separate reader keeps the positions of active trips and writes them to object storage.

**Path of a request:**

1. Dispatch writes one `REQUESTED` trip and one outbox event under the idempotency key.
2. The matcher for the market picks up the trip and asks the index for nearby drivers.
3. It filters by vehicle type and position age, and then asks the ETA service for road travel times.
4. It ranks the shortlist and calls `reserve` for the best driver.
5. The notification service sends the offer.
6. The driver accepts, and one transaction moves both the driver and the trip.

**Latency from request to first offer:**

| Step | Budget |
|---|---|
| Store the request | 100 ms |
| Wait for the matching batch | up to 2,000 ms |
| Find nearby drivers | 50 ms |
| Get travel times | 200 ms |
| Rank and reserve | 150 ms |
| Push the offer | 300 ms |
| **Total** | **about 2.8 s, against a target of 5 s** |

The batch wait dominates. It is a product choice, so I can shorten it at once if the interviewer wants a faster offer.

**Deep dives:**

**1. Ingestion at 2 million updates per second:**

The log sits between ingestion and the index for three reasons. It absorbs spikes, it lets a warm copy read the same updates, and it lets a new index node replay the last 15 seconds.

The partition key needs care. A key of `market_id` alone would send a whole large city to one partition. If the largest market has 5 percent of the drivers, it sends 100,000 updates per second, which is twice the planned limit of one shard. I therefore split each large market into zones, and one zone stays below about 25,000 updates per second. A small control service holds the map from zone to partition and splits a zone that grows too hot.

A driver who crosses a zone border moves to another partition, so the log no longer gives a total order for that driver. The index handles this in two ways:

- It rejects an update whose `(session, seq)` is lower than the stored one.
- The old shard may hold the driver for up to 15 seconds. A search that reads both shards merges results by `driver_id` and keeps the highest `(session, seq)`.

Under overload, only the newest position of a driver matters, so a slow reader may skip older ones. The server can also ask phones to report every 8 seconds, which halves the load to 1 million per second. One lost message would then leave a gap of 16 seconds, so I would raise the age limit to about 25 seconds at the same time.

**2. Geographic index:**

I would use fixed hexagonal cells, such as H3 at resolution 8. One cell covers about 0.74 square km on average. Each shard keeps two maps:

```text
cell_id   -> set of driver_id
driver_id -> {cell_id, lat, lng, session, seq, server_time, product}
```

The driver moves between cell sets only when the cell changes, so most updates touch one record.

A search starts with the pickup cell and its 6 neighbors, which is 7 cells or about 5 square km. If it finds too few drivers, it adds rings. Ring distance k covers 1 + 3k(k + 1) cells, so k = 2 gives 19 cells and about 14 square km. An exact distance check follows, because a group of cells is not a circle. The matcher keeps the 20 closest drivers and sends only those to the ETA service.

The search ignores positions older than 15 seconds, so a silent phone disappears from results without waiting for a cleanup job. The index also hides drivers who are reserved or on a trip, using events from the outbox. That filter is only a hint, because the event can arrive late.

| Option | Strength | Weakness here |
|---|---|---|
| Hexagonal grid | Any server can compute a cell, and neighbors are at similar distances. | Busy and quiet areas need different search sizes. |
| Geohash | It is simple, and many stores support its prefixes. | Nearby points can fall across a cell edge, so a search must also read the 8 neighbors. |
| Quadtree | Cell size adapts to density. | Splits and merges need coordination while drivers move constantly. |
| R-tree | It works well for shapes and mostly fixed data. | Constant movement causes costly tree updates. |

The reports tag this question with geohash, so I would say that geohash also works if the search reads the neighbors. A Redis-like store with a geographic command is a good first version, with one key per zone and vehicle type.

**3. Sparse areas:**

The fixed search size fails when few drivers are online. I would use these steps in order:

1. Widen by rings up to k = 5, which is 91 cells or about 67 square km.
2. Switch to coarse cells. At resolution 6, a cell covers about 36 square km, so 7 cells cover about 250 square km.
3. Stop widening when the expected pickup time passes a product limit, such as 20 minutes. A very far driver usually leads to a cancellation.
4. Consider drivers who will finish a trip nearby within a few minutes. This needs a separate `next_trip_id` field with its own conditional update, so the rule becomes one current trip and one queued trip. I would add it only if the interviewer agrees to change the rule.
5. Keep the request open, search again when a driver appears, and show the rider an honest wait.

There is also no reason to batch in a quiet area, so the matcher sends the offer at once.

**4. One driver, one trip:**

The index can be out of date, and two matchers can run during a failover. The database therefore makes the decision with a conditional update, which is a compare-and-swap:

```sql
-- One transaction. The trip row is already locked and is still REQUESTED.
UPDATE driver_state
   SET state = 'RESERVED', reservation_id = :r,
       reserved_until = now() + interval '12 seconds', version = version + 1
 WHERE market_id = :m AND driver_id = :d
   AND (state = 'AVAILABLE'
        OR (state = 'RESERVED' AND reserved_until < now()));
-- Zero rows changed means that another request won. Try the next driver.
INSERT INTO reservations (market_id, reservation_id, trip_id, driver_id, state, expires_at)
VALUES (:m, :r, :t, :d, 'OPEN', now() + interval '12 seconds');
```

Before the update, the transaction closes any expired reservation for that trip. Expiry uses the database clock, so a phone or a matcher with a wrong clock cannot extend an offer.

The accept is a second transaction. It locks the trip first and the driver second, which is the same order as above, so the two cannot deadlock. It checks that the trip is still `REQUESTED`, that `reservation_id` matches and that the time has not run out. Then it sets the driver to `ON_TRIP` and the trip to `MATCHED`.

Safety does not depend on a timer. The next reservation can take over an expired one, even if the sweeper is late or a matcher crashed. The sweeper only makes the next offer start sooner.

| Technique | What it does here | What it cannot do |
|---|---|---|
| Conditional update | It lets one of many concurrent requests win, without waiting. | The losers must choose another driver. |
| Row lock | It protects the short transaction that changes a trip and a driver together. | It must never stay open for the 12 seconds of an offer. |
| Lock service with a time limit | It keeps two matchers from doing the same work. | It cannot guarantee correctness, because a paused holder may act after the limit. |
| Idempotency key | It makes a repeated request, accept or event return the first result. | It does not order two different requests. |
| Retry | It hides a lost reply. | It is safe only with the idempotency key, and it needs a limit and a random delay. |

If `reserve` times out, the matcher does not know the result. It repeats the call with the same `reservation_id`. The code first looks for that reservation and returns the stored result if it exists.

**5. Service boundaries:**

| Service | Owns | Scales with |
|---|---|---|
| Ingestion | connections and validation | update rate |
| Location index | live positions | update rate |
| Matcher | no durable data | request rate |
| Dispatch | trips, driver state and reservations | request rate |
| Notification | delivery attempts | offers and trip events |
| History | finished trips and paths | stored volume |

The suggested designs often draw driver state and trip state as two services. I would keep them in one service and one database shard, because the main rule covers both. Two databases would turn each accept into a distributed transaction.

If the interviewer insists on two databases, I would order the steps so that a crash is safe:

1. Set the driver to `ON_TRIP` for this trip first, and check the reservation.
2. Set the trip to `MATCHED` second, and check that it is still `REQUESTED`.
3. If step 2 fails, release the driver.
4. A repair job finds drivers who are `ON_TRIP` for a trip that never became `MATCHED`, and it completes or releases them.

A crash between the steps leaves a driver idle for a short time. It never creates two trips for one driver.

**6. Matching quality:**

The baseline serves requests in order and takes the driver with the lowest travel time. It is easy to explain, but it can be poor when requests compete. In Case 2, greedy matching takes 12 minutes in total, and joint matching takes 6.

I would collect the requests of a market for up to 2 seconds and solve them together. Each request has edges to at most 20 drivers. The cost is pickup time, plus a penalty for a likely decline or cancellation, minus a bonus that grows with waiting time. The solver first matches as many requests as it can, and then it lowers the total cost.

The size is small. A market with 5 percent of peak demand gets 105 requests per second, so a 2-second batch has 210 requests and at most 4,200 edges.

One matcher leads each market through a lease. The lease saves work, and the conditional update keeps the result correct.

**7. Network partitions and region loss:**

I choose consistency or availability for each kind of data:

| Data | During a partition | Reason |
|---|---|---|
| Positions | stay available | An old position costs only a poor suggestion. |
| New assignments | stay consistent | Two riders for one driver is worse than a short wait. |
| A trip that has started | stays available on the phone | The driver can finish offline, and the phone sends its events later. |

*Inside a region:* The trip database keeps synchronous copies in three zones and commits on a majority. Losing one zone loses no committed trip. A primary that is cut off from the majority cannot commit, so it cannot assign drivers.

*Between regions:* Each market has one home region, and no single match needs a call to another region. The write lease in step 1 below comes from a small consensus store that spans three regions. A region that can still reach a majority of that store keeps matching. A region that is cut off from that majority stops new assignments when its lease ends, and trips that have started continue on the phones. If one region fails, only its markets are affected.

*Moving a market:* The second region receives an asynchronous copy, so a sudden loss may drop the last few seconds of commits. The move follows these steps:

1. Block the old region from writing. A market record in a small consensus store holds an epoch number, and the old primary must renew a lease against it to accept writes.
2. Wait until the old lease must have ended, and then raise the epoch and promote the copy.
3. Mark every driver in the market as unconfirmed. A driver becomes available only after the phone reconnects and reports its current trip or reports none.
4. Replay the recent trip events that phones have stored, and compare both sides.

Step 3 matters most. The new region may have lost the record of a trip that a driver accepted a few seconds before the failure. The phone knows about that trip, so asking it first prevents a second assignment. A synchronous copy in another region would remove the gap, but each commit would then pay for a round trip between regions.

*Order of degradation:* I lower quality before I refuse rides.

1. Use distance and a local speed estimate in place of the ETA service.
2. Shorten the shortlist, and stop batching.
3. Increase the position interval to 8 seconds, and raise the position age limit to about 25 seconds.
4. Queue new requests for a short time, and show a longer wait.
5. Refuse new requests in the affected market only.

**8. Hot areas:**

A stadium can put thousands of requests into one cell. Zones let several shards share a busy city, and the shortlist cap of 20 keeps the ETA load flat. If the hot cell itself is too busy, I split its drivers over two shards by a hash of `driver_id`, and the search asks both. An airport uses a first-in, first-out queue inside a geofence, because distance has little meaning when all drivers wait in one lot.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Log before the index | It absorbs spikes and supports replay. | It adds some delay and a system to run. | I would write directly to the index at a much smaller scale. |
| Positions in memory only | Updates are cheap and fast. | A crash loses the current index. | I would change it only if exact live positions had to survive a crash. |
| Relational database for assignments | Transactions protect both rules. | It needs sharding by market. | I would use distributed SQL if markets had to split across shards often. |
| Trip and driver state together | The accept is one local transaction. | One service has a larger scope. | I would split them if separate teams needed separate releases. |
| One offer at a time | A driver rarely loses a trip after accepting. | A slow driver delays the rider. | I would offer to several drivers where acceptance is low. |
| Batch of up to 2 seconds | Total pickup time is lower in busy areas. | Each rider waits longer. | I would remove it where few requests overlap. |
| Refuse to assign without a majority | No driver gets two riders. | New matches stop in that market. | I would keep it. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Index node dies | Drivers in its zones vanish from the search. | A warm copy that reads the same log takes over. An empty node replays 15 seconds of the log. |
| Position log is down | Positions stop reaching the index. | Ingestion sends positions directly to the index shards. Trip paths wait on the phones. |
| Log reader falls behind | Search uses old positions. | The reader skips to the newest messages, because old positions have no value for matching. |
| Matcher dies | Requests wait. | The lease ends, and another worker reads `REQUESTED` trips from the database. |
| Trip database primary dies | Assignments stop in one group of markets. | A synchronous copy in another zone takes over. Phones keep trip events and send them again. |
| ETA service is slow | Matching misses its budget. | After 200 ms, use distance and a speed estimate, and record the match as degraded. |
| Gateway dies | About 100,000 phones reconnect. | Phones wait a random time, and gateways limit new connections. |
| Offer push is lost | The driver never sees the offer. | Send it by a second channel. The reservation ends after 12 seconds in any case. |
| A region is lost | Its markets stop matching. | Follow the four steps in deep dive 7. |

**What I would watch, split by market:**

- **Rider and driver outcome:** the match success rate, time to first offer, pickup time error, cancellations, acceptance rate and driver idle time
- **Position health:** the p99 age of positions in search results, log delay and the share of rejected updates
- **Assignment health:** matching latency, the reservation conflict rate, the expiry rate and outbox delay
- **Regional health:** the error rate and the replication delay for each region
- **Safety check:** drivers with two active trips, trips and drivers whose states disagree, and trips that stay too long in one state

Any double assignment pages the on-call engineer. A rising conflict rate is an early sign that the index is out of date or that two matchers are active. I would show each metric by market, because a global average can hide one broken city.

A new matching rule should be tested by switching a whole market between versions over time. A test split by rider is biased, because both groups compete for the same drivers.

**Follow-ups:**

1. **How does the search stay efficient?** It reads 7 small cells from memory on one or two shards, and it caps the shortlist at 20 drivers. Movement inside a cell changes one record.
2. **Where does the latency go?** The batch wait takes up to 2 seconds of about 2.8. After that, the push and the travel times are the largest parts.
3. **What breaks first at ten times the load?** Ingestion would reach 20 million updates per second and need about 400 busy index shards. I would first let parked cars report every 12 seconds, and allow those cars a longer age limit so that one lost message does not hide them. The database would reach about 105,000 transactions per second, which more market shards can absorb.
4. **Why these boundaries?** Services split where the load or the consistency need differs. Trip and driver state stay together, because one rule covers both.
5. **Which database for each kind of data?** Assignments use a sharded relational database, positions use memory, history uses a wide-column store, and paths use object storage.
6. **What consistency does each need?** Reservations and trips are strong. Positions, history and the availability hint in the index are eventual.
7. **What about sparse areas?** Widen by rings, then use coarse cells, stop at a pickup time limit, and keep the request open.
8. **What are the exact state changes?** The table under "State changes" lists them. The accept and the completion each change the trip and the driver in one transaction, so the two records never disagree.
9. **Locks or compare-and-swap?** The conditional update decides the winner. A short row lock protects each transaction, the idempotency key makes retries safe, and a lease only avoids repeated work.
10. **What if a region is cut off?** If its database majority is healthy and it can still renew its write lease, it keeps matching its own markets. If it cannot renew the lease, it stops new assignments when the lease ends. If the region is lost, we block it, promote the copy, and confirm each driver with the phone before we assign again.
11. **What if accept and cancel happen together?** Both transactions need the trip row, so one commits first. If the cancel wins, the same transaction closes the open reservation and sets that driver back to `AVAILABLE`. The driver then sees that the offer is gone. If the accept wins, the cancel applies to a matched trip and releases the driver.
12. **What about a stadium or an airport?** Split hot zones, cap the shortlist and use a queue at fixed pickup areas.
13. **What about a driver near a market border?** I draw borders through quiet areas. An available driver moves to the new market through an explicit handoff. The old market marks the driver as moved, and only then can the new market add the driver. A crash in between leaves the driver offline until a retry, and never active in both.

**What a strong answer shows at each level:**

One report is for a Senior role, and the other has no level. This table is the bank's own judgment.

| Level | What the answer shows |
|---|---|
| SDE II (L4) | The candidate gives a working request path, a sensible index that reads neighbor cells, and a clear trip state machine. Some help is needed on races. |
| Senior (L5) | The candidate separates positions from assignments without help and supports it with arithmetic. The answer covers the conditional update, late accepts, retries, hot partitions, sparse areas and the loss of a zone. |
| Staff (L6) | The candidate explains which data stays available in a partition and why. The answer covers fencing and driver confirmation in a regional move, the order of degradation, matching quality, fair experiments and team ownership. |

A common weak answer draws a geohash box and never explains how the assignment stays unique. Another weak answer uses a lock with a time limit as the only guard. A third puts every position into the trip database.
