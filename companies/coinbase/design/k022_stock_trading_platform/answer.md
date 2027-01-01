# k022: Platform to buy and sell stocks, design answer

**Short version:** We build a broker. A client app talks to an account service that saves the order and holds the money in one database transaction. A venue adapter then sends the order to an outside market and brings the fills back. Prices travel on a separate path, because they need speed and the money path needs exactness. Every step on the money path can be repeated safely.

**Time plan (45 minutes):** The report does not state the round length, so ask. We would spend 5 minutes on scope, 5 on scale, 5 on the API and data, 10 on the diagram and order path, 15 on deep dives, and 5 on failures and trade-offs.

**Clarify:**

- "Do we route orders to outside venues, or do we match buyers with sellers ourselves?" We assume a broker that routes.
- "How much of the round should cover the client?" We assume about a quarter, and we offer to go deeper.
- "Which order types do we need?" We start with market and limit orders for the day.
- "Can users borrow cash or sell shares that they do not own?" We assume no.
- "How fresh must prices be?" We assume one update per second on the screen.
- "What does success mean in the first response?" We say that the order is saved and funded, and that execution arrives later.

The must-have properties come in this order: correct money and shares, no lost orders, a clear order status, fast prices, and then everything else. A stale price is a nuisance when it is labeled. A wrong balance is a serious failure.

**Scale:**

The trading day has 6.5 x 3,600 = 23,400 seconds, and the peak is 25 times the average. All inputs are our assumptions.

| Flow | Per day | Average per second | Peak per second |
|---|---|---|---|
| New orders | 10M | 427 | 10,700 |
| Cancel requests | 3M | 128 | 3,200 |
| Fills | 12M | 513 | 12,800 |

- **Account writes:** Each new order, cancel request and fill is one transaction. The venue also replies once to each order and each cancel, which adds 10,700 + 3,200 = 13,900. The peak is 10,700 + 3,200 + 12,800 + 13,900 = 40,600 transactions per second. If one database shard handles 3,000 small transactions per second, we need at least 14 shards. We use 32, which gives about 1,270 per shard.
- **Page reads:** 2 million users who open 10 screens per day make 20 million screen loads. The peak is 20M / 23,400 x 25 = 21,400 per second. At 3 calls per screen, that is 64,000 reads per second. Read replicas and caches serve most of them.
- **Live prices:** 1 million users who each see 8 symbols need 8 million price updates per second. At 100 bytes each, that is 800 MB per second, or 6.4 Gbit per second. We pack the 8 updates into one frame, so the servers send 1 million frames per second.
- **Connections:** At 50,000 connections per server we need 20 push servers. We run 30, so the loss of one zone still leaves 20.
- **Charts:** One-minute bars need 10,000 symbols x 390 minutes = 3.9 million bars per day. At 48 bytes each, that is 187 MB per day, or about 47 GB per year.
- **Order storage:** Orders take 10M x 500 bytes = 5 GB per day. Fills take 12M x 200 bytes = 2.4 GB. Four ledger rows per fill at 150 bytes take 7.2 GB. The total is 14.6 GB per day, or about 3.7 TB over 252 trading days before replication.

Price fan-out is far larger than order flow. The two paths must therefore share no database and no queue. They meet only at the push servers, where each connection keeps order updates in a separate queue.

**API:**

```text
POST /v1/orders
  body:    client_order_id, symbol, side, type=MARKET|LIMIT,
           limit_price?, quantity, time_in_force=DAY
  202:     order_id, status, price_cap, held_amount, account_version
  409:     the same client_order_id came with a different body
  422:     INSUFFICIENT_FUNDS | INSUFFICIENT_SHARES | BAD_PRICE | SYMBOL_HALTED
  429:     rate limit

POST /v1/orders/{order_id}/cancel
  202:     cancel requested
  200:     the order is already final, and its final state is returned

GET  /v1/orders?client_order_id=...     find an order after a lost response
GET  /v1/orders?status=open&cursor=...  history, newest first
GET  /v1/orders/{order_id}              status, filled_quantity, average_price, fills[]
GET  /v1/portfolio?min_version=...      settled, unsettled and held cash, positions[], version
GET  /v1/instruments?query=...          search by symbol or name
GET  /v1/instruments/{symbol}/bars?interval=1m&from=...&to=...

WS   /v1/stream
  client sends:  subscribe {symbols[]}, unsubscribe {symbols[]}
  server sends:  quotes[{symbol, bid, ask, last, time, seq}]
                 order_update {order_id, status, filled_quantity, account_version}
```

