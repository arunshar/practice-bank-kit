# t029: Stock trading agent with order deadlines, design answer

**Main idea:** Store every order and its deadline in one database row before anything else happens. A small scanner reads an index on the deadline and turns due orders into cancel commands. Workers send commands to the broker under one shared rate limit. The broker decides the final result, so an order that the broker may hold is closed only after the broker confirms it. The one exception is an order with an unclear submit that is past its deadline or has a cancel request. If the broker still does not list it after 60 seconds, we close it and keep watching, as deep dive 2 explains.

**Where the difficulty is:** Fifty thousand timers are easy for one index. The hard parts are the broker's rate limit when many deadlines fall together, and unclear results when a broker call times out.

**A plan for 60 minutes:** Spend 7 minutes on scope, 6 on numbers, 7 on the API and data, 10 on the diagram and the order path, 22 on deep dives, and 8 on failures and trade-offs. The source does not show the round length, so ask for it.

**Clarify:**

- "Does the deadline mean that we start to cancel then, or that no fill may happen after it?" I assume that we start to cancel then. This question matters most, because we cannot control how fast the broker acts.
- "What happens to an order that is partly filled at the deadline?" I keep the filled shares and cancel the rest.
- "Does the broker accept an order ID that we choose, and does it refuse duplicates?" I assume yes, and I show the other case later.
- "What is the broker's rate limit, and does it have a batch status call?" I assume 1,000 requests per second and batches of 100.
- "Can the broker expire orders itself, or push updates?" I assume no, because the problem asks us to poll and cancel.
- "How many orders are open at once, and how many share a deadline?" I assume 50,000 and 10,000.

The must-have properties come in this order: no duplicate order at the broker, no missed deadline, a true status for the client, and then low latency.

**Scale:**

A trading day has 6.5 x 3,600 = 23,400 seconds. All inputs are our assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average new orders | 500,000 / 23,400 | 21.4 per second |
| Peak new orders (20 times the average) | 21.4 x 20 | about 427 per second |
| Single status calls every 5 s | 50,000 / 5 | 10,000 per second, which is 10 times over the limit |
| Batch status calls every 5 s | 50,000 / 100 / 5 | 100 per second, plus a few part-filled batches |
| Budget left for cancels at the peak | 1,000 - 427 - 100 | 473 per second |
| 10,000 cancels at that rate | 10,000 / 473 | about 21 seconds |
| 10,000 cancels when new orders are at the average | 10,000 / (1,000 - 21 - 100) | about 11 seconds |
| Database transactions at the peak | 427 orders x 8 state changes | about 3,400 per second |
| Memory for all open orders | 50,000 x 1 KB | 50 MB |
| Storage | 500,000 x 4 KB (row plus events) | 2 GB per day, or 504 GB in 252 days |

These numbers lead to three conclusions:

1. One relational primary with a replica can hold this load. I do not shard on the first day.
2. The broker's limit is the scarce resource, so every broker call needs a priority.
3. A burst of 10,000 equal deadlines cannot finish in 1 second. We must tell the client this and plan for it.

**API:**

```text
POST /v1/orders
  headers: Authorization, Idempotency-Key
  body:    symbol, side, quantity, type=MARKET|LIMIT, limit_price?, deadline (UTC)
  202:     order_id, status=QUEUED, deadline
  409:     the same key came with a different body
  422:     DEADLINE_TOO_SOON | AFTER_MARKET_CLOSE | BAD_QUANTITY | LIMIT_EXCEEDED
  429/503: rate limit reached, or the broker is unavailable

GET  /v1/orders/{order_id}
  200:     status, quantity, filled_quantity, average_price, deadline,
           cancel_reason?, broker_checked_at, version

POST /v1/orders/{order_id}/cancel
  202:     the cancel is requested
  200:     the order is already final, and its final state is returned

GET  /v1/orders?status=open&cursor=...
Webhook to the client: order_id, version, status, filled_quantity, average_price
```

- The first reply is 202 because it only means that the order is saved. It does not mean that the broker has the order.
- `broker_checked_at` shows how old the status is. It comes from the last full poll of the order's partition, so it needs one write per partition and round.
- Webhooks can arrive twice or out of order. The client keeps the event with the highest `version`.

