# m091: Food ordering and delivery platform, full answer

**Core position:** The three kinds of data need three different guarantees. The cart is durable and versioned. The order is strongly consistent, with an event log. The live location is a lossy value that the next report replaces.

All traffic, latency and size figures below are planning assumptions. They are not figures from the report or from a real company.

**Time plan for 45 minutes:** Use 5 minutes to clarify, 4 for scale, 6 for APIs and data, 8 for the diagram, 17 for the deep dives and 5 for failures. If setup takes 10 minutes, shorten the diagram and keep the deep dives on the cart and location.

## **Clarify:**

Ask these questions, then state a default and move on.

| Question | Default |
|---|---|
| Which users are in scope? | Customers, merchants and drivers are in scope. |
| Can one cart mix stores? | No. There is one active cart per customer and store. |
| When is the customer charged? | Payment is authorized at checkout and captured after the merchant accepts. |
| How deep should dispatch go? | It needs a nearby search, an offer and a safe assignment. |
| How fresh is the map? | The position is under 10 seconds old at the 95th percentile. |
| What must never happen? | We never charge twice, lose a paid order or give one delivery to two drivers. |

**Targets:** Checkout responds within 2 seconds at the 95th percentile, including payment. A cart edit takes under 200 ms. Order status is available 99.99% of the time. Live tracking can aim for 99.9%, because an order can finish without the map.

## **Scale:**

**Orders:**

- The average is 10M / 86,400 s = about 116 orders/s.
- The busiest hour has 20% of 10M = 2M orders, and 2M / 3,600 = about 556 orders/s.
- A burst factor of 3 gives a design target of about 1,700 orders/s.
- Eight events per order give 1,700 x 8 = about 13,600 event writes/s.

**Carts:**

- Assume 3 carts per order and 5 edits per cart. That gives 10M x 3 x 5 = 150M edits/day.
- The busiest hour has 30M edits, and 30M / 3,600 = about 8,300 writes/s.
- Seven days of 2 KB carts need 30M x 7 x 2 KB = 420 GB before replication.
- A sharded durable store handles this load easily. This number drives the cart decision below.

**Driver location:**

- Each delivery takes about 30 driver minutes, so 2M orders/hour x 0.5 hour = 1M orders in progress.
- With 1.25 orders per trip, 1M / 1.25 = 800K busy drivers. Another 200K are idle.
- Busy drivers report every 4 s on average, which gives 800K / 4 = 200K writes/s.
- Idle drivers report every 20 s, which gives 200K / 20 = 10K writes/s. The total is 210K writes/s.
- At about 400 bytes on the wire, ingress is 210K x 400 B = 84 MB/s, or about 0.67 Gbps.
- A day holds about 6 peak-equivalent hours, so it has 210K x 21,600 s = about 4.5B points.
- Raw points of 100 bytes need about 450 GB/day, or 1.4 TB/day with three copies.

**Live viewers:**

- If 40% of 1M active orders have the screen open, there are 400K open connections.
- One update every 4 s gives 100K messages/s. At 200 bytes each, egress is only 20 MB/s. This is an upper bound, because the car appears on the map only after pickup.

**Menus:**

- Assume 500M menu views/day. The busiest hour has 100M views, or about 27,800 reads/s.
- A compressed menu of 30 KB gives 500M x 30 KB = 15 TB/day.
- Ten photos of 40 KB per view would add 200 TB/day. Photos are therefore the main bandwidth cost.

**Order storage:** One order with its items and events needs about 5 KB. That gives 50 GB/day, or about 18 TB/year before replication.

**What the numbers say:** Location dominates writes, and photos dominate bandwidth. Orders are small in volume, so we can afford strong transactions for them.

## **API:**

The server takes the user identity from the session token. It never trusts a user id in the body.

