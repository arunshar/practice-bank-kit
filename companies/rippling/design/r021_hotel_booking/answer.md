# r021 answer: Hotel booking over external inventory (60 minutes)

**Short version:** Search reads a cached copy of availability. The hotel page asks the supplier again. The confirm step trusts only the supplier's own answer. We save each booking attempt before we call the supplier, and we never treat a timeout as a failure.

**Time plan:** Spend 7 minutes on questions, 5 on scale, 10 on the API and schema, 10 on the architecture, 20 on the booking flow and its failures, and 8 on follow-ups.

## **Clarify:**

I would ask these questions first, because each answer changes the design.

| Question | My assumption | What changes if the answer differs |
|---|---|---|
| Who decides that a room is free? | The supplier, except for rooms given to us alone | If we own everything, one local transaction is enough |
| Can suppliers hold a room for a few minutes? | Some can | Without a hold, we promise nothing until the booking is confirmed |
| Do suppliers accept an idempotency key or our reference? | Some do | Without either, an automatic retry is unsafe |
| Do suppliers push changes to us? | Large chains push, and others must be polled | Polling needs a refresh plan and a request budget |
| Does the user book a room type or a named room? | A room type | Named rooms need a row for each room and night |
| Do we take the payment? | Yes, through a provider | If the guest pays at the hotel, the payment steps drop out |

**Functional requirements:** The system must search, show a hotel with live offers, confirm a booking, show its status and cancel it.

**Quality requirements:**

- One confirm action by a user creates at most one supplier booking.
- We show "confirmed" only when we hold a supplier confirmation number.
- Search answers within 300 ms at the 99th percentile, even when a supplier is down.
- A confirm request returns within 8 seconds with a final result or a pending status.
- A slow supplier must not slow down the others.

**A limit to state early:** We cannot stop an outside system from selling the last room. We can only learn the truth at the confirm step and fail cleanly. A lock in our own system does not change that.

## **Scale:**

The source gives no numbers, so all inputs below are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Searches, average | 20,000,000 / 86,400 s | about 231 per second |
| Searches, peak | 231 x 5 | about 1,160 per second |
| Hotel page views | 30% of 20M = 6M a day, / 86,400 | about 69 per second, 350 at peak |
| Bookings, average | 200,000 / 86,400 s | about 2.3 per second |
| Bookings, peak | 2.3 x 10 | about 23 per second |
| Supplier booking calls in flight | 23 per second x 5 s each | about 115 |
| Availability cells | 1M hotels x 10 room types x 365 nights | 3.65 billion |
| Packed cache | 3.65B x 5 bytes (1 for count, 4 for the lowest price) | about 18 GB per copy |
| Availability table | 3.65B x 100 bytes, with one rate plan per room type | about 365 GB, and more with several rate plans |
| Availability changes | 5% of cells a day = 182.5M, / 86,400 | about 2,100 per second |
| Booking storage | 200,000 x 2 KB x 365 days | about 146 GB a year |

**Live checks for every search result:** This is not practical. A page of 20 hotels at 1,160 searches per second would need about 23,000 supplier calls per second. A live check on the hotel page needs about 350 per second across all suppliers.

**Polling speed:** A full pass is slow. Take a supplier with 100,000 hotels, a limit of 100 calls per second and 30 nights per call. One full year needs 13 calls per hotel, so a full pass needs 1.3 million calls. That takes 13,000 seconds, or about 3.6 hours. Near dates and popular hotels must therefore be refreshed first.

These numbers lead to two conclusions. Booking traffic is small enough for one relational primary with a replica, so I would not shard it at the start. The availability table is much larger and changes far more often, so it gets its own database, partitioned by `hotel_id`. The hard parts are correctness across two systems and the freshness of the cache.

## **API:**

