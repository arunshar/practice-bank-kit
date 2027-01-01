# t024 answer: Buy a book at the lowest price from many outside sellers

**The answer in four sentences:** The API saves the request and an event in one database transaction, then returns 202. A worker gathers prices in parallel until a fixed deadline, through a gateway that protects each seller. The worker then places one order at a time, using a key that makes a repeated order harmless. The seller charges the customer through a limited payment token, and an unclear order result is resolved before any other seller is tried.

**A plan for the 60 minutes:** Spend 5 minutes on questions, 5 on numbers, 10 on the API and tables, 10 on the diagram, and 25 on failures. Keep 5 minutes for questions. Write this list on the board first and return to it after each interruption.

## **Clarify:**

| Question | Choice used here |
|---|---|
| Who charges the customer? | The seller is the merchant of record. We pass a payment token. |
| What does "lowest" mean if some sellers are silent? | It is the lowest among sellers that answered by the deadline, and we report the coverage. |
| Does the price include shipping and tax? | Yes. We compare landed totals. |
| May we use the second cheapest seller if the first is sold out? | Yes, if its price is within the customer's limit. |
| What is the request rate? | We assume 1 million per day and 60 per second at peak. |
| What are the seller limits? | We assume 20 calls per second for each seller. |
| Is it worse to miss a purchase or to buy twice? | Buying twice is worse, so an unclear result blocks any new order. |

Ask the first question early. One reported candidate handled the purchase inside the service, and the design became far too complex. The interviewer gave no hint about it.

**Out of scope:** Returns handling, recommendations and seller onboarding screens are left out.

## **Scale:**

All rates below follow from the assumed 1 million requests per day.

- **Requests:** 1,000,000 / 86,400 = 11.6 per second on average. A peak factor of 5 gives about 60 per second.
- **Naive fan-out:** 60 x 200 = 12,000 seller calls per second. Each seller would see 60 calls per second, which is 3 times its limit of 20.
- **Order load on one seller:** If half the requests lead to a purchase, there are 30 orders per second. A cheap seller that wins 30% of them gets 9 orders per second. That leaves 20 - 9 = 11 calls per second for its price checks.
- **Price table size:** 2,000,000 books x 200 sellers = 400 million pairs. At 100 bytes each, that is 40 GB, so storage is easy.
- **Full refresh is too expensive:** Refreshing every pair once a day needs 400 million / 86,400 = 4,630 calls per second, or 23 for each seller. That alone breaks the limit of 20.
- **Slow sellers:** If each seller is slow 1% of the time, all 200 are fast with probability 0.99^200 = 13%. So 87% of requests meet at least one slow seller, and waiting for everyone cannot work.

**How far a cache helps:** At peak, a 10 minute window holds 60 x 600 = 36,000 requests. If popularity follows a Zipf law with exponent 1 over 2 million books, the expected hit rate is about 55%. A 1 hour lifetime raises it only to about 67%. If all books were equally popular, the 10 minute hit rate would be about 2%. These values use x / (1 + x) for each book, where x is its expected number of requests in one lifetime. The cache helps, but it does not solve the limit alone.

**How the budget closes for a typical seller:** Assume a typical seller carries 30% of the books and we know which ones. It gets 60 x 0.30 = 18 checks per second, and a 55% hit rate leaves 18 x 0.45 = 8.1. That fits in 11.

**A seller that carries everything:** It still gets 60 x 0.45 = 27 checks per second. We need a batch price API, a price feed or a higher limit from that seller. With a batch call every 100 ms, it gets at most 10 calls per second.

**Work in flight:** After the catalog filter and cache, there are about 12,000 x 0.30 x 0.45 = 1,620 calls per second. At 0.5 seconds each, that is about 810 open calls. A few machines with asynchronous I/O can hold them.

**Database load:** Each request makes about 6 small writes, so the peak is 60 x 6 = 360 writes per second. One primary database with a standby is enough. We store the quotes of one request as a single compact record, because one row per quote would mean 60 x 60 = 3,600 inserts per second, even when only 60 of the 200 sellers list the book.

