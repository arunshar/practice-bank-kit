# h051: Design a home booking system (answer)

**Short answer:** Keep one row for each home and night in a relational database that is sharded by home. A hold is one transaction that takes every night of the stay or none of them. Search runs on a separate index that may be a few seconds old, because the hold makes the real decision. Payment uses its own state and an idempotency key, so an expiry or a retry cannot cause a double booking or a double charge.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on scale, 10 on the API and data model, 10 on the architecture, 20 on deep dives and 10 on the read path. Protect the last 10 minutes, because the reports say that the round often ends on pagination and indexes. Airbnb interviewers are reported to set the requirements and steer, so follow their lead when it differs from this plan.

## **Clarify:**

I would ask these questions and state the default that I use.

- **Unit:** Is a listing one whole home, or can it have several identical rooms? I assume one home, so a night has one unit.
- **Booking mode:** Does the host approve requests? I assume instant booking.
- **Hold:** Is 10 minutes fixed? I assume yes, with no extension.
- **Freshness:** How old may search results be? I assume about 10 seconds.
- **Payment:** Is there an outside provider with authorize and capture? I assume yes.
- **Cancellation:** What is the refund rule? I assume that the booking stores a copy of its policy.

**Invariants:** I would write these on the board first.

1. One home on one night belongs to at most one booking.
2. A stay is held completely or not at all.
3. A guest without a booking never ends with a completed charge.
4. A retry never creates a second hold, charge or refund.

**Priority under failure:** Booking prefers correctness and refuses a request when the primary database is unreachable. Search prefers availability and shows older results.

## **Scale:**

All inputs are assumptions for sizing. They are 8 million homes, 365 nights, 1 million confirmed bookings per day, 4 nights per stay, 3 holds and 200 searches per confirmed booking, and a peak of 10 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Confirmed bookings | 1M / 86,400 s | about 12 per second, 120 at peak |
| Holds | 3 x 12 | about 35 per second, 350 at peak |
| Night rows changed by holds | 350 x 4 | 1,400 per second at peak |
| Searches | 200M / 86,400 s | about 2,300 per second, 23,000 at peak |
| Inventory rows | 8M x 365 | 2.92 billion |
| Inventory size | 2.92B x 100 bytes | about 292 GB before indexes |
| Per primary | 292 GB / 8 primaries | about 37 GB |
| Availability as bits | 365 bits = 46 bytes, x 8M | about 370 MB |
| Search documents | 8M x 2 KB | 16 GB per copy |

These numbers lead to three conclusions.

1. Booking traffic is small. The hard part is correctness when requests collide on one home.
2. Search has far more traffic than booking, so it needs its own read path that can add copies.
3. Availability for every home fits in memory on one machine, so a fast availability check for search is cheap.

## **API:**

```text
GET  /search?bbox=..&check_in=..&check_out=..&guests=..&cursor=..
     -> {homes: [...20], next_cursor}

GET  /homes/{listing_id}/calendar?from=..&to=..

POST /bookings                      header: Idempotency-Key
     {listing_id, check_in, check_out, guests}
     -> 201 {booking_id, status: HELD, expires_at, total_price}
     -> 409 {reason: DATES_TAKEN}

POST /bookings/{booking_id}/pay     header: Idempotency-Key
     {payment_method_token}
     -> 202 {status: PAYMENT_PENDING}
     -> 410 the hold has expired

GET    /bookings/{booking_id}       -> current status
DELETE /bookings/{booking_id}/hold  release early
POST   /bookings/{booking_id}/cancel -> {refund_amount, refund_status}
```

- The server takes the guest from the session and the price from its own quote. It never trusts the request body for either.
- Payment returns 202 because the provider can be slow or can ask the guest for an extra check.
- `booking_id` contains the shard number, so every call by booking id reaches the right shard directly.

## **Data model:**

I use a relational database sharded by `listing_id`. All nights of one home are on one shard, so a stay of any length needs only a local transaction.