```text
GET  /v1/stores/{store_id}/menu                      -> menu, menu_version (ETag)

PATCH /v1/carts/{store_id}/items/{line_id}           AddToCart / set quantity
     { mutation_id, item_id, options[], quantity, base_version }
     -> 200 { cart, version }  | 409 { cart, version }

POST /v1/orders                                      Checkout
     Idempotency-Key: <uuid>
     { cart_id, cart_version, address_id, payment_token, quoted_total }
     -> 201 { order_id, state, version }
     -> 202 { order_id, state: CREATED }             payment result still unknown
     -> 409 { reason: PRICE_CHANGED | CART_CHANGED | ITEM_UNAVAILABLE }

GET  /v1/orders/{order_id}                           GetOrderStatus
     -> { state, version, eta, driver_position?, position_age_s? }
GET  /v1/orders/{order_id}/stream                    server-sent events

POST /v1/orders/{order_id}/transitions
     { command_id, action: ACCEPT | READY | PICK_UP | DELIVER | CANCEL, expected_version }

POST /v1/drivers/me/locations                        UpdateDriverLocation
     { session_id, points: [{ seq, lat, lng, accuracy_m, speed, heading, device_ts }] }
     -> 202 { next_interval_s }

POST /v1/offers/{offer_id}/accept   { command_id }   -> 200 | 409 offer expired
```

Three details matter here.

- **Quantity is absolute:** The client sends "quantity is 3" and not "add one more". A retry then has the same result.
- **The server sets the reporting interval:** `next_interval_s` lets us slow all drivers down during overload without an app release.
- **Every command has an id:** The server uses it to recognize a retry.

## **Data model:**

| Entity | Store | Key | Main fields | Indexes |
|---|---|---|---|---|
| MerchantMenu | Document or relational store, plus cache and CDN | `(store_id, menu_version)` | items, options, prices, photo keys | `store_id -> current_version` |
| ItemAvailability | Key-value store | `(store_id, item_id)` | available, updated_at | none |
| Cart | Replicated key-value store | `(owner_id, store_id)` | cart_id, version, lines, recent mutation ids, expires_at | `cart_id`, TTL on `expires_at` |
| Order | Sharded relational database | `order_id` | customer_id, store_id, cart_id, cart_version, state, version, price snapshot, address snapshot | `(customer_id, created_at)`, `(state, updated_at)`, unique `(customer_id, idempotency_key)`, unique `(cart_id, cart_version)` for orders not canceled |
| OrderEvent | Same shard as Order | `(order_id, seq)` | command_id, actor, from, to, reason, time | unique `(order_id, command_id)` |
| Outbox | Same shard as Order | `event_id` | payload, published_at | unpublished rows |
| Payment | Same shard as Order | `(order_id, attempt)` | provider_ref, status, amount | `provider_ref` |
| Delivery | Same shard as Order | `delivery_id` | order_id, driver_id, state, version | `order_id` |
| DriverAssignment | Key-value store with conditional writes | `driver_id` | status, active deliveries, lease_until, version | none |
| DriverLocation (live) | In-memory store | `driver_id` | lat, lng, session_id, seq, device_ts, server_ts, TTL 60 s | cell index for available drivers |
| DriverLocation (history) | Object storage | `(date, market, driver_id)` | sampled, compressed points | partition columns |

**Order sharding:** We shard by a hash of `customer_id`, and `order_id` carries the shard number. One lookup then finds an order from its id alone. Customer history and both unique checkout rules also stay on one shard.

**Merchant view:** A merchant needs all open orders for one store, and those orders sit on many shards. A consumer builds a separate table keyed by `(store_id, state, created_at)` from the event stream. The merchant's action still goes to the main order row, so a late view cannot cause an illegal transition.

**Price snapshot:** The order copies item names and prices. A later menu edit must not change an old receipt.

## **Architecture:**

