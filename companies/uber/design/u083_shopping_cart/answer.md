# u083 answer: Shopping cart for food delivery or e-commerce

**Summary:** A cart is one small versioned document per customer and store. Every accepted edit goes to a replicated key-value store, and Redis only speeds up reads. The cart shows live prices and holds no stock. A quote fixes the price for 10 minutes, and placing the order holds the stock. A durable checkout workflow then creates exactly one order.

All traffic, size and capacity figures are planning assumptions from `question.md`, except where the text names the Feb 2026 page.

**Two reported forms:** The May 2026 card asks for the full scope, and the Feb 2026 page asks for a marketplace cart, where each pair of user and merchant has at most one active cart. The design below already keys a cart by customer and store, so it fits both. Deep dives 8 to 13 hold the parts that only the Feb 2026 page asks for: tables and indexes, the price copy, hot carts, the shard key, cleanup and the rating lists.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 7 on the API and data, 7 on the diagram, 17 on the deep dives and 5 on failures. Lead with checkout, because it carries the money risk. For the marketplace form, lead with the one-cart rule, the tables and the version check, because the page names these as the graded points. Its plan gives about 5 minutes each to requirements, data and API, then 15 to 25 minutes to the design and 15 to 20 to scaling.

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
| Is a list of top-rated products part of the cart service? | No, it is an extension | It gets its own pipeline (deep dive 13). |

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

**Numbers of the Feb 2026 page:**

- Edits are 10M x 3 = 30M a day, and 30M / 86,400 = about 347/s. A peak of 20 times the average is about 7,000/s.
- Reads are 10M x 20 = 200M a day, and 200M / 86,400 = about 2,315/s. A peak of 10 times the average is about 23,000/s.
- There are 50M active carts x 5 items = 250M item rows. At 250 bytes each, they take 62.5 GB before indexes and copies.

These rates are about 4 times lower than the plan above, so the same design holds with room to spare. The hard part of this form is correct edits inside one cart. Raw throughput is the smaller problem.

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

**One PATCH call for all edits:** The Feb 2026 page uses a single edit call with a list of operations. I would offer it when the interviewer prefers one endpoint.

```text
PATCH /v1/users/{user_id}/carts/{merchant_id}      Idempotency-Key: <uuid>
      { expected_version: 17,
        operations: [ { type: "set_quantity", sku_id: "sku_1", quantity: 3 } ] }
      -> 200 { cart_id, new_version: 18, subtotal_amount: 37.50, conflict: false }
      -> 409 { latest version and cart }           expected_version is old

POST  /v1/users/{user_id}/carts/{merchant_id}/checkout
      -> { checkout_id, cart_id, pricing_revalidated, inventory_validated,
           status: "ready_for_payment" }
```

- **All or nothing:** The operations of one call run in one transaction, so they all apply or none does.
- **Two different guards:** The key recognizes a repeated request. The version recognizes a request that was built on an old cart. One of them cannot replace the other.
- **Order of the checks:** The server checks the key first. A retry of a successful edit carries an old version, and it must get the stored answer and no 409.
- **Owner in the path:** The server compares `user_id` with the login token and refuses a mismatch.
- **Amounts:** The page sends decimals such as 37.50, and this block keeps its form. I would send 3750 with a currency code.

## **Data model:**

| Entity | Store | Key | Main fields |
|---|---|---|---|
| Cart | Replicated key-value store with conditional writes | partition `owner_id`, sort `store_id` | `cart_id`, `version`, `state`, `checkout_id`, `lease_until`, lines, recent edits, `last_order_id`, `expires_at` |
| CartItem | Inside the Cart document | `line_id` | `item_id`, sorted `option_ids`, quantity, note, `seen_title`, `seen_image`, `seen_unit_price`, `seen_price_version`, `added_at` |
| Price | Pricing service, cached by store | `(store_id, item_id)` | amount, currency, `price_version`, availability flag |
| Promotion | Relational database in the pricing service | `promo_id` | rule, start, end, `total_limit`, `per_user_limit` |
| Redemption | Same database | unique `(promo_id, user_id, slot)` | `checkout_id`, state HELD, USED or RELEASED |
| Quote | Key-value store with expiry | `quote_id` | owner, `cart_id`, `cart_version`, price lines, discounts, tax, total, `expires_at` |
| Order | Sharded relational database | `order_id`, unique `checkout_id` | state, version, copied items and prices |
| StockHold | Inventory database, next to the stock row | unique `(checkout_id, item_id)` | quantity, state, `expires_at` |
| Store | Catalog service | `store_id` | hours, market, `menu_version` |