```text
calendar_night   PK (listing_id, night)
                 status      AVAILABLE | HELD | PAYMENT_PENDING | BOOKED | BLOCKED
                 booking_id  null when AVAILABLE or BLOCKED
                 hold_expires_at
                 price

booking          PK (listing_id, booking_id)
                 guest_id, check_in, check_out, guests
                 total_price, policy_copy, expires_at
                 status      HELD | PAYMENT_PENDING | CONFIRMED
                             | EXPIRED | RELEASED | PAYMENT_FAILED | CANCELLED
                 UNIQUE (listing_id, guest_id, idempotency_key)

payment_attempt  PK (listing_id, booking_id, attempt_no)
                 provider_ref, status
                 at most one open attempt per booking (partial unique index)

refund           PK (listing_id, refund_id)
                 booking_id, amount, status

outbox           PK (shard_id, seq)
                 listing_id, listing_version, payload
```

A `booking` row with the status `HELD` is the hold record, so I do not need a separate `BookingHold` table. The primary key on `calendar_night` gives each night one row with one `booking_id`. Two bookings therefore cannot both own a night.

The `listing` table lives on the same shard. It holds the location cell, the active flag, a base price for sorting, the guest limit, the minimum stay and a `calendar_version`. Every calendar change raises that version.

```text
             hold                 pay                      authorized
AVAILABLE ---------> HELD -----------------> PAYMENT_PENDING ---------> BOOKED
    ^                  |                           |                      |
    +-- expired or ----+                           |                      |
    |   released                                   |                      |
    +------- failed, and the hold time is over ----+                      |
    +------------------------- cancelled ---------------------------------+
```

A clear decline before `hold_expires_at` moves the nights from `PAYMENT_PENDING` back to `HELD` with the same expiry time. The guest can then try another card, and the retry does not extend the hold.

## **Architecture:**

```text
                       guests and hosts
                              |
                 CDN / nearest region gateway
                 /                          \
        READ PATH (every region)      WRITE PATH (home region of the listing)
                |                              |
         Search service                 Booking service
          |          |                         |
   Search index   Availability         Inventory database
   (geo + dates)  cache (bits)         (sharded by listing_id,
          ^          ^                  primary + sync replica)
          |          |                    |            |
          +-- Indexer <-- event log <-- outbox     Expiry sweeper
                              |
                  +-----------+-----------+
                  |                       |
            Payment worker          Email, host calendar,
                  |                 analytics
           Payment provider
                  ^
             Reconciler (settles unknown payment results)
```

**Booking path:**

1. The guest searches. The search service reads the index in the nearest region.
2. Before it returns a page, the service checks the 20 homes against the availability cache and drops the ones that were just taken.
3. The guest starts checkout. The booking service holds all nights in one transaction on the primary.
4. The guest pays. The nights move to `PAYMENT_PENDING`, and the worker authorizes the card.
5. One transaction marks the nights as `BOOKED` and the booking as `CONFIRMED`. The worker then captures the money.
6. The outbox sends the change to the index, the cache and the email service.

## **Deep dives:**

### 1. The race on one home and night

This is the center of the question, so I would write the SQL.

```sql
BEGIN;
SET LOCAL lock_timeout = '200ms';

-- A retry with the same key inserts no row. Then ROLLBACK and return
-- the booking that already exists.
INSERT INTO booking (listing_id, booking_id, guest_id, idempotency_key,
                     check_in, check_out, status, expires_at, ...)
VALUES (...)
ON CONFLICT (listing_id, guest_id, idempotency_key) DO NOTHING;

WITH free AS (
  SELECT night FROM calendar_night
   WHERE listing_id = :l AND night >= :check_in AND night < :check_out
     AND (status = 'AVAILABLE'
          OR (status = 'HELD' AND hold_expires_at < now()))
   ORDER BY night
   FOR UPDATE
)
UPDATE calendar_night c
   SET status = 'HELD', booking_id = :b,
       hold_expires_at = now() + interval '10 minutes'
  FROM free
 WHERE c.listing_id = :l AND c.night = free.night;

-- The affected row count must equal check_out - check_in.
-- If it is lower, ROLLBACK and return 409.

-- The listing row is always locked last, so this adds no deadlock.
UPDATE listing SET calendar_version = calendar_version + 1
 WHERE listing_id = :l;

INSERT INTO outbox (...);   -- carries the new calendar_version
COMMIT;
```

