# b104 answer: E-commerce platform

**Summary:** Browsing is a read problem, so caches and a search index serve it. Ordering is a correctness problem, so sharded relational databases own orders and stock. A durable order state machine connects them. It holds stock with a conditional update, asks the provider for payment, and then either commits or releases the hold.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the API and data, 10 on the diagram, 15 on the order flow and inventory, and 5 on failures. The shared editor may have no drawing canvas, so practice the diagram as plain text.

## **Clarify:**

I would ask these questions and state my default for each one.

| Question | Default | Effect on the design |
|---|---|---|
| Which part matters most? | Order flow and inventory | It decides the deep dives. |
| Is there one seller or many? | Many | A checkout splits into one shipment per seller. |
| Do we build the payment system? | No, a provider authorizes and captures | We need idempotent calls and reconciliation. |
| May we ever oversell? | No, against our stock record | The hold must be strongly consistent for each SKU. |
| When is stock held? | At order placement, for 15 minutes | We need an expiry path. |
| Are there flash sales? | Yes, planned ones | Hot SKUs need admission control. |

**Functional requirements:** A buyer can view and search products, edit a cart, get a quote, place an order, pay, cancel and see the status. A seller can edit products, change stock and mark shipments.

**Non-functional requirements:** Browsing must be fast and available, and it may be a few seconds old. Ordering must never lose an accepted order, never charge twice, and never confirm more units than we have.

## **Scale:**

All inputs are the assumptions in `question.md`. A day has 86,400 seconds, and I use 5 times the average as the normal peak.

| Quantity | Arithmetic | Result |
|---|---|---|
| Product views | 50M x 20 / 86,400 | 11,574 per second on average, about 58,000 at peak |
| Searches | 50M x 5 / 86,400 | 2,894 per second on average, about 14,500 at peak |
| Cart writes | 50M x 2 / 86,400 | 1,157 per second on average, about 5,800 at peak |
| Orders | 5M / 86,400 | 58 per second on average, about 290 at peak |
| Sale target | 10,000 / 58 | about 170 times the average order rate |
| SKU records | 200M x 5 KB | 1 TB |
| Images | 100M products x 5 images x 200 KB | 100 TB in object storage behind a CDN |
| Orders on disk | 5M x 3 KB | 15 GB a day, 5.5 TB a year, 16.4 TB with three copies |
| Cache for the top 10% of SKUs | 20M x 5 KB | 100 GB |
| Store reads at a 95% cache hit rate | 58,000 x 5% | about 2,900 per second |

**Write load during a sale:** I assume that one database shard handles 2,000 short write transactions per second. A load test must confirm that number.

- Each order needs about 4 transactions on the order database, for create, hold result, payment result and confirmation. That gives 10,000 x 4 = 40,000 per second. The minimum is 20 shards. I choose 32, which gives 1,250 per second on each.
- Each of the 2 lines needs one hold and one commit. That gives 10,000 x 2 x 2 = 40,000 per second. The minimum is 20 shards. I choose 64, which gives 625 per second on each.

**What the numbers say:** Ordinary order traffic is small, and one strong database could take it. The sale target and the hot SKUs drive the sharding. Averages also hide the real problem, because sharding by SKU does not help when every buyer wants the same SKU.

## **API:**

```text
GET  /products/{product_id}
GET  /search?q=&filters=&cursor=

GET  /cart
PUT  /cart/items/{sku_id}      {qty, cart_version}

POST /quotes                   {items[], address_id, coupon_ids[]}
  -> {quote_id, lines[], shipping, tax, total, expires_at}

POST /orders                   Idempotency-Key: <uuid>
                               {quote_id, payment_method_id}
  -> 201 {order_id, status: AWAITING_PAYMENT, payment_url, hold_expires_at}
  -> 202 {order_id, status: CREATED}         the client polls or subscribes
  -> 409 {code: SOLD_OUT | PRICE_CHANGED | KEY_REUSED}

GET  /orders/{order_id}
GET  /orders?cursor=
POST /orders/{order_id}/cancel

POST /webhooks/payments        signed by the provider, deduplicated by event_id

Internal: Reserve(order_id, lines[], expires_at), Commit(order_id), Release(order_id)
```

