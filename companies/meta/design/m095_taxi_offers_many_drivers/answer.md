# m095 answer: Taxi requests that several drivers can accept

The core of this question is a two-sided agreement under concurrency. Accepting is cheap and many drivers can do it at once. Picking and confirming change two scarce things, the request and the driver, so those steps need a transaction.

All scale numbers and time limits below are assumptions for the interview. The source gives none.

**Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

| Question | Default |
|---|---|
| Can the picked driver refuse? | Yes. The driver confirms or declines within 15 seconds. |
| Can a driver offer on several requests? | Yes, up to 3, and only one rider can hold the driver at a time. |
| What happens after a decline or a timeout? | The request opens again and keeps its other offers. |
| Who sets the price? | The platform quotes one fare before dispatch. |
| How long does a request live? | 2 minutes, with a hard limit of 5 minutes after failed picks. |

Functional scope: request a ride, invite nearby drivers, collect offers, pick, confirm or decline, cancel, and show live status.

Two rules must hold at all times:

1. A request has at most one matched driver.
2. A driver is held by at most one request, and has at most one active trip.

I choose consistency over availability for pick and confirm. A brief error is better than two riders who wait for the same car. Driver locations and the displayed offer list can be a few seconds old, because the pick transaction checks the truth again.

Latency targets: the first invitation leaves within 1 second at p95, an offer reaches the rider within 1 second at p95, and pick and confirm each finish within 300 ms at p99 on the server.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average requests | 10,000,000 / 86,400 | about 116 per second |
| Peak requests | 116 x 5 = 580, rounded up | 600 per second |
| Invitations | 600 x 20 drivers x 1.5 waves on average | 18,000 per second |
| Offers | 600 x 30 invitations x 20% accept | 3,600 per second |
| Picks | 600 x 1.2 picks per request | 720 per second |
| Confirm, decline or timeout | one for each pick | 720 per second |
| Core transactions | 600 + 3,600 + 720 + 720 | 5,640 per second |
| Location updates | 1,000,000 drivers / 4 seconds | 250,000 per second |
| Location memory | 1,000,000 x 100 bytes | 100 MB before index and replicas |
| Open requests | 600 per second x 90 seconds average life | 54,000 |
| Live connections | 1,000,000 drivers + 54,000 riders | about 1.05 million |
| Gateway servers | 1,054,000 / 50,000 = 22, plus 30% headroom | about 29 |
| New rows per day | 10M requests x 1 KB + 60M offers x 200 bytes | 10 GB + 12 GB = 22 GB |
| Hot storage for 7 days | 22 GB x 7 | 154 GB before indexes and replicas |

I also check that supply fits demand. If 70% of peak requests become trips of 20 minutes, then 600 x 0.7 x 1,200 seconds gives 504,000 busy drivers. About half of the 1 million online drivers stay free. Each free driver sees 18,000 / 500,000 = 0.036 invitations per second, which is about 2 per minute.

The numbers lead to two conclusions:

- Location traffic is large but disposable, so it belongs in memory and never touches the main database.
- Match traffic is small. With 16 shards, 5,640 transactions become about 353 per shard per second, so a relational database can give us real transactions. A city with 5% of all traffic needs only 282 per second.

**API:**

```
Rider
POST /v1/ride-requests                       {pickup, dropoff, quote_id}      -> {request_id, state, version}
GET  /v1/ride-requests/{id}                                                   -> {state, version, offers[], selection}
POST /v1/ride-requests/{id}/selection        {offer_id, expected_version}     -> {selection_id, confirm_deadline}
POST /v1/ride-requests/{id}/cancel           {}

Driver
POST   /v1/ride-requests/{id}/offers         {invite_token}                   -> {offer_id, expires_at}
DELETE /v1/offers/{offer_id}
POST   /v1/selections/{selection_id}/confirm                                  -> {trip_id}
POST   /v1/selections/{selection_id}/decline {reason}

WebSocket
driver -> server : location
server -> driver : invitation, selected, request_closed
server -> rider  : offers_changed, selection_confirmed, selection_failed, request_expired
```