**Why exactly one guest wins:** Suppose that A wants the nights 1 to 5 and B wants 3 to 7. Both lock nights in date order. If B locks night 3 first, A waits there. B commits, A checks the row again and sees that it is taken. A's count is then too low, so A rolls back. This second check happens at the `READ COMMITTED` level in PostgreSQL. At `REPEATABLE READ` or above, A gets a serialization error, and the service must retry it.

**Why the order matters:** Without `ORDER BY night`, A could hold night 3 while B holds night 4, and each would wait for the other. That is a deadlock. One fixed order prevents it. Payment, expiry, cancellation and host edits use the same order.

**Why I do not use `SKIP LOCKED` here:** It fails faster, but two overlapping requests can each skip a night that the other holds. Both would then be refused while the home stays free. A short wait gives one winner, and the 200 ms limit keeps a queue from using up the connections.

**Expired holds:** The query treats an expired hold as free, so nights return on time even when the sweeper is late. The sweeper only cleans up. It frees a row only if the row still carries the old `booking_id`, is still `HELD` and has expired. It therefore cannot free a night that a new guest has taken or that has moved to payment. It also marks a `HELD` booking as `EXPIRED` once its own `expires_at` has passed, because a new guest may already own the nights.

**Host edits:** When a host blocks dates, the same kind of conditional update runs. The first commit wins. A host cannot silently block a night that is held or booked.

### 2. Lock choices

| Choice | How it works | Problem | Verdict |
|---|---|---|---|
| Conditional update with row locks | The database checks the status and counts rows | Every attempt reaches the primary | My choice |
| Optimistic version | Read `calendar_version`, then write only if it is unchanged | Any edit to the home causes a retry, even on other dates | Good when conflicts are rare |
| Range exclusion constraint | The database rejects overlapping date ranges in the booking table | The rule cannot use the current time, so expired holds must be removed first | A good second choice |
| Redis lease with a TTL | `SET key value NX PX 600000` for each night | A failover can lose the lease, and a slow holder can write after expiry | Use only as a filter in front |

The Redis lease looks attractive because expiry is automatic. It cannot be the only guard, because the database must reject a late writer itself. In this design the `booking_id` and status check does that. At 350 holds per second at peak, I would leave Redis out of the booking path and add it only if a load test showed a need.

### 3. A stay over several nights without a transaction

Sharding by `listing_id` makes this problem go away, and I would say so first. If the store has no transaction over several rows, I would use a saga.

1. Write the booking record as `HELD` with an expiry.
2. Take the nights in date order. Each step is a conditional write that sets `booking_id` and the expiry.
3. If a step fails, release every night that still carries this `booking_id`, and return 409.
4. Confirm by changing the one booking record to `CONFIRMED`, only if it is not `EXPIRED`. That single write is the commit point.
5. A guest who finds an expired night must first change the old booking record from `HELD` to `EXPIRED` with a conditional write. Only then may the guest take the night.

A night then counts as sold when its booking record is confirmed. A crash in the middle of step 2 is safe, because the nights expire. Step 5 matters because a late confirm and a new hold could otherwise both succeed. Both now compete for one record, so only one of them wins. The cost is that other guests can briefly see nights as taken by a stay that later fails.

### 4. Payment, expiry and idempotency

**Expiry during payment:** The pay call changes the nights from `HELD` to `PAYMENT_PENDING`. It does so only if the `booking_id` matches, the hold has not expired, and the row count equals the number of nights. Normal expiry ignores `PAYMENT_PENDING`, so nobody can take the nights while the card is being checked.