```text
GET  /v1/hotels/search?lat=&lng=&radius_m=&check_in=&check_out=&rooms=2
                      &guests=&amenities=wifi&bed=king&sort=price&cursor=
     -> {hotels: [{hotel_id, name, distance_m, from_price, checked_at}], next_cursor}

GET  /v1/hotels/{hotel_id}/offers?check_in=&check_out=&rooms=&guests=
     -> {offers: [{quote_id, room_type, rate_plan, total, currency,
                   cancel_policy, holdable, expires_at}]}          live check

POST /v1/bookings                          header: Idempotency-Key
     {quote_id, guest_details, payment_token}
     -> 201 {booking_id, status: HELD, hold_expires_at}    a hold was placed
     -> 202 {booking_id, status: CONFIRMING}               no hold is offered
     -> 409 {reason: SOLD_OUT | PRICE_CHANGED, new_quote?}

POST /v1/bookings/{booking_id}/confirm     header: Idempotency-Key
     -> 200 {status: CONFIRMED, confirmation_no}
     -> 202 {status: CONFIRMING}           the client polls or gets a push
     -> 409 {reason: SOLD_OUT | PRICE_CHANGED, new_quote?}, 410 {reason: HOLD_EXPIRED}

GET  /v1/bookings/{booking_id}
POST /v1/bookings/{booking_id}/cancel
POST /v1/suppliers/{supplier_id}/events    signed updates from suppliers
```

- **Location input:** The client turns a place name into a point with a geocoder and sends coordinates. The server never has to guess what "Springfield" means.
- **Quote:** A quote is a stored record of the supplier, room type, rate, total price and cancel policy. The client sends only `quote_id`, so it cannot change the price.
- **Same key, different body:** The server stores a hash of the request. A reused key with a different body gets a 422.

**Supplier adapter:** Each supplier has an adapter with one common interface.

```text
check(offer, stay, rooms)        -> available, price
hold(offer, stay, rooms, ref)    -> hold_token, ttl          optional
book(offer or hold_token, ref)   -> CONFIRMED(no) | REJECTED(reason) | UNKNOWN
find_by_ref(ref)                 -> booking | NOT_FOUND      optional
cancel(confirmation_no)          -> CANCELLED | REJECTED | UNKNOWN
```

The `UNKNOWN` result is part of the interface on purpose. Every adapter author must decide which errors are clear refusals and which are not.

## **Data model:**

```text
supplier           supplier_id PK, name, can_hold, idempotency_mode
                   (KEY | LOOKUP | NONE), key_valid_for, max_processing_time,
                   push_updates, rate_limit

hotel              hotel_id PK, name, lat, lng, geohash, time_zone,
                   star_rating, amenities, active

supplier_hotel     (supplier_id, external_hotel_id) PK, hotel_id FK

room_type          room_type_id PK, supplier_id, hotel_id FK, external_id,
                   name, max_guests, bed_type, size, amenities

room               room_id PK, room_type_id FK, room_number
                   (only for hotels that sell a named room)

rate_plan          rate_plan_id PK, room_type_id FK, meal_plan,
                   cancel_policy, currency

availability       (hotel_id, night, room_type_id, rate_plan_id) PK
                   rooms_left, price_minor, min_stay, closed_to_arrival,
                   source_version, observed_at

quote              quote_id PK, rate_plan_id, check_in, check_out, rooms,
                   total_minor, currency, policy_copy, expires_at

booking            booking_id PK, user_id, quote_id, status, version,
                   supplier_id, confirmation_no, hold_token, hold_expires_at,
                   cancel_requested, idempotency_key, request_hash, created_at
                   UNIQUE (user_id, idempotency_key)
                   UNIQUE (supplier_id, confirmation_no)

supplier_attempt   (booking_id, attempt_no) PK, supplier_ref UNIQUE,
                   sent_at, result, next_check_at, lease_until
                   partial UNIQUE (booking_id) WHERE result IS NULL

payment            payment_id PK, booking_id, provider_ref, status, amount

managed_night      (room_type_id, night) PK, capacity, booked
hold_night         (room_type_id, night, booking_id) PK, rooms, expires_at

outbox             seq PK, booking_id, event, payload
```

**Relationships:**

- One hotel has many room types, and one room type has many rate plans. Availability belongs to a rate plan on a night.
- One physical hotel can appear at several suppliers. `supplier_hotel` maps them to one `hotel`. Room types stay separate for each supplier, because matching "Deluxe King" across suppliers is unreliable.
- A reservation is the temporary hold, and a booking is the final sale. I keep both in the `booking` row as states, so they cannot disagree.
- `availability` is a copy that we can rebuild. `booking`, `supplier_attempt` and `payment` are our own truth, and they need backups and strict transactions.
- `managed_night` exists only for rooms that a hotel gives to us alone.