**Data model:**

| Table | Key fields | Keys and indexes |
|---|---|---|
| orders | order_id, client_id, idempotency_key, request_hash, symbol, side, quantity, type, limit_price, deadline, status, filled_qty, average_price, broker_order_id, cancel_reason, cancel_requested_at, version | primary key (order_id), unique (client_id, idempotency_key), partial index (deadline) where the order is not final and cancel_reason is null |
| broker_commands | command_id, order_id, kind (SUBMIT or CANCEL), attempts, next_attempt_at, locked_until, done_at | unique (order_id, kind), partial index (kind, next_attempt_at) where done_at is null |
| fills | execution_id, order_id, quantity, price, executed_at | primary key (execution_id), index (order_id) |
| poll_partitions | partition_id, lease_owner, lease_until, last_full_poll_at | primary key (partition_id) |
| order_events | order_id, version, old_status, new_status, detail, created_at | primary key (order_id, version), append only |

`broker_commands` is an outbox. A command is written in the same transaction as the state change that causes it, so we cannot save one without the other. The dispatcher reads this table directly, and a separate queue is not needed at 427 orders per second.

If the broker's status reply contains only a total and no execution IDs, we drop the `fills` table. We then store the total filled quantity and only let it grow.

```text
QUEUED ----> SUBMITTING ----> OPEN ----> PARTIALLY_FILLED ----> FILLED
  |              |              |               |
  |              |              +-------+-------+
  |              v                      v
  |          REJECTED        EXPIRED (deadline) or CANCELED (client)
  +--> EXPIRED or CANCELED (never sent to the broker)
```

A poll can skip a state, so an order may go from SUBMITTING straight to FILLED. An order that the broker never received can also go from SUBMITTING to EXPIRED or CANCELED, as deep dive 2 shows.

A requested cancel is a separate field, and it is not a status. An order can still fill while its cancel is in flight, so both facts must be visible together. Final states never change. A rare broker correction goes to a person.

**Architecture:**

```text
 client --HTTPS--> API servers --one transaction--> Orders DB
   ^                                                (orders, commands, events)
   | webhook                                         ^       ^         ^
   |                                                 |       |         |
 Notifier <------- order_events ---------------------+       |         |
                                                             |         |
 Deadline scanner (3 copies): due rows -> CANCEL commands ---+         |
                                                                       |
 Dispatcher workers: claim SUBMIT and CANCEL commands -----------------+
 Status pollers: batches of 100 open orders ---------------------------+
 Reconciler: compares the broker's list with ours ---------------------+
       |
       v
 Rate limiter (priority: CANCEL, SUBMIT, STATUS) --> Broker adapter --> Broker API
```

One order takes this path:

1. The API server checks the request. One transaction inserts the order as QUEUED and adds a SUBMIT command. The client gets 202.
2. A dispatcher claims the command, sets the order to SUBMITTING, and commits. It then checks the deadline once more and calls the broker with our `order_id` as the broker's client order ID.
3. The broker accepts, and the worker stores `broker_order_id` and sets the status to OPEN.
4. A poller reads the status in a batch every 5 seconds. It applies new fills and adds an event when something changed.
5. If the order is not final at its deadline, the scanner sets `cancel_reason` and adds a CANCEL command.
6. A dispatcher sends the cancel. The poller keeps reading until the broker reports a final state, and only then do we close the order.

**Deep dives:**

**1. Tracking thousands of deadlines**

The database row is the timer. Three scanner copies run the same query every 200 ms.

```sql
BEGIN;
WITH due AS (
  SELECT order_id, status, broker_order_id FROM orders
   WHERE deadline <= now() AND cancel_reason IS NULL
     AND status IN ('QUEUED','SUBMITTING','OPEN','PARTIALLY_FILLED')
   ORDER BY deadline
   LIMIT 500
   FOR UPDATE SKIP LOCKED
), marked AS (
  UPDATE orders o
     SET cancel_reason = 'DEADLINE', cancel_requested_at = now(),
         status = CASE WHEN o.status = 'QUEUED' THEN 'EXPIRED' ELSE o.status END,
         version = o.version + 1
    FROM due WHERE o.order_id = due.order_id
  RETURNING o.order_id, o.broker_order_id
)
INSERT INTO broker_commands (order_id, kind, next_attempt_at)
SELECT order_id, 'CANCEL', now() FROM marked WHERE broker_order_id IS NOT NULL
ON CONFLICT (order_id, kind) DO NOTHING;
COMMIT;
```

