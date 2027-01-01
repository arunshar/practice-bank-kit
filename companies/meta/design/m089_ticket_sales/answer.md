# m089: Ticket purchasing system (answer)

**Short answer:** The database is the only authority on seats. A hold is a conditional update inside one transaction, and it carries an expiry time that every later step checks. A waiting room admits buyers at a rate that the database and the remaining seats can support. Checkout moves the seats into a separate payment state, so an expiring hold cannot take seats away from a buyer whose payment is running.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the API and data model, 10 on the architecture, 15 on two deep dives, and 5 on failures. Spend the deep dives on the hold and the flash sale, because the source names those two areas. The source says that the standard design is only the baseline. A candidate stands out by arguing for the hold lifetime, the retry rules and idempotency.

## **Clarify:**

I would ask these questions and then state the default that I use.

- **Seat type:** Are seats numbered, general admission, or both? I design numbered seats first and add general admission as an extension.
- **Scale:** How large are the biggest event and its crowd? I assume 50,000 seats and 2 million people in the first minute.
- **Hold:** How long is a hold, and may a buyer extend it? I assume 8 minutes with no extension.
- **Limits:** How many tickets may one person buy? I assume 6 per event.
- **Freshness:** May the seat map be slightly old? I assume about 2 seconds is fine, because the hold request makes the real decision.
- **Payment:** Do we use an outside provider? I assume yes, with authorize, capture, void and status calls.

**Functional requirements:** A buyer can search and browse events, view a seat map, hold specific seats, pay, and receive tickets. Unpaid seats return to sale when the hold ends. Search and browsing use a separate read path.

**Invariants:** One seat has at most one valid ticket. A buyer who does not receive tickets is never left with a completed charge. A retry never creates a second hold, charge or order.

**Priority under failure:** The purchase path prefers correctness, so it refuses a sale when it cannot reach the primary database. The browse path prefers availability, so it serves an older map.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average ticket sales | 100M per year / 31.5M seconds | about 3.2 tickets per second |
| Crowd arrival, hot event | 2M people / 60 s | about 33,000 joins per second |
| Orders in the hot event | 50,000 seats / 2.5 per order | 20,000 orders |
| Buyers who can succeed | 20,000 / 2M | 1% of the crowd |
| Queue status checks | 2M people / one check per 10 s | 200,000 requests per second |
| Time to admit the first group | 20,000 shoppers / 200 per second | 100 s |
| Hold attempts in the source, with no waiting room | 100,000 attempts / 10 s | 10,000 per second |
| Hold attempts behind the waiting room | 200 admitted per second x 1.5 tries | 300 transactions per second |
| All write transactions | 300 holds + 200 checkouts + 200 confirmations | about 700 per second at most |
| Seat map reads | 20,000 shoppers / one refresh per 2 s | 10,000 requests per second |
| Full map size | 50,000 seats x 2 bits | 12.5 KB |
| One section of the map | 1,000 seats x 2 bits | 250 bytes |
| Order storage | 100M tickets x 500 bytes | 50 GB per year |

These numbers lead to three conclusions.

1. Storage and average traffic are small. The hard part is contention on one event for a few minutes.
2. About 99% of the crowd cannot buy a ticket. The system should tell them so cheaply, before they reach the database. The figure in the source shows the same thing. Of 100,000 attempts on one event, at most 20,000 orders of average size can succeed.
3. After admission control, one event needs about 700 write transactions per second. I expect one well-sized relational primary to handle that, and I would confirm it with a load test.

## **API:**

