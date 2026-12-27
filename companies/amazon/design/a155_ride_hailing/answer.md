# a155 answer: Ride-hailing service like Uber

**The idea in three sentences:** Live positions are soft data, so they live in Redis and most repeated GPS writes are dropped before they get there. Trips and driver claims are hard data, so they live in a durable database and change only through conditional writes. The search in Redis suggests drivers, and the database decides who gets the trip.

**Plan for the round:** Expect 30 to 35 minutes after the behavioral part. Spend 4 minutes on scope, 3 on arithmetic, 4 on the API and data, 6 on the diagram and at least 13 on deep dives. The report names GPS writes, the spatial index and Redis GEO, so reach those three by the halfway point.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Which flows are in scope? | Quote, request, match, live tracking and trip completion are in scope. |
| How many drivers are online, and how often do they send GPS? | One million drivers at peak each send every 4 seconds. |
| How old may a position be? | A position reaches search within 2 seconds at p99. |
| Is a ride offered to one driver or to many? | It goes to one driver at a time, for 15 seconds. |
| Does nearest mean distance or travel time? | Distance finds the candidates, and travel time ranks them. |
| What must never happen? | A driver must never hold two trips. |
| Do we keep every GPS point? | We keep the points of a trip and discard the idle ones. |

**Scale:**

All inputs are assumptions from `question.md`.

*Trips*

- The average is 10 million / 86,400 = about 116 requests per second. I plan for a peak of 400.
- Busy drivers at peak are 400 per second x 1,200 seconds = 480,000. That leaves 520,000 of the 1 million drivers available, so the assumptions fit together.
- Trip records take 10 million x 2 KB = 20 GB per day.

*GPS messages*

A simple client sends 1,000,000 / 4 = 250,000 messages per second. An adaptive client sends less:

| Driver state | Drivers | Interval | Messages per second | Goes to the search index? |
|---|---|---|---|---|
| Busy | 480,000 | 4 s | 120,000 | No, only to the rider and the trip history |
| Available and moving | 208,000 | 4 s | 52,000 | Yes |
| Available and parked | 312,000 | 15 s | 20,800 | Only the last-seen time changes |
| Total | 1,000,000 | | 192,800 | 72,800 touch the index |

Index updates fall from 250,000 to 72,800 per second, which is a cut of about 71%. Most of that cut comes from keeping busy drivers out of the search index.

*Redis*

- A moving driver needs 3 commands and a parked driver needs 2. The load is 52,000 x 3 + 20,800 x 2 = 197,600 commands per second.
- I plan for 50,000 commands per second on each primary, and I would confirm that with a load test. The minimum is 4 primaries, so I run 8 to keep each one near half load.
- Without the filters, 250,000 x 3 = 750,000 commands per second would need 15 primaries at full load.
- Memory is small. At 500 bytes per driver, 520,000 drivers take about 260 MB. The write rate sets the cluster size.

*History and connections*

- Each trip stores 1,200 / 4 = 300 points. The total is 3 billion points per day, or 150 GB at 50 bytes each before compression.
- At 50,000 open connections per host, 1 million drivers and about 680,000 riders need 34 gateway hosts plus spares. The rider count is 480,000 waiting or riding plus 200,000 with the map open.

**API:**

| Call | Purpose | Notes |
|---|---|---|
| `POST /quotes` | Returns a price and a pickup estimate | The quote has an ID and expires after 5 minutes. |
| `POST /rides` | Requests a ride from a quote | It needs an `Idempotency-Key`, so a retry returns the same ride. |
| `GET /rides/{id}` | Returns the current state | The app calls it after a reconnect. |
| `POST /rides/{id}/cancel` | Cancels a ride | It is valid only in some states. |
| `POST /offers/{id}/accept` or `/decline` | Records the driver's answer | An expired offer returns 409. |
| `POST /rides/{id}/events` | Records arrived, started or completed | Only the assigned driver may call it. |
| `PUT /drivers/me/status` | Goes online or offline | It returns a session number that grows with each login. |

Positions use a WebSocket, because a new HTTPS request every 4 seconds wastes battery and headers. One message looks like this:

```json
{"session": 12, "seq": 43, "captured_at": 1767000000123,
 "lat": 44.9752, "lng": -93.2277, "speed_mps": 9.8, "accuracy_m": 6}
```

The driver ID comes from the authenticated connection, so a client cannot write another driver's position. The same socket carries offers to drivers and car positions to riders. A push notification backs up an offer when the socket is down.

**Data model:**