```text
 Customer app        Merchant app          Driver app
      |                   |                    |
      v                   v                    v
  +-------+      +-----------------------------------+
  |  CDN  |      | API gateway: auth, rate limits     |
  +---+---+      +--+--------+---------+----------+--+
      |             |        |         |          |
      v             v        v         v          v
   Menu svc     Cart svc  Order svc  Dispatch  Location svc
      |             |        |  \      |   |      |      |
  menu DB +      cart KV  order DB \   |   |  live store  location
  cache          (+cache) + events  \  |   |  + cell      stream
                          + outbox   \ |   |    index        |
                             |     payment |      |          +--> sampler -> object store
                             v     provider|      v          +--> ETA service
                        order stream ------+   publish by
                         |     |     |         delivery_id
                         v     v     v            |
                    merchant notify  analytics    v
                    view     service        Tracking gateway
                               |            (server-sent events)
                               v                  |
                         phone push               v
                                             Customer app
```

**Order path:** The client calls the cart service, then checkout. The order service writes the order, calls the payment provider and records the result. The outbox publishes each change, and the merchant view, notifications and dispatch consume it.

**Location path:** The driver app sends points to the location service. The service updates the live value and publishes to the tracking gateway. It also appends to a stream for ETA and history. This path never writes to the order database.

## **Deep dives:**

### 1. Cart persistence

**Decision:** Every accepted cart edit is written to a replicated durable store. A cache is optional and serves reads only.

The options compare as follows.

| Option | Benefit | Problem |
|---|---|---|
| Phone only | It is free and works offline. | A second device sees nothing, and a reinstall loses the cart. |
| Cache only | It is very fast. | A failover or eviction can lose carts. |
| Cache first, database later | It has fast writes and few database writes. | A crash loses recent edits, and two copies can disagree. |
| Durable store on each edit | It survives failures and syncs devices. | Each edit costs a few more milliseconds. |

The peak is only about 8,300 writes/s, so the durable option costs little. A lost cart costs an order. The cache-first design would solve a load problem that we do not have.

**Consistency:** The cart needs per-cart ordering, and the customer must see their own edits. It does not need a transaction across menu, stock and payment. We use a conditional write on `version` within one key. Checkout performs the strict checks.

**Conflicts:** Suppose the phone and laptop both start from version 7. The phone writes version 8. The laptop then fails its conditional write. The server reloads the cart and applies the laptop's edit again if it touches a different line. If both edited the same line, the server returns 409 with the current cart, and the app shows it.

**Retries:** The cart keeps its last 50 mutation ids. A repeated id returns the current cart without a new write.

**Devices and login:** Another device loads the cart when the app opens or returns to the foreground. A live cart connection is not worth its cost. A guest cart uses a random id held on the device. At login, the server merges it into the account cart for the same store. It keeps the union of lines and takes the larger quantity for a matching line. It does not add the quantities, because a repeated merge would then double them.

**Fewer writes:** The app waits about 300 ms and sends only the final quantity after quick taps. Carts expire after 7 days without an edit.

### 2. Checkout without a double charge

1. The server loads the cart and compares it with `cart_version`.
2. It reads current prices and availability. If the total differs from `quoted_total`, it returns 409 and asks the customer to confirm.
3. One transaction inserts the order as Created with its snapshot, first event and outbox row.
4. The server asks the provider to authorize, with `order_id:attempt` as the provider's idempotency key.
5. On success, a second transaction moves the order from Created to Paid.
6. A consumer clears the cart only if the cart is still at the version that was ordered.

**Two kinds of duplicate:** The idempotency key catches a retry from one device. The unique `(cart_id, cart_version)` rule catches two devices that send different keys. The second request receives the first order.

**Payment timeout:** A timeout means that the result is unknown. The order stays Created and the client gets 202. A worker asks the provider for the status with the same key. We never start a new attempt until the old one has a known result. If the card was declined, the customer tries another card on the same order with the next attempt number. An unpaid order is canceled after 10 minutes, and any authorization that appears later is voided.

**No transaction during the payment call:** An open database transaction would hold locks while we wait for an outside service.

### 3. Order state machine

```text
Created --authorized--> Paid --accept--> Accepted --pick up--> PickedUp --hand off--> Delivered
   |                     |                  |
   +------ cancel -------+----- cancel -----+----------------> Canceled
```

