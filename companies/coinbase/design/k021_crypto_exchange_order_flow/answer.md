# k021: Place-order flow of a crypto exchange, design answer

**Short version:** An order crosses three durable points. First, the account database saves the order and the hold together. Second, the engine's replicated log fixes the order of commands for a pair. Third, each user's balance is settled together with a record of the fill. Between two points we send messages again until they are confirmed, and the receiver ignores repeats. Any crash therefore leaves the order safe at the last point that it reached.

**Time plan (45 minutes):** Spend 5 minutes on scope, 4 on scale, 5 on the API and data, 10 on the diagram and the normal path, 16 on failures one component at a time, and 5 on trade-offs. The source stresses failures, so they get the largest share.

**Clarify:**

- "Do we run the matching engine, or do we send orders to another venue?" We assume that we run it.
- "Which order types are needed?" We start with limit orders that stay open until canceled.
- "What does the first response promise?" We say that the order is saved and funded, and the trade result arrives later.
- "Are wallets and blockchain transfers in scope?" We assume no, because trades settle in an internal ledger.
- "What should win when we are unsure, availability or correctness?" We choose correctness. We halt one pair and do not guess.
- "What are the peak rate and the latency target?" We propose the numbers below if none are given.

The properties rank in this order: correct money, no lost orders, fair matching, availability, and then latency.

**Scale:**

A day has 86,400 seconds, and the peak is 50 times the average. All inputs are our assumptions.

| Flow | Per day | Average per second | Peak per second |
|---|---|---|---|
| New orders | 40M | 463 | 23,150 |
| Cancels | 30M | 347 | 17,360 |
| Commands in total | 70M | 810 | 40,500 |
| Trades | 20M | 231 | 11,570 |

- **Account writes:** A new order, a cancel request and both sides of a trade each write once. That is 23,150 + 17,360 + 2 x 11,570 = 63,650 transactions per second. The engine's replies (`Accepted` and cancel results) add 40,500, for about 104,000 in total. We assume 2,000 small transactions per second per shard, so we need at least 53 shards. We use 64, which gives about 1,630 per shard.
- **Matching:** The busiest pair gets 40% of the peak, or 16,200 commands per second. We budget 10 microseconds per command on one thread, which allows 100,000 per second. The thread is about 16% busy, so one pair fits on one machine.
- **Open orders:** 5 million orders at 200 bytes take 1 GB. All books fit in memory.
- **Log storage:** At 300 bytes per record, 70 million commands take 21 GB per day. The engine's replies and trades need about 90M / 70M = 1.3 events per command. We allow 2.5 to leave room for book updates, so events take 52.5 GB. The total is 73.5 GB per day, or about 27 TB per year before replication.
- **Availability:** A target of 99.95% allows 21.6 minutes of downtime in 30 days. Placing an order needs only the gateway and one account shard. If each is up 99.99% of the time, the pair is up about 99.98%, which is 8.6 minutes of downtime. Each extra service in the synchronous path uses more of this budget, so we keep that path short.

**API:**

```text
POST /v1/orders
  headers: Authorization
  body:    client_order_id, pair, side, type=LIMIT, limit_price, quantity, time_in_force=GTC
  202:     order_id, status=PENDING, accepted_at
  409:     the same client_order_id came with a different body
  422:     INSUFFICIENT_FUNDS | BAD_INCREMENT | PAIR_HALTED | ACCOUNT_RESTRICTED
  429:     rate limit
  503:     nothing is promised, so retry with the same client_order_id

POST /v1/orders/{order_id}/cancel
  202:     cancel requested
  200:     the order is already final, and its final state is returned

GET  /v1/orders/{order_id}
GET  /v1/orders/by-client-id/{client_order_id}
  200:     status, quantity, filled_quantity, average_price, fees, fills[], version

GET  /v1/balances
  200:     balances[{asset, available, held}], version

WS   /v1/stream/orders      order updates and fills for the caller, with version numbers
```