Durable data is in DynamoDB. PostgreSQL split by city also works, because the design needs only conditional updates and a small transaction.

| Table | Key | Main fields |
|---|---|---|
| `rides` | `ride_id` | rider, driver, state, version, pickup, dropoff, quote ID, timestamps |
| `driver_state` | `driver_id` | state, session, current offer, offer expiry, current ride, vehicle type |
| `offers` | `ride_id`, `offer_id` | driver, sent time, result |
| `idempotency` | `rider_id`, `key` | request hash, ride ID, expiry |
| `outbox` | `event_id` | trip events that wait to be published |

The live data is in Redis:

| Redis key | Type | Content |
|---|---|---|
| `geo:{cell6}:type` | GEO, stored as a sorted set | Available drivers whose position is in that H3 resolution 6 cell |
| `seen:{cell6}:type` | Sorted set | Driver ID, scored by last-seen time |
| `drv:driver_id` | Hash with an expiry | Session, sequence, position, current cell, last-seen time |

The braces around `cell6` are a Redis hash tag. They keep both keys of a cell on the same shard, so one script can update them together.

A ride moves through `MATCHING`, `ASSIGNED`, `ARRIVED`, `IN_PROGRESS` and `COMPLETED`. It can also end as `CANCELED` or `NO_DRIVER`. Every change checks the current state and version.

**Architecture:**

```text
 Driver app                                        Rider app
     | WebSocket: GPS, offers                          | HTTPS, WebSocket
     v                                                 v
 +-------------------------------+           +--------------------+
 | Connection gateways           |<--push----| Ride API           |
 +-------------------------------+           +--------------------+
     | hash by driver_id    ^                          |
     v                      | car position             v
 +-------------------------------+           +--------------------+
 | Location workers              |           | Matching service   |---> Routing (ETA)
 | dedupe, throttle, route by    |           | search, rank,      |
 | driver state                  |           | claim, offer       |
 +-------------------------------+           +--------------------+
     | available     | busy                    | read       | conditional write
     v               v                         v            v
 +-----------+  +-----------+            (Redis GEO)  +----------------+
 | Redis GEO |  | Stream    |                          | DynamoDB       |
 | + seen    |  | (Kinesis) |                          | rides, drivers |
 +-----------+  +-----------+                          +----------------+
                     |                                      | outbox
                     v                                      v
                S3 trip history                   Payments, receipts, analytics
```

*Ride flow*

1. The Ride API checks the quote and writes the ride as `MATCHING`.
2. The matching service searches Redis for available drivers and asks the routing service for travel times.
3. It claims the best driver with a conditional write and sends the offer.
4. The driver accepts, and one transaction assigns the driver and the ride.
5. Location workers remove the driver from the search keys and now send that driver's positions to the rider and to the history stream.

A durable timer for each ride drives steps 2 to 4. If a matching host dies, another host picks up the ride from its stored state.

**Deep dives:**

*1. Removing duplicates and throttling GPS writes*

I filter at three points, because each point catches a different problem.

- **On the phone:** The app samples often but sends by rule. A moving driver sends every 4 seconds. A parked driver sends every 15 seconds. A state change is sent at once.
- **At the location worker:** The gateway routes each driver to one worker by a consistent hash of the driver ID. The worker keeps the last accepted message in memory and compares `(session, seq)`. An equal pair is a duplicate, and a smaller pair is late. Neither one changes the live position.
- **Before the index write:** If the driver is less than 30 m from the last indexed position, the worker updates only the last-seen time. Comparing with the last message would be a bug, because a car that creeps 10 m at a time would never move in the index. I assume a typical GPS error of about 10 m, so noise from a parked car causes almost no index writes.

The phone clock can be wrong, so I order messages by session and sequence. The server's receive time decides whether a driver is still online.

A late point is still useful for a busy driver's trip history. The worker sends it to the stream, and the history job sorts and deduplicates by `(ride_id, session, seq)`.

The last-seen refresh must survive the throttle. A design that drops every unchanged position would make a parked driver look offline.

Two workers may own one driver for a short time during a scale change. The write to `drv:driver_id` therefore uses a small script that rejects an older `(session, seq)`. The worker updates the GEO key only after that script succeeds. The two keys can be on different shards, so a wrong position may last until the next message, and that is acceptable for soft data.

Under overload, the server tells phones to use a longer interval. Workers also keep only the newest waiting message for each available driver, because an older position has no value for search.

*2. Quadtree, geohash or H3*