**Booking states:**

```text
searched   (nothing stored)
selected   (a quote is stored, and no room is reserved)
    |
    | POST /bookings
    +-- supplier can hold --> HOLDING --> HELD --time is up--> EXPIRED
    |                            |          |
    |                       sold out        | confirm
    |                            v          v
    +-- no hold ----------------------> CONFIRMING --supplier says yes--> CONFIRMED
                                 |       |      |                             |
                                 v       |      +--no answer in time          | cancel
                              FAILED <---+         v                          v
                            supplier says no   NEEDS_REVIEW              CANCELLING
                                                                              |
                                                                              v
                                                                          CANCELLED
```

| State | What starts it | Cleanup |
|---|---|---|
| HOLDING | The user starts a booking | An unknown hold result is released by reference, or it runs out at the supplier |
| HELD | The supplier or our database grants a hold | A timer releases it at the expiry time |
| CONFIRMING | The user confirms | After the supplier call, it ends only with a clear yes, a clear no or a person's decision. A card decline before the call returns it to HELD or ends it as FAILED. |
| CONFIRMED | A confirmation number arrives | Capture the money, send the email, refresh the cache |
| FAILED | A clear refusal arrives | Void the payment authorization and suggest other hotels |
| EXPIRED | The hold ran out before the confirm step | Void any authorization and release the hold |
| NEEDS_REVIEW | We cannot settle the result in time | Support contacts the supplier |

Every change is a conditional write, so two workers cannot both move a booking.

```sql
UPDATE booking
   SET status = 'CONFIRMING', version = version + 1   -- the HELD case
 WHERE booking_id = :b AND status = 'HELD'
   AND hold_expires_at > clock_timestamp() + interval '30 seconds';
-- One updated row means that this request won. Zero rows means expired or already moved.
```

## **Architecture:**

```text
                               users
                                 |
                            API gateway
              /                  |                   \
      Search service       Offer service        Booking service
        |        |          (live check)          |          |
  Search index  Availability     |          Booking DB     Payment
  (geo, text,   cache            |          + outbox       provider
   filters)     (counts, price)  |               |
        ^        ^               |        Booking workers
        |        |               |        and reconciler
        |        +--- results ---+               |
        |        |               |               |
     Indexer <-- Inventory       +-------+-------+
                 updater                 |
                    ^            Supplier gateway
                    |            (one adapter, limit, pool and
             pushes and polls     circuit breaker per supplier)
                    |                    |
                    +--------- chains, small hotels, third-party APIs
```

- **Booking database:** I use PostgreSQL, because the booking state needs transactions and unique constraints.
- **Search index:** I use an Elasticsearch-style index for location, text and filters. It holds slow-changing facts about hotels.
- **Availability cache:** It holds the packed counts and prices in memory. It changes about 2,100 times per second, so I keep it out of the search index.
- **Supplier gateway:** All supplier traffic goes through it. Bookings have the first claim on the request budget, then live checks, then background refresh.

**Consistency plan for each step:**

| Step | Data used | Guarantee | If the data is wrong |
|---|---|---|---|
| Search | Index and cache | It can be minutes old | The user sees a hotel that is full, and the next step catches it |
| Open a hotel | Live supplier check, shared for up to 30 seconds | It was true at `checked_at` | The offer disappears at the hold or confirm step |
| Hold | Supplier hold, or our database for our own rooms | The room is ours until the expiry time | If no hold exists, the page says that the room is not reserved yet |
| Authorize the card | Payment provider | The money is reserved and not taken | Void it if the booking fails |
| Confirm | The supplier's booking call | The supplier's answer is final | An unknown answer stays pending and is reconciled |
| After the booking | Supplier updates and a daily comparison | A difference is found by the daily comparison at the latest | An alert starts a repair |

## **Deep dives:**

### 1. The confirm step and lost replies

This is the center of the question. Our database and the supplier cannot share one transaction. I therefore save the intent, make the call, and then save the result.