**Time budget:**

| Step | Time for the step | Clock at the end |
|---|---|---|
| Save, publish and pick up | 0.5 s | 0.5 s |
| Gather prices (one call is limited to 2 s, with one retry if time remains) | 5 s | 5.5 s |
| First order, with up to 2 s of waiting for a seller slot | 5 s | 10.5 s |
| Resolve an unclear first order | 3 s | 13.5 s |
| Second order | 5 s | 18.5 s |
| Save the result and notify | 0.5 s | 19 s |

Most requests finish after the first order. A worker starts a new order only when at least 6 seconds remain.

## **API:**

```
POST /v1/purchase-requests
Idempotency-Key: <uuid made by the client>
{ "isbn": "9780000000001", "max_price_cents": 2000, "currency": "USD",
  "payment_method_token": "pm_...", "ship_to_id": "addr_..." }
-> 202 { "request_id": "r1", "status": "RECEIVED", "deadline_at": "..." }

GET /v1/purchase-requests/r1
-> 200 { "status": "PURCHASED", "seller": "B", "price_cents": 1725,
         "sellers_asked": 60, "sellers_answered": 57 }
-> 200 { "status": "PRICE_TOO_HIGH", "suggested_price_cents": 1725,
         "quoted_at": "..." }

POST /v1/purchase-requests/r1/cancel     allowed until an order is sent
POST /v1/seller-events/{seller_id}       signed callbacks: shipped, cancelled, refunded
```

- **Repeat of the same POST:** The service returns the first request. The same key with a different body returns 409.
- **Result delivery:** The browser polls once per second or keeps a server-sent event stream open. An email covers a closed browser. The database row is the truth, and the notification is only a hint to read it.

**Seller adapter:** One small adapter per seller maps its API to this common interface.

```
get_quotes(isbns)                                  -> [price, stock, valid_until]
place_order(key, isbn, price_limit, pay_token)     -> CONFIRMED | REJECTED(reason) | UNKNOWN
find_order(key)                                    -> order | NOT_FOUND
cancel_order(key)                                  -> CANCELLED | TOO_LATE
```

`UNKNOWN` is a real result of the interface. A timeout is not a rejection.

## **Data model:**

A relational database such as PostgreSQL fits, because the rate is low and the design needs transactions.

```
purchase_request(
  request_id PK, customer_id, idempotency_key, body_hash,
  isbn, max_price_cents, currency, payment_ref, ship_to_id,
  status, version, deadline_at, lease_until, created_at,
  UNIQUE(customer_id, idempotency_key))

order_attempt(
  attempt_id PK,              -- also the idempotency key sent to the seller
  request_id FK, attempt_no, seller_id, price_limit_cents,
  state,                      -- SENDING, UNKNOWN, CONFIRMED, REJECTED, CANCELLED
  seller_order_id, charged_cents, updated_at,
  UNIQUE(request_id, attempt_no))

-- The database itself allows only one live or successful attempt.
CREATE UNIQUE INDEX one_live_attempt ON order_attempt(request_id)
  WHERE state IN ('SENDING', 'UNKNOWN', 'CONFIRMED');

outbox(event_id PK, request_id, type, payload, created_at, published_at)
quote_summary(request_id PK, asked, answered, quotes_json)
seller(seller_id PK, adapter, rate_limit, max_open_orders, can_auto_order)
```

The quote cache lives in Redis. Its key is `(seller_id, isbn)`, and its value is the price, the stock flag and the time it was read. A lost cache costs more seller calls, but it loses no truth.

**States of a request:**

```
RECEIVED -> GATHERING -> ORDERING -> PURCHASED -> CANCELLED_BY_SELLER
                |           |  ^
                |           |  +--- next seller after a definite rejection
                |           +-----> CONFIRMING -> PURCHASED or back to ORDERING
                |           +-----> PAYMENT_DECLINED | NOT_PURCHASED
                +-> PRICE_TOO_HIGH | NO_QUOTES
```

