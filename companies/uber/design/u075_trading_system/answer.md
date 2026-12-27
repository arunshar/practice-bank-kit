# u075: Stock trading system, design answer

**Short version:** Two kinds of state need strict order. Money needs one order of changes per account, and matching needs one order of changes per symbol. We therefore split accounts by user and books by symbol, and we connect the two with durable logs. Each side ignores messages that it has already applied. That gives every order and every fill one effect, without a distributed transaction.

**Time plan (45 minutes):** Spend 5 minutes on scope, 5 on scale, 5 on the API and data, 10 on the diagram and order path, 15 on deep dives, and 5 on failures and trade-offs.

**Clarify:**

- "Are we the exchange that matches orders, or a broker that routes them?" We assume both.
- "Which order types do we need?" We start with limit orders for the day.
- "Can users borrow cash or sell shares that they do not own?" We assume no.
- "What does success mean in the first response?" We say that the order is saved and funded, and that execution arrives later.
- "What are the peak rate, the latency target and the book size?" We propose the numbers below if none are given.

The must-have properties come in this order: correct money, no lost orders, fair matching, low latency, and then availability. When we cannot be sure that matching is correct, we halt a symbol and do not guess.

**Scale:**

The trading day has 6.5 x 3,600 = 23,400 seconds, and the peak is 25 times the average. All inputs are our assumptions.

| Flow | Per day | Average per second | Peak per second |
|---|---|---|---|
| New orders | 60M | 2,564 | 64,100 |
| Cancels | 40M | 1,709 | 42,700 |
| Commands in total | 100M | 4,274 | 106,800 |
| Trades | 30M | 1,282 | 32,100 |

- **Account writes:** A new order reserves funds, a cancel request changes the order, and a trade changes two accounts. The peak is 64,100 + 42,700 + 2 x 32,100 = 171,000 transactions per second. The engine's replies also change the order row. `Accepted` events add up to 64,100 and cancel results add up to 42,700, for about 278,000 in total. If one database shard handles 3,000 small transactions per second, we need at least 93 shards. We use 128, which gives about 2,170 per shard.
- **Matching:** We budget 5 microseconds per command on one thread, which allows 200,000 commands per second. The hottest symbol gets 10% of the peak, or 10,700 per second. One thread is about 5% busy, so one symbol does not need two machines.
- **Open orders:** 10 million orders at 200 bytes take 2 GB in total, spread over all engines. The book fits in memory.
- **Log storage:** We assume 200 bytes per record. The 100 million commands take 20 GB per day. At 2.5 events per command, events take 50 GB per day. Together that is 70 GB per day, or about 17.6 TB over 252 trading days before replication.
- **Market data:** 1 million viewers who each watch 5 symbols at 1 update per second need 5 million messages per second. At 100 bytes each, that is 500 MB per second. At 50,000 connections per server we need 20 servers, and we run 40.

The market data fan-out is far larger than the order flow, so it must never share a path with orders.

**API:**

```text
POST /v1/orders
  headers: Authorization
  body:    client_order_id, symbol, side, type=LIMIT, limit_price, quantity, time_in_force=DAY
  202:     order_id, status=PENDING_NEW, accepted_at
  409:     the same client_order_id came with a different body
  422:     INSUFFICIENT_FUNDS | INSUFFICIENT_SHARES | BAD_TICK | SYMBOL_HALTED
  429:     rate limit

POST /v1/orders/{order_id}/cancel
  202:     order_id, status=PENDING_CANCEL
  200:     the order is already final, and its final state is returned

GET  /v1/orders/{order_id}
  200:     status, quantity, filled_quantity, average_price, fills[], version

GET  /v1/orders?status=open&cursor=...
GET  /v1/positions
  200:     positions[{symbol, quantity, reserved_quantity, average_cost}], cash, reserved_cash, version

WS   /v1/stream/orders                order updates and fills for the caller
WS   /v1/stream/market?symbols=...    a snapshot, then updates with sequence numbers
```

The account comes from the login token and never from the request body. The client creates `client_order_id` before the first attempt and reuses it on every retry. The cancel call is safe to repeat because it only asks for an end state.

**Data model:**

The account database is a relational store that is sharded by `account_id`. Everything that must change together for one user lives on one shard.