```text
GET  /search?q=&city=&from=&to=                 event list from the search index
GET  /events/{event_id}                         event details, cached at the edge
GET  /events/{event_id}/sections/{sec}/seats    seat states and prices, up to 2 s old

POST /events/{event_id}/queue                   -> {queue_ticket, position}
GET  /events/{event_id}/queue/serving           -> {now_serving}   same answer for everyone
POST /events/{event_id}/queue/admit             {queue_ticket} -> {admission_token, expires_at}

POST /holds            headers: Admission-Token, Idempotency-Key
     {event_id, seat_ids[]}
     -> 201 {hold_id, expires_at, total_price}
     -> 409 {unavailable_seat_ids}
DELETE /holds/{hold_id}

POST /holds/{hold_id}/checkout    header: Idempotency-Key
     {payment_method_token}
     -> 202 {order_id, status: PENDING}
     -> 410 the hold has expired
GET  /orders/{order_id}           -> PENDING | CONFIRMED | FAILED
```

- The server takes the user from the session, and it never trusts a user id or price in the body.
- The server sends `expires_at`, and the client only draws a countdown from it.
- Checkout returns 202 because the payment provider may be slow. The client polls the order.

## **Data model:**

I choose a relational database partitioned by `event_id`. All rows for one event live on one partition, so a hold of several seats is a local transaction.

```text
event_seat   PK (event_id, seat_id)
             section, row, number, price_tier
             status            AVAILABLE | HELD | PAYMENT_PENDING | SOLD
             hold_id           null when AVAILABLE
             hold_expires_at
             version           raised by 1 on every change

hold         PK (event_id, hold_id)
             user_id, seat_count, total_price, expires_at
             status            ACTIVE | CHECKING_OUT | CONFIRMED | EXPIRED | RELEASED
             UNIQUE (event_id, user_id, idempotency_key)

orders       PK (event_id, order_id)
             hold_id UNIQUE, user_id, amount
             payment_key, payment_ref
             status            PENDING | CONFIRMED | FAILED

ticket       PK (event_id, ticket_id)
             seat_id, order_id, status VALID | VOID
             UNIQUE (event_id, seat_id) WHERE status = 'VALID'

buyer_limit  PK (event_id, user_id)     tickets_held_or_bought
outbox       PK (event_id, seq)         payload, published_at
```

The partial unique index on `ticket` is the last defense. A bug in the hold code would then cause a failed insert, and it would not create a second valid ticket.

**Seat states:** The source calls these states held, paying, confirmed and released. They match `HELD`, `PAYMENT_PENDING`, `SOLD` and the return to `AVAILABLE`.

```text
             hold                    checkout                   confirm
AVAILABLE ----------> HELD ----------------> PAYMENT_PENDING ----------> SOLD
    ^                  |                            |
    +---- expiry or ---+                            |
    |     release                                   |
    +------------ payment failed or voided ---------+
```

## **Architecture:**

```text
                 clients
                    |
            CDN / edge cache  ---- event pages, section maps, now_serving
                    |
               API gateway  ------ login, rate limits, bot checks
              /     |      \
     Waiting room   |     Seat map service <---- Redis map cache
     (Redis, per    |                                 ^
      event)        |                                 |
              Booking service                         |
           (hold, checkout, confirm)                  |
                    |                                 |
      Relational DB, partitioned by event_id          |
      (primary + synchronous replica)                 |
           |                  |                       |
      Expiry sweeper       Outbox --> event log ------+
                              |            |
                       Payment worker   Ticket delivery, email, analytics
                              |
                       Payment provider
                              ^
                       Reconciler (looks up unknown results)

 Search path, separate from everything above:
 event tables --> change data capture --> Elasticsearch --> search API --> edge cache
```

**Purchase path:**

1. The buyer joins the waiting room and receives a signed queue ticket with a position.
2. The buyer's client reads `now_serving`. When the number passes the position, the client trades the queue ticket for a short admission token.
3. The buyer views a section and sends a hold request. The booking service checks the token and runs one transaction.
4. The buyer checks out. The seats move to `PAYMENT_PENDING`, and an order and an outbox row are written in the same transaction.
5. The payment worker authorizes the card, marks the seats as sold, and then captures the money.
6. Consumers of the event log update the seat map and deliver the tickets.

## **Deep dives:**

### 1. The hold transaction

