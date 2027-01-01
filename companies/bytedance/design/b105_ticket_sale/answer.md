# b105 answer: Ticket sale for a sudden rush of buyers

**Short version:** A waiting room at the edge absorbs the crowd and admits about 250 buyers per second. The database is the only authority on stock. It takes a hold with a conditional update that cannot go below zero. A state change on the hold row makes sure that each hold is either sold or released, and never both.

All numbers below come from the Assumptions list in `question.md`. Say in the interview that they are your assumptions, and ask the interviewer to correct them.

**Clarify:**

Ask these questions in the first five minutes, and state a default for each one.

1. How many buyers and how many tickets do we expect? The default is 2,000,000 buyers and 50,000 tickets.
2. Do buyers pick exact seats, or only a price tier? The default is a tier with a count.
3. How long is a hold, and how many tickets can one buyer take? The default is 5 minutes and 4 tickets.
4. Does the payment provider support authorizing first and capturing later? What rate can it take? The default is yes, at 300 payments per second.
5. What does fair mean here? The default is a random draw for the opening crowd, and arrival order after that.
6. Are search, refunds and resale in scope? The default is no.

**Functional requirements:** A buyer can join the queue, see progress, hold tickets, pay, and receive tickets. An unpaid hold returns to sale.

**Non-functional requirements:** The system never oversells. Its database load stays flat however large the crowd is. A buyer in the queue always sees a truthful status. During a failure, the sale pauses and stays correct.

**Scale:**

| Quantity | Arithmetic | Result |
| --- | --- | --- |
| Raw peak | 2,000,000 buyers in 1 second | 2,000,000 requests/s |
| Successful orders | 50,000 tickets / 2 per order | 25,000 orders |
| Buyers who can win | 25,000 / 2,000,000 | 1.25% |
| Holds needed | 25,000 orders / 0.8 completion | 31,250 holds |
| Admission rate | Below the 300/s payment limit, with a margin | 250 buyers/s |
| Time to hold all stock once | 25,000 holds / 250 per second | 100 s |
| Total admission time | 31,250 / 250 | 125 s |
| Payments started | 250 x 0.8 | 200/s |
| Database transactions | 250 holds + 200 payment starts + 200 confirmations + 50 releases | about 700/s |

**What the hot row can take:** Assume that a stock update keeps its row lock for 4 ms, because the lock lasts until the synchronous commit finishes. One row then takes at most 1 / 0.004 = 250 updates per second. The sale needs 250 holds plus 50 releases, which is 300 updates per second, so one row is not enough. Ten stock buckets give 30 updates per second each, and each row is busy 30 x 4 ms = 12% of the time.

**What happens with no waiting room:** The raw peak is 2,000,000 / 250 = 8,000 times the limit of one row. No amount of database tuning closes that gap, so the crowd must stop before the backend.

**Waiting room:** With a random client delay of 0 to 10 seconds, joins arrive at 200,000 per second. Eight Redis shards take 25,000 each. An entry of about 150 bytes gives 2,000,000 x 150 B = 300 MB, or about 38 MB per shard.

**Page traffic:** A 200 KB sale page for 2,000,000 buyers is 400 GB. Over 10 seconds that is 40 GB/s, or 320 Gbit/s, so only a content delivery network (CDN) can serve it.

**Time to sell out:** Each wave of holds returns 20% of its tickets when it expires. The unsold count after each wave is 10,000, then 2,000, then 400, then 80. If every abandoned hold waits the full 5 minutes, four waves take about 4 x 5 = 20 minutes plus about 2 minutes of admission. The hold length therefore controls the end of the sale. A "give up my tickets" button shortens it.

**API:**