**Order of steps:** The worker authorizes the card, commits the booking, and then captures the money. An authorization only reserves money. If the booking cannot be committed, the worker voids it and the guest never pays. If the capture fails after the commit, the worker retries it with the same key. A permanent refusal goes back to the guest for another card, and the booking is cancelled if none works.

**Idempotency key:** The source suggests `idempotency_key = booking_id`. That stops a double charge when one request is retried. It has a gap, because a guest whose first card is declined needs a second attempt, and the provider may replay the old decline for the same key. I use `booking_id:attempt_no`. A second attempt needs a live hold, so it must start before the hold expires. The one exception is a confirmed booking whose capture was refused, because that booking already owns its nights. The database allows only one open attempt per booking, and a new attempt starts only after the last one has clearly failed. A refund uses its own `refund_id`.

**Unknown result:** A timeout does not say whether the authorization happened. The reconciler asks the provider by key. It confirms the booking if the authorization exists. Otherwise it voids the attempt, waits for proof, and then frees the nights. The home may stay blocked for a few minutes, which is better than a double booking.

### 5. Cancellation and refund

One transaction does four things. It marks the booking `CANCELLED`, frees the future nights that carry this `booking_id`, writes a `refund` row and writes an outbox row. The amount comes from the policy copy in the booking. If the money has not been captured yet, the worker captures only the part that the policy keeps, or voids the authorization.

A worker then sends the refund with `refund_id` as the key and retries until the provider accepts it. The nights go back on sale immediately, because the refund does not depend on them. When a host cancels, the guest gets the full amount and the nights become `BLOCKED`, so the host cannot resell them at a higher price without a review.

### 6. The search index

Each home is one document with its location, guest limit, price, ranking signals and a list of `unavailable_nights`.

- **Location:** The document stores geohash cells. A map view becomes a small set of cells, and an exact distance or box check removes extra homes at the edges.
- **Dates:** The query excludes every home that has a value of `unavailable_nights` in `[check_in, check_out)`. One range condition covers the whole stay. The source describes the same idea as an inverted index in date buckets.
- **Guests:** The query keeps homes where `max_guests >= guests`.

**Updates:** The indexer reads the outbox events and applies an event only if its `calendar_version` is newer. Late or repeated events do no harm.

**Holds in search:** I publish bookings, blocks and cancellations to the index. I send holds only to the small availability cache, because most holds end within 10 minutes and would cause many index writes. The check of 20 homes before each page hides most held homes. If a guest still opens one, the hold returns 409 and the page suggests similar homes.

### 7. Pagination and relational indexes

The reports say that candidates lose points here, so I would answer precisely.

**Why offset is slow:** `OFFSET 10000 LIMIT 20` reads 10,020 rows and throws away 10,000. It also repeats or skips homes when rows change between pages.

**Keyset pagination:** The client sends back the sort values of the last row, and the database seeks straight to that point.

```sql
SELECT listing_id, price
  FROM listing l
 WHERE l.geo_cell = :cell
   AND l.active
   AND l.max_guests >= :guests
   AND (l.price, l.listing_id) > (:last_price, :last_id)
   AND NOT EXISTS (
        SELECT 1 FROM calendar_night c
         WHERE c.listing_id = l.listing_id
           AND c.night >= :check_in AND c.night < :check_out
           AND (c.status IN ('BOOKED', 'BLOCKED', 'PAYMENT_PENDING')
                OR (c.status = 'HELD' AND c.hold_expires_at >= now())))
 ORDER BY l.price, l.listing_id
 LIMIT 20;
```

- **Tie-breaker:** `listing_id` makes the order unique. Without it, homes with equal prices can be lost between pages.
- **Cursor:** The cursor is an opaque signed string with the last sort values and a hash of the filters. A changed filter starts again at page one.
- **Limits:** Keyset paging cannot jump to page 50. That is fine for a scrolling list.

**Indexes:**