- The account comes from the login session and never from the request body.
- The client creates `client_order_id` before the first attempt and reuses it on every retry.
- Money and prices are decimal strings, because a JavaScript number is a floating-point value.

**Data model:**

The account database is relational and is sharded by `account_id`. Everything that must change together for one user lives on one shard.

| Table | Key fields | Keys and indexes |
|---|---|---|
| accounts | account_id, available_cash, held_cash, unsettled_cash, version | primary key (account_id) |
| positions | account_id, symbol, available_qty, held_qty, cost_basis | primary key (account_id, symbol) |
| orders | order_id, account_id, client_order_id, request_hash, symbol, side, type, hold_price, quantity, filled_qty, status, cancel_requested, created_at | primary key (order_id), unique (account_id, client_order_id), index (account_id, status, created_at) |
| fills | venue_id, trade_date, exec_id, order_id, price, quantity | primary key (venue_id, trade_date, exec_id), index (order_id) |
| ledger_entries | entry_id, account_id, asset, amount, reason, reference_id, settle_date | unique (reference_id, account_id, asset, reason), append only |
| outbox | position, order_id, command, payload | read in commit order |

- The `order_id` contains the shard number, so a fill or a read by order id goes straight to one shard.
- The ledger is the source of truth. The balances in `accounts` and `positions` are totals that we can rebuild from it.
- Instruments live in a small table with a search index. Bars live in a time-series store, and finished bars never change, so a CDN can cache them.
- The latest quote for each symbol lives in memory. We can lose it, because the feed sends it again.

The order states are:

```text
PENDING -> OPEN -> PARTIALLY_FILLED -> FILLED
   |        |             |
   |        +-------------+--> CANCELED or EXPIRED (filled_qty may be above 0)
   +--> REJECTED
```

`cancel_requested` is a flag beside the state. An order with this flag can still fill until the venue confirms the cancel. A fill can also arrive before the venue's "accepted" message, so the code accepts a fill in the `PENDING` state.

**Architecture:**

```text
 Web and mobile clients
   | HTTPS (orders, reads)                    ^ WebSocket (quotes, order updates)
   v                                          |
 CDN and API gateway                     Push servers (30)
 (login, rate limit)                       ^          ^
   |          |                            |          |
   |          +--> Instrument, search      |          | conflated quotes
   |               and chart service       |          |
   v                                       |     Quote service (latest price)
 Order and account service                 |          ^
   32 shards by account_id                 |          |
   one transaction: order + hold + outbox  |     Feed handler <-- market data feed
   |                    ^                  |          |
   | outbox relay       | execution        |          +--> bar builder --> bar store
   v                    | consumer --------+
 Venue adapters --> durable execution log
   (one owner per venue session)
   |        ^
   v        |
 Outside venues                 Clearing firm --daily file--> Reconciliation
```

The normal path of a buy order has seven steps:

1. The user fills in the ticket, and the client creates a `client_order_id` when the review step opens.
2. The gateway checks the session and the rate limit, and it routes the request to the account shard.
3. The service checks the symbol, the price rules and the trading status. For a market order it reads the latest quote and computes the price cap.
4. One transaction inserts the order, moves cash from available to held, and adds an outbox row. It commits to a synchronous replica in another zone and returns 202.
5. The relay reads the outbox in order and gives the command to the venue adapter, which sends it to a venue.
6. The venue reports a fill. The adapter writes the report to a durable log and only then confirms it to the venue session.
7. The execution consumer applies the fill to the account shard in one transaction. The push server then tells the client.

**Latency budget:** The target is 200 ms at p99 inside the region. We assume 10 ms for the gateway, 10 ms for the checks and the quote read, and 50 ms for the transaction with its replica commit. That is 70 ms, so 130 ms is left for queues and slow commits. We would confirm these figures with a load test. The venue call happens after the reply, so it does not count against this target.