The same transaction also writes the event rows, which I left out to keep the query short.

- **Cost:** The partial index holds at most 50,000 entries, and each scan reads only the due ones. An idle scan is almost free.
- **Parallel copies:** `SKIP LOCKED` lets the copies take different rows. No leader is needed, and one crashed copy delays nothing.
- **Recovery:** A deadline that passed during an outage still matches `deadline <= now()`. The first scan after the restart picks it up, so a crash can delay a cancel but cannot lose it.
- **Burst:** If a scan returns a full page of 500 rows, the scanner runs again at once. Ten thousand rows need 20 pages.
- **Clock:** The query uses the database clock, so different server clocks do not matter. We alert when that clock drifts from the time service.

An in-memory heap or timer wheel gives finer timing, but it loses its content in a crash and must be rebuilt from this same table. I would add one only when a 200 ms scan is too coarse or the scan becomes too costly.

**2. Placing each order once**

There are two places where a retry can create a duplicate.

- **Client to us:** The unique key `(client_id, idempotency_key)` stops a second row. On a conflict we compare `request_hash`. We return the first order, or 409 when the body differs.
- **Us to the broker:** We send our `order_id` as the broker's client order ID on every attempt. The broker refuses a repeat.

A timeout does not say whether the broker has the order. The worker leaves the order in SUBMITTING and follows this rule:

```text
resolve(order):
  found = broker.lookup(client_order_id = order.id)
  if found:                      store broker_order_id and the status,
                                 and add a CANCEL command if cancel_reason is set
  else if now < deadline and cancel_reason is null:
                                 submit again with the same order_id
  else if missing for 60 s:      close as EXPIRED or CANCELED, by cancel_reason,
                                 and let the reconciler keep watching
  else:                          look up again after a short delay
```

A command has a `locked_until` time of 15 seconds, and one broker call has a timeout of 5 seconds. When a worker dies, another worker takes the command after the lock ends and starts with `resolve`.

One gap remains. A worker can freeze after its deadline check and send the order much later. The broker does not know our locks, so it accepts the order. The reconciler covers this case after the fact. It cancels an open broker order that we have already closed. A market order can fill at once and never show up as open, so the reconciler also looks up our recently closed "missing" orders by ID. We cannot undo such a fill, so a person handles it.

**3. Deadline against submit**

The scanner and the submit worker both lock the order row, so one of them always goes first.

| State at the deadline | Action |
|---|---|
| QUEUED | Close it as EXPIRED. A worker that claims the command later sees the final state and does nothing. |
| SUBMITTING | Set `cancel_reason` only. When the worker stores `broker_order_id`, it sees the field and adds the CANCEL command in the same transaction. |
| OPEN or PARTIALLY_FILLED | Set `cancel_reason` and add the CANCEL command. |
| Final | Do nothing. |

**4. Cancel against fill**

A successful cancel call often means only that the broker received the request. We therefore never move an order to EXPIRED on that reply. We wait for a final status and take the filled quantity from it.

| Broker's final answer | Our result |
|---|---|
| Canceled, 0 filled | EXPIRED with 0 shares |
| Canceled, 30 filled | EXPIRED with 30 shares |
| Filled, so the cancel came too late | FILLED, and the CANCEL command is marked done |

Status replies can arrive out of order. An update is applied only when the row is not final, and `filled_qty` can only grow. An old "open" reply therefore cannot reopen a closed order.

**5. The rate limit and the burst**

All calls pass one token bucket of 1,000 per second. Each kind has a reserved share, and it may borrow what the others do not use.

| Kind | Reserved per second | Reason |
|---|---|---|
| CANCEL | 450 | A late cancel can cost the client money |
| SUBMIT | 430 | It covers the peak of 427 |
| STATUS | 120 | It covers 100 batch calls and some lookups |