```sql
BEGIN;
-- Claim the idempotency key first. If no row is inserted, this is a retry,
-- so ROLLBACK and return the hold that already exists.
INSERT INTO hold (...) ON CONFLICT (event_id, user_id, idempotency_key) DO NOTHING;

-- Lock the free seats in a fixed order, and never wait for a locked seat.
SELECT seat_id FROM event_seat
 WHERE event_id = :e AND seat_id = ANY(:seats)
   AND (status = 'AVAILABLE'
        OR (status = 'HELD' AND hold_expires_at < now()))
 ORDER BY seat_id
 FOR UPDATE SKIP LOCKED;
-- :k is the number of different seats, because the API removes duplicates.
-- If fewer than :k rows come back, ROLLBACK and return 409.

UPDATE event_seat
   SET status = 'HELD', hold_id = :h, version = version + 1,
       hold_expires_at = now() + interval '8 minutes'
 WHERE event_id = :e AND seat_id = ANY(:seats);

-- Raise buyer_limit by :k only if the result is at most 6, else ROLLBACK.
INSERT INTO outbox (...);
COMMIT;
```

- **Correctness:** Row locks and the status check make sure that only one transaction can take a seat.
- **Fast failure:** `SKIP LOCKED` means that a losing request returns 409 at once. A long line of waiting requests would use up the connection pool. A request can lose to a transaction that later rolls back, which is acceptable because the buyer can try again.
- **Lazy expiry:** The query treats an expired hold as available. Seats return to sale on time even when the sweeper is late.
- **One clock:** Every expiry check uses the database clock, so clock differences between application servers do not matter.
- **Retries:** The key is claimed before the seats are checked. A retry therefore returns the first hold, and it does not get a 409 caused by the buyer's own seats.

The sweeper runs every few seconds. It marks old holds as `EXPIRED`, frees their seats, lowers `buyer_limit`, and writes an outbox row so the map changes. It changes the hold status with a condition, so each hold is released exactly once. It frees only the seats that still carry the old `hold_id`, so it cannot free a seat that a new buyer has already taken. The old buyer's limit may stay high for a few seconds until the sweeper runs, so that buyer may be refused a new hold for a moment. The limit is never too low.

### 2. Lock choice, and how to defend it against the source view

The source compares three ways to hold a seat and prefers the Redis lock. My design is a fourth way, so I expect a challenge here.

| Method | How it works | Main problem |
|---|---|---|
| Row lock during the whole checkout | A transaction stays open while the buyer decides and pays | It holds a connection for minutes, and carts that lock seats in different orders can deadlock |
| Optimistic check | Read the status and version, then update only if the version is the same | Many buyers lose at the last step under heavy conflict |
| Redis lock with a lifetime | `SET key value NX EX seconds` takes the lock in one atomic step, and it expires alone | It is not the system of record, as the next part explains |
| Hold stored as a state (my choice) | A short transaction writes `HELD` and an expiry time, and then commits | Each hold costs one database write |

**The argument of the source, and my reply:** The source argues against database row locks. A buyer who thinks for minutes keeps a transaction and its connection open, and two such buyers can deadlock. I agree with that. My transaction does not stay open while the buyer thinks. It takes row locks for a few milliseconds, in a fixed order and without waiting, and then the hold lives on as data. So I keep the safety of the database without the long lock.

**When I would accept the Redis lock:** If the interviewer wants it, or if conflict traffic is too high for the database, I put Redis in front and keep the database check behind it. At 10,000 attempts per second with no waiting room, most requests then fail in Redis and never reach the database. A cart with several seats takes all locks in one Lua script:

```lua
-- KEYS: one key per seat, such as seat:{e42}:A12
-- ARGV[1]: hold id, ARGV[2]: lifetime in seconds
for i = 1, #KEYS do
  local owner = redis.call('GET', KEYS[i])
  if owner and owner ~= ARGV[1] then return 0 end
end
for i = 1, #KEYS do
  redis.call('SET', KEYS[i], ARGV[1], 'NX', 'EX', ARGV[2])
end
return 1
```