**Deep dives:**

**1. The client:**

The main screens are search, stock detail, order ticket, orders and portfolio. We would use TypeScript with a component library such as React.

- **Three kinds of state:** Server data such as orders and positions sits in a query cache. Live quotes sit in a separate store that is keyed by symbol. Form input stays local to the ticket. This split stops a price tick from redrawing the whole page.
- **Quote rendering:** Each price cell subscribes to its own symbol. The client subscribes only to symbols that are visible, and it applies updates at most once per frame.
- **Portfolio value:** The client multiplies positions by live quotes for display. The server never uses that number for a decision.
- **No optimistic balance:** The client shows "Submitting" after the tap, and it shows "Order placed" only after the 202. It shows "Filled" only after a fill. A like button can guess the result, and a money screen should not.
- **Reconnect:** After a break, the client opens the socket, subscribes, and then fetches open orders and the portfolio. Each update has a version, so the client drops anything older than what it already shows.
- **Stale prices:** When no message or heartbeat arrives for 5 seconds, the client dims the price and shows its time. The server applies its own quote-age rule and rejects a market order when its quote is too old.
- **Accessibility:** The ticket works with a keyboard. Price direction uses a sign or an arrow as well as color. A screen reader announces order changes and does not announce every tick.

The ticket is a small state machine:

```text
EDITING -> REVIEW -> SUBMITTING -> PLACED -> (live order status)
   ^         |           |
   |         |           +--> UNKNOWN: look up client_order_id, then retry
   +---------+-----------+--> ERROR: show the reason and keep the input
```

The client saves `client_order_id` in session storage before it sends the request, so a page reload does not lose it. When the user edits the ticket, the client makes a new id, because it is now a different order.

**2. No double spend when a client retries:**

```sql
BEGIN;
INSERT INTO orders (...) VALUES (...)
  ON CONFLICT (account_id, client_order_id) DO NOTHING;
-- No row inserted: read the old order, compare request_hash,
-- and return the old result, or 409 when the hash differs.
UPDATE accounts
   SET available_cash = available_cash - :hold,
       held_cash      = held_cash + :hold,
       version        = version + 1
 WHERE account_id = :a AND available_cash >= :hold;
-- No row updated: store the order as REJECTED, write no outbox row, commit.
INSERT INTO outbox (...) VALUES (...);
COMMIT;
```

The unique key makes the retry safe. The condition in the update stops two parallel orders from spending the same cash. The order and its command commit together, so a funded order always gets sent. A sell order does the same with shares in `positions`.

**3. Talking to a venue without sending an order twice:**

This is the hardest step, because the venue is outside our transaction. Many venues use the FIX protocol, which numbers the messages in each session.

- Our `order_id` becomes the client order id at the venue. It never changes between attempts.
- The adapter writes "about to send" to its durable log before it writes to the socket.
- After a crash or a timeout, the new adapter first repairs the session by exchanging the missing message numbers. It then asks the venue for the status of each order that has no answer.
- If the venue knows the order, we continue from its status. If the venue does not know it, we send it again with the same id.
- We must confirm for each venue that it rejects a repeated id. Where it does not, an operator decides about the uncertain order.
- One adapter owns one venue session through a lease. A session accepts one login, which also helps to keep an old owner out.
- A cancel uses the same session as its order, so the two arrive in the right order.

We never send an uncertain order to a second venue. That mistake could buy the shares twice.

**4. No double fill:**

For each fill report, the consumer runs one transaction on the account shard:

1. Insert the fill with key `(venue_id, trade_date, exec_id)`. Stop if it exists.
2. For a buy, take `hold_price x q` out of held cash. Pay `fill_price x q` and return the difference to available cash. Add `q` shares.
3. For a sell, remove `q` held shares and add the money to unsettled cash with a settlement date.
4. Raise `filled_qty`, write the ledger rows, and raise the account version.

