# j054 answer: Design a payment webhook system

**The idea in four sentences:** The payment service writes the event in the same database transaction as the payment change, so the two cannot disagree. A fan-out step then creates one stored delivery row for each matching endpoint. A dispatcher keeps trying each row until the merchant answers 2xx or 72 hours pass. The merchant checks the signature, records the event ID and skips copies.

**Plan for the round:** Spend 5 minutes on scope, 5 on arithmetic, 8 on the API and data, 12 on one complete flow and 25 on deep dives. Keep 5 minutes for questions. The design is often written in a shared document, so practice with short headings and a text diagram.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Do we own the payment itself? | No. We start at a committed payment change. |
| How many events are there? | 100 million per day, with a peak of 12,000 per second. |
| Can a merchant see a duplicate? | Yes. Each copy has the same event ID. |
| Do we promise order? | No. Each event carries an object version. |
| How fast is the first attempt? | The p99 is under 5 seconds for a healthy endpoint. |
| How long do we try? | We try for 72 hours, and the merchant can replay for 30 days. |

I would state one rule early. The webhook is a notice, and the payment service and ledger hold the truth. A failed webhook never blocks or reverses a payment.

**Scale:**

Every input is an assumption from `question.md`, because the report gives no numbers.

| Quantity | Per day | Average per second | Peak per second |
|---|---|---|---|
| Events | 100 million | 100 million / 86,400 = 1,157 | about 12,000 |
| Deliveries (x 1.5) | 150 million | 1,736 | 18,000 |
| HTTP attempts (x 1.2) | 180 million | 2,083 | 21,600 |

*Storage*

- Events take 100 million x 3 KB = 300 GB per day, or 9 TB for 30 days.
- Delivery rows take 150 million x 300 bytes = 45 GB per day, or 1.35 TB for 30 days.
- Attempt records take 180 million x 300 bytes = 54 GB per day, or 1.62 TB for 30 days.
- Outgoing traffic at peak is 21,600 x 3.5 KB = about 76 MB per second.

*Database writes at peak*

- We write 12,000 event rows and 18,000 delivery rows per second.
- Each attempt updates its row twice, once to claim it and once to save the result. That adds 43,200 writes.
- The total is about 73,200 row writes per second. With 32 shards, each shard takes about 2,300 per second, and batching lowers the number of transactions.
- Each shard holds (9 TB + 1.35 TB) / 32 = about 325 GB before replicas and indexes.

*Open calls (calls in flight = rate x time per call)*

- Assume that 98% of attempts take 300 ms and 2% reach the 10-second limit.
- Normal calls need 21,168 x 0.3 = 6,350 slots.
- Timeouts need 432 x 10 = 4,320 slots.
- The total is about 10,700. Only 2% of the calls use about 40% of the slots.
- At 500 calls per sender, we need 22 senders. We run 33, so the loss of one of three zones leaves 22.

At this size, a sharded relational database can hold the delivery state. It gives transactions and exact status, and we need no separate store for retries.

**API:**

```text
Merchant API
POST   /v1/webhook_endpoints        {url, event_types[], api_version} -> 201 {id, secret}
PATCH  /v1/webhook_endpoints/{id}   {url?, event_types?, enabled?}
DELETE /v1/webhook_endpoints/{id}
POST   /v1/webhook_endpoints/{id}/rotate_secret   {overlap_hours}
POST   /v1/webhook_endpoints/{id}/test
GET    /v1/webhook_endpoints/{id}/deliveries?status=EXPIRED&after=<cursor>&limit=100
POST   /v1/webhook_endpoints/{id}/replays         {event_ids[]} or {from, to, status}
GET    /v1/events?type=refund.succeeded&after=<cursor>&limit=100
GET    /v1/events/{id}

Request that the merchant receives (HTTPS only)
POST shop.example/hook
Webhook-Signature: t=1790000000,v1=<hex HMAC-SHA256>
{
  "id": "evt_123",
  "type": "refund.succeeded",
  "api_version": "2026-08-01",
  "created": 1789999998,
  "livemode": true,
  "data": {
    "object": {"id": "pay_9", "version": 7, "status": "refunded",
               "amount": 5000, "currency": "usd"}
  }
}
```