- Redis runs a script without other commands in between, so the cart gets every seat or none. I have not run this script here.
- All keys of one script must live on one node. The part in braces is a hash tag, and it sends all seats of event `e42` to the same slot.
- The same hold id may call the script again. `NX` leaves an existing key alone, so a retry returns 1 and does not extend the lifetime.
- Release uses a second script that deletes a key only if it still holds the same hold id. A plain `DEL` could remove the lock of the next buyer.

**How a lock with a lifetime fails:** The simple form is `SET seat:{id} {hold_id} NX EX 480` for 8 minutes. It is fast, and the lifetime gives expiry for free. It has these problems as the only guard.

- **Client crash:** A buyer who closes the browser keeps the seat blocked until the lifetime ends. A shorter lifetime with a renewal from the open page returns the seat sooner.
- **Clock skew:** The server that stores the key decides when it expires. An application server with a fast or slow clock can disagree about the remaining time. So no application server may compare its own clock with `expires_at`. A replica that takes over after a failover uses its own clock as well. Schemes that lock on several Redis nodes also assume that the clocks run at nearly the same speed.
- **Lost locks:** Redis replication is asynchronous by default. A failover can lose a lock that a buyer already holds, and a second buyer can then take the same seat.
- **Late holders:** A worker can pause until its lock expires and then write its result. The lock cannot stop that write.

The fix for all of these is a check at the resource. In this design `hold_id` does that job. Checkout and confirmation both run an update of this form and compare the row count with `seat_count`:

```sql
UPDATE event_seat SET status = 'PAYMENT_PENDING', version = version + 1
 WHERE event_id = :e AND hold_id = :h
   AND status = 'HELD' AND hold_expires_at > now();
```

An old hold matches no rows, because the seat now carries a different `hold_id` or an expired time. The service then returns 410 and no payment starts.

Once the database makes this check, the Redis lock only reduces load. At about 700 transactions per second I leave it out. I would add it as a filter in front of the database if load tests showed heavy conflict traffic, and the database check would stay.

### 3. Expiry during payment

A payment may start with 5 seconds left on the hold. If seats could expire at that point, the buyer could be charged for seats that someone else now holds.

The source calls this the classic trap, and it accepts two answers. The first is to extend the lock when the payment starts. The second is to accept the rare case of a buyer who paid and lost the seat, and to refund at once. My design uses a strong form of the first answer, and it keeps the refund for the cases that remain.

1. Checkout moves the seats from `HELD` to `PAYMENT_PENDING` only if the hold is still valid. Normal expiry ignores the new state.
2. The worker **authorizes** the card with `payment_key` as the idempotency key. This reserves money and does not take it.
3. One transaction sets the seats to `SOLD`, creates the tickets and confirms the order.
4. The worker **captures** the money, and it retries with the same key until the provider confirms.
5. If the card is declined, one transaction fails the order and frees the seats. If step 3 fails, the worker voids the authorization.

**Unknown result:** A timeout does not tell us whether the authorization happened. The reconciler looks up the payment by its key. It confirms the order if the authorization exists. Otherwise it cancels the payment, waits for proof of the cancellation, and then frees the seats. A few seats may stay blocked for some minutes, which is better than selling a seat twice.

**With a Redis lock:** Before the service asks the provider for a payment, it runs a script that extends the lifetime only if the key still holds this hold id. If the script finds another owner or no key, the service refuses the payment. The final database update still checks `hold_id`, because the extended lock can run out too. If that update fails after the money was taken, the service refunds automatically and tells the buyer.

**Capture failure:** An authorization can occasionally fail to capture. The order then goes to a small queue for retry, and the last resort is to void the ticket and return the seat to sale.

### 4. Flash sale and the waiting room

