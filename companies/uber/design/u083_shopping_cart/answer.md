# u083 answer: Shopping cart for food delivery or e-commerce

**Summary:** A cart is one small versioned document per customer and store. Every accepted edit goes to a replicated key-value store, and Redis only speeds up reads. The cart shows live prices and holds no stock. A quote fixes the price for 10 minutes, and placing the order holds the stock. A durable checkout workflow then creates exactly one order.

All traffic, size and capacity figures are planning assumptions from `question.md`.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 7 on the API and data, 7 on the diagram, 17 on the deep dives and 5 on failures. Lead with checkout, because it carries the money risk.

## **Clarify:**

I would ask these questions and state my default for each one.

| Question | Default | Effect on the design |
|---|---|---|
| Is this food delivery or general e-commerce? | Food delivery | The cart key contains the store. |
| Can one cart mix stores? | No | One checkout creates one order. |
| Is stock counted? | Only for some items, such as groceries | Other items need just an availability check. |
| Which price does the customer pay? | The quoted price, for 10 minutes | We need a stored quote. |
| When is stock held? | When the order is placed | Abandoned carts lock nothing. |
| How fast must another device see an edit? | Within a few seconds, and on every app open | A version hint is enough. |
| Is losing a cart acceptable? | No | The cart needs a durable store. |

**Functional requirements:** The service supports add, update, remove, view, clear, merge, quote and checkout.

**What must never happen:** One cart must not create two orders. A customer must not pay more than the total they accepted. We must not promise more counted stock than we have.

**What may be slightly wrong:** A price or an availability flag on the cart page may be a few seconds old, because the quote and the checkout check them again.

## **Scale:**

**Orders and carts:**

- The busiest hour has 20% of 10M orders, which is 2M orders. That gives 2M / 3,600 = about 556 checkouts/s. The design target is 3 times higher, or about 1,700/s.
- There are 10M x 3 = 30M active carts a day.
- Edits are 30M x 5 = 150M a day. The busiest hour has 30M, so 30M / 3,600 = about 8,300/s. The target is 25,000 writes/s.
- Views are 30M x 20 = 600M a day. The busiest hour has 120M, so 120M / 3,600 = about 33,300/s. The target is 100,000 reads/s.

**Storage:**

- One cart needs about 2.5 KB. Four lines of 250 bytes take 1 KB, the header takes 300 bytes, and a log of 50 recent edits at 24 bytes takes 1.2 KB.
- Account carts: 30M x 70% x 30 days = 630M.
- Anonymous carts: 30M x 30% x 7 days = 63M.
- The upper bound is 693M x 2.5 KB = about 1.7 TB, or 5.2 TB with three copies.

**Partitions:** I assume that one partition takes 1,000 conditional writes/s, and a load test must confirm it. The minimum is 25,000 / 1,000 = 25 partitions. I choose 64, which gives about 390 writes/s and 27 GB on each.

**Cache:**

- Carts active in the last two peak hours number 30M x 20% x 2 = 12M. They need 12M x 2.5 KB = 30 GB, or 60 GB with one replica.
- Redis serves 100,000 views, 25,000 reads that begin an edit, and 25,000 writes per second, or 150,000 operations. At a planned 50,000 operations per node, 3 primaries are the minimum. I choose 6 primaries, so losing one leaves enough capacity.
- At a 90% hit rate, the store serves about 12,500 reads/s, which is 10% of the 125,000 reads.

**What the numbers say:** The write rate is modest, so we can afford a durable write for every edit. Keys are spread by customer, so ordinary carts create no hot key. The hot keys are the prices of a popular store and the stock of a popular item.

## **API:**

The server takes the customer from the login token or from a signed guest token. It never trusts an owner id in the body.