Each change is an update of the form `WHERE request_id = ? AND version = ?`. A worker that lost its turn updates zero rows and stops. NOT_PURCHASED means that an affordable price existed, but every attempt failed or time ran out. A CONFIRMING request that passes 20 seconds also ends there if the seller never took the order.

## **Architecture:**

```
 Browser --card--> Payment provider (returns a token)
    |
    | POST, GET
    v
 +-----------+  one transaction  +---------------------------+
 | API       |------------------>| PostgreSQL                |
 +-----------+                   | request, attempt, outbox  |
                                 +-----+---------------^-----+
                                       |               |
                              relay reads outbox       | state changes
                                       v               |
                                 +-----------+   +-----+--------------+
                                 | Queue     |-->| Worker             |
                                 | (SQS)     |   | 1. aggregator      |
                                 +-----------+   | 2. orchestrator    |
                                                 +-----+--------------+
                                                       | quotes, orders
                                                       v
      +-------------+            +-------------------------------------+
      | Quote cache |<---------->| Seller gateway, sharded by seller   |
      | (Redis)     |            | rate limit, open-call cap, breaker, |
      +-------------+            | merge of equal calls, adapters      |
                                 +---+---------+---------+-------------+
                                     v         v         v
                                 Seller 1   Seller 2 ... Seller 200

 Seller callbacks -> API -> PostgreSQL -> outbox -> Notifier -> email, live stream
 Sweeper and reconciler -> repair stuck requests and unclear orders
```

1. The API checks the input and writes the request and the outbox event together. It then returns 202.
2. The relay publishes the event, and one worker takes a lease on the request.
3. The aggregator asks the gateway for quotes from every seller that lists the book. It collects answers in memory until the deadline.
4. The orchestrator sorts the quotes by price. It either saves the suggestion or saves an order attempt and sends the order.
5. The final state and a notification event are saved in one transaction.

**The aggregator and orchestrator share a process:** They are two modules in one worker. A second queue between them would add delay and another place to fail, and 60 requests per second does not need it.

**Recovery at each hop:**

| Hop | Failure | Result and recovery |
|---|---|---|
| API to database | The commit fails or its answer is lost | The client retries with the same key and gets one request. |
| Database to queue | The publish fails | The outbox row stays unpublished, and the relay tries again. |
| Queue to aggregator | The worker dies while gathering | The lease ends after 6 seconds without renewal. The queue shows the message again after a visibility timeout of about the same length, and a live worker extends both. Another worker gathers again, mostly from the cache. This is safe because a price check buys nothing. |
| Orchestrator to seller | The worker dies after sending an order | The next worker finds the attempt in SENDING. It asks the seller about that key and does not create a new order. |
| Orchestrator to notifier | The notification is lost | The saved state is correct, and the outbox sends the event again. |

## **Deep dives:**

### 1. Ask 200 sellers without a long wait

The worker starts all calls at the same time and sets one shared deadline of 5 seconds. It takes whatever has arrived by then. One seller call is limited to 2 seconds and gets one retry with a small random delay.

```python
async def gather_quotes(isbn, sellers, deadline):
    tasks = [asyncio.create_task(gateway.quote(s, isbn, deadline)) for s in sellers]
    done, late = await asyncio.wait(tasks, timeout=deadline - now())
    for t in late:
        t.cancel()
    return [t.result() for t in done if t.exception() is None and t.result().in_stock]
```

A late answer still updates the cache if the gateway receives it, so the next request benefits. The code above shows the shape only, and an empty seller list must return early.

**Low coverage:** If fewer than half of the asked sellers answer, the service waits up to 2 more seconds. After that it uses what it has and shows the coverage. If time is lost here, the second order attempt is skipped.

### 2. Protect each seller