```text
POST /v1/events/{event_id}/queue
  -> 202 {queue_ticket (signed: user, shard, score), poll_url, join_after_ms}

GET  /edge/events/{event_id}/now-serving.json        served by the CDN, cached 1 s
  -> {state: "waiting|open|all_held|sold_out", watermark_by_shard: [...]}

POST /v1/events/{event_id}/admission                 {queue_ticket}
  -> 200 {access_token, expires_in_s}  or  425 with Retry-After

POST /v1/events/{event_id}/holds                     Idempotency-Key, access_token
  {tier_id, qty}
  -> 201 {hold_id, state: "HELD", expires_at}
  -> 409 NOT_ENOUGH_STOCK | BUYER_LIMIT     429 slow down     503 Retry-After

GET    /v1/holds/{hold_id}                           -> {state, expires_at}
DELETE /v1/holds/{hold_id}                           the buyer gives up the hold
POST   /v1/holds/{hold_id}/payment                   Idempotency-Key
  -> 202 {payment_id, redirect_url}  or  410 HOLD_EXPIRED

POST /v1/payments/webhook                            signed by the provider
```

The server takes the user identity from the session, never from the request body. A client repeats a timed-out request with the same idempotency key and gets the first result back.

**Data model:**

The source of truth is one PostgreSQL primary with a synchronous standby in another zone. The data is small. The 31,250 holds at about 300 bytes are about 10 MB, so the difficulty is contention and not size.

```sql
CREATE TABLE stock_buckets (
  tier_id    BIGINT,
  bucket_no  SMALLINT,
  available  INT NOT NULL CHECK (available >= 0),
  PRIMARY KEY (tier_id, bucket_no)
);

CREATE TABLE holds (
  hold_id      UUID PRIMARY KEY,
  event_id     BIGINT NOT NULL,
  user_id      BIGINT NOT NULL,
  tier_id      BIGINT NOT NULL,
  qty          INT NOT NULL CHECK (qty BETWEEN 1 AND 4),
  state        TEXT NOT NULL,        -- HELD, PAYING, SOLD, RELEASED
  expires_at   TIMESTAMPTZ NOT NULL, -- can move forward once, when payment starts
  idem_key     TEXT NOT NULL,
  UNIQUE (event_id, user_id, idem_key)
);
CREATE INDEX holds_expiry ON holds (expires_at) WHERE state IN ('HELD', 'PAYING');

CREATE TABLE hold_items (            -- which bucket gave which tickets
  hold_id UUID, bucket_no SMALLINT, qty INT NOT NULL,
  PRIMARY KEY (hold_id, bucket_no)
);

CREATE TABLE buyer_quota (
  event_id BIGINT, user_id BIGINT, qty INT NOT NULL CHECK (qty BETWEEN 0 AND 4),
  PRIMARY KEY (event_id, user_id)
);

CREATE TABLE payments (
  payment_id UUID PRIMARY KEY, hold_id UUID NOT NULL,
  provider_ref TEXT UNIQUE, state TEXT NOT NULL
);

CREATE TABLE tickets (
  ticket_id UUID PRIMARY KEY, hold_id UUID NOT NULL, seq SMALLINT NOT NULL,
  UNIQUE (hold_id, seq)
);

CREATE TABLE outbox (                -- capture, void, refund and email jobs
  job_id UUID PRIMARY KEY, kind TEXT, payload JSONB, done BOOLEAN DEFAULT false
);
```

**The invariant:** For every tier, capacity equals the sum of `available` over its buckets plus the quantity in holds that are `HELD`, `PAYING` or `SOLD`. Every transaction below keeps this equation true.

**Cache data:** Redis stores the waiting room and the rate limit counters. It also stores a copy of the stock count for display, which is about one second old. No Redis value decides whether a ticket is sold.

**Architecture:**

```text
 2,000,000 buyers
      |
      v
+---------------------------+   static page, now-serving file, bot checks,
| CDN and edge              |   limits per address
+---------------------------+
      | join, admission                       | requests with an access token
      v                                       v
+----------------------+              +----------------------+
| Load balancer A      |              | Load balancer B      |
| Queue service        |              | Checkout service     |  limits per account
+----------------------+              +----------------------+
      |                                  |               |
      v                                  v               v
+----------------------+   stock   +--------------+   +------------------+
| Redis, 8 shards      |<--count---| PostgreSQL   |   | Payment provider |
| waiting room         |           | primary +    |   +------------------+
+----------------------+           | sync standby |        | webhook
      ^                            +--------------+        v
      | moves the watermark          ^      ^         Checkout service
+----------------------+             |      |
| Admission controller |     Expiry sweeper  Outbox worker
+----------------------+
```