| Table | Key fields | Keys and indexes |
|---|---|---|
| accounts | account_id, available_cash, reserved_cash, version | primary key (account_id) |
| positions | account_id, symbol, available_qty, reserved_qty, cost_basis | primary key (account_id, symbol) |
| orders | order_id, account_id, client_order_id, request_hash, symbol, side, limit_price, quantity, filled_qty, reserved_left, status, created_at | primary key (order_id), unique (account_id, client_order_id), index (account_id, status, created_at) |
| fills | trade_id, account_id, side, order_id, price, quantity, fee, traded_at | primary key (trade_id, account_id, side), index (order_id) |
| ledger_entries | entry_id, account_id, asset, amount, reason, reference_id | unique (reference_id, account_id, asset, reason), append only |
| outbox | position, destination engine, payload | read in commit order |
| applied_events | engine_id, last_event_seq | primary key (engine_id) |

- The `order_id` contains the account shard number, so a read by order id goes straight to one shard.
- The matching engine keeps its book in memory. Its durable state is a replicated command log plus snapshots.
- A full trade history by symbol goes to a separate analytics store, which is fed from the event log.

The order states are:

```text
PENDING_NEW -> OPEN -> PARTIALLY_FILLED -> FILLED
     |           |            |
     |           +------------+--> CANCELED or EXPIRED (filled_qty may be above 0)
     +--> REJECTED
```

`PENDING_CANCEL` is a flag that we show next to the state. An order with this flag can still fill until the engine processes the cancel.

**Architecture:**

```text
 client
   | HTTPS                                           ^ WebSocket
   v                                                 |
 API gateway (login, rate limit, route by account)   |
   |                                                 |
   v                                                 |
 Account shard 1..128 (by account_id)          Push gateways
   one transaction: order + reserve + outbox         ^
   |                         ^                       |
   | outbox relay            | settlement consumer   |
   v                         |                       |
 Matching shard 1..64 (by symbol)                    |
   sequencer -> replicated log (3 zones)             |
             -> single-threaded engine               |
             -> event log ---+-----------------------+
                             |
                             +--> book builder -> market data cache
                             +--> analytics and audit store
                             +--> reconciliation
```

The normal path of a buy order has six steps:

1. The gateway checks the login and the rate limit. It then sends the request to the account shard.
2. The account shard runs one transaction. It inserts the order, moves cash from available to reserved, and adds an outbox row. It commits to a synchronous replica in another zone and returns 202.
3. The relay reads committed outbox rows in order and sends each one to the engine that owns the symbol.
4. The engine leader gives the command a sequence number and copies it to a majority of three replicas. It then applies the command to the book.
5. The engine emits events such as `Accepted`, `Trade` and `Canceled`. Each event has a number that comes from the log, so a replay produces the same number.
6. The settlement consumer applies each event on the buyer's shard and on the seller's shard. The user gets a push message.

**Latency budget:** At p99 we allow 5 ms for the gateway, 25 ms for the account transaction and 20 ms of slack before the 202. The match usually follows within tens of milliseconds, and the push reports it.

**Deep dives:**

**1. No double debit when a client retries**

```sql
BEGIN;
INSERT INTO orders (...) VALUES (...)
  ON CONFLICT (account_id, client_order_id) DO NOTHING;
-- No row inserted: read the old order, compare request_hash,
-- and return the old result, or 409 when the hash differs.
UPDATE accounts
   SET available_cash = available_cash - :hold,
       reserved_cash  = reserved_cash  + :hold
 WHERE account_id = :a AND available_cash >= :hold;
-- No row updated: store the order as REJECTED, write no outbox row, commit.
INSERT INTO outbox (...) VALUES (...);
COMMIT;
```

The unique key makes the retry safe. The condition in the update stops two parallel orders from spending the same cash. The order and its message commit together, so there is never a funded order that nobody sends. A sell order does the same with shares in `positions`.

**2. No lost or repeated commands between the account shard and the engine**

- The relay may crash after sending and before saving its progress, so it can send a row twice.
- Each message carries the account shard id, its commit position, and the position of the previous message to the same engine.
- The engine stores the last applied position for each account shard. It drops an old position, and it asks for a resend when the previous position does not match.
- These markers are part of the engine's replicated state, so they survive a failover. They need only 128 numbers per engine, and the engine does not have to remember every order id.
- The same ordering makes a cancel arrive after its own order.

**3. Matching**

Each side of the book is a set of price levels in sorted order. Each level is a queue in arrival order, stored as a doubly linked list. A hash map leads from the order id to its node.

```text
match(incoming):
  while incoming.left > 0 and best opposite price is acceptable:
      maker = oldest order at that price
      q = min(incoming.left, maker.left)
      emit Trade(maker, incoming, maker.price, q)
      reduce both; remove maker when it reaches 0
  if incoming.left > 0: add it to the end of its own price level
```