Every call to a seller goes through the one gateway shard that owns that seller. The limits can then live in local memory, and the shards need no shared counter. A shard holds a lease on its sellers. If the shard dies, the new owner starts with an empty token bucket, so a move never causes a burst.

- **Rate limit:** A token bucket allows 20 calls per second. Orders take tokens before price checks.
- **Open-call cap:** Each seller has a separate cap on open calls, so a slow seller cannot use up all the connections.
- **Merge equal calls:** If ten requests want the same book from the same seller, the gateway makes one call and shares the answer.
- **Order slots:** An order waits up to 2 seconds for a slot. If none opens, the order was never sent, so the next seller is safe to use. The result then tells the customer that a cheaper seller was busy.
- **Seller signals:** On a 429 response, the gateway follows the `Retry-After` time and lowers its own rate.

### 3. Offline, failing and slow sellers

A circuit breaker counts recent failures for each seller. It opens when at least half of the last 20 calls failed. While it is open, the gateway skips the seller at once. After 30 seconds it lets one test call through, and a success closes the breaker.

Timeouts and 5xx errors count as failures. A "book not found" answer is healthy, so it does not count. Price checks and orders use separate breakers, because a seller's checkout can fail while its price API works.

A price check may be retried freely. An order may be sent again only with the same key.

### 4. Saved in the database, but not in the queue

**The state without protection:** The customer holds a request id in RECEIVED, and no worker knows about it. The customer polls until the deadline and nothing happens. Publishing first only reverses the problem, because a worker may receive a request that was never committed.

**How to say the fix without naming it:** "I write the request and a small 'to be published' row in the same transaction, so either both exist or neither does. A separate process reads those rows, publishes them to the queue, and marks them as sent. If the publish fails, the row is still there and it tries again. If it crashes after publishing but before marking, it publishes twice, so my consumer must accept duplicates."

This is the transactional outbox. It guarantees that every committed request is published at least once, and it never publishes a request that rolled back. It does not give exactly-once delivery.

The relay reads with `FOR UPDATE SKIP LOCKED` every 100 ms, so several relays can run. A sweeper also finds requests that sit in RECEIVED for more than 3 seconds and alerts us that the relay is slow.

**A simpler option:** At 60 requests per second, workers could poll the request table directly and we could drop the queue. The queue is useful when workers scale or deploy separately. Offering this choice shows judgment.

### 5. Duplicate messages and duplicate orders

A duplicate can appear at three places, and each needs its own guard.

1. **From the client:** The unique key on `(customer_id, idempotency_key)` returns the first request.
2. **From the queue:** The worker takes a lease with a version check. If a second worker sees a final state, it deletes the message. If it sees a live lease, it leaves the message in the queue for a later try. Deleting it there would strand the request if the first worker then died.
3. **At the seller:** The worker saves the `order_attempt` row before the call, and `attempt_id` is the key sent to the seller. Two workers that both act on the same row send the same key, so the seller creates one order.

The third guard matters most. A lease can expire while a paused worker still runs, and only the seller can reject the second order at that moment. If a seller has no idempotency key, we cannot promise one order. We use that seller for suggestions only.

### 6. The order call timed out

We do not know whether the seller took the order. Trying another seller now could buy the book twice.

1. Mark the attempt UNKNOWN and call `find_order(key)`.
2. If the order exists, save it as CONFIRMED.
3. If it does not exist, call `cancel_order(key)`. The seller must remember this key, so that our delayed first call is refused if it arrives later.
4. Move to the next seller only after the cancel succeeds.
5. If the seller stays silent, set CONFIRMING and tell the customer. The reconciler keeps asking with growing delays.

The `one_live_attempt` index enforces the rule in the database, even if the code has a bug.

### 7. Sold out, or the price moved

The quote is a hint, and the order is the real check. Each order carries a price limit, and the seller must reject the order if its price is now higher.