- **Request idempotency:** Every POST accepts an `Idempotency-Key` header. A repeated request returns the saved first result. The same key with a different body returns an error.
- **Errors:** An error has a stable code, a readable message and the name of the bad field.
- **Pagination:** Lists use a cursor. Page numbers would skip or repeat rows while new events arrive.
- **Events list:** A merchant can read `/v1/events` to catch up after a long outage. It also works as a nightly check.
- **Money:** Amounts are integers in the minor unit of the currency, and the currency code is always present.

**Data model:**

The payment database gets one new table. The webhook database is separate, and it is sharded by merchant.

| Table | Key | Main fields | Notes |
|---|---|---|---|
| `outbox` (payment database) | `event_id` | merchant, type, object ID, object version, snapshot | It is written in the payment transaction. |
| `endpoint` | `endpoint_id`, index on merchant | URL, event types, API version, encrypted secrets, status | It lives on the merchant's shard. |
| `event` | `event_id` | type, object ID, object version, snapshot, created time | It never changes after the insert. |
| `delivery` | `delivery_id`, unique on (event, endpoint, replay number) | status, attempt count, next attempt time, lease token, lease end, expiry | The unique rule stops double fan-out. |
| `endpoint_schedule` | `endpoint_id`, index on next due time | breaker state, next due time | It is one timer for each endpoint. |
| `attempt` (append-only store) | delivery, attempt number, token | time, status code, latency, body hash, short error | It serves the dashboard and the audit. |

```text
PENDING --claim--> SENDING --2xx--> DELIVERED
   ^                  |
   |                  +--failure, or the lease ends--> PENDING with a later due time
   |                                                       |
   +-------------------------------------------------------+
                                                           +--72 hours--> EXPIRED
A replay creates a new delivery row with the next replay number.
```

A claim stores a new lease token and a lease end 30 seconds later. A failure result must carry the current token, or it is ignored. A 2xx result is accepted even when its token is old, because the merchant did receive the event. DELIVERED never changes back.

The `event` and `delivery` tables are partitioned by the day on which the event was created, so old data is removed by dropping a partition. A unique key on a partitioned table must include the partition column. The event's creation day never changes, so a repeated fan-out reaches the same partition and still meets the unique key. The shard map uses 4,096 small buckets on 32 machines. A move then affects one bucket at a time.

**Architecture:**

```text
[Payment service]                                    merchants
   | one transaction:                                    |
   | payment + ledger + outbox                           v
   v                                               [Endpoint API]
[Payment DB] --change feed--> [Relay]                    |
                                 |                       v
                                 v              +------------------+
                   [Event log, by bucket] ----> | Webhook DB       |
                                 |  fan-out     | 32 shards, by    |
                                 +------------> | merchant         |
                                                +------------------+
                                                   ^           |
                                     result        |           | due rows
                                                   |           v
[Attempt store] <------------------------- [Dispatcher, one per shard]
       |                                           ^           |
       v                                           |           v
[Dashboard, audit files]                        [Senders: render, sign]
                                                               |
                                                               v
                                                      [Egress proxies]
                                                               |
                                                               v
                                                        merchant URLs
```

Here is the path of one refund:

1. The payment service commits the refund, the ledger entries and the outbox row in one transaction. The event ID is created there.
2. The relay reads the database change feed and publishes the event to a replicated log. The log is partitioned by bucket.
3. A fan-out worker opens one transaction on the merchant's shard. It inserts the event, reads the matching endpoints and inserts one delivery for each. It commits its log position after the transaction.
4. The dispatcher of that shard claims due rows. It gives them to senders within the limit of each endpoint.
5. A sender builds the body, signs it and posts it through an egress proxy.
6. The dispatcher saves DELIVERED, or it saves the next attempt time.

First attempts and retries use the same table and the same code. Endpoint settings sit on the same shard as the deliveries. Fan-out therefore reads current settings in its own transaction and needs no cache.

**Deep dives:**

*1. No lost event at the start*

The tempting design commits the payment and then calls the webhook service. A crash between these two steps loses the event with no trace. The reverse order can announce a payment that never committed. The outbox puts both records in one local transaction, so both exist or neither does.

The relay should read the change feed. A simple poll that remembers the last row number has a trap. Row 101 can commit before row 100, so the poll moves past 100 and never sees it.

*2. At least once, step by step*

Each step saves its output before it marks its input as done. A crash repeats work and does not skip it.