- **Joining:** The service gives each person a position with one atomic counter per event. People who arrive before opening time are placed in random order when the sale opens, so a faster network gives no advantage. Later arrivals join at the end.
- **Waiting:** All clients read the same `now_serving` number. The edge caches it for 1 second, so 200,000 checks per second become about one origin request per second for each edge site.
- **Admission:** Two limits apply together. The rate limit is 200 people per second, which protects the database. The second limit keeps shoppers who do not yet hold seats near `available seats / 2.5`, which is 20,000 at the start. More shoppers than that would mostly fight over the same seats.
- **Refill:** The gate admits more people as shoppers leave and as holds expire.
- **Sold out:** The gate closes when no seats are available or held. Until then, waiting people see that remaining tickets depend on expired holds.
- **Isolation:** Large events get their own database partition and their own booking worker pool. A hot event then cannot use up the connections of other events.
- **Warm caches:** Event pages, section maps and the queue page are loaded into the edge and Redis before opening time. Otherwise the first second of the sale would send every miss to the origin.

An admission token names the user and the event, and it expires after 10 minutes. The booking service can verify the signature without a lookup.

### 5. Seat map

Consumers read the outbox events and keep one small bitmap per section in Redis. Each event carries the seat `version`, and the consumer ignores an older one. I do not use the outbox `seq` for this, because two transactions can commit in the opposite order of their sequence numbers. The edge caches each section for 1 second. At 10,000 reads per second and 250 bytes each, the payload is about 2.5 MB per second.

The map may show a seat that was just taken. The hold request then returns 409 with the unavailable seats, and the client marks them and suggests nearby ones.

### 6. General admission and best available

Every buyer now updates one count, so the row becomes hot. If a commit holds the row lock for about 5 ms, one row supports about 200 updates per second.

I split the count into buckets. With 20 buckets, the limit is about 20 x 200 = 4,000 updates per second.

```sql
UPDATE ga_bucket SET available = available - :q
 WHERE event_id = :e AND bucket = :b AND available >= :q;
```

A request starts at a random bucket and tries others when that bucket is short. Near the end, a request may need to combine several buckets in one transaction, always in bucket order. The hold records which buckets it used, so expiry returns the right counts.

**Best available:** The buyer gives a quantity and a price range, and the system picks adjacent seats. The display map is too old for this choice. It may be 2 seconds behind, and at 300 holds per second about 600 requests could pick the same best seats from one old copy.

1. Each section has one picker process with a live bitmap in memory, and it handles one request at a time.
2. The picker looks for enough free neighbors in one row. It prefers a choice that leaves no single free seat, because single seats are hard to sell.
3. It marks the seats in its bitmap and then runs the hold transaction of section 1. If the hold fails, it corrects the bitmap and tries the next group.
4. The database stays the authority. Buyers who choose their own seats do not go through the picker, and a new picker after a crash loads its bitmap from the seat rows.
5. If no row has enough neighbors, the service offers two smaller groups, and the buyer decides.

### 7. Bots and fairness

- The limit of 6 is enforced in the hold transaction through `buyer_limit`. A check in the application alone would allow parallel requests to pass together.
- The gateway limits requests by account, device and network. Risky sessions get an extra challenge before they join the queue.
- Queue tickets are tied to an account, so they cannot be sold or copied.
- **For an MLE candidate:** A bot score can be added at the join step. A rule-based limit is the baseline. Labels come from confirmed abuse and chargebacks, and they arrive late. The score should trigger a challenge first, because blocking a real fan is costly.

### 8. Search and browsing on a separate path

Search must not depend on the booking database, because that database is busiest exactly when most people browse.

1. Event data, such as names, places, dates and price ranges, lives in the event tables.
2. Change data capture reads the database log and sends each change to Elasticsearch. The booking code does not write to two systems.
3. The search API reads only Elasticsearch and the edge cache. It has its own servers, so a sale cannot use up its capacity.
4. The index may be some seconds old. It holds a rough label such as "few left" and never the state of a single seat.

If Elasticsearch fails, the direct link to an event still works. If the booking path fails, people can still find events and read about them.