- A cancel takes O(1) after the hash lookup. It takes O(log P) more when it empties one of P price levels in a balanced tree. An array indexed by tick is faster when prices stay in a known band.
- One thread owns a book, so there are no locks.
- The engine must be deterministic. It takes the time from the sequenced command and never from the local clock, and it uses no random values.
- The leader publishes an event only after the command is committed to the majority. A user therefore never sees a trade that disappears after a failover.

The bank entry for the Citadel limit order book has tested code for this part.

**4. No double fill in settlement**

For each trade, each account shard runs one transaction for its side:

1. Insert the fill with key `(trade_id, account_id, side)`. Stop if it exists.
2. For a buyer, take `limit_price x q` out of reserved cash. Debit `trade_price x q` and return the difference to available cash. Add `q` shares.
3. For a seller, remove `q` reserved shares and add the cash.
4. Raise `filled_qty`, write the ledger entries, and move `last_event_seq` forward.

In Example 1, the two fills consume $402.00 and $603.00 of the $1,005.00 hold. The debits are $400.00 and $601.20, so $2.00 and $1.80 return to available cash.

The buyer and the seller can live on different shards, and we do not lock both. The buyer's leg pays into a clearing account, and the seller's leg takes out of it. The clearing balance for a trade returns to zero when both legs are done. A trade is final once the engine log has committed it, so both legs can always be retried until they succeed.

**5. Cancel against fill**

The engine log decides. Whichever command has the lower sequence number wins.

| Order in the log | Result |
|---|---|
| Cancel, then the matching sell | The order is canceled, and the sell looks for another buyer |
| A sell for all shares, then the cancel | The order is filled, and the cancel gets `TOO_LATE` |
| A sell for 30 of 100, then the cancel | 30 shares are filled, and 70 are canceled |

The account shard never releases a hold when it receives the cancel request. It waits for the engine's `Canceled` event. That event contains the total filled quantity, and the consumer releases the rest only when its own `filled_qty` agrees. An early release would let the user spend cash that a late fill still needs. Day orders end in the same way. At the close, the sequencer writes one expire command per symbol, and each `Expired` event releases what is left of the hold.

**6. Sharding**

- **Accounts:** We split by a hash of `account_id` into 128 shards. One large trading firm could make one row hot, so we give it sub-accounts with their own cash.
- **Symbols:** We split 10,000 symbols over 64 engines with an explicit placement table, at about 156 symbols each. A plain hash could put two hot symbols together.
- **Moving a symbol:** We pause it, record the sequence number, copy a snapshot, start it on the new engine with a higher epoch number, and update the table. We prefer to do this outside trading hours.

**7. Market data**

A book builder reads the event log and keeps the best price, the depth by level and the latest trades. A client first gets a snapshot with sequence number N, and then the updates after N. When it sees a gap, it asks for a new snapshot. Slow retail clients get only the latest value for each interval, because old quotes have no use. Professional feeds get every event on a separate channel.

**Trade-offs:**

| Decision | Our choice | Benefit | Cost |
|---|---|---|---|
| Strong or eventual consistency | Strong for one account and for one symbol. Eventual between them and for market data. | Money and matching are exact, and shards stay independent | A position can trail a trade for a short time |
| Sync or async | Reserve and save in the request. Match and settle after it. | The first answer is fast, and a slow engine does not hold connections | Clients must handle a pending state and a push message |
| Single-node or distributed matching | One leader thread per symbol, with replicas for safety | Price and time priority is simple and fair | One symbol is limited to one core, and failover pauses it |
| Shard by user or by symbol | Both, for different state | Each invariant sits inside one shard | We need logs and duplicate checks between them |
| Database or in-memory accounts | A relational database at first | Constraints and transactions are easy to audit | It uses many shards, and it reaches its limit before matching does |
| Halt or continue when unsure | Halt the symbol | No wrong trade is published | Users cannot trade it for a few seconds |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The client times out | It retries with the same `client_order_id` and gets the first result |
| The account shard dies before commit | Nothing was saved, and the retry creates the order |
| The account shard dies after commit | The synchronous replica has the order, and the relay continues from there |
| The relay sends twice | The engine sees an old position and drops the copy |
| The engine leader dies before the majority has the command | No event was published. The relay resends to the new leader. |
| The engine leader dies after commit | The new leader has the command and emits the same event numbers |
| An old leader wakes up | Its lower epoch number is refused by the replicas and the consumers |
| The settlement consumer dies | It restarts from `last_event_seq`, and the fill key stops repeats |
| An engine is down for longer | We mark its symbols as halted and refuse new orders. The sequencer expires commands that waited longer than their time limit, so no order trades on an old price. |
| The region is lost | The other region has an asynchronous copy, so it can miss the last moments. We keep trading halted until we have reconciled the logs. |