In Example 1, the fills use $210.00 and $315.00 of the $525.00 hold. The payments are $200.00 and $300.60, so $10.00 and $14.40 return to available cash. The user ends with 75.00 + 24.40 = $99.40.

Each trade has two ledger rows for cash and two for shares. The user's side changes one way, and a clearing account changes the other way, so each pair adds up to zero. A venue sometimes cancels or corrects a trade later. We then write reversing rows and never edit old ones.

**5. Live prices:**

- The feed handler reads the market data feed and keeps the latest quote for each symbol. Two handlers run at once, and the quote service drops repeated messages by sequence number.
- Each push server holds a map from symbol to connections. It subscribes only to the symbols that its users watch.
- Each connection has one slot per symbol, and a new quote replaces the old one. A slow phone therefore gets the newest price and never builds a long queue.
- Order updates use a separate queue that never drops a message silently. If that queue grows too long, the server closes the connection, and the client fetches the current state.
- Quote rights depend on contracts with the exchanges, so the push server checks which users may see live quotes and which get delayed ones.

The bank entry k020 covers this path in more depth.

**6. Reading your own writes:**

A replica can lag, so a user could place an order and then not see it. The 202 returns `account_version`, and the client sends it as `min_version` on the next read. A replica that is behind that version passes the read to the primary.

**7. Security:**

- We require a second factor at login, and we ask for it again on a new device and before a withdrawal.
- Web sessions use secure, HTTP-only cookies with protection against cross-site requests. A strict content policy limits the damage from injected scripts.
- Every read and write checks that the order belongs to the session's account.
- Limits on order size, order rate and distance from the last price stop many mistakes and stolen sessions. An operator can block a symbol or an account.

**Trade-offs:**

| Decision | Our choice | Benefit | Cost |
|---|---|---|---|
| Broker or exchange | Broker | We skip the order book and use existing markets | We depend on venues and on a clearing firm |
| Sync or async | Hold and save in the request. Execute after it. | The first answer is fast, and a slow venue does not hold connections | The client must show a pending state |
| Consistency | Strong for one account. Eventual for quotes and history. | Money is exact, and prices scale | A total on the screen can trail for a moment |
| WebSocket or polling | WebSocket, with polling as a fallback | One connection carries quotes and order updates | We must manage reconnects and server drains |
| One service or many | Orders, cash and positions stay in one service | One local transaction protects the money | That service is larger, and its team must guard it |
| Price cap on market orders | A cap 5% from the quote | The hold always covers the cost | A fast move can leave the order partly filled |
| Reject or accept when unsure | Reject new orders when quotes or checks are stale | No order is based on a bad price | Users cannot trade for a short time |

We would start smaller than the diagram. One database, one adapter and one push service are enough for a first launch. The first shard split comes when peak writes pass about 3,000 per second.

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The client loses the response | It looks up or resends the same `client_order_id` and gets the first result |
| The account shard dies before commit | Nothing was saved, and the retry creates the order |
| The account shard dies after commit | The synchronous replica has the order and the outbox row |
| The relay sends a command twice | The adapter finds the same outbox position in its log and ignores the copy |
| The adapter dies while sending | The next owner repairs the session and asks for the status first |
| A venue goes down | New orders go to another venue. Orders that are already sent wait for a status. |
| The execution consumer dies | It continues from its last position, and the fill key stops repeats |
| The quote feed stops | The client labels prices as stale, and the server rejects new market orders |
| A push server dies | Its clients reconnect after a random delay and fetch the current state |
| The region is lost | The second region has an asynchronous copy that can miss the last moments. We block trading until we have compared it with the venues and the clearing firm. |

We watch these signals:

- **User path:** We track the success rate and the p99 of "place order", by client version and by shard.
- **Stuck orders:** We alert on any order that stays in `PENDING` for more than 10 seconds while the market is open. We never release its hold by guessing.
- **Backlog:** We track the age of the oldest outbox row and of the oldest unapplied fill. Age is a better alarm than count.
- **Money checks:** We page someone when available cash is negative, when `filled_qty` is above the order quantity, or when a ledger pair does not add up to zero.
- **Quotes:** We track the delay from the feed to the screen, and the share of symbols with no recent update.
- **Client:** We track JavaScript errors, socket reconnects, and tickets that enter the `UNKNOWN` state.