- The client creates `client_order_id` before the first attempt and reuses it on every retry.
- Prices and quantities travel as decimal strings, because many JSON parsers turn numbers into floating point.
- The account comes from the login token and never from the body.
- A timeout tells the client nothing. The client may repeat the call or read the order by its own id, and both are safe.

**Data model:**

The account database is relational and is sharded by `account_id`. Everything that must change together for one user lives on one shard.

| Table | Key fields | Keys |
|---|---|---|
| balances | account_id, asset, available, held | primary key (account_id, asset), check available >= 0 and held >= 0 |
| orders | order_id, account_id, client_order_id, request_hash, pair, side, limit_price, quantity, filled_qty, hold_left, status, cancel_requested, version | primary key (order_id), unique (account_id, client_order_id) |
| fills | pair, trade_id, side, order_id, account_id, price, quantity, fee | primary key (pair, trade_id, side) |
| ledger_entries | account_id, asset, amount, reason, reference_id | unique (reference_id, account_id, asset, reason), append only |
| outbox | order_id, pair, command, payload | read in commit order |
| applied_events | pair, last_event_seq | primary key (pair) |

- **Units:** Bitcoin has 8 decimal places and Ether has 18. A signed 64-bit integer at 18 decimals overflows above about 9.2 Ether, so balances use wide integers. The engine uses 64-bit counts of the pair's smallest price step and quantity step.
- **Rounding:** Dollars are kept with 10 decimals, so a price in cents times a quantity in 10^-8 BTC is exact. The hold is rounded up once, and each fill's fee is rounded down. The sum of many small fills therefore never passes the hold. Rounding each fee up could pass it by a few units.
- **Routing:** The `order_id` contains the shard number, so a read goes straight to one shard.

The order states are:

```text
PENDING -> OPEN -> PARTIALLY_FILLED -> FILLED
   |         |            |
   |         +------------+--> CANCELED (filled_qty may be above 0)
   +--> REJECTED or EXPIRED
```

An order can also go from `PENDING` straight to a filled state when it matches at once. `cancel_requested` is a flag and not a state, because the order can still fill until the engine processes the cancel.

**Architecture:**

```text
 client
   | HTTPS                                        ^ WebSocket
   v                                              |
 API gateway (login, limits, routing)        Push gateways
   |                                              ^
   v                                              |
 Account shard 1..64 (by account_id)              |
 [1] one transaction: order + hold + outbox       |
   |                         ^                    |
   | outbox relay            | settlement [3] ----+
   v                         |
 Matching engine 1..16 (by pair)
 [2] sequencer -> replicated log in 3 zones
               -> single-threaded book
               -> event log -+--> settlement
                             +--> price display system (k020)
                             +--> reconciliation and audit
```

The normal path of a buy order has six steps:

1. The gateway checks the login, the rate limit and the format. It sends the request to the account shard.
2. The shard checks the account flags and the pair status. One transaction saves the order, moves dollars from available to held, and adds an outbox row. This is durable point 1, and the client gets its 202.
3. The relay reads committed outbox rows and sends each one to the engine for that pair.
4. The engine leader gives the command a number and copies it to a majority of three replicas. This is durable point 2. The leader then applies the command to the book.
5. The engine publishes `Accepted`, `Trade` or `Canceled` events. Their numbers come from the log, so a replay produces the same numbers.
6. Settlement applies each event in one transaction on each user's shard. This is durable point 3, and the user gets a push.

**Latency budget:** At p99 we allow 10 ms for the gateway, 5 ms for the checks and 40 ms for the transaction. That leaves 45 ms of slack below the 100 ms target.

**Deep dives:**

**1. The failure boundaries:**

This table is the center of the answer. We would draw it for the interviewer.

| The order has reached | What is safe | Who retries | What stops a repeat |
|---|---|---|---|
| The gateway only | Nothing | The client | The unique `client_order_id` |
| Point 1, the account commit | The order and its hold | The relay | The position number that the engine remembers |
| Point 2, the engine log | The order's place in line, and any trade it causes | Settlement | The fill key and `last_event_seq` |
| Point 3, the settlement commit | The user's new balance | The push service, or the client by reading | The version number on the order |