- Create carries an `Idempotency-Key` header, so a retry returns the first request.
- The caller's identity comes from the login token. The server never trusts a rider or driver id in the body.
- `invite_token` is signed over the request id, driver id and expiry. It proves that the driver was invited, so the database does not store 18,000 invitations per second.
- Request, offer and selection ids carry a region prefix, so a call that has only one id still reaches the right shard.
- `selection_id` is new for every pick. A late confirm for an old pick therefore cannot confirm a newer one.
- A lost race returns `409` with the current state, so the app can redraw without a second call.

**Data model:**

The main store is a relational database, sharded by dispatch region. A dispatch region is a metro area. The request, its offers and the drivers who are online in that region share one shard, so a normal match is a single-shard transaction.

```
ride_requests
  request_id PK, region_id, rider_id, pickup, dropoff, fare_quote
  state            OPEN | AWAITING_CONFIRM | MATCHED | CANCELLED | EXPIRED
  version          integer, grows on each state change
  selection_id, selected_driver_id, confirm_deadline     (null unless a pick is active or matched)
  created_at, expires_at

offers
  PK (request_id, driver_id), offer_id UNIQUE
  state            ACTIVE | WITHDRAWN | DECLINED | TIMED_OUT
  eta_seconds, created_at, expires_at
  INDEX (driver_id, state)

drivers
  driver_id PK, region_id
  state            AVAILABLE | HELD | ON_TRIP | OFFLINE
  held_request_id, hold_expires_at

trips
  trip_id PK, request_id UNIQUE, driver_id, state, started_at
  UNIQUE (driver_id) WHERE state is active               (a second guard against double booking)

outbox
  event_id PK, aggregate_id, version, type, payload, published_at
```

Driver locations live in an in-memory geo index, keyed by map cell (H3 or geohash), with a time to live of about 15 seconds. The primary key on `offers` makes a repeated accept harmless.

The request moves through these states:

```
            rider picks                     driver confirms
   OPEN ----------------> AWAITING_CONFIRM -----------------> MATCHED
    ^  |                     |        |
    |  |                     |        +-- rider cancels ----> CANCELLED
    |  |   decline or        |
    +--|---- timeout --------+
       |
       +-- rider cancels --> CANCELLED
       +-- window ends ----> EXPIRED
```

**Architecture:**

```
 Rider app                                             Driver app
     |  \                                               /  |
     |   \------------ Real-time gateway --------------/   |
     |                 ^              |                    |
     v                 |              | locations          v
 +-------------------------------------------------------------+
 |            API gateway (login, rate limits)                 |
 +-------------------------------------------------------------+
     |                 |              |
     v                 |              v
 Match service         |        Location service --> geo index (memory)
  (state machine)      |                                 ^
     |                 |                                 | nearby drivers
     v                 |                                 |
 Region DB shard       |                          Dispatch service
  requests, offers,    |                           (waves, ETA filter)
  drivers, trips,      |                                 ^
  outbox               |                                 |
     |                 |                                 |
     +--> event log ---+--> Notification service         |
              |                                          |
              +------------------------------------------+
              +--> analytics and archive

 Timer worker --> Match service (offer window, confirm deadline)
```

A request that succeeds follows this path:

1. The match service stores the request as `OPEN` and writes an outbox event in the same transaction.
2. The dispatch service reads the event and asks the geo index for nearby drivers. It drops drivers who are busy, ranks the rest by estimated pickup time, and invites the best 20.
3. If fewer than 3 offers arrive in 10 seconds, dispatch widens the radius and sends the next wave. It stops after 3 waves.
4. Each accept inserts one offer. The rider's screen gets grouped updates about every 250 ms.
5. The rider picks. One transaction holds both the request and the driver.
6. The driver gets a `selected` message with a 15-second countdown and confirms.
7. One transaction creates the trip and marks the request as `MATCHED`. Events then tell the other drivers that the request is closed.

**Deep dives:**

*1. Many drivers accept at once*

