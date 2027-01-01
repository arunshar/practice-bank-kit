# c055 answer: Shop stock and orders without overselling

**Short version:** Keep stock and orders in one relational database. Take stock with a single conditional UPDATE, in the same transaction that inserts the order. Use an idempotency key so that retries are safe. Serve availability from a cache and treat it as advice. Add special handling only for a SKU that load tests or metrics show to be hot.

**Plan for 30 minutes:** Spend 3 minutes on questions, 3 on scale, 5 on the API and data, and 5 on the order path. Spend 10 on contention, because the report says that was the focus. Keep 4 for failures.

**Clarify:**

I would ask these questions and then state a default for each.

| Question | Default |
|---|---|
| Is overselling ever allowed? | No. The database must make it impossible. |
| May the availability answer be stale? | Yes, by about one second. |
| When does stock leave the shelf? | It is reserved when the order is created and sold when payment succeeds. |
| How long does an unpaid order hold stock? | 10 minutes. |
| Is a hot item scarce or deep? | I design for both, because they need different fixes. |
| Does one order hold one SKU? | Yes at first. Baskets come later. |

The central rule is an invariant for each SKU:

```text
available >= 0, reserved >= 0
available + reserved + sold = units received
```

I would write this down first, because every later choice is checked against it.

**Scale:**

All inputs are assumptions. The timings below are also assumptions, and a load test must replace them.

- **Reads:** 200,000,000 / 86,400 is about 2,300 per second. The tenfold peak is about 23,000 per second.
- **Orders:** 1,000,000 / 86,400 is about 12 per second. The fiftyfold peak is about 580 per second.
- **Stock table:** 1,000,000 rows x 100 bytes is 100 MB. It fits in memory.
- **Orders table:** 1,000,000 rows x 500 bytes is 0.5 GB per day, or about 183 GB per year.
- **Hot SKU:** 100,000 attempts / 10 seconds is 10,000 attempts per second on one row.

Normal order traffic fits on one primary database, so sharding on day one is not needed. The hot row is the real limit. Assume a network round trip of 0.5 ms and a durable commit of 1 ms. The commit time includes the reply from a synchronous standby in a nearby zone. A distant standby would make both limits lower.

| Method | Time the row lock is held | Limit for one row |
|---|---|---|
| SELECT FOR UPDATE, then UPDATE, then INSERT, then COMMIT | 0.25 + 0.5 + 0.5 + 0.25 + 1 = 2.5 ms | about 400 per second |
| INSERT first, conditional UPDATE last, then COMMIT | 0.25 + 0.25 + 1 = 1.5 ms | about 670 per second |

Both limits are far below 10,000 per second. A larger database machine does not fix this, because the work on one row is serial.

**API:**

```text
GET /inventory/{sku_id}
200 {"sku_id": "sku_123", "available": 42, "status": "IN_STOCK", "as_of": "..."}
404 unknown SKU

POST /orders
Idempotency-Key: <key made by the client>
{"user_id": "user_1", "sku_id": "sku_123", "quantity": 1}

GET /orders/{order_id}
POST /orders/{order_id}/cancel
```

| Code for POST /orders | Meaning | Should the client retry? |
|---|---|---|
| 201 | The order was created and the units are reserved. | No |
| 200 | This key was used before, and the earlier order is returned. | No |
| 400 | The quantity or body is invalid. | No |
| 404 | The SKU does not exist. | No |
| 409 OUT_OF_STOCK | There are not enough units. | No |
| 422 | The key was reused with a different body. | No, this is a client bug |
| 429 or 503 with Retry-After | The SKU or the service is too busy. | Yes, with the same key |

Being sold out and being busy need different codes. The first is a final business answer, and the second invites a retry. The service takes the user from the login token and rejects a body that names someone else.

**Data model:**