**Flow of one purchase:**

1. The buyer loads the page from the CDN and joins the queue. The queue service returns a signed queue ticket.
2. The browser reads the now-serving file from the CDN until its own score has been reached.
3. The buyer exchanges the queue ticket for an access token that lasts 10 minutes.
4. The checkout service creates a hold in one database transaction.
5. The buyer pays. The provider authorizes the money and calls the webhook.
6. The checkout service marks the hold as sold, writes the tickets, and queues the capture of the money.
7. The sweeper releases any hold whose time has passed.

**Deep dives:**

### Area 1: the spike at opening

**Layers of protection:** Each layer passes on far less traffic than it receives.

| Layer | What it does | What passes through |
| --- | --- | --- |
| CDN | It serves the page and the now-serving file. | Joins and admissions only |
| Edge limits | They cap requests per address and run bot checks. | About 200,000 joins/s for 10 s |
| Waiting room | It stores the crowd in memory. | 250 buyers/s |
| Checkout limits | They allow 1 hold request per second per account, with a burst of 3. | About 250 holds/s |
| Connection pool | It caps concurrent database work at 50 connections. | About 700 transactions/s |

**Load balancing:** The balancer sends each request to the instance with the fewest open requests. The queue service and the checkout service have separate pools, so the crowd in the queue cannot use up the capacity of people who are paying. Both pools are scaled up before the sale, because automatic scaling takes minutes and the spike takes seconds.

**Order in the queue:** The first group contains everyone who joins before the opening or within 10 seconds after it. The server gives each user a score made of the group number followed by a keyed hash of the event and user. The hash works as a random draw, and a user who joins again gets the same draw. A Redis score is a double, which is exact only up to 53 bits, so I use about 12 bits for the group and 40 for the hash. Later groups are one second wide, which is close to arrival order. A random first group also means that a retry after a rejected join costs the buyer nothing. Admission starts when the first group closes, 10 seconds after the opening.

**Storage of the queue:** Each shard is a Redis sorted set, and `ZADD NX` keeps the first score of a user. Users are spread over shards by hash, so each shard holds a fair sample. The controller admits the same number from each shard. A buyer's position is about their rank in the shard times 8.

**Progress without heavy polling:** The controller publishes one watermark per shard, which is the highest score admitted so far. The browser compares its own score with that watermark. If 2,000,000 browsers read a 500-byte file every 10 seconds, the CDN serves 200,000 reads per second, or about 100 MB/s. The origin sees about one read per second from each CDN location.

**Admission linked to stock:** The controller runs once per second and uses this rule.

```text
room   = ceil(1.1 * available / 2) - admitted_buyers_without_a_hold
admit  = clamp(room, 0, 250)

available == 0 and some holds are open   -> state = all_held, admit nobody
available == 0 and no hold is open       -> state = sold_out, close the queue
```

The number 2 is the average order size. The factor 1.1 covers admitted buyers who leave without a hold. A person who closed the browser never claims an admission. Another buyer may claim it and then leave without a hold. The controller therefore stops counting any admission that has not led to a hold after 2 minutes, and it admits someone else. The rounding up matters at the end. With 1 ticket left, the rule gives 0.55, and rounding down would admit nobody and strand that ticket.

**Honest messages:** The page tells a buyer far behind the stock that a ticket is unlikely. When all tickets are held, the page says that some may return. This message is better than a sold-out notice that later turns out to be false.

**Overload inside the backend:** A checkout instance that waits too long for a connection returns 503 with a retry time. Clients retry with exponential backoff and random jitter, and they reuse the idempotency key. The load stays bounded because the waiting room lowers its rate when hold latency rises.

### Area 2: stock and concurrency

**Who enforces each change of state:**

| From | To | Trigger | What enforces it |
| --- | --- | --- | --- |
| available | held | hold request | The conditional update on `stock_buckets` and the insert into `holds`, in one transaction |
| held | paying | the buyer starts to pay | A conditional update on the hold, which checks the state and the time |
| paying | sold | payment is authorized | A conditional update on the hold, and the ticket insert in the same transaction |
| held or paying | available | timeout or cancel | A conditional update on the hold, and the stock increment in the same transaction |