### 9. When the interviewer changes the scope

One report describes a sudden change: one machine, one school. The wrong reaction is to remove boxes from the big diagram one at a time. I would stop, repeat the new task in one sentence, and start with a clean page.

**One school on one machine:**

- **Size:** 600 seats x 200 bytes = 120 KB. If 600 students press the button within 10 seconds, that is 60 requests per second.
- **Design:** One web process and one relational database run on the same machine. There is no Redis, no queue, no waiting room and no search engine.
- **Simplest correct version:** One table of seats and one transaction per hold. The update sets `HELD` only where the seat is free or the old hold has expired. A single lock around the whole operation would also work. At 2 ms per hold it allows 500 holds per second, which is far above 60.
- **Why a database and not a dictionary in memory:** A restart would lose the holds and sales in memory. The database brings them back from its log.
- **Payment:** One provider call with an idempotency key, or payment at the school office. The seat states do not change.
- **Backup:** A copy of the database file goes to another machine after the sale and once per day.

**Three sizes, in two minutes each:**

| Size | What I add | What breaks first after that |
|---|---|---|
| 1 server | One process and one database with a conditional update | The machine is a single point of failure |
| 10 servers | Stateless servers behind a load balancer, one primary with a synchronous replica, a shared cache for the seat map, and a waiting room for large sales | One hot event saturates the primary |
| Several regions | A home region per event for all writes, local reads and search in every region, and a failover plan per event | Buyers far from the home region see slower holds |

The seat states, the conditional update and the idempotency keys stay the same at every size. Saying this aloud shows that the small version was not wasted.

## **Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Hold authority | Database row with an expiry | Each hold is a database write | Put the Redis lock in front if conflict traffic is too high, and keep the database check |
| Hold time | 8 minutes, set per event | Abandoned seats stay off sale for 8 minutes | Shorten it for very popular events |
| Locking | Row locks with fast failure | Some buyers see a 409 and retry | Use optimistic version checks when conflicts are rare |
| Expiry | Lazy check plus a sweeper | Two code paths must agree | Keep both, because the sweeper alone can be late |
| Payment | Authorize, sell, then capture | More states and a reconciler | Use a single charge if the provider has no authorize step, and refund on failure |
| Crowd control | Waiting room | Buyers wait, and the queue is one more service | Turn it off for events with low demand |
| Partition key | `event_id` | One event is limited to one primary | Split by section if one event outgrows a primary |

**Choosing the hold time:** A long hold helps slow buyers finish and leaves more seats idle. A short hold returns seats sooner and makes more buyers lose seats during checkout. I would measure how long successful checkouts take and set the hold a little above the 95th percentile. Suppose 30% of 20,000 first holds are abandoned. Then 6,000 holds, or 15,000 seats, return to sale only after 8 minutes. An explicit release button and a release on leaving the page recover some of them sooner.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Primary database fails | Holds and sales stop for that partition | Promote the synchronous replica, so committed holds survive. Pause admission until it is healthy. |
| Booking server crashes in a transaction | The transaction rolls back | The client retries with the same key |
| Waiting room Redis fails | New admissions stop | Existing tokens still work. Positions live inside signed queue tickets, so the service restores the counter from its last saved value and moves it forward by a safe margin. |
| Payment provider is slow or down | Seats build up in `PAYMENT_PENDING` | Open a circuit breaker, pause admission, and extend active holds with a server-side rule |
| Payment result unknown | The buyer sees a pending order | The reconciler resolves it by payment key |
| Outbox consumer is late | The seat map is old and 409s rise | Alert on lag. Sales stay correct. |
| Sweeper stops | The map shows expired seats as held | Lazy expiry still frees them for new holds. Alert on the oldest expired hold. |
| Event log delivers twice | A consumer sees a repeated event | The map consumer applies a seat change only when its `version` is newer. Ticket delivery removes repeats by `order_id`. |

**Correctness alerts:** These values must be zero, and any other value pages a person.