| Crash point | Result |
|---|---|
| Before the payment commits | There is no payment change and no event. |
| After the relay publishes and before it saves its position | The event is published again with the same ID. |
| After fan-out commits and before the log position is saved | The insert runs again, and the unique keys turn it into no change. |
| After the merchant returns 200 and before we save it | The lease ends, the row is claimed again and the merchant sees a copy. |

We cannot remove the last case. We cannot save our row and change the merchant's system in one atomic step.

*3. Idempotency at four places*

| Place | Key | What it prevents |
|---|---|---|
| Merchant calls our API | `Idempotency-Key` | A retried refund request creates one refund and so one event. |
| Payment service to event store | `event_id` | A repeated publish creates one event. |
| Fan-out | (event, endpoint, replay number) | A repeated fan-out creates one delivery. |
| Merchant receives the event | `event_id` in the merchant's own table | A repeated delivery ships one order. |

The merchant must save the event ID and make its change in the same transaction:

```sql
BEGIN;
INSERT INTO processed_event (event_id) VALUES ('evt_123')
  ON CONFLICT DO NOTHING;          -- no row inserted means a copy: skip the change
UPDATE orders
   SET status = 'refunded', payment_version = 7
 WHERE payment_id = 'pay_9' AND payment_version < 7;
COMMIT;                            -- return 200 only after this
```

A check followed by a separate insert is not safe, because two copies can arrive together. A call to another system, such as an email or shipping API, cannot join this transaction. The merchant should queue that work in the same transaction and pass the event ID as the key of the outside call.

The merchant should keep each event ID for longer than 30 days, because a replay can bring an old event back at any time in that period.

*4. Order*

A failed payment event can arrive after its refund event. Strict order would let one bad event block every later event of that payment, so we do not promise it.

- Each event carries the full object and its version number. The payment service raises the version in the payment transaction.
- The merchant applies an event only when its version is higher than the stored one. In case 5, version 7 (refunded) arrives first, and version 6 (paid) is then ignored.
- If the order row does not exist yet, the merchant creates it from the event or reads the current payment through the API.
- A merchant that must run a step for every event type should not drop old versions. It records each event and orders them by version.

*5. Signature verification*

The sender computes HMAC-SHA256 over the timestamp, a dot and the raw body. Each attempt gets a fresh timestamp and signature. The merchant can use this check:

```python
import hashlib
import hmac

def verify(raw_body: bytes, header: str, secrets: list[bytes], now: int,
           tolerance: int = 300) -> bool:
    pairs = [part.strip().partition("=") for part in header.split(",")]
    stamps = [v for k, _, v in pairs if k == "t"]
    sent = [v for k, _, v in pairs if k == "v1"]
    if len(stamps) != 1 or len(stamps[0]) > 12:     # int() raises on very long digit strings
        return False
    if not (stamps[0].isascii() and stamps[0].isdigit()):
        return False
    if abs(now - int(stamps[0])) > tolerance:
        return False
    signed = stamps[0].encode() + b"." + raw_body
    good = [hmac.new(s, signed, hashlib.sha256).hexdigest().encode() for s in secrets]
    return any(hmac.compare_digest(g, v.encode()) for g in good for v in sent)
```

- **Raw body:** The merchant must check the bytes it received. Parsing the JSON and writing it again can change spaces or key order, and the check then fails.
- **Time limit:** The signed timestamp must be within 5 minutes. This limits how long an attacker can reuse a captured request. The event ID table stops a reuse inside that time.
- **Safe comparison:** `compare_digest` takes the same time for a near miss and a far miss, so timing reveals nothing useful.
- **Version label:** The `v1` label lets us add a new method later. A merchant must ignore labels that it does not know.
- **Rotation:** For 24 hours, the header carries two `v1` values, one for each secret. The merchant changes its secret at any time in that period.
- **Storage:** We need the real secret to sign, so we encrypt it with a managed key. A one-way hash would not work here. Each endpoint has its own secret, and test mode never shares one with live mode.
- **HMAC or public key:** HMAC is simple and fast, but the merchant could also create valid signatures. A public-key signature fixes that, and it helps when a third party must check the message.

*6. Retries*

```text
5 s, 30 s, 2 min, 10 min, 30 min, 1 h, 2 h, 4 h, 8 h, then 12 h four times
```

These 13 waits allow 14 attempts over about 63.7 hours. Each wait changes by a random amount of up to 20%, so failed calls do not return together. The delivery expires at 72 hours in every case, and this can cut the last attempt when the random changes are large.