- **Worst burst:** With only its reserved share, a burst of 10,000 cancels takes 10,000 / 450 = 22 seconds. Borrowing brings this to about 11 seconds on a normal afternoon.
- **Order inside the burst:** We send the earliest deadline first. Among equal deadlines, large open quantities go first, and we cap each client's share so that one client cannot fill the line.
- **Check at entry:** We count open orders per deadline second. When one second already holds more than we can cancel in the promised time, we warn the client or ask for another deadline.
- **Workers:** At 1,000 calls per second and 200 ms per call, about 1,000 x 0.2 = 200 calls are in flight. Ten workers with 30 connections each cover this and leave room for slow calls.
- **Limiter failure:** The bucket lives in Redis. If Redis is down, each of the 10 workers falls back to a fixed 50 per second, which is half of the limit in total.
- **Broker says 429:** We reduce the bucket rate, wait for the time that the broker names, and add random delay to retries.

**6. Polling**

- A poller takes 100 open orders, makes one call and compares the replies with our rows. It writes to the database only when something changed.
- The next poll time stays in memory. Writing it for each order would cost 50,000 / 5 = 10,000 useless updates per second. After a crash, the new poller simply polls everything again.
- Each poller owns some of 64 hash partitions through a lease in `poll_partitions`. After each round it saves the poll time once per partition, which is 64 / 5 = about 13 small writes per second. Two pollers that overlap for a moment do no harm, because updates are safe to repeat.
- A fill appears after 2.5 seconds on average and 5 seconds at most, plus the call time.
- New market orders usually fill fast, so we poll them after 1 second. Orders with a cancel in flight get the same treatment. Each poller puts the quick checks from all its partitions into shared batches. With 10 pollers, each one checks about 43 new orders per second, so this adds only about 10 calls per second.

**7. Reconciliation**

Every minute during the day, the reconciler asks the broker for all open orders and compares them with ours. It also looks up, by our order ID, each order that we closed as missing. It repeats that lookup until the market closes. This list is short, because an order gets there only after an unclear submit.

| Difference | Action |
|---|---|
| The broker has an open order that we closed | Cancel it and page a person |
| The broker filled an order that we closed as missing | Record a correction event, tell the client and page a person |
| The broker has an order that we do not know | Page a person, because it may come from outside our service |
| We say OPEN, and the broker does not list it | Fetch its status and apply the final state |
| The filled quantities differ | Take the broker's value and record a correction event |

**Trade-offs:**

| Decision | Our choice | Benefit | Cost |
|---|---|---|---|
| Timer | Indexed table with a 200 ms scan | It survives crashes and is easy to inspect | It is less precise than a memory timer |
| Queue | Commands in the database | The state and the command commit together | The database does more work, and a log such as Kafka is better at much higher rates |
| Delay queue product | Not used | The deadline exists in one place | A managed delay queue would remove the scan, but a client cancel would leave stale messages in it |
| Durable workflow engine | Not used at first | There is less to operate | An engine such as Temporal gives timers and retries for free, and I would consider it if the order flow gets more steps |
| Start of the cancel | At the deadline | The client gets the full time to fill | A fill can happen shortly after the deadline |
| First reply | 202 after the save | It is fast, and it works when the broker is slow | The client must follow the status |
| Unclear state | Keep it open and say so | The client never gets a false answer | Some orders stay pending for longer |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| An API server dies before the commit | Nothing was saved, and the client's retry creates the order |
| An API server dies after the commit | The retry with the same key returns the saved order |
| A scanner dies | The other copies continue, and its locked rows become free |
| A dispatcher dies during a call | The lock ends after 15 seconds, and another worker resolves the order |
| The database primary dies | The synchronous replica takes over. No accepted order is lost, and overdue deadlines are found by the first scan. |
| The broker is slow or down | A circuit breaker pauses submits and returns 503 to new orders. Cancels keep retrying with a small probe rate. |
| The broker is down at a deadline | The order shows that a cancel is requested but not confirmed. We alert the client and an operator, and we send the cancels first after recovery. |
| The client's webhook is down | We retry with growing delays, and the client can always read the order |

We watch these signals:

- **Deadline lag:** We measure the time from the deadline to the first cancel call and to the broker's confirmation. We page when the oldest overdue order without a cancel call is more than 5 seconds late outside a known burst.
- **Coming load:** We count orders per deadline for the next 10 minutes and compare them with the cancel budget. This warns us before the burst.
- **Unclear orders:** We count orders in SUBMITTING for more than 30 seconds.
- **Broker health:** We track the error rate, 429 replies, latency and tokens used for each call kind.
- **Correctness:** We page on any duplicate broker order, any order that is open at the broker but closed here, and any filled quantity above the order quantity.

**Security:** Clients can only see their own orders. Broker keys stay in a secret store, and logs never contain them. Each client has limits on order size and order rate. An operator has one switch that stops all new submits and leaves cancels running.

**Follow-ups:**

1. **Ten thousand equal deadlines?** The scanner marks them in 20 pages. The broker limit then spreads the cancels over 11 to 22 seconds. We predict this from the deadline count, warn clients at entry, and ask the broker for a batch cancel or a higher limit.
2. **The scheduler crashes?** The deadline is in the database, and two other copies scan the same table. If all three die, the first copy that returns finds every overdue row.
3. **Cancel against fill?** The broker's final state decides. The client may see "cancel requested" and then FILLED, and the documentation must say so.
4. **The broker is down at the deadline?** We cannot cancel, and we must not claim that we did. We show the unconfirmed state, alert people, and retry. A second contact path at the broker, such as a trading desk, belongs in the runbook.
5. **Submit timeout, then the deadline?** We look the order up by our ID. If it exists, we cancel it. If it stays missing for 60 seconds, we close it as EXPIRED, and the reconciler keeps watching for it.
6. **No batch status call?** We first look for a call that lists changes since a cursor. Without one, we have 1,000 - 427 = 573 calls per second at the peak. If we keep 173 for cancels, 400 remain, and one full round takes 50,000 / 400 = 125 seconds. We would poll new orders and orders with a pending cancel often, and limit orders far from the market price rarely. The cancel reserve must grow before a known burst.
7. **One hundred times more open orders?** Five million open orders at 1 KB are still only 5 GB. Batch polling every 5 seconds would need 10,000 calls per second, so the broker limit fails first. We need push updates and a higher limit. On our side we hash orders by `order_id` into partitions, and each partition has its own scanner.
8. **A second broker?** Each broker gets its own adapter, rate limit, circuit breaker and state mapping. The order stores its broker. We never send an unclear order to the second broker, because both could fill it.
9. **Proof at the end of the day?** After the close, no order may be open here. We compare each order's filled quantity and average price with the broker's daily statement, and we record every correction as an event.

**Answers for the variants:**

- **Native expiry:** We send the deadline with the order, and the broker enforces it even when we are down. Our scanner stays as a backup and checks a few seconds after the deadline.
- **Push updates:** Events pass through the same update rule as polls. We keep a slow poll of about once per minute, because a push can get lost.
- **No idempotency key:** After a timeout we must not submit again right away. We search the broker's recent orders by account, symbol, side, quantity and time. If the match is not certain, a person decides. We also allow only one unclear order per account, symbol and side, so that a match has one meaning. A missed trade is usually safer than a double trade, but the client should confirm this rule.
- **Hard deadline:** We start to cancel early. The lead time is the burst size divided by the cancel rate, plus the broker's slowest normal confirm time. For 10,000 orders at 450 per second and 2 seconds to confirm, that is about 24 seconds. Even this is not a guarantee, and only a native expiry comes close to one.

**What a strong answer shows at each level:**

The source does not state a level, so this split is our judgment.

- **Mid level:** The candidate gives a clear API and state machine, stores the deadline durably, uses an idempotency key, and handles partial fills.
- **Senior:** The candidate also resolves timeouts by lookup, treats the broker as the source of truth, and closes the race between submit and deadline. They calculate the polling load and see that the broker limit fails before the database does.
- **Staff:** The candidate also asks what the deadline promises, reserves the rate budget by priority, and predicts bursts. They add reconciliation for the gap that locks cannot close, and they name the number that would force a more complex design.

**Mistakes that cost points:**

- The candidate starts one thread or one in-memory timer per order and has no plan for a crash.
- The candidate reports CANCELED as soon as the cancel request is sent.
- The candidate submits again after a timeout with a new ID.
- The candidate calls the broker inside a database transaction and holds the lock during a slow call.
- The candidate polls each order every second and ignores the rate limit.