Each driver writes a different row, so accepts do not block each other. The accept transaction takes a shared lock on the request row and checks that the request is still live. Many accepts can hold the shared lock together. A pick needs the exclusive lock, so it waits for the short accept transactions in front of it, which normally takes a few milliseconds.

```sql
BEGIN;
SELECT state, expires_at FROM ride_requests
 WHERE request_id = :r FOR SHARE;               -- must be OPEN or AWAITING_CONFIRM
SELECT state FROM drivers
 WHERE driver_id = :d FOR UPDATE;               -- must be AVAILABLE
SELECT count(*) FROM offers
 WHERE driver_id = :d AND state = 'ACTIVE'
   AND expires_at > clock_timestamp();          -- must be below 3
INSERT INTO offers (...) VALUES (...)
 ON CONFLICT (request_id, driver_id) DO NOTHING;
INSERT INTO outbox (...);                       -- only if a new offer row was written
COMMIT;
```

The driver row lock makes the limit of 3 exact, and only that driver's own actions wait for it. On a conflict, the service returns the stored offer if it is active. A renewal updates `expires_at`, and a driver who declined or timed out on this request is refused.

I do not keep an offer counter on the request row, because every accept would then fight over that row. The invitation limit already caps offers at 60. The service also accepts offers while a pick is pending, so the rider has fresh choices if the driver declines.

*2. The rider picks a driver*

The pick must change the request and the driver together. Conditional updates do the check and the write in one step.

```sql
BEGIN;
UPDATE ride_requests
   SET state = 'AWAITING_CONFIRM', selection_id = :s, selected_driver_id = :d,
       confirm_deadline = clock_timestamp() + interval '15 seconds',
       version = version + 1
 WHERE request_id = :r AND rider_id = :rider
   AND state = 'OPEN' AND version = :expected_version
   AND expires_at > clock_timestamp();          -- must change 1 row

UPDATE drivers
   SET state = 'HELD', held_request_id = :r,
       hold_expires_at = clock_timestamp() + interval '15 seconds'
 WHERE driver_id = :d AND state = 'AVAILABLE';  -- must change 1 row

SELECT 1 FROM offers                            -- read after the driver row is locked
 WHERE request_id = :r AND driver_id = :d AND state = 'ACTIVE'
   AND expires_at > clock_timestamp();          -- must return 1 row
INSERT INTO outbox (...);
COMMIT;                                         -- roll back if any check fails
```

If two riders pick driver B, both transactions try to update B's row. The first one commits. The second one then sees `HELD`, changes no rows and rolls back. Its request is still `OPEN`, and that rider is told to pick someone else.

Every transaction locks the request row first and the driver row second. This fixed order prevents a deadlock between a pick and a timeout. A withdrawal does not touch the request row, but it locks the driver row before it changes the offer. A pick and a withdrawal therefore run one after the other. If the withdrawal commits first, the pick finds no active offer and rolls back. If the pick commits first, the driver is `HELD` for that request, so the service refuses the withdrawal and the app offers a decline. The code uses the wall clock (`clock_timestamp()` in PostgreSQL) because `now()` is frozen when the transaction starts, and the transaction may have waited for a lock.

*3. The driver confirms*

```sql
BEGIN;
UPDATE ride_requests
   SET state = 'MATCHED', version = version + 1
 WHERE request_id = :r AND selection_id = :s AND selected_driver_id = :d
   AND state = 'AWAITING_CONFIRM' AND confirm_deadline > clock_timestamp();  -- must change 1 row
UPDATE drivers
   SET state = 'ON_TRIP', hold_expires_at = NULL
 WHERE driver_id = :d AND state = 'HELD' AND held_request_id = :r;           -- must change 1 row
INSERT INTO trips (trip_id, request_id, driver_id, state) VALUES (...);
INSERT INTO outbox (...);
COMMIT;                                         -- roll back if any check fails
```

A decline or a cancel during the hold uses the same shape. It changes the request, returns the driver from `HELD` to `AVAILABLE`, and writes the outbox event in one transaction. A decline also marks the offer as `DECLINED`. Without this step, the driver would stay blocked.