**Create a hold:**

```sql
BEGIN;
-- 1. A repeated request finds the earlier hold and returns it.
INSERT INTO holds (hold_id, event_id, user_id, tier_id, qty, state, expires_at, idem_key)
VALUES (:h, :e, :u, :t, :q, 'HELD', now() + interval '5 minutes', :key)
ON CONFLICT (event_id, user_id, idem_key) DO NOTHING
RETURNING hold_id;                 -- no row: ROLLBACK, then read the old hold

-- 2. The buyer limit is checked inside the same transaction.
INSERT INTO buyer_quota AS b (event_id, user_id, qty) VALUES (:e, :u, :q)
ON CONFLICT (event_id, user_id) DO UPDATE SET qty = b.qty + excluded.qty
WHERE b.qty + excluded.qty <= 4
RETURNING qty;                     -- no row: ROLLBACK, BUYER_LIMIT

-- 3. The stock comes last, so the hot row stays locked for the shortest time.
UPDATE stock_buckets SET available = available - :q
WHERE tier_id = :t AND bucket_no = :b AND available >= :q
RETURNING available;               -- no row: ROLLBACK, then try another bucket

INSERT INTO hold_items (hold_id, bucket_no, qty) VALUES (:h, :b, :q);
COMMIT;
```

**Why this cannot oversell:** Two buyers may ask for the last ticket together. The database lets one update lock the row, and the other one waits. After the first commit, the second update checks `available >= :q` again on the new value and changes no row. The `CHECK` constraint is a second guard against a coding mistake.

**Bucket choice:** The service starts at a random bucket and tries the others when it finds too little stock. Each try is a new transaction, because an update that waited for a row can keep its lock even when it changes nothing. Near the end, a buyer may want 4 tickets while each bucket has only 1. In one more transaction, the service then locks all buckets of the tier in ascending order and collects the quantity from several of them. The fixed order prevents a deadlock. It reports `NOT_ENOUGH_STOCK` only after this full check.

**Start to pay:**

```sql
UPDATE holds SET state = 'PAYING',
       expires_at = GREATEST(expires_at, now() + interval '2 minutes')
WHERE hold_id = :h AND user_id = :u AND state = 'HELD' AND expires_at > now()
RETURNING hold_id;                 -- no row: return the current state, or 410 if it expired
```

`GREATEST` protects a buyer who pays early, because a plain `now() + 2 minutes` would shorten a fresh hold. In normal operation the longest hold is about 7 minutes. A database outage or a payment provider that does not answer can make it longer. The time can move only once, because the update needs the state `HELD`. If a card is declined, the hold stays in `PAYING`, and the buyer can try another card until that time. Each try is a new row in `payments`, and only one try may be open at once. The database clock makes every time decision, so clock differences between servers do not matter.

**Confirm the sale:**

```sql
BEGIN;
UPDATE holds SET state = 'SOLD'
WHERE hold_id = :h AND state = 'PAYING'
RETURNING qty;                     -- no row: see the late payment case
INSERT INTO tickets (ticket_id, hold_id, seq) VALUES (...);   -- one row per ticket
INSERT INTO outbox (job_id, kind, payload) VALUES (...);      -- capture the money
COMMIT;
```

**Release a hold:** The sweeper reads expired hold ids once per second through the partial index. It runs one short transaction for each hold.

```sql
BEGIN;
UPDATE holds SET state = 'RELEASED'
WHERE hold_id = :h AND state = 'HELD' AND expires_at <= now()
RETURNING event_id, user_id, tier_id, qty;   -- no row: someone else handled it
UPDATE buyer_quota SET qty = qty - :q WHERE event_id = :e AND user_id = :u;
-- for each row of hold_items, in ascending bucket order:
UPDATE stock_buckets SET available = available + :item_qty
WHERE tier_id = :t AND bucket_no = :b;
COMMIT;
```

A buyer who gives up a hold uses the same transaction without the time check.