```sql
CREATE TABLE products (
  product_id TEXT PRIMARY KEY,
  name       TEXT NOT NULL,
  status     TEXT NOT NULL
);

CREATE TABLE inventory (
  sku_id     TEXT PRIMARY KEY,
  product_id TEXT NOT NULL REFERENCES products,
  available  INT NOT NULL CHECK (available >= 0),
  reserved   INT NOT NULL CHECK (reserved >= 0),
  version    BIGINT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE orders (
  order_id        UUID PRIMARY KEY,
  user_id         TEXT NOT NULL,
  sku_id          TEXT NOT NULL REFERENCES inventory,
  quantity        INT NOT NULL CHECK (quantity BETWEEN 1 AND 10),
  status          TEXT NOT NULL,   -- CREATED, PAID, CANCELLED, EXPIRED
  idempotency_key TEXT NOT NULL,
  request_hash    TEXT NOT NULL,
  expires_at      TIMESTAMPTZ NOT NULL,
  created_at      TIMESTAMPTZ NOT NULL,
  UNIQUE (user_id, idempotency_key)
);
CREATE INDEX unpaid_orders ON orders (expires_at) WHERE status = 'CREATED';

CREATE TABLE outbox (
  event_id BIGSERIAL PRIMARY KEY,
  order_id UUID, sku_id TEXT, kind TEXT, created_at TIMESTAMPTZ,
  sent_at  TIMESTAMPTZ   -- NULL until the relay has published the row
);

CREATE TABLE stock_receipts (
  receipt_id TEXT PRIMARY KEY,
  sku_id     TEXT NOT NULL REFERENCES inventory,
  quantity   INT NOT NULL CHECK (quantity > 0)
);
```

A restock inserts a receipt and raises `available` in one transaction. The audit gets units received from the receipts and units sold from the PAID orders.

The CHECK constraints are a second guard. A bug in the service then causes a failed transaction and not an oversale. The outbox is a table of events written in the same transaction as the change. A relay publishes those events later, so an event is never lost between the database and the message system. The relay marks each row as sent and does not simply remember the highest `event_id`, because a transaction with a lower id can commit later and would be skipped.

**Architecture:**

```text
                      reads
 client --> gateway --------> availability service --> cache --(miss)--> replica
              |                                          ^
              | orders                                   | newer version only
              v                                          |
        order service                              relay reads outbox
              |  limit per SKU                           ^
              v                                          |
        primary database: inventory + orders + outbox ---+--> payment worker
              ^                                                    |
              |                                                    v
        expiry job (unpaid after 10 min)                   payment provider
```

The normal order path is one short transaction at READ COMMITTED isolation in PostgreSQL.

```sql
BEGIN;

INSERT INTO orders (...) VALUES (...)
ON CONFLICT (user_id, idempotency_key) DO NOTHING
RETURNING order_id;
-- no row: ROLLBACK, load the earlier order, compare request_hash, return 200 or 422

INSERT INTO outbox (...) VALUES (...);

UPDATE inventory
SET available = available - :q, reserved = reserved + :q,
    version = version + 1, updated_at = now()
WHERE sku_id = :sku AND available >= :q;
-- no row: ROLLBACK, return 409 OUT_OF_STOCK

COMMIT;
-- return 201
```

1. The order insert claims the idempotency key. A second copy of the same request waits on the unique index until the first copy commits or rolls back.
2. The UPDATE checks and deducts in one statement, so no other buyer can act between the check and the write.
3. The UPDATE comes last because its row lock lasts until COMMIT. Late locking keeps the hot row free for longer.
4. A rejected order leaves no row. A later retry with the same key is judged again, and it still cannot create two orders.

**Deep dives:**

**1. Pessimistic or optimistic control:**

Pessimistic control assumes that a conflict will happen. It locks the row, reads it, decides and then writes. Optimistic control assumes that conflicts are rare. It reads without a lock, and at write time it checks that nothing changed.

| | Pessimistic: SELECT FOR UPDATE | Optimistic: version check | Conditional UPDATE on stock |
|---|---|---|---|
| A conflict causes | waiting | a failed write and a retry | a short wait, then a new check |
| Best fit | several steps depend on the row value | rare conflicts, or a gap between read and write | simple arithmetic on one row |
| Main cost | long lock time, timeouts, deadlocks | wasted work and retry storms | logic must fit in one statement |
| Hot row | serial, with a queue of waiters | very poor | serial, with the shortest lock |

The version check has a specific weakness here. It fails when any other buyer changed the row, even if 40,000 units remain. Suppose 100 buyers read the same version and retry together. One wins in each round, so the total is 100 + 99 + ... + 1 = 5,050 attempts for 100 orders. Random backoff reduces that, but it adds delay.

The conditional UPDATE tests the fact that matters, which is `available >= q`. People often call it optimistic because the application takes no lock before it decides. The database still takes a row lock for the write, so a hot row still becomes a queue. A strong candidate says this without being asked.

Isolation level matters too. In PostgreSQL at READ COMMITTED, a waiting UPDATE checks its WHERE clause again on the new row. At REPEATABLE READ it fails with a serialization error, and the service must retry the whole transaction.

My choice is the conditional UPDATE. I would use SELECT FOR UPDATE when a rule needs several reads, such as a purchase limit per household. I would use a version check for an admin screen where a person edits a record for minutes.

**2. Hot product with scarce stock:**