The client creates the idempotency key once for each press of the button, and it reuses the key on every retry. The server takes the user from the login token and never from the request body. Money is an integer in minor units with a currency code.

## **Data model:**

| Store | Main fields | Key and sharding |
|---|---|---|
| Catalog (document store or MySQL) | product, seller, attributes, SKUs, list price, version | `product_id` |
| Search index | title, category, price, coarse in-stock flag | derived from the catalog |
| Cart (key-value store) | items, quantities, `cart_version` | `user_id` |
| `orders` | `order_id`, `user_id`, status, total, quote snapshot, `next_action_at`, version | shard by `user_id` |
| `order_lines` | `order_id`, `sku_id`, `seller_id`, qty, unit price paid, shipment | same shard as the order |
| `idempotency` | `user_id`, key, request hash, `order_id`, unique on (`user_id`, key) | same shard as the order |
| `outbox` | event id, `order_id`, type, payload | same shard as the order |
| `inventory` | `sku_id`, `warehouse_id`, on_hand, available, reserved | shard by `sku_id` |
| `reservation` | `order_id`, `sku_id`, `warehouse_id`, qty, state, `expires_at`, unique on (`order_id`, `sku_id`) | same shard as the inventory row |
| `payments`, `ledger` | provider reference, amount, state, balanced debit and credit rows | `order_id` |

**Order ids:** The order id contains the bits of the logical shard. A webhook or a support agent who has only the order id can then find the shard without a lookup table. I use 1,024 logical shards on 32 machines, so growth moves whole logical shards.

**Price snapshot:** The order stores the price, the title and the tax that the buyer accepted. Later catalog edits never change an old order.

**Stock invariant:** For each row, `on_hand = available + reserved`, and `available >= 0`. A hold moves units from available to reserved. A commit subtracts them from reserved and on_hand. A release moves them back to available.

## **Architecture:**

```text
 app / web
    |
 CDN (images) --- API gateway (login, rate limits, sale admission)
    |
    +-- browse path ---------------------------------------------+
    |     Product service -> Redis -> Catalog DB                 |
    |     Search service  -> Search index <- change stream ------+
    |     Cart service    -> Cart KV
    |
    +-- order path
          Quote service  (price, coupon, tax, shipping)
                |
          Order service + saga workers ---- Orders DB (by user)
             |          |                       | outbox
             v          v                       v
       Inventory     Payment service         Kafka (key = order_id)
       service          |      ^                |
             |          v      | webhook        +-> seller order view
       Inventory DB   Payment provider          +-> fulfillment
       (by SKU)                                 +-> notifications
                                                +-> analytics, reconciliation
```

**Order flow in the normal case:**

1. The buyer asks for a quote. The quote service reads the current price, checks stock without holding it, and stores a quote for 10 minutes.
2. The buyer places the order. One local transaction inserts the idempotency row, the order in state CREATED, its lines and an outbox event.
3. The order service calls Reserve for every line. When all holds succeed, the order moves to AWAITING_PAYMENT.
4. The payment service opens a payment session with the provider. It uses the order id and the attempt number as the provider's idempotency key.
5. The buyer pays on the provider's page. The provider sends a signed webhook, and the order moves to PAID.
6. The order service calls Commit. The order moves to CONFIRMED, and an event starts one shipment for each seller.

**Browse path:** Product reads use Redis with a short time limit, and a change stream clears entries after an edit. The search index is built from the same stream. It holds a coarse in-stock flag, because an exact count would rewrite the index on every sale.

**Cart:** The cart is stored on the server under the user id. A version number catches two devices that edit at once. A guest cart merges into the user cart at login, and the larger quantity wins for each SKU. The cart shows live prices and promises nothing.