We do not claim exactly-once delivery. Messages can arrive more than once, and each one has one effect.

**2. Saving the order and the hold:**

```sql
BEGIN;
INSERT INTO orders (...) VALUES (...)
  ON CONFLICT (account_id, client_order_id) DO NOTHING;
-- No row inserted: read the old order and compare request_hash.
-- Return the old result, or 409 when the hash differs. Stop here.
UPDATE balances
   SET available = available - :hold, held = held + :hold
 WHERE account_id = :a AND asset = :asset AND available >= :hold;
-- No row updated: mark the order REJECTED, write no outbox row, commit.
INSERT INTO outbox (...) VALUES (...);
COMMIT;
```

- The condition in the update stops two parallel orders from using the same dollars.
- For a buy, the hold is price x quantity plus the fee. For a sell, the hold is the coins.
- The outbox row commits with the order. A crash can never leave a funded order that nobody will send.
- Without the outbox we would write to the database and then to a queue. A crash between the two writes would freeze the user's money.

**3. From the account shard to the engine:**

- One relay per shard reads the outbox in commit order, for example from the database's change log. An auto-increment id is not safe for this, because a transaction with a lower id can commit later and be skipped.
- A lease picks the active relay, and a standby takes over when the lease ends.
- The relay saves a separate position for each engine. A stopped engine then delays only its own pairs, and orders for the other engines keep moving.
- Two relays can overlap for a moment, or one can crash before it saves its progress. Both cases only cause repeats.
- Each message carries its commit position and the position of the previous message from that shard to the same pair.
- For each pair, the engine remembers the last position from each account shard. It drops an old position. If the previous position does not match, a message is missing, and the engine asks for it.
- That is 64 numbers per pair, or 25,600 in total. They live in the replicated state, so they survive a failover and move with the pair.
- A cancel updates the order row first. Its outbox row therefore commits after the order's own row, and the engine sees them in the right order.

**4. The matching engine:**

- One thread owns each book, so there are no locks. Each side is a sorted set of price levels, and each level is a queue in arrival order. A hash map finds an order for a cancel.
- The engine is deterministic. It takes time from the log entry and never from the local clock, so every replica builds the same book.
- The engine blocks self-trades. If an account's new order would match its own resting order, the engine cancels one of them by a fixed rule. A user could otherwise create fake volume.
- The leader publishes a trade only after a majority has the command. A user never sees a trade that later disappears.
- Each leader has a higher epoch number than the one before it. Replicas refuse writes from an old epoch, so an old leader that wakes up cannot commit anything.
- Three replicas in three zones tolerate the loss of one. If two are lost, the engine stops. That is the right choice, because a lone replica cannot know whether another leader exists.

**5. Settlement:**

For each trade, the shard of each user runs one transaction:

1. Insert the fill with key `(pair, trade_id, side)`. Stop if it exists.
2. For a buyer, take the hold for this fill, which is limit price x fill quantity plus its fee. Pay the real cost and return the difference to available. Add the coins.
3. For a seller, remove the held coins and add the dollars minus the fee.
4. Raise `filled_qty`, write the ledger entries, and set `last_event_seq`.

In Example 1, fill 1 uses $12,060.00 of the hold and costs $12,039.90, so $20.10 returns. Fill 2 uses $18,090.00 and costs $18,074.925, so $15.075 returns. The sum is $35.175.

The buyer and the seller can be on different shards. We do not lock both. Each side posts against a clearing account, whose balance for the trade returns to zero when both sides are done. The trade is already final at point 2, so each side is retried until it succeeds. A failed settlement never cancels a trade.

When both users are on one shard, one transaction posts both sides. If each side ran alone, the first would raise `last_event_seq`, and the shard could then drop the second as a repeat. The ledger's `reference_id` includes the side, so the two clearing rows do not collide.