**Release after payment started:** A hold in `PAYING` needs one extra step. The sweeper first asks the provider to cancel the payment. If the provider says that the payment was already authorized, the sweeper runs the confirm transaction. If the payment is cancelled, the sweeper releases the hold, and its update then checks for `PAYING`. If the provider does not answer, the hold stays in place and the sweeper tries again. This choice risks a short undersell and avoids an oversell.

**The race between confirm and release:** Both transactions update the same hold row and both check its state. The row lock puts them in order, so exactly one of them changes the row. The stock increment belongs to the release transaction, so stock can return only once.

**Payment arrives after the release:** The webhook handler finds the state `RELEASED`. It tries to take the same quantity again with the normal stock and quota updates.

- If the stock is there, the hold moves from `RELEASED` to `SOLD` in that same transaction. The transaction also replaces the old `hold_items` rows with the new buckets and writes the tickets.
- If the stock is gone, or the buyer has since used up the 4-ticket limit, the handler queues a job that voids the authorization, and the buyer gets a clear message. If the payment method takes money at once, the job sends a refund.

The capture happens only after the sale commits, so a buyer rarely pays for tickets that do not exist. A repeated webhook does no harm. The hold is already `SOLD`, or the void job already exists, because its `job_id` is derived from `provider_ref`.

**Three ways to decrease stock:**

| Method | Oversell risk | Undersell risk | Under heavy load |
| --- | --- | --- | --- |
| Conditional database update | None, because the check and the write are one step | A stuck hold, which the sweeper repairs | Updates wait in line on the row, and buckets shorten that line |
| Optimistic version check | None | Buyers give up after failed retries while stock remains | One writer per version wins and the others retry, so wasted work grows quickly |
| Atomic cache counter, saved to the database later | Real. A failover can lose recent decrements and sell those tickets again | Real. A crash after the decrement and before the database write loses tickets | It is the fastest, at roughly 100,000 operations per second on one node |

**My choice:** I use the conditional database update with ten buckets. After admission, the load is 300 stock updates per second, and the database handles that. Optimistic versioning is a poor fit here, because every buyer changes the same row. The conditional update fails only when stock is truly short.

**When the cache counter becomes useful:** Suppose that the sale needs 10,000 holds per second. I would then put a Redis counter in front of the database as a filter. A script checks and decrements in one step, and only the winners reach the database. The database still runs its own conditional update. A wrong counter can then reject or admit too many requests, but it cannot sell a ticket twice. A job resets the counter from the database every few seconds.

**Three ways to expire a hold:**

| Method | Strength | Weakness |
| --- | --- | --- |
| Key with a time to live | It is simple, and the key vanishes on time. | Redis expiry events can be late or lost, so the stock may never return. |
| Delayed queue | It releases close to the exact time and avoids scans. | A lost or repeated message needs another safety check. |
| Sweeper on an indexed column | It survives restarts, because the hold row is the record. | It releases up to about one second late. |

I use the sweeper as the mechanism that must work. About 50 holds expire per second, so its load is small. A delayed queue can be added for speed, and it would call the same release transaction.

**Trade-offs:**

- **Waiting room or a message queue of orders:** A message queue also smooths the load, but the buyer does not know the result for a long time. It would also carry almost 2,000,000 requests that must fail. The waiting room puts people in line before they create any order.
- **Random draw or arrival order:** Arrival order rewards bots and fast networks in the first seconds. A random draw is easier to defend, but some early buyers will find it unfair. The product owner should confirm this choice.
- **Buckets or one row:** Buckets spread the row locks. They add a harder path at the end of the sale, when stock is scattered.
- **Counts or one row per ticket:** Per-ticket rows with `FOR UPDATE SKIP LOCKED` also work for 50,000 tickets, and they avoid one hot row. A search can miss rows that another buyer has locked for a moment, so it may report too little stock. I use counts for general admission and rows for exact seats.
- **Hold length:** A longer hold helps slow payers. It also delays the end of the sale, because each wave of returned tickets waits for the timeout.
- **Synchronous standby:** It adds a few milliseconds to each commit and lengthens the row lock. It also keeps acknowledged holds through the loss of one database node, so I accept the cost.