1. **Transaction A:** Move the booking to `CONFIRMING`. Insert `supplier_attempt` with `supplier_ref = booking_id:1`. Commit.
2. **Payment:** Authorize the card for the quoted total, with the booking id and attempt number as the key. If the bank declines, close the attempt without a supplier call. A live hold can go back to `HELD`, and every other booking becomes `FAILED`.
3. **Transaction B:** Set `sent_at`. Commit before any byte goes to the supplier.
4. **Call:** Send the booking request with `supplier_ref`.
5. **Transaction C:** Store the result, move the booking to `CONFIRMED` or `FAILED`, and write an outbox row. Commit.
6. **After commit:** A worker captures the money, sends the email and refreshes the cache.

**A crash between any two steps is safe:** If `sent_at` is empty, no request was sent, so a worker can continue. If `sent_at` is set and no result exists, the request may have arrived, so the worker treats the result as unknown. An attempt has a lease, so one worker handles it at a time. A worker with an expired lease could still send late, and the shared `supplier_ref` limits that risk.

**An unknown result:** A timeout, a dropped connection or an unclear 500 error does not mean failure. The next action depends on the supplier.

| Supplier ability | Action after an unknown result |
|---|---|
| Accepts an idempotency key | Retry with the same key and exponential backoff, while the key is still valid |
| Finds a booking by our reference | Look it up. If it is absent, wait for the supplier's maximum processing time and look again. Only then send again. |
| Offers neither | Do not retry. Match the supplier's booking list by guest name and dates, or send the case to support. |

The wait in the second row matters. The first request can still be in the supplier's queue when the lookup says "not found". A quick second request could then create two bookings.

**A new attempt number is allowed only after a clear refusal.** A retry of the same attempt keeps the same reference. If we marked an attempt as failed by mistake and the supplier did book it, the reconciler finds that extra booking and cancels it.

**The user's view:** The API waits up to 8 seconds. After that it returns 202, and the page says that the hotel is still confirming. We never say "failed" while the result is unknown, because the user would then book another hotel.

### 2. Holds, and what a local lock can prove

There are three kinds of supply, and each one needs a different answer.

| Supply | Hold method | What the hold proves |
|---|---|---|
| Supplier with holds | Supplier hold token with its time limit | The room is reserved against everyone |
| Supplier without holds | None. Go straight to the booking call. | Nothing is reserved before the confirmation |
| Rooms given to us alone | Rows in our database | The room is reserved, because only we can sell it |

**A local Redis lock on an outside room:** It proves little. It stops two of our users from competing with each other. It does not stop a buyer on another website. I would use it only to limit how many of our own requests reach the supplier for one scarce offer.

**The hold's clock:** The supplier's time limit starts when the supplier grants the hold. I count from the moment before we sent the request and subtract 30 seconds. Our copy then always ends first.

**Rooms given to us alone:** This code holds `:rooms` rooms for the whole stay.

```sql
BEGIN;                                   -- READ COMMITTED
SELECT night, capacity, booked
  FROM managed_night
 WHERE room_type_id = :rt AND night >= :check_in AND night < :check_out
 ORDER BY night
   FOR UPDATE;                           -- one lock order prevents deadlocks

SELECT night, SUM(rooms) AS held
  FROM hold_night
 WHERE room_type_id = :rt AND night >= :check_in AND night < :check_out
   AND expires_at > clock_timestamp()
 GROUP BY night;

-- Require one managed_night row per night of the stay, and for every night
-- capacity - booked - held >= :rooms. Otherwise ROLLBACK and return SOLD_OUT.

INSERT INTO hold_night (room_type_id, night, booking_id, rooms, expires_at)
SELECT :rt, night, :b, :rooms, clock_timestamp() + interval '10 minutes'
  FROM managed_night
 WHERE room_type_id = :rt AND night >= :check_in AND night < :check_out;
COMMIT;
```

- The confirm step locks the same nights in the same order. It checks that the hold is still live, deletes the hold rows and adds to `booked`.
- An expired hold stops counting as soon as its time passes. A cleanup job only deletes old rows, so a late job does no harm.
- I use `clock_timestamp()`, because `now()` in PostgreSQL is the start of the transaction. A transaction that waited for a lock would otherwise use an old time.
- For our own rooms, this one transaction also confirms the booking. No supplier call is needed. We authorize the card before it and capture after it.

**Expiry column or Redis lock:**

| Choice | Advantage | Problem |
|---|---|---|
| Expiry column in the database | The hold and the booking share one transaction | Every attempt is a database write |
| Redis `SET key value NX PX 600000` | It expires alone, and it is fast | A failover can lose it, and a slow owner can write after it expires |