| From | To | Who may do it | Effect |
|---|---|---|---|
| Created | Paid | payment worker | The merchant sees the order. |
| Paid | Accepted | merchant | Payment capture and dispatch start. |
| Accepted | PickedUp | assigned driver | Live tracking starts for the customer. |
| PickedUp | Delivered | assigned driver | The trip closes and tracking stops. |
| Created, Paid | Canceled | customer, merchant, timeout worker | Any authorization is voided. |
| Accepted | Canceled | support | The driver is released and a refund starts. |

Delivered and Canceled are final. "Food is ready" is a timestamp on the order, because it does not change who owns the next step. Driver assignment has its own small state machine on Delivery: Searching, Offered, Assigned, PickedUp, Delivered. A driver change then does not move the order backward.

**One transition:**

```sql
BEGIN;
SELECT state, version FROM orders WHERE order_id = :id FOR UPDATE;
-- If (order_id, command_id) exists in order_event, return that result.
-- If expected_version is stale, or the move or the actor is not legal, roll back and return 409.
UPDATE orders SET state = :to, version = version + 1 WHERE order_id = :id;
INSERT INTO order_event (order_id, seq, command_id, actor, from_state, to_state, reason, at)
VALUES (:id, :version + 1, :command_id, :actor, :from, :to, :reason, now());
INSERT INTO outbox (event_id, payload) VALUES (:event_id, :payload);
COMMIT;
```

- **Idempotent:** A retry with the same `command_id` finds its old event and returns the same answer.
- **Traceable:** The log records who acted, when, why, and the states before and after.
- **No lost message:** The state, event and outbox row commit together. A relay publishes the outbox at least once, so consumers skip any `(order_id, seq)` that they have processed.
- **Ordered:** The stream is partitioned by `order_id`. A consumer that sees a gap in `seq` reads the order again.

The current state stays in the order row, and the log explains it. Full event sourcing would rebuild state from the log on each read. That adds work and brings little benefit for about eight events per order.

### 4. Dispatch at a high level

1. Dispatch reads the Accepted event and estimates when the food will be ready.
2. It searches the cell that holds the store and then the neighboring cells for available drivers.
3. It ranks a short list by road travel time and reads the assignment records to drop busy drivers.
4. It reserves one driver with a conditional write and a lease of about 20 seconds.
5. The driver accepts. Dispatch then sets `driver_id` on Delivery only if its state is still Offered for that offer.
6. If the driver declines or the lease ends, dispatch tries the next driver.

The live index only suggests drivers. The assignment record decides. A stale position can produce a poor offer, but it cannot give a delivery to two drivers. The driver record and the order sit on different shards, so a repair job releases any reservation that has no matching delivery.

### 5. Driver location

**Update frequency:** The rate depends on what the driver is doing.

| Driver state | Interval |
|---|---|
| Idle and available | 20 s |
| Driving to the store or the customer | 4 s |
| Within about 500 m of the stop | 2 s |
| Standing still | 30 s heartbeat |

The app animates the car between points. A 1-second interval would raise 200K writes/s to 800K writes/s for busy drivers, and it would drain phone batteries. The customer would see little difference.

**Write amplification:** A simple design writes each point to a database, two indexes and three replicas. Ours does the following:

- One small overwrite goes to the live store.
- One batched append goes to the stream.
- The cell index changes only when an available driver enters a new cell or changes status.
- The history keeps about one point in five at about 16 bytes. That is 0.9B x 16 B = about 14.5 GB/day, compared with 450 GB/day of raw points.

**Out-of-order points:** The live store accepts a point only if `(session_id, seq)` is newer. A new driver session gets a larger session id from the server. Without this check, a delayed packet would move the car backward.

**Sharding:** Live positions are sharded by a hash of `driver_id`. Each driver writes to one key at a low rate, so these keys spread evenly. If one shard safely takes 50K writes/s, then 210K / 50K = 5 shards are the minimum. I would run 16, so that a lost shard or a busy evening leaves room.