| Index | Serves |
|---|---|
| `listing (geo_cell, price, listing_id) INCLUDE (max_guests) WHERE active` | The location filter, the sort and the cursor |
| `calendar_night (listing_id, night)`, the primary key | The date check for one home, and the hold |
| `calendar_night (hold_expires_at) WHERE status = 'HELD'` | The sweeper |
| `booking (listing_id, check_in)` | The host's list of upcoming stays |

- **Column order:** Columns with an equality test go first, and then the sort columns. `geo_cell` is an equality test and `price` is the sort. `max_guests` is a second range, so the index cannot seek on it. I include it so that the check needs no extra table read.
- **Location before dates:** A map area cuts 8 million homes to a few thousand. A date filter alone keeps most homes, so it is a poor first step.
- **Several cells:** A map view covers several cells, and one index scan over them is not in price order. I read the first 20 rows from each cell with the same cursor and merge them.

**Where this query runs:** Homes are sharded by `listing_id`, so a location search in the database would have to ask every shard. That is the reason for the separate search index. The relational version is right for a smaller system, and an interviewer may ask for it directly.

**Paging in the index:** The same idea applies with the sort key `(rank_score, listing_id)`. Scores can change between pages, so I fix the ranking version and use an index snapshot for a few minutes. The client also removes repeated homes.

### 8. Popular homes and festival weekends

- **One popular home:** Only one guest can win, so more servers do not help that row. Suppose 5,000 guests try in one minute, which is about 83 attempts per second. If each lock lasts 5 ms, the row can serve about 200 per second. The waits stay short, and most losers fail as soon as they see the status.
- **More pressure:** If attempts grow far beyond that, I cache "held until 12:10" for the home and refuse requests before they reach the database. A stale entry can only cause a wrong refusal for a short time. It cannot cause a double booking.
- **Optimistic concurrency:** The source suggests sharding by listing plus optimistic concurrency for these bursts. The conditional update already has the useful part, because it writes only if the status is unchanged. A version check for the whole home would add retries for guests who want different dates.
- **One popular city:** Hashing by `listing_id` spreads the homes of a city over all shards. Sharding by city would send the whole festival to one machine.
- **Unfair holds:** A guest can have 3 active holds at most, and the gateway limits requests by account and device. The guest's holds are on different shards, so a small counter service with an expiry enforces this limit. It may be slightly wrong, and that does not affect correctness.

### 9. Many regions

Each home has one home region for writes, chosen by its location. The search index, the cache and the photos are copied to every region. A guest in Tokyo who books a home in Paris searches locally, and only the hold and the payment call travel to Europe. That adds a few hundred milliseconds to a rare action.

After a write, the booking page reads from the primary until the local copy has caught up. The guest therefore always sees the new booking. I would not accept writes for one home in two regions, because each hold would then need agreement between regions.

## **Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Inventory shape | One row per night | 2.92 billion rows, mostly `AVAILABLE` | Store only taken nights and let the primary key reject a second insert |
| Hold authority | The database | Each attempt is a database write | Add a cache filter when a load test shows a need |
| Search freshness | About 10 seconds old | Some guests see a 409 | Publish holds to the index for very busy areas |
| Shard key | `listing_id` | "My trips" needs a copy by guest | Keep it, and build the guest view from the event log |
| Payment | Authorize, confirm, capture | More states and a reconciler | Use one charge and refund on failure if the provider lacks authorize |
| Hold time | 10 minutes | Unpaid nights stay off sale | Adjust it from the measured checkout time |
| Write region | One per home | Distant guests wait slightly longer | Keep it, because bookings are rare |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A shard primary fails | Bookings stop for that share of homes | Promote the synchronous replica, so committed holds survive |
| The booking server crashes in a transaction | The transaction rolls back | The client retries with the same key |
| The payment provider is down | Nights build up in `PAYMENT_PENDING` | Stop new payments, show a clear message, and let the reconciler settle the rest |
| The payment result is unknown | The guest sees a pending booking | The reconciler settles it by key |
| The indexer falls behind | More 409 responses | Alert on lag. Bookings stay correct. |
| The sweeper stops | Old holds look taken in the calendar view | New holds still work, because they check the expiry themselves |
| An event arrives twice | A consumer repeats work | Consumers compare `calendar_version` or `booking_id` |