The limit is the smaller of two numbers: the customer's maximum and the next cheapest quote. For quotes of $17.25 and $18.50 with a maximum of $20.00, the order goes to B with a limit of $18.50. If B now costs $18.00, B is still the cheapest and the purchase goes through. If B now costs $19.00, the order is rejected and we try the next seller.

A definite rejection for stock or price removes that cache entry and moves to the next quote within the limit. We make at most two order attempts inside the deadline. If an order was rejected and no remaining quote is within the maximum, the result is NOT_PURCHASED. The response also suggests the cheapest remaining price, if there is one.

If a seller cannot take a price limit, we check its live price just before the order. A small gap remains, and it is that seller's risk to accept or refuse during onboarding.

### 8. When the customer pays

**Chosen model, the seller charges:** The payment provider issues a token that works for one seller, one use and one maximum amount. The seller authorizes and charges it when it accepts the order. We store the seller's order id and the charged amount. We never hold the money. Not every provider lets a platform pass such a token to an outside merchant, so I would confirm this first.

- **Moving to another seller:** We revoke the first token and issue a new one for the next seller.
- **Card declined:** We stop with PAYMENT_DECLINED. Trying the same card at more sellers would look like fraud.
- **Seller cancels later:** The seller refunds the customer, because it took the money. Its callback moves our request to CANCELLED_BY_SELLER, and we notify the customer. We do not buy again without a new request, because the consent was used and prices have changed.
- **Missing callback:** The reconciler compares our orders with each seller's order list every day.

**Other model, we charge:** Some interviewers want this, and some sellers may only bill us as a business. We authorize the order amount after choosing the seller and before ordering. We capture after CONFIRMED and void after a definite rejection. If the seller cancels after the capture, we refund the customer and recover the money from the seller. This model adds a ledger, refunds, tax duties, disputes and more card compliance work. Authorizing at the start would lock funds for customers who only get a suggestion.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Fixed gather deadline | The delay is bounded. | We can miss a cheaper slow seller. | The customer accepts a longer wait. |
| 10 minute quote cache | It removes about half of the calls under the Zipf assumption. | A price can be old, so we may skip the true lowest. | Sellers send price-change feeds. |
| Gather in one worker's memory | There are no 12,000 messages per second. | A crash repeats the gather. | One gather no longer fits in a worker. |
| Orders one at a time | It prevents buying twice. | A failure adds seconds. | I would not send parallel orders. |
| Seller is merchant of record | We have no ledger and no captured funds. | We depend on the seller's refund behavior. | The business wants one bill or its own margin. |
| Block on an unclear order | There is no double purchase. | A few customers wait past 20 seconds. | The seller offers a firm reservation step. |
| Gateway sharded by seller | Limits are local and exact. | A dead shard pauses its sellers for a short time. | One seller needs more than one shard. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Redis is down | More live calls are needed. | The rate limits still hold, so coverage drops and sellers stay safe. |
| The database primary is down | New requests fail. | The API returns 503, and the standby takes over. No order is sent, because the attempt row must be saved first. |
| Workers fall behind | Deadlines pass in the queue. | Scale on message age. A request with too little time left ends without an order. |
| A seller returns a false low price | Many orders go to it and fail. | Flag quotes far below the median, and check them live. |
| A seller sends no callbacks | Order states grow old. | The daily reconciliation finds the gap. |
| A bad message fails repeatedly | It blocks a worker. | Move it to a dead-letter queue after 5 tries and alert. |

**Watch these numbers:**

- **Customer view:** Track the share of requests finished within 20 seconds, p99 time to result, and the split of final states.
- **Quality of the price:** Track sellers answered over sellers asked. Audit a sample by asking all sellers later, and measure how often we missed the lowest price.
- **Each seller:** Track error rate, p95 delay, 429 count, breaker state and order rejection rate.
- **Safety:** Track the count and age of UNKNOWN attempts. Alert on any request with two confirmed orders, because the correct value is zero.
- **Plumbing:** Track the age of the oldest unpublished outbox row and the oldest queue message.