```text
GET    /v1/carts                                   all active carts of the caller
GET    /v1/carts/{store_id}?min_version=8          GetCart
       -> { cart_id, version, state, lines[], notices[], estimate }

POST   /v1/carts/{store_id}/items                  AddItem
       { mutation_id, cart_id, base_version, item_id, option_ids[], quantity }
PUT    /v1/carts/{store_id}/items/{line_id}        UpdateItem, absolute quantity
       { mutation_id, cart_id, base_version, quantity }
DELETE /v1/carts/{store_id}/items/{line_id}        RemoveItem
DELETE /v1/carts/{store_id}/items                  ClearCart
       (both deletes carry mutation_id, cart_id and base_version as query fields)
       every edit -> 200 { cart } | 409 { code, cart }
       codes: VERSION_CONFLICT | CART_LOCKED

POST   /v1/carts/merge        { guest_token }      -> 200 { carts[] }

POST   /v1/carts/{store_id}/quote
       { cart_id, cart_version, address_id, coupon_codes[] }
       -> { quote_id, lines[], fees, discounts, tax, total, expires_at }

POST   /v1/checkouts          Idempotency-Key: <uuid>
       { cart_id, cart_version, quote_id, payment_method_id }
       -> 201 { order_id, state }
       -> 202 { checkout_id, state: PENDING }      the result is not known yet
       -> 409 { code: CART_CHANGED | PRICE_CHANGED | ITEM_UNAVAILABLE
                      | COUPON_INVALID | CHECKOUT_IN_PROGRESS }
GET    /v1/checkouts/{checkout_id}
```

- **Add is relative and update is absolute:** "Add one" means a change, so it needs `mutation_id` to be safe on a retry. "Quantity is 3" is naturally safe to repeat.
- **First add:** The first AddItem sends no `cart_id`. The server creates the cart with a write that succeeds only when no record exists.
- **Conflicts return the cart:** The app can redraw at once and does not need a second request.
- **Money:** Every amount is an integer in minor units with a currency code.

## **Data model:**

| Entity | Store | Key | Main fields |
|---|---|---|---|
| Cart | Replicated key-value store with conditional writes | partition `owner_id`, sort `store_id` | `cart_id`, `version`, `state`, `checkout_id`, `lease_until`, lines, recent edits, `last_order_id`, `expires_at` |
| CartItem | Inside the Cart document | `line_id` | `item_id`, sorted `option_ids`, quantity, note, `seen_unit_price`, `seen_price_version`, `added_at` |
| Price | Pricing service, cached by store | `(store_id, item_id)` | amount, currency, `price_version`, availability flag |
| Promotion | Relational database in the pricing service | `promo_id` | rule, start, end, `total_limit`, `per_user_limit` |
| Redemption | Same database | unique `(promo_id, user_id, slot)` | `checkout_id`, state HELD, USED or RELEASED |
| Quote | Key-value store with expiry | `quote_id` | owner, `cart_id`, `cart_version`, price lines, discounts, tax, total, `expires_at` |
| Order | Sharded relational database | `order_id`, unique `checkout_id` | state, version, copied items and prices |
| StockHold | Inventory database, next to the stock row | unique `(checkout_id, item_id)` | quantity, state, `expires_at` |
| Store | Catalog service | `store_id` | hours, market, `menu_version` |

**One document per cart:** All lines live in one record, so one conditional write changes the cart atomically. A limit of 100 lines keeps the record small.

**Line identity:** `line_id` is a hash of the item, its sorted options and its note. A burger with cheese and a plain burger are two lines. The same choice made on two devices becomes one line.

**Prices in the cart:** `seen_unit_price` only lets us say "the price rose from 1000 to 1100". It is never used to charge the customer.

**Versions and ids:** Every condition checks both `cart_id` and `version`. After an order or an expiry, the next cart gets a new `cart_id`. A phone that was offline for a month therefore cannot match an old version number by accident.

**Cart states:**

```text
            Checkout                 order confirmed
ACTIVE ----------------> CHECKING_OUT --------------> ACTIVE (new cart_id, no lines)
   ^                          |
   +--------------------------+
     payment declined, item sold out, or checkout closed
```

A state change does not raise `version`, because the lines are the same. A quote therefore stays valid after a declined card. Every edit also checks that the state is ACTIVE, and the service removes the Redis entry after a state change.

An anonymous cart has two more states, MERGING and MERGED, which deep dive 3 explains.

## **Architecture:**