The events also carry the previous event number for the same account shard, so settlement can detect a missing event.

**6. Cancel against fill:**

The engine log decides, and the lower number wins. A cancel request never releases the hold. The shard waits for the `Canceled` event, which contains the total filled quantity, and it releases the rest only when its own `filled_qty` agrees. An early release would let the user spend dollars that a late fill still needs.

**7. When an engine is down:**

An old order is dangerous in a fast market, because the price can move while the order waits. We therefore define the behavior for each length of outage:

| Outage | Behavior |
|---|---|
| Under 5 seconds | Orders wait in the outbox, and users see `PENDING`. This covers a normal leader change. |
| Longer | The pair is marked as halted. The gateway refuses new orders for it and still accepts cancels. Other pairs continue. |
| Recovery | New orders older than 5 seconds are expired by the sequencer, which writes the expiry to the log and releases the hold through an event. |
| Reopening | The pair first allows only cancels, then only orders that rest in the book, and then all orders. |

The age check happens only in the engine log. If the account shard also expired orders on its own timer, it could release a hold for an order that trades a moment later.

**Trade-offs:**

| Decision | Our choice | Benefit | Cost |
|---|---|---|---|
| Answer before or after matching | Answer after the hold is saved | A slow engine does not break order entry | The client must handle a pending state |
| Distributed transaction or messages | Durable messages with duplicate checks | No lock spans two systems, so one failure stays local | A balance can trail a trade for a short time |
| Consistency or availability | Halt the pair when there is no majority | There is never a second version of a trade | Users cannot trade that pair for a while |
| One thread or many for a pair | One thread | Time priority is simple, and replay is exact | One core limits a pair |
| Database or in-memory accounts | A relational database at first | Constraints and audits are easy | It needs 64 shards and reaches its limit before matching does |
| Synchronous or asynchronous second region | Asynchronous | Each order stays fast | A lost region can lose the last moments, so we halt and reconcile |

**Failure modes and monitoring:**

| Component | How it tolerates faults | While it is failing |
|---|---|---|
| Client | It saves `client_order_id` before it sends | It repeats the call or reads the order by its own id |
| Gateway | It has no state and runs in three zones | The load balancer removes the bad machine, and clients retry with growing random delays |
| Login and account flags | Short-lived tokens are checked locally, and flags are cached for a short time | When flags are too old, we refuse new orders and still accept cancels |
| Account shard | One primary has two standbys in other zones, and a commit waits for either one | One shard is 1/64 of the users, or about 1.6%. A standby that has every commit is promoted. |
| Relay | It uses a lease and a saved position for each engine | Orders wait as pending, and the engine drops repeats |
| Matching engine | It has three replicas, a replicated log and epochs | About 25 pairs pause, and a warm replica takes over within seconds |
| Event log | It is copied to three zones | The engine can publish again from its command log with the same numbers |
| Settlement | It uses the fill key and `last_event_seq` | Balances trail, the hold still protects them, and nobody can overspend |
| Push gateway | It keeps no order state | The client reconnects, reads the order and compares versions |
| Region | It has an asynchronous copy | We stop trading, reconcile the logs and then reopen |

**Cold restart:** If all replicas of an engine restart, it loads a snapshot and replays the log. With a snapshot each minute, the busiest pair replays at most 16,200 x 60 = 972,000 commands. At 10 microseconds each, that takes about 10 seconds.

We watch these signals:

- **Speed:** We track p50, p99 and p99.9 for the first answer, the match and the settlement delay.
- **Oldest item:** We track the age of the oldest unsent outbox row and the oldest unsettled event. Age shows trouble earlier than a count does.
- **Stuck orders:** We alert on an order that stays `PENDING` for more than 5 seconds. We look for it in the engine log, and we never release its hold by guessing.
- **Money alarms:** We page at once when a balance is negative, when `filled_qty` is above `quantity`, or when a clearing balance stays open.
- **Engine agreement:** The replicas compare a hash of the book at the same log number. A mismatch halts the pair.
- **Drills:** We kill a leader, a primary and a whole zone on a schedule in a test environment that replays recorded load.