| Question | Quadtree | Geohash | H3 |
|---|---|---|---|
| How does it divide space? | Squares that split when they hold too many points | A fixed grid of rectangles | A fixed grid of hexagons, with 12 pentagons at each resolution |
| Does it adapt to density? | Yes, by design | No, so you choose a prefix length | No, so you choose a resolution |
| How do you find a cell? | Walk down a shared tree | Compute it from latitude and longitude | Compute it from latitude and longitude |
| What does a moving driver cost? | A delete and an insert, and sometimes a split or merge | A new cell ID only when a border is crossed | The same as geohash |
| How are neighbors? | They have different sizes | They share an edge or only a corner | All six share an edge and are at nearly equal distance |
| Where does it fit best? | Places that rarely move, such as restaurants | Prefix scans in an ordinary index | Moving objects, sharding and area statistics |

I choose H3. Any server can compute a cell ID with no shared tree, so there is nothing to lock or rebalance while drivers move. The equal neighbors also suit widening searches and surge areas.

A Quadtree is better when density varies a lot and the points are nearly static. It can work for drivers in the memory of one process, and a rebuild every few seconds is simple. It then needs its own sharding and recovery plan, which Redis already gives me.

I use two resolutions:

- **Resolution 6** has an average area of about 36 square km. It sets the Redis key and the shard.
- **Resolution 8** has an average area of about 0.74 square km. It groups demand, supply and cached map tiles.

H3 has two traps. A child hexagon is not fully inside its parent, so parent cells are only approximate when I roll up counts. A cell is also not a circle, so I always apply an exact distance filter at the end.

*3. Using Redis GEO*

Redis GEO stores each point in a sorted set and uses a 52-bit interleaved geohash as the score. `GEOADD` moves a driver, and `GEOSEARCH` returns members in a radius sorted by distance.

It has three limits that shape the design:

1. **Sharding:** One key lives on one shard. A single worldwide key cannot scale out. I use one key per resolution 6 cell and vehicle type.
2. **Expiry:** Members have no expiry of their own. The `seen` set holds the last-seen time. Search ignores anyone older than 30 seconds, and a sweeper removes them.
3. **Filtering:** The key knows only position. Vehicle type is in the key, and driver state is checked at claim time.

A search has these steps:

1. List every resolution 6 cell that touches the search circle. A random 2 km circle touches about 2.6 cells on average, and a border case can touch more.
2. Send `GEOSEARCH ... ASC COUNT 50` to those cells in parallel and merge the results by driver ID.
3. Drop drivers who have not been seen for 30 seconds.
4. Keep the closest 20 and ask the routing service for travel times. A river can make the closest driver a poor choice.
5. Claim the best one. If too few drivers remain, widen the circle.

At 400 requests per second and about 2 searches each, this is near 400 x 2 x 2.6 = 2,080 `GEOSEARCH` calls per second. The write load is far larger than this.

A driver who crosses a cell border is added to the new key before the old entry is removed. A search may see the driver twice for a moment, and the merge removes the copy. The hash holds the current cell, so the sweeper can also delete a leftover entry.

The small cars on the home screen are a separate read. With 200,000 open maps and a 5 second refresh, they add 40,000 reads per second. I serve them from a result cached for 3 seconds per resolution 8 cell. The points are slightly shifted, so nobody can follow a named driver.

*4. One driver, one trip*

Redis can be stale, so it never decides a claim. The matching service runs this conditional update on `driver_state`:

```text
SET state = OFFERED, offer_id = :o, offer_expires_at = :now + 15 s
IF  state = AVAILABLE
    OR (state = OFFERED AND offer_expires_at < :now)
```

Two riders may pick the same driver, but only one update succeeds. The loser tries its next candidate.

An accept runs as one transaction with two conditions. The driver must still hold this unexpired offer, and the ride must still be `MATCHING`. If the rider cancels first, the accept fails and the driver is released. The expiry inside the row means that a crashed matching host cannot lock a driver forever.