| Response | Action |
|---|---|
| 2xx | Save DELIVERED. |
| 429 or 503 with Retry-After | Wait for the stated time, up to 1 hour. |
| 410 | Disable the endpoint and tell the merchant. |
| 3xx | Count it as a failure. We do not follow redirects. |
| Other 4xx | Retry, because a 401 or 404 is often a short deployment mistake. |
| 5xx, timeout, DNS or TLS error | Retry. |

A dispute has a deadline for the merchant's answer. An expired dispute event can therefore cost the merchant money. If a dispute delivery fails for 1 hour, we also send an email and show it in the dashboard.

*7. One bad endpoint must not delay the others*

- **Due work by endpoint:** The dispatcher first picks due endpoints and then takes a few rows for each. A million waiting rows of one endpoint cannot hide the rows of another.
- **Limit:** Each endpoint has at most 25 open calls by default. One dispatcher owns the shard, so it counts them in memory.
- **Breaker:** After 10 failures in a row, the endpoint is marked as down. We then send one waiting delivery as a probe, first after 30 seconds and later every 5 minutes. The other rows wait and use up no attempts, but their 72 hours still run.
- **Slow pool:** Slow endpoints share at most 30% of the slots of a shard.
- **Recovery:** After a good probe, the limit rises from 1 to 25 in steps. New events go first, and old ones always keep a tenth of the slots.
- **Long failure:** We email the merchant after 1 hour and after 24 hours. We disable the endpoint after 72 hours of steady failure. Events are still stored, so the merchant can replay the period.

A dispatcher holds a lease on its shard. When it dies, a new one takes over and reads the rows. If both run for a moment, the row lease stops most double sends, and any copy that remains is allowed by the contract.

*8. Security of outgoing calls*

A merchant chooses the URL, so it could point at our own network. This attack is called server-side request forgery. The egress proxy resolves the name, blocks private and metadata addresses, and connects to the exact address that it checked. It repeats this on every new connection. The proxy also has no route to internal services. A registration challenge proves that the merchant controls the address.

*9. Card data and payload versions*

- The payload never holds a full card number or security code. It may hold the brand and the last four digits. This keeps card numbers out of our stores, logs and merchants' logs, and it limits the scope of the PCI card security rules.
- An endpoint is fixed to one API version. We store one internal snapshot, and a pure function turns it into the body for that version. Every retry gives the same body.
- Adding a field is a safe change. Removing or renaming a field needs a new version.

**Trade-offs:**

| Decision | Chosen | Alternative | When the alternative wins |
|---|---|---|---|
| Capture | Outbox in the payment transaction | Publish to the log directly | Direct publishing is simpler for events that may be lost, such as page views. |
| Waiting work | Delivery table in a sharded database | Log plus a separate backlog store | The log form is better near 1 billion events per day, where a row for each pending delivery costs too much. |
| Delivery row | Written before the first attempt | Written with the result | The late row saves writes, but the status is less exact and a missing delivery is harder to find. |
| Order | Version number, no strict order | One open delivery for each payment | Strict order suits a merchant that cannot compare versions. One failure then blocks that payment. |
| Payload | Full snapshot | Event ID only | The small form is safer for private data, but each event then needs a read from our API. |
| Shard key | Merchant | Event ID | Event ID spreads load evenly, but fan-out and merchant lists then need many shards. |

One very large merchant can overload its shard. I would give it several buckets, chosen by a hash of the event ID, and copy its endpoint settings to each bucket. Each bucket then gets a share of the endpoint limit, and its lists must merge the buckets.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The webhook system is down | Notices are late, and payments continue | Events wait in the outbox and the log. |
| The relay stops | No new events leave the payment database | Page on the age of the oldest unpublished row. A long stop also makes the database keep its change files, so watch the disk. |
| A sender dies | Its open calls have no result | The leases end after 30 seconds, and the rows are claimed again. |
| A shard loses its primary | That shard pauses | A synchronous replica takes over. The log holds new events. |
| Our outgoing network fails | Every endpoint looks broken | A global check sees failures across unrelated hosts. It stops automatic disabling and pages us. |
| A bad release breaks signatures | Merchants reject valid events | Release to a few buckets first, and roll back when 4xx responses rise. |