**One document per cart:** All lines live in one record, so one conditional write changes the cart atomically. A limit of 100 lines keeps the record small.

**Line identity:** `line_id` is a hash of the item, its sorted options and its note. A burger with cheese and a plain burger are two lines. The same choice made on two devices becomes one line.

**Copies in the cart:** `seen_unit_price` lets us say "the price rose from 1000 to 1100". The seen title, image and price also let the cart page work while the catalog or pricing service is down. They are never used to charge the customer. Deep dive 9 compares this with fresh reads.

**Tables:** Deep dive 8 gives the same model as relational tables with indexes.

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

I choose the last option. A lost cart often means a lost order, and 25,000 writes/s does not require the risk of the first two options. The Feb 2026 page defends the relational option, and deep dive 8 explains when I would take it.

**Keeping the cache correct:** The service writes the store first. It then writes Redis with a small script that replaces the entry only when the new version is higher. A slow reader that loaded version 7 cannot overwrite version 8. A new `cart_id` keeps counting from the old version of that key, so the comparison still works after an order. When a cart expired and started again, the script compares `created_at` first.

**Reading your own edit:** The Redis write can fail after the store write. The app therefore sends the highest version it has seen as `min_version`. If the cached cart is older, the service reads the store with strong consistency. Checkout always reads the store.

**Expiry:** A Redis entry lives for 2 hours. The page suggests 1 to 5 minutes, and the version rule above is the reason why I can keep it longer. The stored cart carries `expires_at`, which moves forward on each edit. Many stores delete expired records late, so the reader also checks the time itself.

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
5. **Confirm the order:** Move the order to CONFIRMED and commit the holds. The outbox tells the store.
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

### 8. Relational form: tables and indexes

I use this form when the interviewer asks for a schema, or when the team already runs a sharded relational database. I ran these tables and the steps of the edit below in SQLite, and the example with versions 17 and 18 gave the expected totals.

```sql
CREATE TABLE carts (
  cart_id        UUID PRIMARY KEY,
  user_id        UUID NOT NULL,
  merchant_id    UUID NOT NULL,
  state          TEXT NOT NULL CHECK (state IN
                   ('active', 'checking_out', 'checked_out', 'abandoned', 'expired')),
  version        BIGINT NOT NULL DEFAULT 1,
  currency       CHAR(3) NOT NULL,
  subtotal_minor BIGINT NOT NULL DEFAULT 0,      -- cents, never a float
  unit_count     INT NOT NULL DEFAULT 0,
  created_at     TIMESTAMPTZ NOT NULL,
  updated_at     TIMESTAMPTZ NOT NULL,
  expires_at     TIMESTAMPTZ
);
CREATE UNIQUE INDEX one_open_cart ON carts (user_id, merchant_id)
  WHERE state IN ('active', 'checking_out');
CREATE INDEX carts_by_user   ON carts (user_id, updated_at DESC);
CREATE INDEX carts_by_expiry ON carts (state, expires_at);

CREATE TABLE cart_items (
  cart_id          UUID NOT NULL,
  sku_id           UUID NOT NULL,
  product_id       UUID NOT NULL,
  quantity         INT NOT NULL CHECK (quantity BETWEEN 1 AND 99),
  seen_price_minor BIGINT NOT NULL,              -- the copies for display
  seen_title       TEXT NOT NULL,
  seen_image       TEXT,
  seen_stock       TEXT NOT NULL,                -- in_stock, low_stock, unknown
  added_at         TIMESTAMPTZ NOT NULL,
  updated_at       TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (cart_id, sku_id)
);
CREATE INDEX cart_items_by_product ON cart_items (product_id);

CREATE TABLE cart_mutations (
  cart_id         UUID NOT NULL,
  idempotency_key TEXT NOT NULL,
  user_id         UUID NOT NULL,
  operations      JSONB NOT NULL,
  response        JSONB,
  created_at      TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (cart_id, idempotency_key)
);

CREATE TABLE checkout_intents (
  checkout_id      UUID PRIMARY KEY,
  cart_id          UUID NOT NULL,
  merchant_id      UUID NOT NULL,
  pricing_version  TEXT NOT NULL,
  stock_checked_at TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL
);
```