```text
        phone            laptop
          |                 |
          +--------+--------+
                   v
        API gateway (login or guest token, rate limits)
          |                          |                   \
          v                          v                    v
     Cart service --------> Pricing service        Checkout service
      |        |             (quotes, promos)      (durable workflow)
      v        v                 |    ^              |    |    |
   Redis    Cart store           v    |              v    |    v
   (reads)  (truth)        price cache|        Order DB   |  Payment
               |            by store  |        + outbox   |  provider
               | change stream        |                   v
               v                      |              Inventory
         Sync service                 |              service
         (version hints)              |                   |
               ^                      |                   |
               |                      |                   |
               +------- event stream (key = store_id) <---+
                          price changed, item delisted, sold out
                                      ^
                                      |
                                Catalog service
```

**Edit path:** The cart service validates the item against the catalog, writes the cart store with a condition, and then updates Redis. The answer goes back after the durable write.

**View path:** The service reads the cart from Redis and falls back to the store. It fetches the store's current prices and flags in one batch, and joins them to the lines in memory.

**Checkout path:** The checkout service locks the cart, creates the order, holds stock and coupons, authorizes payment, and then confirms. It is separate from the cart service, so a slow payment provider cannot use up the servers that handle edits to other carts.

## **Deep dives:**

### 1. Storage, caching and expiry

| Option | Benefit | Problem |
|---|---|---|
| Redis only | It is the fastest and simplest option. | Replication is asynchronous by default, so a failover can lose recent edits. All 1.7 TB would sit in memory. |
| Redis first, database later | Edits are fast and the database sees fewer writes. | A crash loses the edits that were not flushed. |
| Relational rows per line | Queries are flexible. | Each view reads several rows, and we do not need the joins. |
| Key-value store plus a Redis read cache | Edits are durable, and views are fast. | Two copies can differ for a short time. |

I choose the last option. A lost cart often means a lost order, and 25,000 writes/s does not require the risk of the first two options.

**Keeping the cache correct:** The service writes the store first. It then writes Redis with a small script that replaces the entry only when the new version is higher. A slow reader that loaded version 7 cannot overwrite version 8. A new `cart_id` keeps counting from the old version of that key, so the comparison still works after an order. When a cart expired and started again, the script compares `created_at` first.

**Reading your own edit:** The Redis write can fail after the store write. The app therefore sends the highest version it has seen as `min_version`. If the cached cart is older, the service reads the store with strong consistency. Checkout always reads the store.

**Expiry:** A Redis entry lives for 2 hours. The stored cart carries `expires_at`, which moves forward on each edit. Many stores delete expired records late, so the reader also checks the time itself.

### 2. Idempotency and concurrent edits

An edit runs these steps:

1. Read the cart, from Redis when it is there. If `mutation_id` is in the recent edits, return the current cart.
2. If the cart is CHECKING_OUT, return `CART_LOCKED`.
3. If `base_version` equals the stored version, apply the edit.
4. If `base_version` is older, compare the edited line with the lines that changed since then. Apply the edit when the line is untouched. Otherwise return 409 with the current cart.
5. Write with the condition that `cart_id` and `version` still match and that the state is still ACTIVE. If the condition fails, read the cart from the store and start again, with at most 3 tries. A stale cached copy therefore costs one extra try and never loses an edit.

The recent edits hold the last 50 entries of mutation id, line and version. This log answers both questions: "is this a repeat?" and "which lines changed?" When `base_version` is older than the oldest entry in the log, we cannot answer either question. The server then returns 409 and does not guess.

ClearCart touches every line, so it conflicts with any newer edit. The customer sees the new line before it is deleted.

**Why not last write wins:** Writing the whole cart from one device would silently drop the other device's item. A lock held by a device is also wrong, because a phone can lose its connection while it holds the lock.

**Device sync:** The change stream feeds the sync service. It sends `{store_id, cart_id, version}` to other connected devices of that customer, and they fetch the cart if they are behind. A lost hint does little harm, because the app also loads the cart when it opens. The app groups quick taps for 300 ms and sends only the final quantity.

### 3. Merging an anonymous cart

The anonymous cart has the owner id `guest:<random 128-bit id>`, and the device holds it in a signed token. The two carts live on different partitions, so I use a repeatable sequence and avoid a distributed transaction.

1. Change the guest cart from ACTIVE to MERGING, and record the target user. This freezes its lines.
2. Write the account cart with the merged lines. The edit uses the mutation id `merge:<guest cart_id>`.
3. Mark the guest cart MERGED, with an expiry of one day.