- seats with two valid tickets
- captured payments without a confirmed order after 15 minutes
- sold seats without a ticket

**Health metrics:** I would watch hold latency at the 50th and 99th percentiles, the 409 rate, database lock waits, the age of the oldest `PAYMENT_PENDING` seat, outbox lag, and queue admission rate.

**Product metrics:** I would watch the share of holds that end in a sale, the time to sell out, and the share of holds that expire during checkout.

**Before a large sale:** I would run a load test with 2 million simulated joins and a skewed choice of seats. I would also kill the primary during the test and then check the three correctness counts.

## **Follow-ups:**

1. **Which way to hold a seat?** I store the hold as a state with an expiry time, written by a short transaction. A row lock during the whole checkout ties up connections. An optimistic check fails late. A Redis lock is a good filter in front, and the database stays the authority. Section 2 has the reply to the view of the source.
2. **What if a hold expires during payment?** Checkout has already moved the seats to `PAYMENT_PENDING`, and normal expiry does not touch that state. With a Redis lock, I extend the lifetime when the payment starts, and I refund automatically in the rare case that the seat is lost anyway.
3. **How do you lock a cart with several tickets?** In the database, one transaction takes all rows in seat order or rolls back. In Redis, one Lua script checks every key and then sets every key, and all keys share one hash tag.
4. **How can a lock with a lifetime fail?** The client can crash and block the seat until the end. Clocks can disagree about the end. A failover can lose the key, and a paused worker can write too late. The check of `hold_id` at the database covers the cases that could sell a seat twice.
5. **How does search stay fast during a sale?** It has its own index, fed by change data capture, and its own servers. Section 8 shows the path.
6. **Why is a cache lock not enough?** It can be lost in a failover, and it cannot stop a late writer. The database must check `hold_id` and expiry when it writes.
7. **What if the payment result is unknown?** Keep the seats blocked, look up the payment by its key, and free them only after the payment is confirmed as canceled.
8. **How do you choose the hold time?** Use the measured checkout time, and compare lost checkouts with idle seats. Set it per event.
9. **How do you isolate a hot event?** Give it a separate partition, worker pool and admission limit.
10. **How do you scale general admission?** Split the counter into buckets and record the buckets used by each hold.
11. **How do you limit bots?** Combine a verified account, a limit inside the transaction, rate limits and a challenge for risky sessions.
12. **What if the primary fails during a sale?** Promote the synchronous replica and pause admission. Buyers may wait for a short time, but no committed hold is lost.
13. **How do you support refunds and resale?** Set the old ticket to `VOID` and either free the seat or issue a new ticket in the same transaction. The partial unique index still allows only one valid ticket per seat.
14. **How do you serve several regions?** Keep one home region for writes to each event and cache reads everywhere. Active writes in two regions would need agreement across regions for each hold, which adds delay and brings little benefit for one venue.

## **What a strong answer shows at each level:**

The source states no level, so these bars are coaching guidance written for this bank.

- **E4:** The candidate defines the seat states, writes a correct conditional update, and handles expiry. The candidate sees that the seat map can be old and that the hold request makes the decision.
- **E5:** The candidate finds the contention problem from the arithmetic and adds admission control. The candidate explains why a cache lock is not enough, and covers expiry during payment, idempotency and unknown payment results without a prompt.
- **E6:** The candidate narrows the scope early and spends the time on the riskiest parts. The candidate links the admission rate to remaining seats and checkout time, isolates hot events, and defines correctness checks and a rehearsal before launch. The candidate also says which parts to build first and which to leave out.

**Common mistakes:**

- The candidate cannot start again when the interviewer shrinks the task to one machine.
- The candidate uses a Redis lock as the only guard.
- The candidate charges the card before the seats are secured.
- The candidate relies on a sweeper alone, so seats return late.
- The candidate sends the whole crowd to the database.
- The candidate spends 20 minutes on event search, which the problem does not stress.