**Follow-ups:**

1. **Cancel against fill?** The venue decides, because it alone knows the order of events. We set `cancel_requested` and keep the hold. We release the hold after the venue confirms the cancel, and only when our `filled_qty` equals the venue's total. If our total is lower, a fill is still on its way. In Example 2, B sells 30 shares and gets 70 back.
2. **A silent venue?** The user sees "Pending" with a short explanation, and the hold stays. We repair the session and ask for the status. New orders go to another venue at once. We never move the uncertain order.
3. **The open at 9:30?** Orders placed at night are saved, funded and marked as scheduled for the open. A release job sends them at a controlled rate. If 1 million orders wait and our venue sessions together accept 50,000 messages per second, the release takes 20 seconds. Read traffic also peaks, so we add servers before the open and do not wait for load to trigger scaling.
4. **Stop orders?** A trigger service holds stop orders in memory by symbol, sorted by trigger price, with the database as the durable copy. When a trade price crosses the trigger, the service submits the linked order with a fixed id. A repeated trigger therefore creates one order. We hold the shares for a sell stop, or the cash for a buy stop, when the user creates it. A buy stop therefore needs a limit price or a cap fixed at creation.
5. **Fractional shares?** We store quantity as an integer number of millionths of a share. Venues trade whole shares in the common case, so the firm buys whole shares into its own inventory account and assigns parts to users. This makes the firm a trading party. It needs risk limits and legal review, so we would launch it later.
6. **Matching orders ourselves?** The client, the account shards and the ledger stay the same. A matching engine replaces the venue adapter. Each symbol has one single-threaded engine that uses price and time priority, and a replicated log orders its commands. Each engine's log also decides the race between a cancel and a fill. We now settle both sides of each trade, so a clearing account sits between the buyer's shard and the seller's shard. Running an exchange also brings different licenses.
7. **Crypto?** The market never closes, so there is no nightly window for maintenance or reconciliation. We reconcile all the time and deploy without a stop. Trades inside the platform settle at once in our ledger. Deposits and withdrawals go through a blockchain and wait for confirmations. Custody of keys becomes a major service of its own. Amounts need more decimal places, so we store a scale for each asset. The bank entry k021 covers the order flow of a crypto exchange.
8. **One very popular stock?** The price fan-out suffers first. Each push server gets one copy of the quote and sends it to its own users, so the feed side does not grow with the number of users. Accounts are sharded by user, so orders for one symbol spread over all the shards. The venue session is the next limit, and we spread orders over several sessions.
9. **A/B test of a new ticket?** We assign users at random and keep each user in one group on every device. The main metric is the share of started tickets that end in the order the user wanted. The guard metrics are order errors, cancels within 10 seconds, support contacts and page speed. We do not use trading volume as the goal, because it rewards a design that pushes people to trade too much. Both groups use the same server checks for money.
10. **Proof at the end of the day?** We rebuild cash and positions from the ledger and compare them with the stored totals. We then compare our trades, cash and shares with the clearing firm's file, one execution id at a time. A difference opens a case with an owner. We block withdrawals on an affected account until the case is closed.

**What a strong answer shows at each level:**

The report does not state a level. The split below is our judgment.

- **Mid level:** The candidate gives clear screens, APIs and tables. They use an idempotency key, hold cash in a transaction, and handle partial fills.
- **Senior:** The candidate settles the broker or exchange question in the first minutes. They separate the price path from the money path, close the gap between the database and the venue with an outbox, and explain what the client shows while the result is unknown.
- **Staff:** The candidate also covers uncertain orders at a venue, reconciliation with the clearing firm, trade corrections and the rush at the open. They start with a small version and name the number that forces the next step.

**Mistakes that cost points:**

- The candidate designs only the backend, although the prompt says full-stack.
- The candidate spends the round on an order book without asking whether the platform is an exchange.
- The candidate releases the hold when the user taps cancel.
- The candidate sends an order again under a new id after a timeout.
- The candidate uses floating-point numbers for money.
- The candidate shows an order as filled before the venue has reported a fill.