**Differences from the page:** The page has the same four tables and the same unique rules. It stores decimal amounts, and I store cents, as in the rest of this design. It also gives each mutation its own ID next to a unique index on `(cart_id, idempotency_key)`. I make that pair the primary key, because no query needs the extra ID.

**What each key does:**

- **`one_open_cart`:** This partial unique index enforces the main rule in the database. Two devices that both create the first cart cannot both succeed, and the loser reads the winner's cart. The page limits the index to `active`. I also cover `checking_out`, because a declined payment returns that cart to `active`, and a second active cart would then block the change.
- **`(cart_id, sku_id)`:** One SKU has one row per cart, so a repeated insert becomes an update. A meal with options needs `line_id` in place of `sku_id`.
- **`(cart_id, idempotency_key)`:** One request is recorded once.
- **`carts_by_user`:** It serves the list of a user's carts, newest first.
- **`carts_by_expiry`:** It serves the cleanup job.
- **`cart_items_by_product`:** It finds the carts that hold a recalled product. It also costs one index write for each new line, so I add it only when a job needs it.

**One edit is one transaction:**

```sql
BEGIN;
INSERT INTO cart_mutations (cart_id, idempotency_key, user_id, operations, created_at)
VALUES (:c, :key, :u, :operations, now())
ON CONFLICT (cart_id, idempotency_key) DO NOTHING;
-- 0 rows: this is a retry. ROLLBACK and return the stored response.

UPDATE carts SET version = version + 1, updated_at = now()
 WHERE cart_id = :c AND version = :expected_version AND state = 'active';
-- 0 rows: ROLLBACK and return 409 with the latest cart.

INSERT INTO cart_items VALUES (...)
ON CONFLICT (cart_id, sku_id)
DO UPDATE SET quantity = excluded.quantity, updated_at = excluded.updated_at;

-- Recompute unit_count and subtotal_minor, store the response, add an outbox row.
COMMIT;
```

The rollback on a 409 also removes the recorded key. The client can therefore load the cart, set the new version and send the edit again. If a known key arrives with different operations, the server refuses it.

**Which store I defend:**

| Point | Relational, sharded by `user_id` | Key-value document |
|---|---|---|
| One open cart per merchant | The partial unique index enforces it. | The key `(owner_id, store_id)` enforces it. |
| Atomic edit | One transaction covers the cart, its lines, the key and the outbox row. | One conditional write covers the document, and a change stream replaces the outbox. |
| One line changes | One small row changes, plus the cart row. | The whole document of a few KB is written again. |
| Support and reports | SQL answers new questions directly. | New questions need an export or another index. |
| Growth | The team must run shards, moves and failover. | Partitioning and failover come with most managed stores. |

Both are correct here. At the peak of 7,000 edits/s, I would accept the page's relational choice, because the constraints are easy to explain and to check. At 25,000 edits/s with simple access by key, I prefer the document. In a key-value store the page suggests the partition key `USER#{user_id}` with the sort key `MERCHANT#{merchant_id}`, which is the key of my main design.

### 9. A stored copy of the price, or a fresh read

| Policy | Benefit | Problem |
|---|---|---|
| Show only the stored copy | A view is one read, the page is stable, and it works while the catalog is down. | The total can be old, and the customer learns it at checkout. |
| Read price and stock fresh on each view | The total is current. | Each view adds downstream calls, and a slow service slows the cart. |
| Store the copy and join cached prices | The view is fast, and it shows a changed price. | Two sources must be explained. |