Suppose 1,000 units meet 10,000 attempts per second. At about 670 orders per second, the stock sells out in about 1.5 seconds. The danger is the crowd of waiters, because they can use every database connection and stop orders for other products.

- Limit the work in flight for each SKU. With 50 requests in flight and 1.5 ms each, the last one waits about 75 ms.
- Return 429 with Retry-After to the overflow, or place those users in a visible waiting room.
- Set a sold-out flag in the cache after a true rejection. Later requests stop before they reach the database.
- Clear the flag when a reservation is released. Give it a short lifetime as well, so a lost message cannot hide stock for long.

A counter in a cache such as Redis can also admit a limited number of buyers. It is only a gate. A cache failover can lose recent writes, so the database must still make the final decision.

**3. Hot product with deep stock:**

Now 100,000 units are available and most requests should succeed. There are two good fixes.

*Stock buckets.* Split the row into rows keyed by (sku_id, bucket_id). At 670 per second each, 10,000 / 670 is about 15 buckets. I would use 32, because random choice does not spread load evenly.

- An order picks a random bucket and runs the same conditional UPDATE on it.
- If that bucket is short, the order tries the others in turn.
- The order records which buckets it used, so that a cancellation or expiry returns the units to the right rows.
- Before it returns "sold out", the service makes one careful pass. It locks the buckets in bucket order and takes units from several if needed.
- As stock runs low, a job merges the buckets back into one row. This limits stranded units.
- The total commit rate still has to fit the machine, so this needs a load test.

*One writer with batches.* Send hot orders to a log partitioned by sku_id, with one consumer for each partition. The consumer takes 100 requests at a time, deducts the accepted total once and inserts the accepted orders in one transaction. If a batch takes 10 ms, that is 100 / 0.010 = 10,000 per second.

- The API then returns 202 with a status URL, because the answer arrives later. This changes the contract.
- The consumer can crash after its commit and see the same batch again. The replay is safe only if the consumer skips orders whose idempotency key already exists and deducts units only for the orders that it newly inserts.
- During a consumer handover, two writers may run briefly. The conditional UPDATE still prevents an oversale.

I would choose buckets when the caller needs an immediate answer. I would choose the single writer for a planned sale where fair ordering matters and a short wait is fine.

**4. Reserve, pay, expire:**

A payment call can take seconds, so it must never run inside the stock transaction. The order moves through a small state machine.

```text
CREATED --payment authorized--> PAID
CREATED --user cancels--------> CANCELLED
CREATED --10 minutes pass-----> EXPIRED
```

Each move is a conditional update, so only one of two racing actions can win.

```sql
BEGIN;
UPDATE orders SET status = 'EXPIRED'
WHERE order_id = :id AND status = 'CREATED';
-- continue only if one row changed
UPDATE inventory
SET available = available + :q, reserved = reserved - :q, version = version + 1
WHERE sku_id = :sku;
COMMIT;
```

A move to PAID lowers `reserved` and leaves `available` alone. This guard also stops a repeated expiry job from returning the same units twice.

Payment can succeed just as the order expires. I would authorize the card first, then try the move to PAID, and capture the money only if that move wins. If expiry won, the worker voids the authorization. Capture uses the order id as its idempotency key and is retried from the outbox.

**5. Reads and orders disagree:**

The availability answer is a hint. A user can see one unit and still lose the race, and the page should say so clearly. No order is ever accepted because of a cached number.

- The relay reads the outbox, loads the current row and writes the count to the cache with its version.
- The cache accepts a value only when its version is newer. While an entry exists, a delayed message cannot replace a fresh count with an old one. After it expires, a slow message or a lagging replica can bring back an older count, but only until the next expiry or update.
- Each entry expires after about one second, which limits the harm of a lost event.
- Web servers keep very hot SKUs in local memory for about 100 ms. With 50 servers, that is at most 500 cache reads per second for one SKU.
- One request refills an expired entry while the others wait or use the old value. This stops a rush to the database.
- The page can show "in stock", "low stock" or "sold out". Those labels change less often than an exact count.

**6. Growth past one primary:**

Partition by sku_id and keep the order row in the same partition as its stock row. The order transaction then stays local. The order id carries the partition number, so a lookup by id is direct. A user's order history comes from a separate table that the outbox feeds.

This choice has a cost. The unique key now holds only inside one partition, so a key reused for a different SKU is not detected. The service can document that rule or keep a separate store for keys.

**Trade-offs:**