A hot standby takes over within a few seconds. A cold restart loads a snapshot and replays the log. With a snapshot each minute, the hottest symbol replays at most 10,700 x 60 = 642,000 commands, which takes about 3.2 seconds at 5 microseconds each.

We watch these signals:

- **Speed:** We track p50, p99 and p99.9 for the acknowledgment, the match and the settlement delay, by shard.
- **Backlog:** We track the oldest unsent outbox row, the engine queue and the settlement lag. The age of the oldest item is a better alarm than the count.
- **Stuck orders:** We alert on any order that stays in `PENDING_NEW` for more than 5 seconds. We resend it, and we never release its hold by guessing.
- **Money checks:** We page someone at once when available cash is negative, when `filled_qty` is above the order quantity, or when a clearing balance stays open.
- **Engine checks:** The replicas compare a hash of the book at the same sequence number. A mismatch halts the symbol.
- **Book checks:** A best bid at or above the best ask after matching means that there is a bug.

**Security and audit:** Each account can act only on its own orders. The logs are append-only and are kept for audits. Risk limits cap order size, distance from the last price and message rate. An operator can halt a symbol or an account.

**Follow-ups:**

1. **Strong or eventual consistency?** Reservations, the order book and settlement within one account are strong. Market data, history and the time between a trade and a position update are eventual. The user cannot overspend during that time, because the hold covers the worst price.
2. **Sync or async?** The reservation is synchronous because the user needs to know that the order is saved. Matching is asynchronous because an order can wait in the book for hours in any case.
3. **Single-node or distributed matching?** We match one symbol on one node and spread the symbols over many nodes. Splitting one book would need agreement between nodes on every trade to keep time priority. That is slower than one thread, and one thread is only 5% busy at our peak.
4. **Cancel against fill?** The engine log gives the only answer, as in deep dive 5.
5. **A hot symbol?** We move it to its own engine first. We then batch the log writes, move all event formatting off the matching thread, and limit message rates per account. When the queue is still too long, we refuse new orders early and keep accepting cancels.
6. **The leader dies in the middle of a trade?** If the command was committed, the trade exists and users get the event a little later. If it was not, the order still waits and is sent again. In both cases nobody sees a trade that is later removed.
7. **Market orders?** We turn a market buy into an immediate-or-cancel limit order with a price cap, such as 5% above the last trade. We reserve cash at the cap. A market sell gets a price floor in the same way, and it reserves shares. What does not fill at once is canceled, and the unused cash is released.
8. **Proof at the end of the day?** We replay the event log and rebuild cash and positions. We compare them with the database. For each stock, all share changes from trades must sum to zero. All cash changes must sum to zero when fees and the clearing account are included. Each trade must have exactly two fills.
9. **Broker only?** The account side stays the same. An exchange adapter replaces the engine and maps our order id to the exchange's id. After a timeout, the adapter asks the exchange for the order's status before it sends again. The exchange's execution id becomes part of the fill key, and a daily file from the exchange is used for reconciliation.
10. **One million orders at once?** Spread evenly over 64 engines, that is 15,625 orders each, or about 78 ms of matching. The account shards are the bottleneck: 128 x 3,000 = 384,000 per second gives about 2.6 seconds. We would add shards, or run accounts as in-memory state machines with a replicated log, like the engine. If all one million orders are for one symbol, the engine needs about 5 seconds, so we show the delay and expire old commands.

**What a strong answer shows at each level:**

The reports do not state a level for this question. The split below is our judgment.

- **SDE II:** The candidate gives clear APIs and tables, uses an idempotency key, reserves cash in a transaction, explains price and time priority, and handles partial fills.
- **Senior (L5):** The candidate also separates account shards from symbol shards without being asked. They close the gap between the database and the queue with an outbox, settle cancel races by sequence number, and work out which part reaches its limit first.
- **Staff (L6):** The candidate also covers deterministic replay, fencing of old leaders, moving a symbol safely, and proof by reconciliation. They say when the system should halt. They also start with a simple version, such as one engine with a standby, and name the number that would force the next step.

**Mistakes that cost points:**

- The candidate calls the queue "exactly once" and does not explain duplicate handling in the consumer.
- The candidate releases the hold when the user asks to cancel.
- The candidate locks a database row for every match.
- The candidate uses floating-point numbers for money.
- The candidate scales one order book over several nodes before checking whether one thread is enough.