The page picks the first policy. It refreshes the copy on each edit and checks strictly at checkout. I use the third policy, because the join is one batch read from a cache by store. If that read fails, the service shows the copy and marks the total as an estimate. All three policies need the strict check at checkout, because neither a copy nor a cached price is a promise.

### 10. Many edits on one cart

Most carts have one or two editors, so the version check is enough. Conflicts become common in a group order or with a client that sends each tap. I would change two things, in this order.

1. **Operations that merge on the server:** "Add one unit" becomes `quantity = quantity + 1`, and "remove this SKU if present" can be repeated without harm. These need no expected version, and the idempotency key still stops a repeated add. "Set the quantity to 3" still needs the version, because the customer chose 3 after seeing some other number.
2. **One worker per cart:** I route all edits of one `cart_id` to one queue partition, and one worker applies them in order. This removes the conflicts. The cost is a queue in the request path, and the edits of that cart wait while its worker restarts. The worker still checks the idempotency key, because the queue can deliver an edit twice.

### 11. Shard key

| Key | Benefit | Problem |
|---|---|---|
| `user_id` | One shard answers "all my carts" and "my cart at this merchant". The unique index on `(user_id, merchant_id)` works, because both carts are on one shard. | A single account with extreme traffic loads one shard. |
| `cart_id` | Writes spread evenly, and a caller that holds a cart id goes to one shard. | The list of a user's carts must ask every shard or a second index. The database can no longer enforce one cart per merchant across shards. |

I choose `user_id`, as the page does, because most reads start from the user. The rows of `cart_items` and `cart_mutations` must sit on the same shard as their cart, so every request gives the user id to the router. A request that has only a `cart_id` needs a lookup, or I put a shard hint inside the id. A group order is the exception, because many users edit one cart. That cart uses its own id as the key.

### 12. Carts that nobody opens again

- **Expire:** A job reads `carts_by_expiry` in small batches and changes `active` rows past `expires_at` to `expired`. The condition in the update is checked again, so an edit that just extended the cart wins.
- **Act before the job:** The expired row still occupies the unique index until the job runs. AddItem therefore closes an expired cart and creates the new one in the same transaction.
- **Archive:** A second job moves old `expired` rows to cheap storage and deletes their lines and mutations. The active tables stay near 50M carts.
- **Tell other systems:** A cart with items and no edit for a set time produces one abandoned-cart event. A marketing service decides whether to send a message, and it respects the user's settings.
- **Keep for audit:** Checked-out carts stay in a separate store for support and disputes. The order has its own copy of lines and prices, so it does not depend on the cart.

### 13. Products with the highest average rating

This is a ranking over events, so I keep it away from the cart database. A long scan for a report must not slow down edits.

```text
rating service --> log (key = product_id) --> stream job --> OLAP store (any range)
                                                   |
                                                   +-------> Redis lists: 1 hour, 1 day
```

- **Event:** A rating has `rating_id`, `product_id`, `user_id`, a score from 1 to 5 and the event time. The job drops a repeated `rating_id`.
- **Buckets:** The job keeps `rating_sum` and `rating_count` for each product and minute, and it rolls them up per hour.
- **Any range:** Add the sums and the counts over the buckets of the range, and divide at the end. Use hour buckets for the middle of the range and minute buckets for its two ends. An average of bucket averages is wrong, because buckets have different counts.
- **Common windows:** Every minute the job adds the newest bucket to the 1 hour and 1 day totals and subtracts the bucket that left the window. Each product lives on one partition, so each partition can send its local top K, and a merge gives the exact global list. Redis stores that list.
- **Few reviews:** One review with 5 stars must not win. I require a minimum number of reviews for each window. A smoother rule is $(C \cdot m + sum) / (C + count)$, where $m$ is the average over all products and $C$ is the number of reviews at which I start to trust a product.
- **Changed rating:** The service sends the old score as a subtraction and the new score as an addition. The subtraction goes to the bucket of the original rating.
- **Size, with my numbers:** If one shopper in ten leaves one rating a day, there are 1M ratings a day, or about 12/s. The ratings create at most 1M minute rows a day. A range of 30 days reads at most 30M hour rows, which an OLAP store can scan. u068 covers the ranking part in depth.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Source of truth | Durable key-value store | Redis alone | Losing carts costs orders, and the write rate is affordable. |
| Cart shape | One document | One row per line | One conditional write covers the cart. The limit is that a very busy shared cart has more conflicts. |
| Product details | Stored copy plus cached prices | Copy only, or fresh only | The view is fast, and it still shows a changed price. Checkout checks again in every case. |
| Shard key | Customer | Cart id | Most reads start from the customer, and the one-cart rule stays on one shard. |
| Rating lists | Separate stream and OLAP store | A query on the cart database | The scan must not compete with edits. |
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
| Cleanup job stops | Nothing changes for active customers. | AddItem closes an expired cart by itself. An alert fires on the age of the oldest open row past `expires_at`. |
| Rating pipeline stops | The rating lists are old, and carts work. | The page shows the last list with its time. The job resumes from the log. |