**Geographic index:** Available drivers are stored in sets keyed by map cell, with cells of about 0.7 square kilometers. I would use a hexagonal or S2-style grid, because a search is then a cell and its neighbors. A geohash also works, but a search must handle cell borders carefully. An R-tree gives exact shapes, but rebalancing it for constantly moving points costs more.

**Hot keys:** Sharding by city would put a large city on one machine. We shard by cell instead. A stadium can still overload one cell. We split that cell into smaller child cells, or spread its set over several suffixes and read all of them. Dispatch workers can also share a cell's candidate list for about one second.

**Push or poll:** Customers with the tracking screen open get server-sent events. The traffic goes one way, so a WebSocket adds features that we do not need.

- Polling every 4 s would need the same 100K requests/s. At about 1 KB each, it would move 100 MB/s, compared with 20 MB/s for push.
- Push also lets us send nothing when the car has not moved.
- The cost of push is 400K open connections and a way to route messages to them.
- If the stream fails, the app polls GetOrderStatus every 10 s with random jitter.
- If the app is in the background, a phone notification reports state changes only.

**Routing:** Each tracking gateway subscribes to the deliveries that its clients watch. A location message may be lost, because the next one replaces it. An order state change may not be lost. On connect, the client reads the current order and its version. It then ignores older versions, and it reads again if it sees a gap.

**Privacy:** The customer sees the driver only for their own order, and only from pickup to delivery. Exact history has a short retention period and limited access.

### 6. Consistency summary

| Data | Guarantee | Reason |
|---|---|---|
| Menu | It may be about 60 s stale. | Checkout checks price and availability again. |
| Cart | Writes to one cart are ordered, and customers read their own edits. | A lost edit is annoying, but no money moves. |
| Order and payment | Writes are linearizable per order. | Money and food depend on them. |
| Driver assignment | A conditional write covers each driver. | A driver must not receive two conflicting offers. |
| Live location | The latest report wins, and loss is allowed. | The next point arrives within seconds. |

## **Trade-offs:**

1. **Durable cart or cache-only cart:** I choose durable. It costs a few milliseconds and about 420 GB. It protects purchases and syncs devices. I would add a write-behind cache only if edits grew far beyond 8,300/s.
2. **Relational orders or an eventually consistent store:** I choose sharded relational transactions. The cost is a separate merchant view that can lag by a second or two. At 1,700 orders/s, correctness is worth more than cheaper writes.
3. **Live value in memory or every point in a database:** I choose memory plus a sampled history. We may lose a few seconds of positions in a crash. We avoid 210K durable, indexed writes per second.
4. **Push or poll:** I choose push for open screens, with polling as the fallback. We accept the work of managing connections.

**Cost reductions:** Photos come first. Serve small modern formats through a CDN and cache them under names that change with their content. Next, sample and compress location history. Then move orders older than about 90 days to cheaper storage.

## **Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Cart store is slow | The app keeps a local copy and sends edits again with the same mutation ids. |
| Menu database is down | The CDN and cache serve the last menu. Checkout stops for a store whose price cannot be checked. |
| Payment provider is down | A circuit breaker stops new calls. Unknown payments go to the status worker. |
| Order database primary fails | A synchronous replica takes over. Clients retry with the same keys. |
| Live location shard is lost | Drivers refill it with their next report, within about 30 s at most. The app shows the last position and its age. |
| Location traffic is too high | The server raises `next_interval_s`, for idle drivers first. |
| Tracking gateway fails | Clients reconnect with random delay, or they poll. |
| Stream consumer falls behind | Order writes continue. The merchant view is late, so a repair job fills it from the order database. |
| Merchant does not respond | A timer cancels the order after about 5 minutes and voids the payment. |

**Merchant repair job:** Every minute, the job scans each order shard for recent Paid orders that nobody has accepted. It adds any missing ones to the merchant view and alerts the merchant. An index on `(state, updated_at)` keeps the scan small.

