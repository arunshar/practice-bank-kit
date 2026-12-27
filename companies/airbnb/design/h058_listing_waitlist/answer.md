# h058: Design a waitlist for listings, design answer

**Main idea:** Treat an opening as a series of short exclusive offers. The database picks the next guest in priority order, the booking system holds the nights for that guest, and only then does a message go out. Priority is enforced by the order of the holds, so late or reordered messages cannot break it.

**Plan for 45 minutes:** Spend 6 minutes on scope, 4 on arithmetic, 6 on the API, 8 on the schema, and 8 on the diagram and main flow. Use 10 minutes for deep dives, and keep 3 for failures and questions.

**Clarify:**

I would ask these questions first. The source answers none of them, so each one has a stated default.

| Question | Default choice |
|---|---|
| Does a guest wait for a listing or for exact dates? | One listing and one exact stay |
| What does priority mean? | Policy tier, then join time, then entry ID |
| Do we alert everyone or offer to one guest at a time? | One exclusive offer at a time for each night |
| Can the booking system hold nights? | Yes, with an expiry time. I also give a fallback. |
| What happens if nobody accepts? | The nights go on public sale after a capped period |
| Do we charge people who join? | No |

**Requirements:** A guest can join, leave, see their entries, and accept or decline an offer. An opening reaches the first eligible guest within 10 seconds at p99, measured up to the handoff to the notification platform.

**Invariants:** I would write these three on the board.

1. A night has at most one live hold or booking. The booking system enforces this.
2. A guest gets at most one offer for a given opening. A unique key enforces this.
3. No guest gets an offer while a higher-priority eligible guest still needs one of the same nights.

**Scale:**

All inputs are my assumptions. I would confirm them and then compute.

| Quantity | Arithmetic | Result |
|---|---|---|
| Joins | 1 million per day / 86,400 | 12 per second, or about 120 at a 10x peak |
| Active entries | 1 million per day x 45 days average life | 45 million |
| Active storage | 45 million x 1 KB with indexes | 45 GB |
| One year of entries | 1 million x 365 x 1 KB | 365 GB |
| Openings | 300,000 per day / 86,400 | 3.5 per second |
| Openings with a match | 20% of 300,000 | 60,000 per day, or 0.7 per second |
| Offers | 60,000 x 2.5 offers each | 150,000 per day, or 1.7 per second |
| Offer messages | 150,000 x 3 channels | 450,000 per day, or 5 per second |
| Final alerts | 30,000 openings x 20 guests x 2 channels | 1.2 million per day, or 14 per second |
| Status reads | 5 million per day / 86,400 | 58 per second, or 580 at a 10x peak |

**Storm case:** Suppose bad weather causes 50,000 cancellations in 10 minutes. That is 83 openings per second, and about 17 per second have a waiting guest. This is still a small load.

**What the numbers say:** Average load fits on one relational primary with replicas. The hard parts are correct ordering, races with booking, and one very popular listing. I would not start with a sharded store.

**API:**

Guest calls take the user from the login session and never from the body.

```text
POST   /v1/listings/{listing_id}/waitlist-entries
       Idempotency-Key: <uuid>
       { check_in, check_out, guests }
       201 { entry_id, status: "WAITING", joined_at }
       409 BOOKABLE_NOW    the stay is free, so send the guest to booking
       409 ALREADY_WAITING returns the existing entry_id

GET    /v1/me/waitlist-entries?status=&cursor=
DELETE /v1/waitlist-entries/{entry_id}          204, safe to repeat
POST   /v1/waitlist-entries/{entry_id}/resume   leaves the PAUSED state

GET    /v1/waitlist-offers/{offer_id}
       { stay, status, expires_at, price }
POST   /v1/waitlist-offers/{offer_id}/accept
       200 { checkout_url }   410 OFFER_EXPIRED
POST   /v1/waitlist-offers/{offer_id}/decline   204
```

Accept opens checkout. It does not mean that the guest has a booking, and the page must say so.

**Calls to the booking system:**