*Recovery of the whole system:* If delivery stops for 10 minutes at peak, 18,000 x 600 = 10.8 million deliveries wait. They need about 13 million attempts. If traffic then returns to its average, the spare rate is 21,600 - 2,083 = 19,517 attempts per second. The backlog clears in about 11 minutes.

*Metrics to watch*

- **Freshness:** Watch the time from payment commit to first attempt for healthy endpoints, split by event type.
- **Lag:** Watch the oldest outbox row, the log lag and the oldest due delivery on each shard.
- **Outcome:** Watch the first-attempt success rate, attempts per delivery and expired count, with disputes shown separately.
- **Isolation:** Watch open breakers, used slots and the largest backlogs.

*Alerts:* Page our team when freshness passes 5 seconds for 5 minutes, when the lag grows or when the loss check fails. Tell only the merchant when only its endpoint fails.

*Loss check:* An hourly job compares three counts for a closed time period. It compares the committed payment changes with the events, then the events with their expected deliveries, and then looks for any row that is past due and not claimed. It creates a missing row again under the same unique key, so the repair is safe to repeat.

**Follow-ups:**

1. **Crash after the 200:** The row stays in SENDING until its lease ends. We send the event again with the same ID, and the merchant skips it.
2. **Webhook system down:** The payment still commits with its outbox row. No payment request waits for a webhook. The outbox keeps the events, and the merchant can read the payment through the API meanwhile.
3. **Audit:** Events never change, and each attempt is a new record with its time, status and body hash. Daily files go to write-once storage. A correction is a new event, as in a ledger where a mistake is fixed by a new entry.
4. **Public API and versions:** Errors have stable codes, and lists use cursors. Each endpoint keeps its version until the merchant changes it. A merchant can add a second endpoint on the new version, compare both and then remove the old one.
5. **Migration without downtime:** I move one bucket at a time. I copy its rows and follow the change feed until the copy is current. I compare counts and checksums. I then pause fan-out and dispatch for that bucket for a few seconds, let the last changes arrive and switch the shard map. Senders with an old map are refused by a map version number. New events wait in the log during the pause, so payments do not notice. A change feed in the opposite direction keeps the old copy current, so I can switch back.
6. **Refund before payment:** The merchant compares object versions. It applies the refund, and it ignores the older payment state when that arrives.
7. **Two hours of downtime:** Only that merchant notices. At 20 events per second, 144,000 deliveries wait. A limit of 25 calls at 300 ms gives 83 per second. New events use 20 of these, so 63 remain, and the backlog clears in about 38 minutes after the limit is fully raised.
8. **Leaked secret:** The merchant rotates with an overlap of zero hours, because the attacker also holds the old secret. Deliveries fail until the merchant installs the new secret, and the retries then succeed. We also show the merchant the recent attempts, so it can find requests that we never sent.
9. **Internal address:** The proxy checks the resolved address on each new connection. It also has no route to internal services, so a missed check still fails.
10. **Silent loss:** The hourly loss check finds a gap between payment changes, events and deliveries. A test merchant in each shard also gets a known event every minute.
11. **Ten times the volume, or two regions:** At ten times, I would add shards and group them into cells, so that one failure affects one cell. I would then test whether to write only failed deliveries as rows. For two regions, each merchant has a home region with a copy in the other. A failover can repeat deliveries. Events stay safe only if the payment database itself loses nothing in the failover, because the outbox lives there.
12. **Card data and currencies:** The payload leaves out card numbers and security codes. An amount is an integer with its currency code, because some currencies have no minor unit. If settlement uses another currency, the event carries both amounts and the exchange rate used.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are our own guide.

| Level | What the interviewer should see |
|---|---|
| Mid-level | The candidate puts a durable queue between the payment and the call. Retries use backoff with random changes, events carry an ID and the body is signed. |
| Senior | The candidate uses an outbox, explains each crash point and shows idempotency on both sides. The answer handles order by version, checks the raw body, limits each endpoint and does the arithmetic. |
| Staff | The candidate also designs the merchant contract: versions, replay, the events list and early dispute warnings. The answer covers a loss check, a safe shard move, recovery load and the point where the design must change. |

**Common mistakes:** Some candidates call the merchant inside the payment request. Others promise exactly-once delivery, or publish the event after the commit with no outbox. Many check the signature on parsed JSON, or return 200 before the merchant has saved the event.