## **Deep dives:**

### 1. Holding stock without overselling

One local transaction on the SKU's shard makes the hold:

```sql
BEGIN;
INSERT INTO reservation (order_id, sku_id, warehouse_id, qty, state, expires_at)
VALUES (:o, :s, :w, :q, 'HELD', :t)
ON CONFLICT (order_id, sku_id) DO NOTHING;
-- 0 rows inserted: this is a repeat. Return the stored state and stop.

UPDATE inventory
   SET available = available - :q, reserved = reserved + :q
 WHERE sku_id = :s AND warehouse_id = :w AND available >= :q;
-- 0 rows updated: ROLLBACK and return SOLD_OUT.
COMMIT;
```

The check and the subtraction are one statement, so two buyers cannot both take the last unit. The row lock makes the second update wait, and it then sees the new value. The primary key on `reservation` makes a retry safe. The key leaves out the warehouse on purpose. Otherwise a retry that picks another warehouse would hold the same line twice. In this version, one line ships from one warehouse.

Commit and Release first change the reservation row with `WHERE state = 'HELD'`. They touch the counts only when that update changed one row. A repeated or late call therefore changes nothing.

**A late Reserve:** A Reserve call can time out, and its message can arrive after the Release for the same order. Release therefore writes a RELEASED row when it finds no reservation. The late Reserve then hits the primary key and holds nothing.

**Several lines:** Lines can live on different shards, so I hold them in parallel. If one line fails, the service releases the others and returns the sold-out lines. No database lock lasts across a network call. Lines that share a shard are locked in SKU order, which prevents deadlocks.

### 2. The order state machine

```text
CREATED -> AWAITING_PAYMENT -> PAID -> CONFIRMED -> SHIPPED -> DELIVERED
   |              |             ^
   v              v             | provider says "captured"
CANCELLED     CANCELLING -------+
                  | provider confirms "void"
                  v
               EXPIRED (release stock)
```

An orchestrator in the order service drives the steps. Every change is a conditional update, such as `SET status = 'PAID' WHERE order_id = :o AND status IN ('AWAITING_PAYMENT', 'CANCELLING')`. The outbox event is written in the same transaction.

A worker scans for orders whose `next_action_at` has passed and repeats the pending step. A crash therefore delays an order and does not lose it. This works only because every step is idempotent.

A buyer can also cancel after CONFIRMED and before shipping. The order then goes through a refund, and a stock movement returns the units to sale.

I choose an orchestrator over services that only react to each other's events. The state sits in one table, so support and on-call staff can see where an order stopped.

### 3. The race between expiry and payment

The risky order of events is this: we release the stock, someone else buys it, and then the first payment arrives.

1. At the deadline, the worker moves the order to CANCELLING. The stock stays held.
2. The worker asks the provider to void the payment session.
3. If the provider confirms the void, the order becomes EXPIRED and the stock is released.
4. If the provider says that the money was already captured, the order becomes PAID and the hold is committed.
5. If the provider does not answer, the worker retries, and the hold stays a little longer.

Some payment methods cannot be voided. A payment may then arrive after expiry. The system tries to take the stock again, and it refunds the buyer in full when that fails.

A normal Reserve cannot do this, because it would meet the RELEASED row and hold nothing. A separate call moves each row from RELEASED straight to COMMITTED and subtracts from available and on_hand in the same transaction. A repeated Release then finds no HELD row and changes nothing. The order moves from EXPIRED to PAID only when every line succeeds. Otherwise a stock movement returns the lines that were taken.

### 4. Payment timeouts and duplicate charges

A timeout means that the result is unknown. The service must not treat it as a failure or open a second payment. It queries the provider with the same idempotency key until it gets a final answer.

The webhook handler checks the signature, inserts the provider's `event_id` under a unique key, and applies a conditional state change. It also checks the amount and the currency against the order. Webhooks can be lost, so a poller queries every payment that has been pending for more than a few minutes.