**Business metrics:** I would watch adds per second, quotes per cart, checkout success, and the share of checkouts that fail with `PRICE_CHANGED` or `ITEM_UNAVAILABLE`. A sudden fall in adds per second is the fastest sign of a broken client.

**System metrics:** I would watch latency at the 99th percentile for each call, the cache hit rate, the 409 rate, retries per edit, event delay, and the age of the oldest PENDING checkout.

**Safety checks:** A job runs every few minutes and expects zero results. It looks for carts locked past the lease, authorizations without a live order, holds without an open checkout, two open carts for one customer and store, and two confirmed orders with the same `cart_id`.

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

11. **How do you rank products by average rating?** I keep a sum and a count per product and minute in a separate pipeline, add them over the range, and divide last. Redis holds the lists for the last hour and the last day, and an OLAP store answers other ranges. Deep dive 13 has the details.
12. **What are the tables and indexes?** The tables are carts, cart_items, cart_mutations and checkout_intents. A partial unique index on `(user_id, merchant_id)` for open carts makes a second open cart fail in the database. Deep dive 8 has the statements.
13. **Copy or fresh read?** I store a copy of the price, title and image, and I join cached prices on a view. Checkout asks the pricing and inventory services again. Deep dive 9 compares the policies.
14. **What if conflicts become common?** I send operations that merge on the server, such as "add one unit". If that is not enough, one worker applies all edits of one cart in order. Deep dive 10 explains which operations still need a version.
15. **User or cart as the shard key?** I split by user, because most reads start from the user and the unique rule then stays on one shard. Deep dive 11 has the other side.
16. **What happens to forgotten carts?** A job expires them, archives the rows and sends one abandoned-cart event. Checked-out carts are kept apart for audit. Deep dive 12 has the steps.

**Flash sale variant:** For 1,000 units and 200,000 customers, a counter in front of inventory admits slightly more than 1,000 requests and refuses the rest at once. The conditional update in the database still makes the final decision.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate asks whether one user has one cart or one cart per merchant. They define the calls and the data model, pick a durable store with a cache, and explain expiry. They make a repeated add safe and explain why the cart price is not final.
- **Senior (L5):** The candidate leads the discussion and shows the arithmetic. They compare the moments for the price lock and the stock hold, and they choose with reasons. They walk through two devices at checkout, a crash in the merge and an unknown payment result.
- **Staff (L6):** The candidate draws clear ownership lines between cart, pricing, inventory and orders. They connect the hold and quote rules to business cost, and they name the numbers that would change each rule. They plan the rollout, the safety checks and the move from one store per cart to many.

**Practice tasks that the source names:**

1. Write the two cart tables and the rule for one open cart from memory.
2. Trace two devices that send an edit with the same version, including the 409 and the second try.
3. Explain the rating lists in 3 minutes, with sums and counts per bucket.

**Common weak points:** Weak answers start with one global cart and miss the rule of one cart per merchant. They compare timestamps to detect a conflict, and two devices can have different clocks. They reserve stock on every add, or rewrite every cart on a price change. They call a system idempotent without saying where the key is stored. They unlock a cart on a timer without checking the order.