Confirm, decline, cancel and timeout all compete for the same request row. The database puts them in an order, and only the first valid one succeeds. If confirm wins against cancel, the cancel becomes a normal cancellation of a matched trip. A repeated confirm finds the trip by `request_id` and returns it.

The driver's other offers do not need to change inside this transaction. An event withdraws them a moment later. An old offer that is still on a screen is harmless, because a pick checks that the driver is `AVAILABLE`.

*4. Deadlines*

A timer worker must release a hold even when both phones are offline. When a pick commits, its event schedules a delayed job for the deadline. The job runs a conditional update that names the `selection_id` and requires that the deadline has passed. It opens the request again, frees the driver and marks the offer as `TIMED_OUT`. A job that runs twice or runs late changes nothing.

The reopened request gets `expires_at = max(expires_at, now + 30 seconds)`, limited to 5 minutes after creation. A sweeper scans an index on `confirm_deadline` every few seconds and catches any lost job. The confirm query also checks the deadline, so a late timer can delay the release but cannot allow a late confirm.

*5. Live updates that can get lost*

The database is the truth, and the socket is only a fast hint. Each state event carries the request `version`. The app ignores an older version and calls `GET` when it reconnects or sees a gap. A new offer does not raise this version, because accepts must not write to the request row. Each `offers_changed` message therefore carries the full current list, so the next message repairs a lost one. While the list is open, the app also calls `GET` every 10 seconds. That is at most 54,000 / 10 = 5,400 reads per second, and read replicas can serve them. A stale list is safe, because the pick checks the offer again. The `selected` message also goes out as a mobile push, because the driver has only 15 seconds. The countdown on the phone uses the server's deadline and a measured clock offset.

*6. A driver near a region border*

The driver row may be in another shard than the request. I would treat the request row as the authority and use a lease on the driver:

1. Take the driver lease with a conditional update in the driver's shard. The lease holds the request id and an expiry.
2. Update the request in its own shard. If this fails, release the lease.
3. On confirm, extend the lease first, and then change the request to `MATCHED`.
4. An outbox event marks the driver as `ON_TRIP`. The step is idempotent, so it can be retried.

A cleanup job reads the request before it frees an expired lease. This rule stops it from freeing a driver whose confirm already succeeded. The path is slower and more complex, so I use it only at borders.

*7. Helping the rider choose*

The app sorts offers by pickup time, then by rating and vehicle match, and it shows about 10. Before the match, the rider sees a first name, vehicle, rating and estimated pickup time. The driver sees the approximate pickup area, the destination area and the fare. Exact addresses and masked phone contact appear only after the confirm step.

**Trade-offs:**

| Decision | Choice | Alternative and its cost |
|---|---|---|
| When to hold the driver | At the pick | Holding only at confirm lets two riders wait for one driver, and one of them always loses. My choice blocks the driver for up to 15 seconds. |
| Concurrency control | Conditional updates in one database transaction | A Redis lock is fast, but it can expire while its owner still works. The database would still need its own check. |
| Sharding key | Dispatch region | Sharding by request id spreads load better, but nearly every match would cross shards. |
| Invitations | Waves of 20 | Inviting every nearby driver gives more choice, but it creates noise and many wasted accepts. |
| Offers per driver | Up to 3 | A limit of 1 makes accepts more reliable, but drivers earn less and riders see fewer offers. |
| After a decline | The rider picks again | Automatic fallback to the next driver is faster, but it removes the rider's choice unless the rider opted in. |
| Workflow state | A state column and timers | A workflow engine handles timers and retries well, but it adds another system on the critical path. |