One trace id follows a request through the queue and every seller call.

**Tests before launch:** Use a fake seller that can delay, fail, sell out, change its price, and accept an order but drop the reply. Kill the worker before and after each write. The check is always the same: one request has at most one order.

## **Follow-ups:**

1. **200 sellers without a long wait:** Call them in parallel, stop at 5 seconds, and use cached prices. With 1% slow calls, 87% of requests meet a slow seller, so waiting for all is wrong.
2. **Too many orders to one seller:** Use a token bucket and a cap on open orders in the gateway shard that owns the seller. Orders go before price checks.
3. **Sold out at purchase:** A definite rejection leads to the next cheapest quote within the limit, while time remains.
4. **Offline, 500 or slow:** Use a short timeout, one retry for price checks, a breaker, and a separate call cap for each seller. The result shows the coverage.
5. **When money is taken:** The seller charges when it accepts the order, and it refunds if it cancels. If we are the merchant, we authorize before the order and capture after the confirmation.
6. **10,000 sellers:** The full fan-out would be 60 x 10,000 = 600,000 calls per second, so asking everyone stops working. Sellers push catalog and price feeds into an index keyed by book. For each request, we read the index and check only about 20 likely sellers live, which is 60 x 20 = 1,200 calls per second. A few random extra sellers show whether the index misses good prices. If a seller carries 5% of the books, the index has 2 million x 10,000 x 0.05 = 1 billion entries, or about 100 GB, and we shard it by book. Adapters must become a standard API that sellers implement, because nobody can maintain 10,000 custom ones.
7. **Price changed:** The order carries a price limit, so the customer never pays above the maximum. If the seller is no longer the cheapest, it rejects the order and we move on.
8. **Row saved, publish failed:** Without a guard, the request is stuck in RECEIVED. The outbox row in the same transaction lets a relay publish it later.
9. **Duplicate message:** The lease and version stop most repeats. The saved attempt id, sent as the seller's idempotency key, makes the remaining ones harmless.

**Storefront variant:** Ask who holds the stock.

- **We hold the stock:** We are the merchant of record, so we need the payment model with authorize and capture. A purchase reserves stock with one conditional update, and a timer releases the reservation if the payment fails.

  ```sql
  UPDATE inventory SET available = available - 1, reserved = reserved + 1
  WHERE isbn = ? AND available > 0;   -- zero rows changed means sold out
  ```

- **Browsing and search:** A search index is fed from the catalog table through the same outbox idea. It can be a few seconds old, because the checkout checks stock again. Book pages can be cached heavily, since 2 million records of about 2 KB are only 4 GB.
- **Order management:** Orders move through PLACED, PAID, SHIPPED, DELIVERED, CANCELLED and REFUNDED. The table needs an index on `(customer_id, created_at)` for the order history page.
- **Outside sellers hold the stock:** Browsing reads indexed feeds, and the checkout uses the broker flow above.

## **What a strong answer shows at each level:**

These bars are this bank's judgment. The reports did not give a scoring guide.

- **L4:** The candidate draws the asynchronous API, the parallel calls with a timeout, sensible tables, and the buy or suggest rule. With prompting, the candidate adds retries and an idempotency key.
- **L5:** The candidate asks who charges the card and computes the load on each seller. The candidate explains the outbox, duplicate handling, rate limits and the sold-out path without help. The failure of each hop has a clear state.
- **L6:** The candidate treats a timed-out order as unknown and refuses to try another seller until it is resolved. The candidate shows that a cache alone cannot meet the limits, names components that could be removed, and leads the discussion back to the plan after each question. The candidate also describes how the design moves to 10,000 sellers.

**Common ways to lose points:**

- The candidate presents a fast happy path and has no time or answers left for failures.
- The candidate names a pattern without explaining its mechanism or its guarantee.
- The candidate claims exactly-once delivery from a queue.
- The candidate places orders with several sellers at once and plans to cancel the extras.
- The candidate stores card numbers.