```text
getNights(listing_id, from, to)       -> state per night, version
claimOpening(opening_id, until)       -> keeps opened nights off public sale
releaseOpening(opening_id)            -> puts unheld nights on public sale
placeHold(key=offer_id, listing_id, stay, user_id, expires_at)
                                      -> HELD hold_id, or CONFLICT
releaseHold(hold_id)                  -> RELEASED, BOOKED, or CHECKOUT_UNTIL t
```

**Events:** The service consumes `NightsOpened { opening_id, listing_id, start, end }` and `BookingConfirmed { hold_id, user_id, stay }`. It produces `OfferCreated`, `OfferExpired` and `NightsPublicAlert`. All of them use `listing_id` as the partition key.

**Data model:**

Nights are dates in the listing's local calendar. A stay is the half-open range from check-in to check-out, so a guest leaving on the 12th does not conflict with one arriving on the 12th. All timestamps are in UTC.

```sql
CREATE TABLE waitlist_entry (
  entry_id     BIGINT PRIMARY KEY,
  listing_id   BIGINT NOT NULL,
  user_id      BIGINT NOT NULL,
  check_in     DATE NOT NULL,
  check_out    DATE NOT NULL,
  guests       SMALLINT NOT NULL,
  tier         SMALLINT NOT NULL DEFAULT 0,   -- fixed at join time
  joined_at    TIMESTAMPTZ NOT NULL,          -- server clock
  status       TEXT NOT NULL,
  missed_count SMALLINT NOT NULL DEFAULT 0,
  CHECK (check_out > check_in)
);
-- one live entry per guest and stay
CREATE UNIQUE INDEX ON waitlist_entry
  (listing_id, user_id, check_in, check_out)
  WHERE status IN ('WAITING','OFFERED','PAUSED');
-- read a listing's line in priority order
CREATE INDEX ON waitlist_entry
  (listing_id, tier DESC, joined_at, entry_id)
  WHERE status = 'WAITING';
CREATE INDEX ON waitlist_entry (user_id, joined_at DESC);

CREATE TABLE waitlist_line (        -- one row per listing, used as the lock
  listing_id   BIGINT PRIMARY KEY,
  active_count INT NOT NULL
);

CREATE TABLE opening (
  opening_id     BIGINT PRIMARY KEY,   -- comes from the booking event
  listing_id     BIGINT NOT NULL,
  start_night    DATE NOT NULL,
  end_night      DATE NOT NULL,        -- exclusive
  window_ends_at TIMESTAMPTZ NOT NULL,
  status         TEXT NOT NULL         -- OPEN, RELEASED
);

CREATE TABLE offer (
  offer_id   BIGINT PRIMARY KEY,
  opening_id BIGINT NOT NULL,
  entry_id   BIGINT NOT NULL,
  hold_id    BIGINT,
  status     TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  UNIQUE (opening_id, entry_id)
);
CREATE UNIQUE INDEX ON offer (entry_id)
  WHERE status IN ('PLACING','ACTIVE');
CREATE INDEX ON offer (status, expires_at);

CREATE TABLE outbox (
  event_id BIGINT PRIMARY KEY, listing_id BIGINT, type TEXT,
  payload JSONB, created_at TIMESTAMPTZ, sent_at TIMESTAMPTZ
);
```

**States:**

```text
Entry:  WAITING -> OFFERED -> BOOKED
           ^          |
           +----------+  decline, expiry, or failed hold
        WAITING -> PAUSED     after two missed offers in a row
        any live state -> LEFT (guest leaves) or LAPSED (check-in passed)

Offer:  PLACING -> ACTIVE -> BOOKED | DECLINED | EXPIRED
        PLACING -> FAILED     the booking system refused the hold
```

**Why entries and offers are separate:** An entry can receive several offers over its life. One row for both would lose that history and would make the duplicate rule hard to express.

**Why there is no stored position:** A position column would need an update to every later row each time someone leaves. The index already gives the order.

**Architecture:**