**Follow-ups:**

1. **A timeout at the client?** The client repeats the call with the same id, or it reads the order by that id. If the read finds nothing, the first call may still be on its way. The client should therefore repeat with the same id and never create a new one.
2. **The engine is down for one minute?** The pair is halted after 5 seconds. Resting orders are safe in the log and keep their place. New orders that waited too long expire, and their holds return. Deep dive 7 has the details.
3. **Cancel against fill?** The engine log gives the only answer. The user may see "cancel requested" and then "filled", and the product text should allow for that.
4. **An order that always crashes the engine?** Replication does not help, because every replica processes the same command and crashes too. The gateway and the shard check formats and limits first. The engine turns any expected bad input into a `Rejected` event. For a true bug, we halt the pair and deploy a fix. If we must skip the command, an operator adds a logged skip entry that all replicas obey.
5. **The balance database loses its primary?** A commit is confirmed only after a standby has it, so the hold survives. We promote a standby that has every confirmed commit, and we block the old primary from accepting writes. A client that got no answer repeats its call.
6. **Market orders?** We turn a market buy into a limit order that fills at once or is canceled, with a price cap such as 2% above the best offer. The hold uses the cap. A market sell gets a price floor and holds the coins.
7. **Ten times the planned peak?** Cancels are the last thing we drop, because they reduce users' risk. We first slow the price display, then lower rate limits per account, and then refuse new orders early with a 429. The account shards reach their limit first, at 64 x 2,000 = 128,000 writes per second against a planned peak of 104,000. The next step is more shards, or accounts held in memory with a replicated log.
8. **Deposits and withdrawals?** A deposit becomes available only after enough confirmations for that chain, because a recent block can be replaced. The deposit is written once, with the transaction and output index as its key. A withdrawal moves funds from available to held with the same conditional update, so an order and a withdrawal cannot spend the same coins. The wallet system signs and sends later.
9. **Proof without a closing time?** We cut the event logs at chosen sequence numbers and compare them with the ledger up to the same numbers. For each asset, all trade entries must sum to zero when fees and clearing are included. Each trade must have exactly two fills. A separate job compares the ledger's total with the coins and dollars that the custody system reports.
10. **Broker boundary (variant 2)?** The account side stays the same, and an adapter replaces the engine. It sends our order id to the venue as the client id. After a timeout, the order is in an unknown state, so the adapter asks the venue before it sends again. The hold stays until the venue gives a final answer. The venue's execution id becomes the fill key.
11. **Smallest first version (variant 3)?** One database with standbys and one engine with replicas are enough. The outbox, the client id and the fill key are needed from the first day, because they protect money. One shard handles 2,000 writes per second, and each order causes about 104,000 / 23,150 = 4.5 writes. We therefore split accounts when the peak nears 440 new orders per second.

**What a strong answer shows at each level:**

The report does not state a level. The split below is our judgment.

- **Mid level:** The candidate gives a clear API and tables, uses an idempotency key, holds funds in a transaction and describes the order states. They explain what a client does after a timeout.
- **Senior:** The candidate also names each durable point without being asked. They close the gap between the database and the queue with an outbox, and they settle with duplicate checks. They go through every component and say what users see when it is down.
- **Staff:** The candidate also covers deterministic replay, blocking of old leaders, commands that crash every replica, and reopening a pair in stages. They limit how many users one failure can reach. They start from the small version and name the number that forces the next step.

**Mistakes that cost points:**

- The candidate says "the queue is exactly once" and stops there.
- The candidate writes to the database and the queue separately and does not discuss a crash between them.
- The candidate releases a hold after a timeout or on a cancel request.
- The candidate adds replicas to every box but does not say which data each replica is guaranteed to have.
- The candidate stores money as floating point, or forgets that Ether at 18 decimals overflows 64 bits.
- The candidate puts a blockchain transfer inside each trade.