| Choice | Benefit | Cost |
|---|---|---|
| One relational database | Stock and order commit together | One primary limits total writes |
| Conditional UPDATE | No retry loop and a short lock | A hot row is still serial |
| Reserve before payment | A paying user keeps the unit | Unpaid orders hold stock for 10 minutes |
| Advisory cached reads | Cheap reads at 23,000 per second | Some users see stock that is gone |
| Buckets | Parallel writes and an immediate answer | Harder reads, and stock can be stranded |
| One batching writer | High rate and clear ordering | Delayed answer and more to operate |
| Separate stock and order services | Teams can deploy alone | It needs a saga, which undoes earlier steps after a failure |

I would keep stock and orders together until the organization or the load forces a split. The invariant is easy to prove inside one transaction.

**Failure modes and monitoring:**

| Failure | Result | Handling |
|---|---|---|
| Client times out after COMMIT | The client does not know the outcome | It retries with the same key and gets 200 with the order |
| Two copies arrive together | The unique index lets one through | The second waits, then returns the first order |
| Database fails before COMMIT | Nothing was saved | Return 503, and the client retries with the same key |
| Service loses the COMMIT reply | The outcome is unknown | Look up the key on the primary before answering |
| Deadlock or lock timeout | One transaction is cancelled | Retry two or three times with random backoff, then return 503 |
| Primary fails over | Recently confirmed orders could be lost | Use synchronous replication for this database |
| Cache is down | Reads move to replicas | Limit the rate and show only "in stock" labels |
| Expiry job stops | Reserved stock is stuck | Alert on the age of the oldest overdue order |
| Payment provider is down | Orders stay unpaid | Extend holds within a set limit, or pause sales |

**Lock order:** Every transaction touches the order row first and the stock row second. A basket sorts its SKUs before it updates them. One fixed order prevents most deadlocks.

**Alerts:**

- The invariant check must show zero drift. A job compares units received with available, reserved and sold units.
- Any CHECK violation on stock pages an engineer, because it means there is a bug.
- Track order latency at p50 and p99, along with the rates of 201, 409, 429 and 503.
- Track lock wait time and requests in flight for the top SKUs. This tells us when a SKU needs hot handling.
- Track outbox delay, cache age, overdue unpaid orders and stranded bucket stock.

**Tests I would run:** Start 1,000 parallel buyers on 100 units and require exactly 100 orders with zero units left. Repeat with duplicate keys, killed database connections and an expiry job that races with payment.

**Follow-ups:**

1. **When do you choose each kind of control?** Choose pessimistic control when conflicts are common and the decision needs several steps on a locked row. Choose optimistic control when conflicts are rare or when a person sits between the read and the write. For a plain stock deduction, the conditional UPDATE is better than both.
2. **How do you handle a hot product?** First limit the work in flight, so the hot SKU cannot harm others. Then ask whether stock is scarce or deep. A sold-out flag solves most of the scarce case. Buckets or a batching writer solve the deep case.
3. **How do the query and the order stay consistent?** They are consistent only at order time. The read may be one second old, and the conditional UPDATE has the final word.
4. **What about timeouts, duplicates and failed writes?** The transaction gives all or nothing. The idempotency key turns an unknown result into a safe retry. Limited retries with random backoff prevent a retry storm.
5. **How do you scale?** Reads scale with the cache and replicas. Writes for different SKUs scale by partition. Writes for one SKU scale only with buckets or batching.
6. **How would a basket work?** Sort the SKUs, run one conditional UPDATE for each and roll back everything if any returns no row. Across partitions, reserve each SKU separately and release all of them if one fails.
7. **Why not a distributed lock?** A lock with a lifetime can expire while its owner is paused, and then two owners act. The database would still need its own check, so the lock adds a step without adding safety.
8. **Why might this firm ask about a shop?** This link is my inference and was not reported. A pre-trade risk check has the same shape, because an order reserves part of a limit before it is sent. A single writer in memory is a common answer there, because latency matters more.

**What a strong answer shows at each level:**

- **New graduate:** The candidate spots the race between reading stock and writing it. They fix it with a transaction or a conditional UPDATE, and they give sensible tables and error codes.
- **Mid level (the reported candidate had 4 years):** They compare pessimistic and optimistic control with real costs. They add idempotency, reservation with expiry and advisory reads without a prompt.
- **Senior:** They estimate the limit of one row from the lock time. They separate the scarce case from the deep case, know that the conditional UPDATE still locks, and handle payment racing with expiry.
- **Staff:** They start simple and name the metric that would trigger each new part. They define the invariant, its audit and the failover policy, and they explain how the API contract changes with a queue.

**Common mistakes:** Weak answers check stock in one step and deduct in another. They trust a cache count for the sale, hold a lock during the payment call, or add a queue before showing that one row is too slow.