```text
 Guest app                                   Booking system
    |                                         |          ^
    v                                 NightsOpened       | getNights, claimOpening,
 +--------------+                   BookingConfirmed     | placeHold, releaseHold
 | Waitlist API |                             v          |
 +------+-------+                    +-----------------+ |
        |                            | Event log, keyed| |
        | join, leave, decline       | by listing_id   | |
        v                            +--------+--------+ |
 +--------------+    lock one line            v          |
 | Postgres     |<------------------- +-----------------++
 | entry, offer |                     | Allocator       |
 | opening, line|<--+                 | workers         |
 | outbox       |   |                 +-----------------+
 +------+-------+   |                          ^
        |           +--- Expiry sweeper -------+
        v                every 5 seconds
 +--------------+     +-----------------------+     push, email,
 | Outbox relay |---->| Notification platform |---> in-app
 +--------------+     +-----------------------+
```

**Main flow:**

1. A cancellation frees nights. The booking system sees that the listing has a waitlist, so it keeps those nights off public sale for 2 minutes and emits `NightsOpened`.
2. An allocator worker inserts the `opening` row if it is missing. When an event arrives twice, the worker keeps the existing row and still runs the next steps, because the first worker may have crashed after the insert. Every later step is safe to repeat.
3. The worker calls `claimOpening`, which extends the 2 minutes to the full waitlist period.
4. In one transaction, the worker locks the `waitlist_line` row, picks the eligible guests, and writes `PLACING` offers.
5. After the commit, it calls `placeHold` for each offer, with `offer_id` as the idempotency key.
6. When the hold succeeds, a second transaction sets the offer to `ACTIVE` and writes `OfferCreated` to the outbox.
7. The relay publishes that event, and the notification platform sends it on each allowed channel.
8. The guest pays through normal checkout. `BookingConfirmed` then closes the offer and the entry.
9. If the guest declines or runs out of time, the worker releases the hold and returns to step 4.

**Deep dives:**

### 1. Picking guests in priority order

The worker walks the line from the front and keeps a set of nights that are already spoken for.

```text
allocate(listing):
  nights = booking.getNights(...)            # read before taking the lock
  lock waitlist_line for listing
  open_nights = nights of all OPEN openings on this listing
  reserved = nights of all live offers on this listing
  for entry in WAITING order by tier desc, joined_at, entry_id:
    opening = oldest OPEN opening that the stay touches
              and that has not yet made this entry an offer
    skip if there is no such opening
    skip if any night is booked, blocked by the host,
         or held by a checkout outside the waitlist
    if the stay overlaps reserved:
        add its nights to reserved         # a higher guest still needs them
    else:
        insert offer(PLACING) for opening, set entry OFFERED
        add its nights to reserved
    stop early when every open night is in reserved
```

A night held by a live waitlist offer counts as reserved and not as booked. If B were skipped because A holds night 12, B's other nights would not be reserved, and C could pass B.

**Example:** Guests A, B, C and D want nights 10 to 12, 12 to 14, 14 to 15, and 16 to 17. All of these nights open together. A and D get offers. B is blocked by A on night 12, and B's nights become reserved, so C must wait too.

**The cost of strict order:** Nights 13 to 15 stay idle while A decides. A looser rule would offer C the stay now, but C could then block B after A declines. The prompt asks for priority order, so I choose the strict rule and cap the idle time.

**Several openings:** An offer under one opening can block a guest who matches another. The allocator therefore walks the line once for all `OPEN` openings together, and it runs again whenever any offer ends. A separate walk for each opening would forget the reserved nights of the other walks, and it could break priority order.

### 2. One guest at a time or everyone at once

| Approach | Strength | Weakness |
|---|---|---|
| Alert everyone | It is simple and fills nights fast | The fastest guest wins, so priority means little, and most guests are disappointed |
| One exclusive offer | Priority is real, and the guest has time to decide | Nights can sit idle while a guest ignores the message |
| Waves of guests | It is a middle path and needs no hold | Order is only approximate inside a wave |

I choose exclusive offers for a limited period, followed by a wave alert. The limits depend on how soon the first opened night is:

| Time until the first night | Offer length | Whole period | Most offers in a row |
|---|---|---|---|
| More than 14 days | 4 hours | 12 hours | 3 |
| 2 to 14 days | 1 hour | 6 hours | 6 |
| Less than 2 days | 15 minutes | 1 hour | 4 |

A decline frees the nights at once, so more guests may be reached when people answer quickly. When the period ends, `releaseOpening` puts the nights on public sale. The remaining matching guests then get an alert that clearly says the stay is not reserved. It goes out in waves of 20 every 5 minutes, and it stops when the nights are booked.

These numbers are product choices. I would tune them with an experiment on hosts' idle nights and guests' acceptance rate.

### 3. Notification fan-out

- **Order:** Push and email can arrive in any order. This does no harm during the exclusive period, because the next guest has no offer until the previous one has ended.
- **Outbox:** The offer change and the outbox row commit together. A crash cannot leave an active offer that nobody will ever be told about.
- **Duplicates:** The relay can publish twice, so the key is `offer_id` plus the message type. The platform makes a separate delivery for each channel from it.
- **Stale messages:** The platform gets `expires_at` and drops a message that is past it. The offer page always reads the current state, so an old email shows an expired offer and cannot book.
- **Unreachable guests:** If every channel reports a permanent failure, the worker ends the offer early and moves on. The guest keeps the same place in line.
- **Separate queues:** Offers use the high-priority queue because their time is short. Final alerts use the normal queue, so a large alert cannot delay an offer.

### 4. Races with booking

- **Search takes the nights first:** The 2-minute protection starts inside the booking system, in the same transaction as the cancellation. The waitlist service sets a `has_waitlist` flag on each listing to switch it on.
- **The waitlist service is down:** Nobody calls `claimOpening`, so the 2 minutes run out and the nights go on sale. The host loses 2 minutes and never loses a booking for longer.
- **Payment at the deadline:** The sweeper does not decide from its own clock. It calls `releaseHold`, and the booking system answers. If the answer is `BOOKED`, the offer becomes `BOOKED`. If checkout has started, the hold is extended once by 10 minutes.
- **A guest joins during an opening:** The API checks availability, inserts the entry, and then checks again. If the stay became free in between, it queues an allocator run for that listing.
- **A crash between the commit and `placeHold`:** The offer stays in `PLACING`. The sweeper repeats the call after 30 seconds, and the idempotency key makes this safe.
- **The hold is refused:** Another checkout took a night. The offer becomes `FAILED`, the entry returns to `WAITING`, and the allocator runs again. If that checkout lapses, the booking system emits a new `NightsOpened` with a new ID, so the guest can get a new offer.

### 5. One very popular listing

Suppose 100,000 people wait for one listing during a major event. The number of messages is still small, because only a few exclusive offers fit into the period. These parts need care:

- **Scanning the line:** The worker reads 500 entries at a time in index order and compares each stay with nights held in memory. It stops when every open night is reserved.
- **Joining:** A join does not take the `waitlist_line` lock. The first join creates that row if it is missing. After that an insert is enough, and `active_count` is updated later from events.
- **The final alert:** Telling 100,000 people about one stay is spam. I would stop at 200 guests per opening.
- **Expectations:** Tell guests at join time when the line is long, and suggest similar listings that are free.

### 6. Growing beyond one database

I would partition by a hash of `listing_id`, because every allocation touches one listing. A guest's own list then spans partitions, so I would build a small read table keyed by `user_id` from the event log. At 45 GB of active data, this step can wait. Moving closed entries to cheap storage after 90 days comes first.

**Trade-offs:**

| Decision | Choice | What I give up |
|---|---|---|
| Fairness against filled nights | Strict priority with a time cap | Some nights sit idle for hours |
| Store | Postgres with a lock per listing | Write scale that this load does not need |
| Queue | Database rows are the line, and the log only wakes workers | The simplicity of one queue per listing |
| Timers | A sweep every 5 seconds over an index | Expiry can be about 5 seconds late |
| Authority | The booking system decides ownership | An extra network call for each offer |
| Stay matching | Exact stays only | Guests with flexible dates need several entries |