**Timeouts and retries:** Internal calls get 200 to 500 ms, and payment gets about 5 s. When payment passes 1.5 s, the API returns 202, so checkout meets its 2 s target. We retry only calls that are idempotent, at most twice, with growing random delay. A retry budget of about 10% of traffic prevents a retry storm.

**What to shed first:** Slow the location updates, then turn off live maps, then simplify ETAs. Keep checkout, merchant accept, pickup and delivery alive to the end.

**Metrics:**

- **Business:** Track checkout success rate, orders per minute against the normal value for that hour, and cancellations by reason.
- **Order health:** Track the age of the oldest order in each state. This finds stuck orders that error rates miss.
- **Money:** Track authorizations without an order, unknown payments older than 5 minutes, and duplicate captures. The target for duplicates is zero.
- **Location:** Track position age at the 95th percentile, rejected old points, and the load of the busiest cell.
- **Pipelines:** Track outbox age, consumer lag and connection count per gateway.

Page a person when checkout success drops, when Paid orders wait too long, or when a duplicate capture appears. A stale map creates a ticket first. The `order_id` appears in every trace, so support can rebuild one order's history.

**Rollout:** Release by market, starting with a small city. Shadow-test a new dispatch rule on recorded orders before it makes real offers.

## **Follow-ups:**

These answers match the practice follow-ups in `question.md`.

1. **Two devices press Checkout:** The unique `(cart_id, cart_version)` rule lets one insert succeed. The other request returns that same order.
2. **Payment timeout:** We do not know yet, and the app says that payment is being confirmed. The worker asks the provider with the same key. A second attempt starts only after the first one is known to have failed.
3. **Cancel against accept:** Both commands lock the same order row, so one goes first. If accept wins, the cancel gets 409 and support takes over. If cancel wins, the merchant gets 409 and does not start cooking.
4. **Stadium event:** The cell sets and dispatch for those blocks heat up first. Per-driver location writes stay evenly spread. We split hot cells, share candidate lists and lengthen the quoted delivery time.
5. **Lost location shard:** Maps show an aging position, and dispatch finds fewer drivers for some seconds. Order state is safe. A replica shortens the gap.
6. **Three customers and one driver:** The tracking service checks the order on every subscription. Each customer sees their own stop count, such as "one stop before yours". The map shows the exact position only when their stop is next and the car has moved away from the previous stop. Before that, it shows only a coarse area, because the place where the car stops would reveal another customer's address.
7. **Scheduled orders:** Add a `scheduled_for` time and a durable timer. Validate the cart at purchase. Send the order to the merchant at the scheduled time minus the preparation time. A card authorization can expire, so authorize close to the start time.
8. **Several regions:** Each market has a home region that owns its orders, drivers and dispatch. Menus are copied everywhere. A regional failover moves whole markets, and we block writes in the old region first. This avoids two regions accepting changes to one order.

## **What a strong answer shows at each level:**

- **E4:** The candidate draws working cart, order and location flows. They choose sensible stores, define the order states, and add idempotency when prompted.
- **E5:** The candidate narrows the scope and leads the discussion. They use the 8,300 cart writes/s and 210K location writes/s to justify different stores. They raise duplicate checkout, unknown payments and out-of-order points without a prompt. They also cover operation, because one report in this bank says that E5 design answers should address maintenance and live issues.
- **E6:** The candidate adds regional ownership, a migration and rollout plan, cost priorities, and a clear order for shedding load. They explain which decisions are hard to reverse, such as the order shard key.

**Common mistakes:** Weak answers keep the cart only in a cache without a reason. They write every location point to the order database. They treat a payment timeout as a failure. They list many components and never defend a choice.

**Use of AI in this round:** State your own decision first. Then ask the assistant to attack it, for example by listing failure cases for checkout. Check its arithmetic aloud. Many reports say that the assistant was never turned on, so practice without it.