A Redis lock with a time limit is a weaker choice for this step. A failover can lose the lock, and then two rides could hold one driver.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Positions are only in Redis | Writes are cheap and fast | A failure loses a few seconds of positions |
| Busy drivers leave the index | The index receives far fewer writes | A driver who is about to finish is not found, unless we add a separate set for them |
| A 30 m movement filter | Parked cars cause almost no index writes | A position can be 30 m out of date |
| Workers write to Redis directly | A stream outage does not stop matching | Workers must handle retries and ownership changes |
| One offer at a time | The driver sees a real offer, and the rule is simple | A decline can cost up to 15 seconds |
| Match at once | The logic is simple and the first offer is fast | The total pickup time over all riders is not the best possible |
| Strong writes for claims | No driver is booked twice | Matching in a city stops if its database is down |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| A gateway dies | Phones reconnect with a random delay, and the sequence check drops repeats. |
| A location worker dies | The hash ring moves its drivers. The new owner reads `drv:driver_id` or accepts the next message. |
| A Redis primary fails | A replica takes over. Lost positions return with the next message, within 4 or 15 seconds. |
| Redis loses a cell | Workers write all their known available drivers again, without the movement filter. |
| The routing service is slow | Matching ranks by straight-line distance after a 300 ms timeout. |
| The history stream is down | Workers buffer for a short time. Phones keep the trip points and send them later. |
| DynamoDB is unavailable | New matches stop, and the app says so. Current trips continue, and the phones queue their events. |
| An event is published twice | Payment uses the ride ID as its idempotency key, so the rider is charged once. |

I would watch these signals for each city:

- **Rider result:** the match rate, the time to first offer, the pickup time compared with the estimate, and the cancel rate
- **Position health:** the p99 age of positions in search results, the accepted, duplicate, late and throttled message rates, and the share of stale candidates
- **Matching health:** the claim conflict rate, the offer timeout rate and the number of rides that stay in `MATCHING` for over 2 minutes
- **Safety check:** the number of drivers with two active rides, which must be zero and pages someone at one
- **Capacity:** the busiest Redis shard, open connections and throttled database writes

A sudden fall in accepted positions for one city pages the team. A high duplicate rate on one app version usually means a client retry bug, so I split that metric by version.

**Follow-ups:**

1. **How do you remove duplicates and throttle GPS writes?** The phone sends by movement, the worker compares session and sequence, and the index changes only after 30 m. The last-seen time is still refreshed.
2. **Would you choose a Quadtree or H3?** I choose H3 for moving drivers, because cell IDs need no shared tree. I would choose a Quadtree for nearly static places with uneven density.
3. **Where does Redis GEO stop being enough?** One key is limited to one shard, members do not expire, and it cannot filter by attributes. Keys per cell and a last-seen set handle these limits. If filters multiply, I would move to a custom in-memory index service with the same H3 shards.
4. **How do you avoid two trips for one driver?** The database accepts a claim only if the driver is available or the last offer has expired. Redis only suggests candidates.
5. **What happens when a concert ends?** The 20,000 requests share a few cells. I put them in a queue for that area, match in short batches and show an honest wait. Surge pricing and pickup zones spread the demand. The hot cell can move to its own shard or split into resolution 7 cells.
6. **What happens when a city loses its Redis data?** Current trips continue, because they do not use the search index. New matches are slower for up to about 15 seconds while drivers report again, and requests wait in `MATCHING`.
7. **How would you match in batches?** I would collect requests for about 2 seconds in one area and build a cost table of travel times. An assignment algorithm then lowers the total pickup time. Claims stay the same, so a wrong batch still cannot book a driver twice. I would test it against the simple matcher by switching whole cities between the two over time, because riders in one city share the same drivers.
8. **How would you compute surge?** A stream job counts open requests and available drivers per resolution 8 cell each minute. It smooths the ratio over neighbors and time, applies a cap and stores a multiplier. The quote fixes the price, so it does not change after the rider accepts.
9. **How would you run several regions?** Each city has one home region that owns its drivers, rides and Redis cells. Only the home region may claim drivers. During a failover, I first block claims in the old region, because asynchronous replication could allow two winners.
10. **How would you handle false positions?** I check for impossible speed, poor accuracy and routes that do not fit the road map. One bad point is ignored. Repeated signs lower the driver's place in matching and send the case to review, because tall buildings can also cause jumps.

**What a strong answer shows at each level:**

- **SDE I:** The candidate draws a working ride flow, separates live positions from trip records and explains why a plain latitude and longitude scan is slow.
- **SDE II:** The candidate also shows the write arithmetic, handles duplicates and late messages, and compares Quadtree with H3 using update cost. The candidate shards the Redis keys and stops double booking with a conditional write.
- **Senior SDE:** The candidate also leads the round without prompts. They notice that busy drivers do not belong in the index, plan for loss of the index and a hot area, define the home region for each city, and tie the metrics to rider outcomes.

Common weak points are one global GEO key, a Redis lock as the only guard against double booking, and a throttle that also drops the heartbeat.