**Why the line is not a message queue:** Guests leave, dates must be matched, and tiers change the order. A queue supports none of these well. Rows in a database can be searched, updated and audited.

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Allocator worker dies | Its log partition moves to another worker, and repeated work is harmless |
| Event log is delayed | The 2-minute protection ends, and the nights go on sale. Guests then get the plain alert. |
| Booking system is slow | Offers wait in `PLACING`. No message goes out without a hold. |
| Notification platform is down | Outbox rows wait. If a message is not handed off within 2 minutes, the worker extends the offer once by the delay, within the period cap. |
| Sweeper stops | Holds still expire in the booking system, so nights are not lost. Later guests wait until it recovers. |
| An event is lost | An hourly job compares free nights with waiting stays and creates the missing opening |

**Alert on:**

- The p99 time from an opening to the first offer handoff passes 10 seconds.
- The oldest unsent outbox row is older than 60 seconds.
- Offers stay in `PLACING` for more than 2 minutes.
- Offers are more than 1 minute past expiry and still `ACTIVE`.
- The audit job finds any priority violation or two live offers for one night.

**Product metrics:** Track the share of openings booked by a waiting guest, the acceptance rate, the idle hours per opening, and the rate of guests who turn off notifications.

**Abuse and privacy:** Limit each guest to 20 live entries, and rate limit joins. Never show who else is waiting. Tier rules must be written down and reviewed, and they must not use protected traits.

**Follow-ups:**

These answer the practice questions in `question.md`.

1. **One guest or everyone?** I use one exclusive offer at a time, and then a wave alert when the period ends. Deep dive 2 compares the options.
2. **How does order survive out-of-order messages?** The order comes from the holds. The second guest has no offer until the first one ends, so message timing cannot change the winner.
3. **What if the offer expires during payment?** The booking system owns the hold and gives the final answer. A checkout that has started gets one extension of 10 minutes.
4. **What stops search from taking the nights?** The booking system protects them in the same transaction as the cancellation. The protection ends by itself, so a failure in my service cannot lock a listing.
5. **What breaks first with 100,000 people waiting?** The final alert and the guests' expectations break first. The scan is paged and stops early, and the alert is capped.
6. **What about an Experience with 10 seats?** The stay becomes a session ID and a party size, and the opening carries a number of seats. The allocator walks the line and reserves seats until none are left. A party of 4 at the front blocks smaller parties when only 2 seats are open, so I would ask whether strict order still applies. My default is to skip parties that cannot fit, because the blocked seats help nobody.
7. **What position do I show?** A single number misleads, because only guests with overlapping dates compete. I show a band such as "fewer than 10 people ahead of you for these dates". It is computed on request and cached for 5 minutes.
8. **What if booking cannot hold nights?** I send waves in priority order with a head start, for example 5 guests every 10 minutes. The message says that the first to book gets the stay. I would state openly that this gives an advantage and does not guarantee order.

**What a strong answer shows at each level:**

The source gives no level for this question. These bars are this bank's own guidance.

- **Mid-level:** The candidate asks what priority means and separates entries from offers. The API is clear, the index matches the main query, and offers expire. Sending is asynchronous and safe to repeat.
- **Senior:** The candidate also explains that order comes from holds and not from messages. Every race with booking has an owner, and the outbox closes the crash window. The arithmetic shows that load is small, so the design stays simple.
- **Staff:** The candidate also handles overlapping stays and names the cost of strict order to the host. The booking contract fails safe when the waitlist is down. The time limits become an experiment with clear metrics, and there is a path to seats, flexible dates and several units.

**Common mistakes:**

- Designing a general notification system leaves too little time for the waitlist itself.
- Matching only on the listing, without dates, sends guests offers that they cannot use.
- Sending the message before the hold exists promises a stay that may be gone.
- Letting two services each decide who owns a night leads to a double booking.
- Sharding on the first diagram ignores the arithmetic.