### 5. A hot SKU in a flash sale

There are 1,000,000 buyers in 10 seconds, which is 100,000 requests per second for one row. I assume that one row accepts about 1,000 conditional updates per second. The 10,000 units would then take 10 seconds to sell, while 990,000 requests wait on a lock.

I add three layers in front of the row:

1. **Gateway:** It requires login, limits each user, and rejects requests as soon as a sold-out flag is set. Each gateway caches that flag for one second.
2. **Admission tokens:** Redis holds a counter that starts slightly above the stock, for example at 1.1 times. A script subtracts one token atomically, and a buyer without a token is rejected at once. About 11,000 requests pass, which is 1.1% of the traffic. I split the tokens over several Redis keys, because 100,000 calls per second is too close to the limit of one node.
3. **Queue and batches:** Admitted requests get a 202 answer and wait in a queue for that SKU. One consumer takes 50 requests at a time and holds stock for all of them in one transaction. That transaction inserts 50 reservation rows and updates the stock row once. The 10,000 units then need about 200 transactions, which one shard can handle easily.

Redis only filters requests, and the database makes the decision. If Redis loses data and admits too many buyers, the conditional update still refuses them. If tokens are lost, a job adds new ones from the database count. The same job adds tokens and clears the sold-out flag when unpaid units return, because otherwise nobody could buy those units.

When a batch asks for more units than are left, the consumer accepts requests in queue order and answers SOLD_OUT to the rest. The hold time can also drop to 5 minutes during a sale, so unpaid units return sooner.

**Alternative:** The stock row can be split into buckets on different shards, for example 10 buckets of 1,000 units. Buckets allow parallel writes, but the last units can be stranded across them. A retry must also return to the bucket that holds its first reservation. I would add buckets only if batching is too slow in a load test.

### 6. Reading orders by seller

Orders are sharded by buyer, so a seller's query would touch every shard. A consumer reads the order events and builds a second table with the key (`seller_id`, day, `order_id`). A consumer ignores any event with an older version than the stored row. The seller view can be a few seconds late, and a very large seller is split into sub-partitions.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| When to hold stock | At order placement | At add to cart | Carts are often abandoned, so cart holds would lock stock for nothing. |
| | | At payment | A buyer could pay and then learn that the item is gone. |
| Cross-service consistency | Saga with compensation | Two-phase commit | The outside provider cannot join our transaction, and locks would last across the network. |
| Stock truth | Relational row per SKU | Redis alone | Redis failover can lose recent writes, and that would oversell. |
| Locking | Conditional update | Read, then compare a version | A hot row causes many version conflicts and retries. |
| Order shard key | Buyer | Seller | Buyers read their orders most, and one large seller would overload a shard. |
| Normal order call | Synchronous hold | Queue for all orders | Buyers get an instant answer. Only sale items use the queue. |
| Search freshness | Seconds late | Synchronous update | Checkout checks again, so old search results cost one extra step at most. |

A smaller company should start with one relational database and one service. Order and stock changes then fit in one transaction, and the saga covers only the payment. I would split them when the write rate or team size needs it.

## **Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Order service crashes after a hold | A worker resumes from `next_action_at`. Holds also have an expiry time as a second check. |
| Inventory shard is down | Orders for its SKUs fail with a clear message. Browsing and other SKUs keep working. |
| Payment provider is down | The circuit breaker opens. We offer another provider for new attempts, and never for an attempt with an unknown result. |
| Kafka is down | Outbox rows wait in the order database. Orders continue, while seller views and emails run late. |
| Redis cache is down | Requests for the same key are merged, and the gateway sheds load to protect the catalog database. |
| Warehouse count is below the reserved count | The system stops sales of that SKU, tries another warehouse, and otherwise refunds the newest orders. |