I choose the database, because 23 bookings per second is a light load. If the interviewer wants the Redis version, the key must include the nights. A key with only `room_id` would block people who want different dates. A safe release deletes the lock only if the caller still owns it.

```lua
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
```

### 3. Location and availability search

**Step 1, location:** The index stores a point and a geohash for each hotel. The service computes the cells that cover the search circle, and then it drops hotels whose exact distance is too large.

- A geohash of 5 characters covers about 4.9 km by 4.9 km at the equator. The cells get narrower toward the poles.
- Two hotels on either side of a cell border can have different prefixes. A search of only the user's own cell would miss close hotels.
- The usual rule of one cell plus its 8 neighbors can miss hotels at high latitudes. I therefore compute the cover from the bounding box of the circle.

| Option | Good for | Weak point |
|---|---|---|
| Geohash prefix | Any database with a normal B-tree index | Cell shape changes with latitude, and borders need extra cells |
| S2 cells | More even cell sizes and tight covers of a circle | It needs a library |
| Bounding box on `lat` and `lng` | A small system | A B-tree uses only the first range well |
| Spatial index (R-tree) | Radius and polygon queries in PostgreSQL | Search traffic would load the database |

I start with geohash, because it is easy to explain and it works in most stores. Elasticsearch stores points in a block k-d tree, so with that engine I would call its distance filter directly and skip the geohash step.

**Step 2, availability:** The candidate hotels go to the availability cache. A room type fits when every night has at least the requested number of rooms. The test is the minimum over the stay, so one bad night removes it. Minimum stay and closed arrival days are checked here too.

A dense city can return 2,000 candidates. With 10 room types and 3 nights, that is 60,000 small reads from memory. I store the cells of one hotel together, so this is a short scan. If the filter leaves fewer than 20 hotels, the service fetches the next batch of candidates.

**The same query in SQL:** An interviewer may ask for the relational version.

```sql
SELECT hotel_id, room_type_id, rate_plan_id, SUM(price_minor) AS total
  FROM availability
 WHERE hotel_id = ANY(:candidates)
   AND night >= :check_in AND night < :check_out
   AND rooms_left >= :rooms
 GROUP BY hotel_id, room_type_id, rate_plan_id
HAVING COUNT(*) = :nights;
```

`COUNT(*) = :nights` rejects a stay with a missing or full night. The total is the price of one room, so the service multiplies it by the number of rooms. The short query leaves out `min_stay` and `closed_to_arrival`, which need two more conditions on the arrival night.

| Index | Serves |
|---|---|
| `hotel (geohash text_pattern_ops) WHERE active` | The prefix search on location |
| `availability (hotel_id, night, room_type_id, rate_plan_id)`, the primary key | The date range for each candidate hotel |
| `booking (user_id, created_at DESC)` | The user's list of trips |
| `supplier_attempt (next_check_at) WHERE result IS NULL` | The reconciler's work list |
| `hold_night (expires_at)` | The cleanup job |

The location filter runs first, because it cuts 1 million hotels to a few thousand. A date filter alone keeps most hotels.

**Paging:** The cursor holds the last sort value and the `hotel_id`. I do not use an offset, because results move while the user scrolls.

### 4. Keeping the cache fresh

- **Push:** Large suppliers send changes. We verify the signature, save the event, answer quickly and process it later. Repeated events are harmless, because the update compares versions.
- **Poll:** Other suppliers are polled by priority. A popular hotel for this weekend can be refreshed every few minutes. A quiet hotel ten months away can wait a day.
- **Learn from traffic:** Every live check and every refusal also updates the cache. The most viewed hotels therefore stay the freshest.
- **Old updates:** An update applies only if its `source_version` is newer. If a supplier sends no version, I use the time when our request started. A slow old reply then cannot replace a newer one.
- **Bootstrap:** A full snapshot loads first, and the changes that arrived during the load are applied after it.
- **Stale data:** Each cell has `observed_at`. Search ranks very old offers lower and hides them past a limit that is set for each supplier.

If 100 users open the same hotel at once, one live call serves all of them, and the result is shared for up to 30 seconds. The confirm step never uses that shared result.

### 5. Price changes