A crash after step 1 or 2 leaves the guest cart in MERGING. The next request with that token, or a repair worker, runs step 2 again. The log recognizes the mutation id, so the lines are not merged twice. The merge id also stays in a small separate list on the account cart for one day, because 50 later edits could push it out of the log.

- **Matching lines:** I take the larger quantity. Adding the two quantities would surprise a customer who chose the same meal on both devices.
- **Different stores:** Each store has its own cart, so the guest cart simply becomes a new account cart.
- **Account cart in checkout:** The merge waits, and the worker completes it after the checkout ends.
- **Another user:** A guest cart that records one target user cannot be merged into a second account.
- **Sign-out:** The app starts an empty guest cart. The account cart must not stay visible on a shared computer.

### 4. Which price the customer pays

| Policy | Benefit | Problem |
|---|---|---|
| Lock at add to cart | The customer sees no surprise. | A cart can live for 30 days, and we would honor very old prices. |
| Live price at payment | The price is always current. | The charge can differ from the total on the screen. |
| Quote with a short life | The customer pays the accepted total, and the risk is limited to 10 minutes. | We must store quotes and handle expiry. |

I choose the quote. The checkout page asks the pricing service for a total that covers items, fees, promotions and tax. The quote belongs to one `cart_id` and one `cart_version`, so any edit makes it invalid.

At checkout the rules are:

- If the quote is valid and matches the cart version, we charge its total.
- If the quote has expired, the service prices the cart again. It continues when the new total is equal or lower, and it charges the new total. When the total is higher, it returns `PRICE_CHANGED` and the customer must accept it.
- A valid quote protects the price. It does not protect availability, so a delisted item still stops the checkout.
- If a store publishes a clear mistake, such as a price of 1 cent, operations can revoke all quotes that use that `price_version`.

**Promotions:** The quote checks that a coupon looks valid, and it consumes nothing. The checkout redeems the coupon. The unique key `(promo_id, user_id, slot)` enforces the limit per customer. A conditional update, `SET used = used + 1 WHERE used < total_limit`, enforces the total limit in the same transaction. A failed checkout releases both.

### 5. When stock is reserved

| Moment | Result |
|---|---|
| Add to cart | Three carts exist for each order, so about two thirds of the holds would block stock for nothing. |
| Opening the checkout page | This is fairer to the customer, but many people leave this page too. |
| Placing the order, before payment | Holds are short, and nobody pays for a missing item. |
| After payment | A customer could pay and then learn that the item is gone. |

I hold stock when the order is placed. The cart and the quote only read a flag such as "in stock", "few left" or "sold out".

The inventory service makes the hold in one local transaction:

```sql
BEGIN;
INSERT INTO stock_hold (checkout_id, item_id, qty, state, expires_at)
VALUES (:c, :i, :q, 'HELD', :t)
ON CONFLICT (checkout_id, item_id) DO NOTHING;
-- 0 rows inserted: this is a retry. Return the stored state.

UPDATE stock SET available = available - :q
 WHERE item_id = :i AND available >= :q;
-- 0 rows updated: ROLLBACK and return SOLD_OUT.
COMMIT;
```

The check and the subtraction are one statement, so two customers cannot both take the last unit. Commit and release first change the hold with `WHERE state = 'HELD'`, so a repeated call has no effect. Release writes a RELEASED row when no hold exists, so a delayed hold request cannot take stock later. Two lines can name the same item with different options, so the caller adds their quantities before the call.

**Restaurant dishes:** Most dishes have no count. The checkout reads the availability flag, and the restaurant confirms when it accepts the order. A refusal voids the payment authorization.

### 6. Checkout creates one order

The checkout service runs a durable workflow, which means that a worker saves each step and can resume after a crash. The `Idempotency-Key` becomes `checkout_id`.

1. **Lock:** Write the cart from ACTIVE to CHECKING_OUT, on the condition that `cart_id` and `version` match. Store `checkout_id` and a lease of 15 minutes.
2. **Create:** Insert the order in state PENDING with copied lines and prices, plus an outbox row, in one transaction. `checkout_id` is unique.
3. **Hold:** Hold stock and redeem the coupon.
4. **Authorize:** Ask the provider to authorize the total, with `checkout_id` and the attempt number as its idempotency key.
5. **Confirm:** Move the order to CONFIRMED and commit the holds. The outbox tells the store.
6. **Reset:** Give the cart a new `cart_id`, no lines and the state ACTIVE, and record `last_order_id`.