**Correctness alerts:** Each of these counts must be zero, and any other value pages a person.

- confirmed bookings that share a home and a night
- confirmed bookings whose night rows do not match the dates
- captured payments after 15 minutes whose booking is neither `CONFIRMED` nor `CANCELLED`
- confirmed bookings without a captured payment after one hour
- cancelled bookings with a refund that is still open after one day

**Health metrics:** I would watch hold latency at the 50th and 99th percentiles, the 409 rate, lock timeouts, indexer lag, the age of the oldest `PAYMENT_PENDING` night, and search latency by region.

**Product metrics:** I would watch the share of searches that lead to a hold, the share of holds that end in a booking, and the share of holds that expire.

**Test before launch:** I would send 1,000 parallel requests with random overlapping dates to one home and kill the primary during the run. Then I would check that no two live or confirmed bookings overlap. Checking the night rows alone is not enough, because each row can store only one owner.

## **Follow-ups:**

1. **How does the read path scale?** Search uses its own index with copies in each region, and photos come from the CDN. The database primary serves only holds, payments and cancellations. More search traffic means more index copies.
2. **How do you page efficiently?** Use a keyset cursor on `(sort value, listing_id)`. The cost of page 500 is the same as the cost of page 1.
3. **Which indexes serve the filters?** Use `(geo_cell, price, listing_id)` for location and order, and the primary key `(listing_id, night)` for dates. Filter by location first, because it removes the most homes.
4. **What is the atomic update?** Lock the free nights in date order, set them to `HELD`, and compare the row count with the number of nights.
5. **What if there are no transactions over several rows?** Use a saga with conditional writes in date order, release on the first failure, and make the booking record the commit point.
6. **How does the idempotency key work?** The provider returns the first result for a repeated key. I add an attempt number, so a second card works.
7. **What about a festival weekend?** Shard by home to spread the city, fail fast on taken nights, and add a cache filter for the most popular homes.
8. **What if the hold expires during payment?** The nights are already in `PAYMENT_PENDING`, and expiry does not touch that state.
9. **What if the provider times out?** Keep the nights blocked, look up the payment by its key, and free them only after a confirmed void.
10. **Why is a Redis lock not enough?** It can be lost in a failover, and it cannot stop a late writer. The database must check ownership when it writes.
11. **What if a second card is used?** It becomes attempt 2 with a new key, after attempt 1 has clearly failed. The nights return to `HELD` until the original expiry, so the guest keeps them while trying again.
12. **What if a host blocks dates at the same time?** Both use the same row locks. The first commit wins, and the other side gets a clear refusal.

## **What a strong answer shows at each level:**

The source gives no grading guide for this question, so these bars are coaching guidance written for this bank. Reports about the process say that G7 and above get one design round, and that G9 and above get a second, more open one.

- **Mid level:** The candidate models one row per home and night, writes a correct conditional update, and handles expiry. The candidate separates search from booking and knows that search can be old.
- **Senior level:** The candidate explains lock order and the deadlock, protects the payment window, and settles unknown payment results without a prompt. The candidate gives exact composite indexes and a keyset query with a tie-breaker.
- **Staff level:** The candidate picks the riskiest parts early and spends the time there. The candidate chooses the shard key from the workload, explains the region plan, defines correctness checks, and says what to build first and what to leave out.

**Common mistakes:**

- The candidate checks availability first and writes later, with no lock or condition between the two steps.
- The candidate uses a Redis lock as the only guard.
- The candidate updates the nights and forgets to compare the row count, so a partial stay is booked.
- The candidate charges the card before the nights are secured.
- The candidate answers the pagination question with `OFFSET`.
- The candidate says that sharding fixes one popular home. It spreads many homes, but one home still has one row per night.