The product flow itself has a cost. Two human decisions follow the accept step, so a match takes longer than automatic dispatch. I would raise this with the interviewer and measure it.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Match service instance dies | The transaction rolls back or is already committed. The client retries with the same key or the same selection id. |
| Database primary fails | A synchronous replica takes over, and the old primary is fenced off. Picks in that region fail for a short time, while other regions keep working. |
| Geo index node is lost | Drivers report every 4 seconds, so a replica or a new node fills again quickly. |
| Event log is slow | Matches stay correct, but messages arrive late. Apps switch to polling every 2 seconds. |
| Timer worker stops | The sweeper releases holds. Confirms after the deadline still fail. |
| Picked driver loses signal | The hold ends after 15 seconds, and the rider picks again. After two missed confirms in a row, the driver is set to `OFFLINE`. |
| Crowd at a stadium | Dispatch limits the invitations per driver and tightens the radius. Create calls are rate limited per rider. Picks and confirms get priority over new requests. |

I would watch these measures, split by region:

- **Correctness:** The number of drivers with two active trips and of requests with two trips must be zero. A scheduled audit query checks both.
- **Stuck state:** This counts requests in `AWAITING_CONFIRM` and drivers in `HELD` more than 5 seconds after the deadline.
- **Funnel:** This tracks requests with at least one offer, requests with a pick, picks that are confirmed and requests that are matched.
- **Delay:** This tracks the time to the first offer, to the pick, to the confirm and to the match.
- **Conflicts:** This tracks the rate of `409` on picks. A high rate means that the offer list is stale or that drivers hold too many offers.
- **System health:** This tracks lock wait time, outbox lag, location age and socket reconnects.

**Follow-ups:**

1. **Two riders pick one driver:** The driver row accepts one change from `AVAILABLE` to `HELD`. The second transaction rolls back, and its rider picks again. The unique index on active trips is a second guard.
2. **The driver never answers:** The timer worker reopens the request after 15 seconds and frees the driver. The rider still has the other offers, and dispatch can send another wave if few are left.
3. **Confirm against cancel or timeout:** All three update the same request row under a condition. The first commit wins, and the others read the final state and return it.
4. **Several offers per driver:** The limit is 3. After a match, an event withdraws the others. Correctness does not depend on that event, because the pick checks the driver row.
5. **Stadium event:** Supply runs out first, and then drivers get too many invitations. I limit invitations per driver, group location cells more finely, and show the rider an honest wait. The database shard is not the first limit, because one city needs only hundreds of transactions per second.
6. **Driver and request in different shards:** The lease flow in deep dive 6 covers this case. The request row decides the result, and every other step can be repeated safely.
7. **Dropped connection:** The app reconnects, calls `GET` and redraws from the returned version. A pick that was sent before the drop is safe to repeat. If the first try succeeded, the `409` response shows the active selection.
8. **Faster matching:** The rider can mark a second choice, and the service picks that driver after a decline. The app can also stop collecting offers early when a very good one arrives. I would test both changes against confirm rate and rider cancellations.

The variants change the design in these ways:

- **First accept wins:** The accept itself becomes the conditional update on the request row. The offers table and the hold are not needed.
- **System picks:** A ranking service waits for a short window, for example 5 seconds, and then calls the same pick transaction.
- **Driver bids:** The offer gets a price, and the price is fixed at the pick. The design then needs rules against price collusion and a price limit.
- **No second confirmation:** The pick moves straight to `MATCHED` in one transaction. The accept is now a promise, so I would limit each driver to one active offer.

**What a strong answer shows at each level:**

- **E4:** The candidate draws the main services, stores requests and offers, and finds nearby drivers with a geo index. The candidate sees the double-booking risk and names a transaction or a lock.
- **E5:** The candidate notices early that the changed flow is the real question and spends little time on maps. The state machine is explicit, and it covers decline, timeout and cancel. The candidate writes the conditional updates, explains the lock order, handles retries, and uses the arithmetic to justify a relational store.
- **E6:** The candidate also questions the product flow, because a second confirmation adds delay and lost matches. The candidate handles region borders and overload, says which data may be stale, defines measures for marketplace health, and proposes a staged launch.

**A 45-minute plan:** Spend 5 minutes on scope and invariants, 4 on scale, 6 on the API and data model, 8 on the architecture, 17 on accept, pick, confirm and timers, and 5 on failures and measures.