A room can still be free at a higher price. The booking call sends the expected total when the supplier allows it, and the supplier then refuses a mismatch. Otherwise we check the price just before the call and accept a small remaining gap. If the price went up, we return `PRICE_CHANGED` with a new quote, and the user must accept it. We do not raise the charge silently. Money is stored as an integer in the smallest unit with its currency.

### 6. Several rooms, and several suppliers

**Several rooms:** Most requests can go out as one supplier call with a room count, and that call succeeds or fails as a whole. If a supplier sells one room per call, I hold all rooms first and then confirm them. If it has no holds, I book them in turn and cancel the finished ones when a later one fails. That is a saga. It also needs a `room_no` in `supplier_attempt`, so that each room has its own attempts, reference and confirmation number. I allow it only for rates with free cancellation. For other rates, the product does not offer several rooms from that supplier.

**Several suppliers for one hotel:** The page shows the best offer for each room. If the first supplier clearly refuses, the system can suggest the second supplier's offer. After an unknown result it must not switch, because the guest could end with two bookings.

### 7. The single suite in peak season

Only one guest can win, so more servers do not help. A waiting queue protects the supplier and gives the losers a clear message.

1. When requests for one offer pass a limit, new users get a place in a Redis sorted set.
2. The service admits N users at a time and gives each a signed token that lasts a few minutes. I would start with N = 5.
3. The booking endpoint accepts requests for this offer only with a valid token.
4. When the room is sold, the service tells everyone in the queue at once.

The queue controls load and fairness. The supplier still decides who gets the room, so losing the queue data cannot cause a double booking.

### 8. Slow and broken suppliers

- **Separate pools:** Each supplier has its own connection limit. At 5 seconds per call, one stuck supplier could otherwise use every worker.
- **Circuit breaker:** After repeated errors, we stop sending new holds and bookings to that supplier for a short time. Its hotels stay in search with a notice or drop out.
- **Lookups go on:** The breaker does not block the reconciler, because pending bookings still need an answer.
- **Retries:** Reads retry freely with backoff and random jitter. Bookings retry only under the rules in deep dive 1.
- **Dead letters:** An event that fails many times goes to a separate queue with an alert, so it does not block the others.

### 9. Reconciliation

The reconciler looks at each open attempt after about 10 seconds, 30 seconds, 2 minutes, 10 minutes and then every hour. If 0.5% of 200,000 bookings end with an unknown result, that is 1,000 cases a day. Most must therefore settle without a person. A case moves to `NEEDS_REVIEW` after 24 hours, or much sooner when check-in is near.

A daily job compares our confirmed bookings with each supplier's list. It looks for three differences.

| Difference | Repair |
|---|---|
| We say confirmed, and the supplier has nothing | Alert at once, rebook the guest or refund |
| The supplier has a booking that we marked as failed | Cancel it at the supplier |
| Dates, rooms or price differ | Send it to support |

## **Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Search data | Cached copy | Some users open a full hotel | Check the top few results live if refusals are frequent |
| Final check | The supplier's booking call | Seconds of waiting | Skip it only for rooms that we own |
| Hold authority | Supplier or database | More states | Add Redis in front if one offer gets very busy |
| Unknown result | Keep it pending | The user waits, and support has some work | Never report a guess |
| Payment | Authorize, book, capture | A capture can still fail | Charge first and refund if the provider has no authorization step |
| Booking store | One PostgreSQL primary with a replica | A limit on writes | Split by `booking_id` after a large growth in traffic |
| Availability cache | Separate from the search index | Two reads for each search | Merge them for a small catalog |
| Booking flow | State table and workers | We write the retry logic ourselves | Use a durable workflow engine if the team already runs one |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A supplier is down | Its offers cannot be booked | The breaker opens, search goes on, and pending bookings wait |
| A reply is lost | The result is unknown | Retry or look up by reference, as the supplier allows |
| Our service crashes in the middle of a call | An attempt has `sent_at` and no result | A worker picks it up as unknown |
| The hold expires during payment | The room may be gone | The 30-second margin blocks late starts. A refused hold voids the authorization. |
| The capture fails after the confirmation | The room is booked and unpaid | Retry, ask for another card, then cancel under the policy |
| The user cancels while we confirm | Two actions compete | Save `cancel_requested`, wait for the result, then cancel if it was booked |
| The cache is empty | Search shows no offers | Reload it from the `availability` table |
| The database primary fails | Bookings stop for a short time | Promote the synchronous replica, then let workers resume open attempts |
| A supplier sends wrong data, such as a price of 0 | Bad offers appear | Reject values outside set limits and alert |