**Failure modes and monitoring:**

| Failure | Effect | Response |
| --- | --- | --- |
| Database primary fails | Holds stop for the length of the failover. | The standby has every acknowledged commit. The controller stops admission. A job extends open holds by the length of the outage before the sweeper starts again. |
| Commit succeeds but the reply is lost | The buyer sees an error. | The retry has the same idempotency key and returns the first hold. |
| A Redis shard is lost | Its buyers lose their stored place. | The signed queue ticket contains the shard and score, so the browser joins again at the same place. |
| Sweeper stops | Held tickets do not return. | Two copies run. The state check makes double work harmless. |
| Payment provider is slow | Holds in `PAYING` pile up. | The controller lowers the admission rate, and the sweeper cancels old payments. |
| Admission controller stops | The watermark stays where it is. | A standby takes over through a lease. The sale pauses and stays correct. |
| Capture fails after the sale commits | A buyer has tickets that are not paid for. | The outbox worker retries. After repeated failure, a person reviews the order. |

**Correctness checks:** A job tests the invariant for each tier every minute. Any difference pages the on-call engineer. If the tier shows more tickets committed than capacity, the job also stops the sale for that tier.

**Dashboards and alerts:**

- The hold success rate, the hold latency at the 99th percentile, and the row lock wait time show the health of the stock path.
- The age of the oldest expired hold should stay below 5 seconds.
- The queue length, the admission rate and the share of admissions that are claimed show the health of the waiting room.
- The rates of late payments, voids and refunds show whether the hold length fits real buyers.
- The rejected requests per account and per address show bot pressure.

**Follow-ups:**

1. **Which component enforces each state change?** The database enforces all four. The first table in Area 2 lists them.
2. **How do the three stock methods compare?** The conditional update is the default. The cache counter is only a filter for a much higher hold rate.
3. **How do admission tokens work?** The token is signed and names the user, the event and an expiry time. The checkout service rejects a token whose user differs from the session, so a sold or shared token is useless without the account.
4. **How does a hold expire?** The sweeper is the guarantee, and a delayed queue is an optional speedup.
5. **What if payment comes late?** The handler tries to take stock again. If that fails, it voids the authorization or refunds the money.
6. **What if a waiting room shard is lost?** The buyers join again with their signed tickets. No hold or sale is lost, because Redis stores neither.
7. **Is a hold safe when the primary fails?** Yes, if the buyer saw a success message, because the standby stored the commit first.
8. **What changes for exact seats?** Each seat gets its own row with a state and a `hold_id`. The hold updates all chosen seats where the state is `available`, in seat order, and rolls back unless every seat changed. Conflicts move to the popular seats, so the service should also offer the best available seats. The seat map is a cached copy that can be a few seconds old.
9. **What if half of the traffic is bots?** The sale requires an account that existed before the sale and has a verified payment method or phone. The random draw removes the value of speed, and one account gets one place. The 4-ticket limit should also apply to each payment card.
10. **How do you prove that it does not oversell?** Run many parallel buyers against a tier with few tickets, with random timeouts, repeated webhooks and killed servers. After each run, check the invariant and check that no hold was both sold and released. Then run a load test at the full join rate, and stop the primary during it.

**What a strong answer shows at each level:**

- **New grad (this report):** The candidate splits the problem into the spike and the stock. They show the conditional update, the hold with a timeout, and one clear reason why two buyers cannot get the same ticket. They include the release step without a prompt.
- **Mid level:** The candidate also sizes the admission rate from the payment and database limits. They handle repeated requests, the race between confirm and release, and the late payment. They compare the cache counter with the database update and name the failure behind each risk.
- **Senior:** The candidate also links admission to stock, explains the waves of returned tickets, and chooses undersell over oversell on purpose. They cover failover, the reconciliation check, fairness, and the test plan. They say which numbers would change the design.

**A weak answer:** It draws one diagram, says "use Redis and a queue", and skips the hold and release steps.

**Plan for the time:** Spend 5 minutes on questions and 5 on numbers. Use 10 minutes for the interface, data and diagram. Spend 15 minutes on each of the two areas, and use what remains for failures.