**One device presses twice:** The same key finds the same `checkout_id`, so the server returns the existing result. If the key arrives with a different cart or quote, the server refuses it.

**Two devices press at once:** Their keys differ, but only one conditional write can lock the cart. The other device gets `CHECKOUT_IN_PROGRESS` with the active `checkout_id`, and it shows that order.

**A step fails:** The workflow releases the stock and the coupon, voids any authorization, cancels the order and returns the cart to ACTIVE. The customer keeps the items.

**The lease expires:** The lease alone must not unlock the cart, because a slow workflow might still create the order. A repair worker first asks the order database to close that `checkout_id`. If no order exists, it inserts a CANCELED row under the same unique key, and a late insert then fails. The worker unlocks the cart only after the order has a final failed state.

**The payment result is unknown:** The checkout stays PENDING and the client gets 202. The worker asks the provider for the status with the same key. It never starts another attempt while the result is unknown. If the stock hold is close to its end, the worker voids the authorization first and releases the stock only after the void is confirmed.

### 7. Price changes and delisted items

A direct approach would find every cart that contains a changed item and rewrite it. One popular item can sit in 200,000 carts, so one event would cause 200,000 writes. Most of those carts will never be opened again.

I use two cheaper paths.

- **On read:** The view joins the lines with current prices and flags. A changed price adds a notice, and a delisted item is shown as unavailable. The service does not silently delete the line. The quote refuses the cart until the customer removes it.
- **For open screens:** Catalog and pricing events are partitioned by `store_id`. A consumer updates the price cache and tells the sync service, which sends "store changed" to the open carts of that store. Each app waits a random time of up to 30 seconds and then loads the cart again. For 50,000 open carts, that adds about 1,700 reads/s.

Each event carries a `price_version`, and the cache ignores a version that is not newer. Duplicates and late events therefore cause no harm. Cached prices also expire after 60 seconds, so a lost event heals itself. A store that changes 500 prices sends one batch event.

**Hot stores:** Each cart server keeps the prices of popular stores in its own memory for 5 seconds. Thousands of views per second then need only one shared cache read per server every 5 seconds.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Source of truth | Durable key-value store | Redis alone | Losing carts costs orders, and the write rate is affordable. |
| Cart shape | One document | One row per line | One conditional write covers the cart. The limit is that a very busy shared cart has more conflicts. |
| Concurrency | Version check with retry by line | Last write wins | We do not lose an item from another device. |
| Price | 10 minute quote | Live price or a long lock | The customer pays the accepted total, and the drift is limited. |
| Stock | Hold at order placement | Hold at add | Abandoned carts do not block sales. The cost is an occasional "sold out" at the last step. |
| Price events | Join on read | Rewrite all carts | The work follows the carts that people open. The cost is one more lookup per view. |
| Edits during checkout | Refused | Allowed on a copy | The rule is simple to explain. The cost is a locked cart while a bank check runs. |
| Checkout | Workflow with compensation | Two-phase commit | The payment provider cannot join our transaction. |

**When I would change my mind:** For concert tickets or a flash sale, I would hold at add time with a visible timer. For very small traffic, I would drop Redis and serve every view from the store.

**Changes for e-commerce:** The sort key becomes a constant such as `main`, because one cart holds many merchants. Each line stores its `merchant_id`. Checkout creates one parent order and one child order per merchant, and it holds stock for every line before it authorizes the total. If one line is sold out, the workflow releases the other holds and shows the customer which line failed.

## **Failure modes and monitoring:**

| Failure | What the customer sees | Response |
|---|---|---|
| Redis loses a node | Some views are slower. | Reads fall back to the store. If the store nears its limit, we refuse cart badge reads first, and the app shows its local copy. |
| Pricing is down | The cart shows items and the last seen prices, marked as not current. | Edits continue. Quotes and new checkouts stop. |
| Inventory is down | Counted items cannot be ordered. | We do not guess. Carts without counted items can continue. |
| Cart store partition is down | Those customers can view a cached cart and cannot edit it. | The replica takes over. The app queues edits with their mutation ids. |
| Payment provider is slow | The order shows "confirming payment". | A circuit breaker stops new attempts, and the worker checks open ones. |
| Workflow worker crashes | The checkout is delayed. | Another worker resumes from the saved step. |
| Event stream is late | Some prices are old for up to 60 seconds. | The cache expiry limits the delay, and the quote checks again. |