**Counts that must be zero:**

- confirmed bookings without a supplier confirmation number
- booking attempts of one user action that have two supplier bookings
- captured payments without a confirmed booking after one hour
- nights of our own rooms where `booked` is above `capacity`

**Health metrics:** For each supplier, I would watch error rate, response time, breaker state and remaining request budget. I would also watch the age of the oldest open attempt, the size of `NEEDS_REVIEW` and the lag of inventory updates.

**The best measure of freshness:** I would track how often a supplier refuses a room that our page had offered, split by supplier and by the age of the data. That rate shows whether a faster refresh is worth its cost.

**Tests before launch:** I would build a fake supplier that can delay replies, drop them after booking, send repeated events and change prices. Then I would kill our workers at each step and check that each user action still ends with at most one supplier booking.

## **Follow-ups:**

1. **When do you use the cache, and when do you call live?** Use the cache for search. Call live on the hotel page and at the hold. Let the supplier's booking call decide.
2. **What are the states?** The stored states are holding, held, confirming, confirmed, failed, expired, cancelling, cancelled and needs review. The state table lists each trigger and cleanup.
3. **Expiry column or Redis lock?** Use the column for our own rooms, because the check and the sale then share one transaction. Neither one binds an outside supplier.
4. **What if the call times out?** Keep the booking pending. Retry with the same key, or look it up by reference.
5. **What about the luxury suite?** Put a waiting queue in front and admit a few users at a time. The supplier still picks the winner.
6. **How do the entities relate?** A hotel has room types, a room type has rate plans, and a rate plan has one availability row per night. A booking points to a quote and has one or more supplier attempts.
7. **Which stores do you use?** PostgreSQL holds bookings. A search index and a memory cache serve search. They follow the inventory updates, and they may lag.
8. **What is synchronous?** The hold and the first 8 seconds of the confirm step are. Capture, email, refresh, retries and reconciliation run in the background.
9. **Which location index do you use?** Use geohash cells that cover the circle, followed by an exact distance filter. S2 is the better choice when even cell sizes matter.
10. **What if the supplier has no idempotency key?** Look up by our reference and wait out the processing time before a second request. If there is no lookup, do not retry automatically.
11. **What if the hold expires during payment?** Start the confirm step only with at least 30 seconds left. If the supplier still refuses, void the authorization and show other rooms.
12. **What if only two of three rooms succeed?** Prefer one call for all rooms or hold them all first. Otherwise cancel the two, and offer this only on rates with free cancellation.
13. **What if two suppliers list the same hotel?** Map both to one hotel record and compare their offers. Switch suppliers only after a clear refusal.
14. **What if the supplier cancels later?** Treat its message as a hint, fetch the current state, tell the guest at once, and help with another hotel or a refund.

## **What a strong answer shows at each level:**

The source gives no grading guide, so these bars are coaching guidance written for this bank. The process reports say that interviewers want schemas, query paths and failure modes without being asked.

- **Mid level (SDE-2):** The candidate separates search from booking, writes a clear schema early, and checks availability again before the sale. The candidate uses an idempotency key and a hold with an expiry.
- **Senior level:** The candidate treats a timeout as an unknown result and saves the intent before the call. The candidate gives the state machine, exact indexes, a reconciler and a plan for suppliers without holds.
- **Staff level:** The candidate says early what cannot be guaranteed and builds the product message around it. The candidate models supplier abilities as data, sets request budgets, defines counts that must be zero, and names what to build first.

**What I would build first:** I would launch with one supplier that supports holds and idempotency keys. The first version has cached search, the live check, the booking states and the reconciler. The waiting queue, several suppliers per hotel and our own managed rooms come later.

**Common mistakes:**

- The candidate locks the room in Redis and claims that double booking is now impossible.
- The candidate marks a booking as failed after a timeout and then tries another supplier.
- The candidate calls the supplier inside an open database transaction, which holds locks for seconds.
- The candidate stores one "available" flag per room and forgets that availability depends on the night.
- The candidate calls every supplier live for each search.
- The candidate searches one geohash cell and misses hotels across the border.