**A hold and its order can disagree:** The inventory service never releases an expired hold on its own clock. It asks the order service first, because the order may be in CANCELLING with a payment in progress.

**Metrics:** I would watch the order success rate, sold-out rate, p99 latency for each step, and the age of the oldest order in each state. I would also watch outbox lag, webhook delay, lock wait time by SKU, and the share of holds that expire.

**Alerts on correctness:** Three alerts call a person at once. They are any negative stock count, any order with two captured payments, and any paid order without stock after 5 minutes.

**Daily checks:** One job compares our ledger with the provider's settlement file. Another checks that the reserved count of each SKU equals the sum of its HELD rows. A third looks for orders that stopped in a state that is not final.

**Security:** Card numbers never touch our servers, because the provider's page collects them. Each order read checks that the user owns the order. Rate limits and bot checks protect the sale path.

## **Follow-ups:**

1. **Last unit:** The conditional update decides, as deep dive 1 shows. Exactly one buyer changes the row, and the other gets SOLD_OUT.
2. **Provider timeout:** The state is unknown. We query with the same idempotency key and show "payment processing" until the provider gives a final answer.
3. **Payment at expiry:** The CANCELLING state keeps the stock held until the provider confirms the void. A capture wins over the expiry.
4. **Third SKU sold out:** The service calls Release for the first two. The calls are idempotent and are retried until they succeed. The buyer can then order the remaining items.
5. **When to deduct:** I hold at order placement and deduct at payment. For cash on delivery, I commit when the seller accepts the order.
6. **Price change:** The buyer pays the quoted price while the quote is valid. After it expires, the server returns PRICE_CHANGED with a new quote, and the buyer must accept it.
7. **Seller list:** Events build a second table keyed by seller, as deep dive 6 shows.
8. **Coupon:** A coupon follows the same pattern as stock. A unique key on (`coupon_id`, `user_id`) stops a second use, and a conditional update protects a total limit. The coupon is released when the order expires.
9. **Several regions:** The catalog is copied to every region. Each user has a home region for orders, and each warehouse's stock has one owning region. An order for stock in another region makes one remote Reserve call. Data residency rules can require that user data stays in its region, so only the needed order fields cross.
10. **Proof for yesterday:** The ledger has balanced rows that are never edited. I compare it with the provider's file, and I recompute each stock count from the opening count plus all movements. Each difference opens a case.

**Variant answers:**

- **Flash sale:** Use deep dive 5.
- **Many sellers in one cart:** Keep one order and one payment, and give each line a shipment. Each seller's part has its own shipping state, cancellation and partial refund. The ledger records what we owe each seller and pays after the return window.
- **Fifteen minutes only:** Give the tables, the conditional update, the state machine and the expiry race. Mention the hot SKU in one sentence.
- **Live shopping:** There is no warning, so the gateway must detect a hot SKU from its request rate. It then turns on tokens and batching automatically.

## **What a strong answer shows at each level:**

| Level | Expected evidence |
|---|---|
| 1-1 to 1-2 (near L3) | The candidate draws the main services, writes sensible tables, and prevents overselling with an atomic update. |
| 2-1 to 2-2 (near L4) | The candidate also shows the arithmetic, uses idempotency keys, picks shard keys with reasons, and handles hold expiry and payment retries. |
| 3-1 to 3-2 (near L5) | The candidate leads the scope, finds the expiry race without a prompt, treats a timeout as unknown, and separates the hot row problem from the sharding problem. The candidate also plans reconciliation. |
| 4-1 and above (near L6) | The candidate also covers multi-region ownership, migration from one database, cost, team boundaries, and what the business accepts when correctness and availability conflict. |

**Common mistakes:**

- The candidate reads the stock, checks it in code, and then writes it back.
- The candidate treats a Redis lock or counter as the only protection against overselling.
- The candidate writes to the database and to Kafka in two separate steps, with no outbox.
- The candidate spends 20 minutes on catalog and search, and never reaches the order flow.