**Business metrics:** I would watch adds per second, quotes per cart, checkout success, and the share of checkouts that fail with `PRICE_CHANGED` or `ITEM_UNAVAILABLE`. A sudden fall in adds per second is the fastest sign of a broken client.

**System metrics:** I would watch latency at the 99th percentile for each call, the cache hit rate, the 409 rate, retries per edit, event delay, and the age of the oldest PENDING checkout.

**Safety checks:** A job runs every few minutes and expects zero results. It looks for carts locked past the lease, authorizations without a live order, holds without an open checkout, and two confirmed orders with the same `cart_id`.

**Tests before launch:** I would replay each edit twice, stop the worker after every checkout step, and run two checkouts on one cart in parallel. I would then turn off Redis at peak load in a test environment.

## **Follow-ups:**

1. **Why not Redis only?** A failover can lose the latest edits, and long-lived carts would fill memory. If the interviewer accepts lost carts, Redis only is simpler and cheaper.
2. **When would you reserve earlier?** I would do it when stock is scarce and demand is sudden. The hold needs a short timer, a limit per customer and a visible countdown.
3. **How is a repeated add safe?** The retry carries the same `mutation_id`, and the cart log recognizes it. If the log is too short to know, the server returns 409 with the current cart.
4. **What happens on a payment timeout?** The cart stays locked, the stock stays held and the total does not change. The worker finds the real result before it confirms or releases anything.
5. **What if the merge crashes?** The guest cart is in MERGING, and the next request completes the merge. The customer may briefly see only the account items.
6. **What if 500 prices change with 50,000 carts open?** One batch event updates the price cache. The apps reload over 30 seconds, which adds about 1,700 reads/s and no cart writes.
7. **How do you limit a coupon?** A unique row limits each customer, and a conditional counter limits the total. At a high redemption rate, I would split the 10,000 uses into 10 counters of 1,000. The last uses then need a check of the other counters.
8. **How would you support a group order?** The cart gets its own id as the key, a member list and a host. Each line records who added it, so two people do not share a line. Only the host can check out. Ten editors on one document are fine, and a live connection sends each new version.
9. **How would you run several regions?** Each customer has a home region that takes all writes for the cart. Other regions forward edits and keep read copies. If the home region fails, an asynchronous copy can miss the last seconds of edits. I accept that for carts. For orders, I would use synchronous copies across zones and move the customer only after the old region is fenced off, which means that it can no longer write. Accepting writes in every region is the alternative, but a union merge can bring back a deleted item.
10. **How do you handle one million concurrent checkouts?** I first ask whether that means open checkouts or arrivals per second. If one million checkouts are open and each lasts 2 seconds, the rate is 500,000/s, which is about 300 times our target. I would admit customers through a waiting room at the rate that payment and inventory can take. If each lasts 5 minutes because people are at the bank page, the rate is 1M / 300 = about 3,300/s, which is 2 times our target. More partitions and workers then solve it.

**Flash sale variant:** For 1,000 units and 200,000 customers, a counter in front of inventory admits slightly more than 1,000 requests and refuses the rest at once. The conditional update in the database still makes the final decision.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate defines the calls and the data model, picks a durable store with a cache, and explains expiry. They make a repeated add safe and explain why the cart price is not final.
- **Senior (L5):** The candidate leads the discussion and shows the arithmetic. They compare the moments for the price lock and the stock hold, and they choose with reasons. They walk through two devices at checkout, a crash in the merge and an unknown payment result.
- **Staff (L6):** The candidate draws clear ownership lines between cart, pricing, inventory and orders. They connect the hold and quote rules to business cost, and they name the numbers that would change each rule. They plan the rollout, the safety checks and the move from one store per cart to many.

**Common weak points:** Weak answers reserve stock on every add, or rewrite every cart on a price change. They call a system idempotent without saying where the key is stored. They unlock a cart on a timer without checking the order.
