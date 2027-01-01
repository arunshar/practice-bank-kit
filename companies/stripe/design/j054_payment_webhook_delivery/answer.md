# j054 answer: Design a payment webhook system

**The idea in five sentences:** An endpoint receives payment data only after its owner proves control of the URL. The payment change and its event commit together in one database transaction, so the two cannot disagree. A fan-out step then creates one stored delivery row for each matching endpoint. A dispatcher keeps trying each row until the merchant answers 2xx or 72 hours pass. The merchant checks the signature, records the event ID and skips copies.

**Plan for the round:** Spend 5 minutes on scope and 5 on arithmetic. Draw the whole life of a webhook in the next 10 minutes, from registration to delivery, and mark the place where each failure is retried. Use 8 minutes for the API and the tables, 27 for deep dives and 5 for questions. The design is often written in a shared document, so practice with short headings and a text diagram.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Do we own the payment itself? | No. We start at a committed payment change. |
| How many events are there? | The statement says millions per day. We size for 10 million per day, with a peak of 1,200 per second. |
| Can a merchant see a duplicate? | Yes. Each copy has the same event ID. |
| Do we promise order? | No. Each event carries an object version. |
| How fast is "immediately"? | The p99 from commit to first attempt is under 5 seconds for a healthy endpoint. |
| Does only 200 count as success? | We document 200 and accept every 2xx code. |
| How slow may a merchant be? | One attempt may take 20 seconds, because the statement names replies of 10 to 15 seconds. |
| How long do we try? | We try for 72 hours, and the merchant can replay for 30 days. |

I would state one rule early. The webhook is a notice, and the payment service and ledger hold the truth. A failed webhook never blocks or reverses a payment.

**Scale:**

The report says only "millions of events per day". Every exact input below is an assumption from `question.md`.

| Quantity | Per day | Average per second | Peak per second |
|---|---|---|---|
| Events | 10 million | 10 million / 86,400 = 116 | about 1,200 |
| Deliveries (x 1.5) | 15 million | 174 | 1,800 |
| HTTP attempts (x 1.2) | 18 million | 208 | 2,160 |

*Storage*

- Events take 10 million x 3 KB = 30 GB per day, or 900 GB for 30 days.
- Delivery rows take 15 million x 300 bytes = 4.5 GB per day, or 135 GB for 30 days.
- Attempt records take 18 million x 300 bytes = 5.4 GB per day, or 162 GB for 30 days.
- Outgoing traffic at peak is 2,160 x 3.5 KB = about 7.6 MB per second.

*Database writes at peak*

- We write 1,200 event rows and 1,800 delivery rows per second.
- Each attempt updates its row twice, once to claim it and once to save the result. That adds 4,320 writes.
- The total is 7,320 row writes per second. One large database could probably carry this load.
- We start with 4 shards, so one failure touches a quarter of the merchants and there is room to grow. Each shard takes about 1,830 row writes per second and holds (900 + 135) / 4 = about 259 GB before replicas and indexes.

*Open calls (calls in flight = rate x time per call)*

We assume that 97% of attempts take 300 ms, 2% go to slow merchants that need 12.5 seconds on average, and 1% reach the 20-second limit.

| Kind of call | Rate at peak | Time | Open calls |
|---|---|---|---|
| Normal | 2,095 per second | 0.3 s | 629 |
| Slow merchant | 43.2 per second | 12.5 s | 540 |
| Timeout | 21.6 per second | 20 s | 432 |
| Total | 2,160 per second | | about 1,600 |

Only 3% of the calls use about 61% of the slots. At 500 open calls per sender, we need 4 senders. We run 6, so the loss of one of three zones leaves 4.

At this size, a sharded relational database can hold the delivery state. It gives transactions and exact status, and we need no separate store for retries.

**API:**

The reported call `registerWebhook(merchantId, callbackUrl, eventTypes)` becomes `POST /v1/webhook_endpoints`. The merchant ID comes from the API key of the caller. If the body could name any merchant, one merchant could subscribe to the events of another.

```text
Merchant API
POST   /v1/webhook_endpoints        {url, event_types[], api_version}
                                    -> 201 {id, secret, status: PENDING_VERIFICATION}
POST   /v1/webhook_endpoints/{id}/verify          send a new ownership challenge
PATCH  /v1/webhook_endpoints/{id}   {url?, event_types?, enabled?}
DELETE /v1/webhook_endpoints/{id}
POST   /v1/webhook_endpoints/{id}/rotate_secret   {overlap_hours}
POST   /v1/webhook_endpoints/{id}/test
GET    /v1/webhook_endpoints/{id}/deliveries?status=EXPIRED&after=<cursor>&limit=100
GET    /v1/webhook_deliveries/{id}/attempts
POST   /v1/webhook_endpoints/{id}/replays         {event_ids[]} or {from, to, status}
GET    /v1/events?type=refund.created&after=<cursor>&limit=100
GET    /v1/events/{id}

Request that the merchant receives (HTTPS only)
POST shop.example/hook
Webhook-Signature: t=1790000000,v1=<hex HMAC-SHA256>
Webhook-Delivery-Id: dlv_77
{
  "id": "evt_1234567890",
  "type": "refund.created",
  "created_at": "2024-12-15T10:30:00Z",
  "api_version": "2026-08-01",
  "livemode": true,
  "data": {
    "payment_id": "pay_abc123",
    "version": 7,
    "status": "refunded",
    "amount": 5000,
    "currency": "usd",
    "customer_id": "cus_xyz789"
  }
}
```

The reported body has `id`, `type`, `created_at` and `data` with the payment ID, amount, currency and customer ID. We add four fields: `api_version`, `livemode`, `data.version` and `data.status`. The deep dives on order and versions use them.

- **Request idempotency:** Every POST accepts an `Idempotency-Key` header. A repeated request returns the saved first result. The same key with a different body returns an error.
- **Errors:** An error has a stable code, a readable message and the name of the bad field.
- **Pagination:** Lists use a cursor. Page numbers would skip or repeat rows while new events arrive.
- **Events list:** A merchant can read `/v1/events` to catch up after a long outage. It also works as a nightly check.
- **Money:** Amounts are integers in the minor unit of the currency, and the currency code is always present.

**Data model:**

The payment database gets one new table. The webhook database is separate, and it is sharded by merchant.

| Table | Key | Main fields | Notes |
|---|---|---|---|
| `outbox` (payment database) | `event_id` | merchant, type, payment ID, object version, snapshot | It is written in the payment transaction. |
| `endpoint` | `endpoint_id`, index on merchant | URL, event types, API version, encrypted secrets, status, last verified time | It lives on the merchant's shard. Only an ACTIVE endpoint gets deliveries. |
| `event` | `event_id` | type, payment ID, object version, snapshot, created time | It never changes after the insert. |
| `delivery` | `delivery_id`, unique on (event, endpoint, replay number) | status, attempt count, next attempt time, lease token, lease end, expiry | The unique rule stops double fan-out. |
| `endpoint_schedule` | `endpoint_id`, index on next due time | breaker state, next due time, recent reply times | It is one timer for each endpoint. |
| `attempt` (append-only store) | delivery, attempt number, token | time, status code, latency, body hash, error class, start of the reply | It serves the dashboard and the audit. |

```text
PENDING --claim--> SENDING --2xx--> DELIVERED
   ^                  |
   |                  +--failure, or the lease ends--> PENDING with a later due time
   |                                                       |
   +-------------------------------------------------------+
                                                           +--72 hours--> EXPIRED
A replay creates a new delivery row with the next replay number.
```

A claim stores a new lease token and a lease end 30 seconds later. The 20-second call limit leaves 10 seconds to save the result. A failure result must carry the current token, or it is ignored. A 2xx result is accepted even when its token is old, because the merchant did receive the event. DELIVERED never changes back. EXPIRED rows do the job of a dead-letter queue: they stay visible, and the merchant can replay them.

The `event` and `delivery` tables are partitioned by the day on which the event was created, so old data is removed by dropping a partition. A unique key on a partitioned table must include the partition column. The event's creation day never changes, so a repeated fan-out reaches the same partition and still meets the unique key. The shard map uses 4,096 small buckets on 4 machines, or 1,024 each. A move then affects one bucket at a time.

**Architecture:**

```text
[Payment service]                                    merchants
   | one transaction:                                    |
   | payment + ledger + outbox                           v
   v                                               [Endpoint API] --challenge--+
[Payment DB] --change feed--> [Relay]                    |                     |
                                 |                       v                     |
                                 v              +------------------+           |
                   [Event log, by bucket] ----> | Webhook DB       |           |
                                 |  fan-out     | 4 shards, by     |           |
                                 +------------> | merchant         |           |
                                                +------------------+           |
                                                   ^           |               |
                                     result        |           | due rows      |
                                                   |           v               |
[Attempt store] <------------------------- [Dispatcher, one per shard]         |
       |                                           ^           |               |
       v                                           |           v               |
[Merchant logs, audit files]                    [Senders: render, sign]        |
                                                               |               |
                                                               v               |
                                                      [Egress proxies] <-------+
                                                               |
                                                               v
                                                        merchant URLs
```

Here is the life of one endpoint and one refund:

1. The merchant registers its URL. The endpoint starts as PENDING_VERIFICATION, and it gets a signed challenge with no payment data. A correct answer makes it ACTIVE.
2. The payment service commits the refund, the ledger entries and the outbox row in one transaction. The event ID is created there.
3. The relay reads the database change feed and publishes the event to a replicated log. The log is partitioned by bucket.
4. A fan-out worker opens one transaction on the merchant's shard. It inserts the event, reads the matching ACTIVE endpoints and inserts one delivery for each. It commits its log position after the transaction.
5. The dispatcher of that shard claims due rows. It gives them to senders within the limit of each endpoint.
6. A sender builds the body, signs it and posts it through an egress proxy.
7. The dispatcher saves DELIVERED, or it saves the next attempt time.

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

The merchant must use the event ID. The payment ID is wrong, because one payment creates several events. The delivery ID is also wrong, because a replay has a new one. The merchant must save the event ID and make its change in the same transaction:

```sql
BEGIN;
INSERT INTO processed_event (event_id) VALUES ('evt_1234567890')
  ON CONFLICT DO NOTHING;          -- no row inserted means a copy: skip the change
UPDATE orders
   SET status = 'refunded', payment_version = 7
 WHERE payment_id = 'pay_abc123' AND payment_version < 7;
COMMIT;                            -- return 200 only after this
```

A check followed by a separate insert is not safe, because two copies can arrive together. A call to another system, such as an email or shipping API, cannot join this transaction. The merchant should queue that work in the same transaction and pass the event ID as the key of the outside call.

The merchant should keep each event ID for longer than 30 days, because a replay can bring an old event back at any time in that period.

*4. Order*

A failed payment event can arrive after its refund event. Strict order would let one bad event block every later event of that payment, so we do not promise it.

- Each event carries the payment state and its version number. The payment service raises the version in the payment transaction.
- The merchant applies an event only when its version is higher than the stored one. In case 5, version 7 (refunded) arrives first, and version 6 (paid) is then ignored.
- If the order row does not exist yet, the merchant creates it from the event or reads the current payment through the API.
- A merchant that must run a step for every event type should not drop old versions. It records each event and orders them by version.
- `created_at` is a poor sort key, because two events can share one second and server clocks can disagree.

*5. Does the merchant own the URL?*

A wrong URL sends real payment data to a stranger. It can be a typing mistake, or an attacker with a stolen API key. So a new endpoint gets no payment data until it passes a check.

1. Registration returns a new random secret, and the endpoint is PENDING_VERIFICATION.
2. We post a challenge of type `endpoint.verification` with 32 random bytes. It goes through the egress proxy and holds no payment data.
3. The merchant's server checks our signature. It then returns `HMAC-SHA256(secret, "verify." + challenge)` in its reply.
4. We compare the value in constant time. A match sets the endpoint to ACTIVE. The challenge expires after 24 hours.

| Method | What it proves | Weak point |
|---|---|---|
| Echo the challenge | The URL answers our format | A public service that repeats its input would pass. |
| Return an HMAC of the challenge (chosen) | The server holds the secret that only this merchant received | The merchant must deploy a few lines of code first. |
| Paste a code from the server log into the dashboard | A person can read what arrives at the URL | It needs a manual step. |
| DNS record or a file on the site | Control of the domain | It says nothing about the exact path, and a shop on a shared host cannot edit DNS. |

- **Changed URL:** A new URL needs a new check. The old URL stays active until the new one passes.
- **Later loss of the domain:** We repeat the challenge every 30 days. A failed check warns the merchant, and after 7 days we pause the endpoint.
- **Abuse of the check:** An attacker could register a victim's address to flood it. We send at most 5 challenges per endpoint per day, and we limit registrations per merchant.
- **Events before the check:** The events are stored, so the merchant can replay them after activation.
- **Every call:** The sender still checks the TLS certificate and the host name.

*6. Signature verification*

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
- **Safe comparison:** `compare_digest` is built so that its running time does not show where two values of equal length differ.
- **Version label:** The `v1` label lets us add a new method later. A merchant must ignore labels that it does not know.
- **Rotation:** For 24 hours, the header carries two `v1` values, one for each secret. The merchant changes its secret at any time in that period.
- **Storage:** We need the real secret to sign, so we encrypt it with a managed key. A one-way hash would not work here. Each endpoint has its own secret, and test mode never shares one with live mode.

The report asks for a choice between a shared key and a key pair:

| Question | HMAC (shared key) | RSA (key pair) |
|---|---|---|
| Who can create a valid signature? | We can, and so can the merchant. | Only we can. |
| What must the merchant protect? | One secret per endpoint | Nothing, because the public key is not secret |
| What does one leak affect? | One endpoint | Every merchant, when all of them trust one public key of ours |
| What does the merchant need? | A few lines with a standard library | A cryptography library, and a way to fetch and replace our public key |
| What does signing cost us? | Microseconds | Roughly 1 ms of CPU or less per signature, which is our estimate. At 2,160 per second, that is up to about 2 cores. |

I choose HMAC as the default. It is simple for the merchant, and a leak stays small. I would offer the key pair to a merchant that must prove to a third party that the message came from us. With one key pair for all merchants, the signed body must also name the endpoint. Without that, one merchant could forward its own valid event to another merchant.

*7. Retries*

```text
5 s, 30 s, 2 min, 10 min, 30 min, 1 h, 2 h, 4 h, 8 h, then 12 h four times
```

These 13 waits allow 14 attempts over about 63.7 hours. Each wait changes by a random amount of up to 20%, so failed calls do not return together. The delivery expires at 72 hours in every case, and this can cut the last attempt when the random changes are large.

| Response | Action |
|---|---|
| 2xx | Save DELIVERED. |
| 429 or 503 with Retry-After | Wait for the stated time, up to 1 hour. |
| 410 | Disable the endpoint and tell the merchant. |
| 3xx | Count it as a failure. We do not follow redirects, because the new address has not passed the ownership check. |
| Other 4xx | Retry, because a 401 or 404 is often a short deployment mistake. |
| 5xx, timeout, DNS or TLS error | Retry. |

A dispute has a deadline for the merchant's answer. An expired dispute event can therefore cost the merchant money. If a dispute delivery fails for 1 hour, we also send an email and show it in the dashboard.

*8. Merchants that need 10 to 15 seconds*

The timeout decides what a slow reply means. Suppose that the limit is 10 seconds and the server needs 12. The merchant does the work, but we record a failure and send the event again. The merchant can repeat the work up to 14 times, and the breaker may stop an endpoint that works. So the limit must be above 15 seconds, and we use 20.

The longer limit costs open calls. Calls that never answer hold 21.6 x 20 = 432 slots at peak, and a 10-second limit would need 216. These rules keep that cost away from other merchants:

- **Cheap waiting:** Senders use asynchronous I/O, so a waiting call holds a socket and a small buffer. It does not hold a thread or a database transaction.
- **Endpoint limit:** An endpoint has at most 25 open calls. At 12.5 seconds per reply, that is 2 deliveries per second. A slow merchant above that rate falls behind, and only its own queue grows.
- **Slow pool:** An endpoint moves to the slow pool when its median reply time over the last 100 calls passes 5 seconds. The pool may use at most 40% of all slots, or 1,200 of 3,000. Slow calls and timeouts need 540 + 432 = 972 at peak, so they fit.
- **Loss of a zone:** The pool then has 800 of 2,000 slots, and slow deliveries wait longer. Normal calls need 629 of the other 1,200, so they stay on time.
- **Contract:** We ask merchants to save the event, answer 200 at once and do the work later. The dashboard shows the reply time and warns above 5 seconds.

*9. One bad endpoint must not delay the others*

- **Due work by endpoint:** The dispatcher first picks due endpoints and then takes a few rows for each. A million waiting rows of one endpoint cannot hide the rows of another.
- **Limit:** One dispatcher owns the shard, so it counts the open calls of each endpoint in memory. Support can raise the limit of 25 to 100 for a merchant that asks.
- **Breaker:** After 10 failures in a row, the endpoint is marked as down. We then send one waiting delivery as a probe, first after 30 seconds and later every 5 minutes. The other rows wait and use up no attempts, but their 72 hours still run.
- **Recovery:** After a good probe, the limit rises from 1 to 25 in steps. New events go first, and old ones always keep a tenth of the slots.
- **Warnings:** We email the merchant after 1 hour and after 24 hours, and the dashboard shows the state. We also send an `endpoint.failing` event to the merchant's other healthy endpoints. The broken endpoint cannot carry its own warning.
- **Long failure:** We disable the endpoint after 72 hours of steady failure. Events are still stored, so the merchant can replay the period.

*Millions of stuck events:* A merchant with 20 events per second collects 3 million rows in about 42 hours of downtime. They take 3 million x 300 bytes = 900 MB on one shard. At 300 ms per call, 25 open calls finish 83 deliveries per second. New events use 20 of these, so 63 remain, and the backlog clears in about 13 hours. No row is then older than about 55 hours when it finishes, which is inside the 72-hour window. At a raised limit of 100 calls, the same backlog clears in about 2.7 hours. Other merchants should not notice, because the limit caps this endpoint at 25 of 3,000 slots.

A dispatcher holds a lease on its shard. When it dies, a new one takes over and reads the rows. If both run for a moment, the row lease stops most double sends, and any copy that remains is allowed by the contract.

*10. Security of outgoing calls*

A merchant chooses the URL, so it could point at our own network. This attack is called server-side request forgery. The egress proxy resolves the name, blocks private, loopback and metadata addresses, and connects to the exact address that it checked. It repeats this on every new connection, because a name can change its address after registration. The proxy also has no route to internal services. Redirects are not followed, so a public address cannot send us to a private one. The ownership challenge takes the same path, because it is the first call to an unknown URL.

*11. What the merchant can see*

- **Delivery list:** The dashboard and the API list deliveries by status, event type and time.
- **Attempt detail:** Each attempt shows its time, reply time, status code, the exact body that we sent and the first 1 KB of the reply.
- **Error class:** We turn a raw error into a clear label, such as "name not found", "certificate expired", "no reply after 20 seconds" or "server error 500".
- **Actions:** The merchant can send a test event, resend one event or replay a period.
- **Health:** Each endpoint shows its success rate, its median reply time, its oldest waiting event and the state of its breaker.
- **Privacy:** Logs belong to one merchant and need its login. They never show the signing secret.

*12. Card data and payload versions*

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
| Payload | Payment state in the body | Event ID only | The small form is safer for private data, but each event then needs a read from our API. |
| Timeout | 20 seconds with a slow pool | 5 seconds with a strict contract | The short limit needs fewer slots when every merchant answers first and works later. |
| Signature | HMAC with one secret per endpoint | RSA key pair | The key pair wins when a third party must check the sender. |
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

*Recovery of the whole system:* If delivery stops for 10 minutes at peak, 1,800 x 600 = 1.08 million deliveries wait. They need about 1.3 million attempts. If traffic then returns to its average, the spare rate is 2,160 - 208 = 1,952 attempts per second. The backlog clears in about 11 minutes.

*Metrics to watch*

- **Freshness:** Watch the time from payment commit to first attempt for healthy endpoints, split by event type.
- **Lag:** Watch the oldest outbox row, the log lag and the oldest due delivery on each shard.
- **Outcome:** Watch the first-attempt success rate, attempts per delivery and expired count, with disputes shown separately.
- **Isolation:** Watch open breakers, used slots, the share of the slow pool and the largest backlogs.

*Alerts:* Page our team when freshness passes 5 seconds for 5 minutes, when the lag grows or when the loss check fails. Tell only the merchant when only its endpoint fails.

*Loss check:* An hourly job compares three counts for a closed time period. It compares the committed payment changes with the events, then the events with their expected deliveries, and then looks for any row that is past due and not claimed. It creates a missing row again under the same unique key, so the repair is safe to repeat.

**Follow-ups:**

1. **At least once:** The outbox ties the event to the payment change, and each later step saves its output before it marks its input as done. The merchant records the event ID in the same transaction as its change and skips a known ID.
2. **Retries:** We make up to 14 attempts inside 72 hours, and the waits grow from 5 seconds to 12 hours. After that the delivery is EXPIRED, and the merchant can replay it for 30 days.
3. **Slow merchants:** The limit of 20 seconds lets a 15-second reply succeed. Each endpoint has at most 25 open calls, and slow endpoints share a pool of 40% of the slots. Waiting calls hold no thread.
4. **Signatures:** We sign the timestamp and the raw body with HMAC-SHA256 and one secret per endpoint. RSA is the better choice when a third party must check the sender.
5. **Volume:** Ten million events per day are 116 per second on average and 1,200 at peak. Four shards, one dispatcher per shard and six senders carry that load. The log absorbs short peaks.
6. **Circuit breaking:** Ten failures in a row open the breaker, and one probe every 5 minutes tests the endpoint. The merchant gets an email after 1 hour and after 24 hours. We disable the endpoint after 72 hours. Two hours of downtime at 20 events per second leave 144,000 rows, and they clear in about 38 minutes after the limit is fully raised.
7. **Event order:** Events can arrive in the wrong order, because a retry is later than a fresh event. The merchant compares object versions. It applies the refund, and it ignores the older payment state when that arrives.
8. **Endpoint ownership:** A new endpoint must return an HMAC of our random challenge, made with the secret that only the merchant received. It gets no payment data before that. We repeat the check when the URL changes and every 30 days.
9. **Internal addresses:** The proxy checks the resolved address on each new connection. It also has no route to internal services, so a missed check still fails.
10. **Merchant logs:** The merchant sees each attempt with its status code, reply time, error class, body and the start of the reply. It can send a test event or replay a period.
11. **Backpressure:** The dispatcher picks endpoints first and rows second, and the limit caps each endpoint. Three million stuck rows clear in about 13 hours at the normal limit, and other merchants stay on time.
12. **Crash after the 200:** The row stays in SENDING until its lease ends. We send the event again with the same ID, and the merchant skips it.
13. **Webhook system down:** The payment still commits with its outbox row. No payment request waits for a webhook. The outbox keeps the events, and the merchant can read the payment through the API meanwhile.
14. **Audit:** Events never change, and each attempt is a new record with its time, status and body hash. Daily files go to write-once storage. A correction is a new event, as in a ledger where a mistake is fixed by a new entry.
15. **Public API and versions:** Errors have stable codes, and lists use cursors. Each endpoint keeps its version until the merchant changes it. A merchant can add a second endpoint on the new version, compare both and then remove the old one.
16. **Migration without downtime:** I move one bucket at a time. I copy its rows and follow the change feed until the copy is current. I compare counts and checksums. I then pause fan-out and dispatch for that bucket for a few seconds, let the last changes arrive and switch the shard map. Senders with an old map are refused by a map version number. New events wait in the log during the pause, so payments do not notice. A change feed in the opposite direction keeps the old copy current, so I can switch back.
17. **Leaked secret:** The merchant rotates with an overlap of zero hours, because the attacker also holds the old secret. Deliveries fail until the merchant installs the new secret, and the retries then succeed. We also show the merchant the recent attempts, so it can find requests that we never sent.
18. **Silent loss:** The hourly loss check finds a gap between payment changes, events and deliveries. A test merchant in each shard also gets a known event every minute.
19. **Ten times the volume, or two regions:** At 100 million events per day, the peak is 12,000 events and 21,600 attempts per second. That is 73,200 row writes per second, so 32 shards take about 2,300 each. Open calls grow to about 16,000. I would run 51 senders, and the 34 that remain after the loss of a zone can hold 17,000 calls. I would group the shards into cells, so that one failure affects one cell. For two regions, each merchant has a home region with a copy in the other. A failover can repeat deliveries. Events stay safe only if the payment database itself loses nothing in the failover, because the outbox lives there.
20. **Card data and currencies:** The payload leaves out card numbers and security codes. An amount is an integer with its currency code, because some currencies have no minor unit. If settlement uses another currency, the event carries both amounts and the exchange rate used.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are our own guide.

| Level | What the interviewer should see |
|---|---|
| Mid-level | The candidate puts a durable queue between the payment and the call. Retries use backoff with random changes, events carry an ID and the body is signed. |
| Senior | The candidate uses an outbox, explains each crash point and shows idempotency on both sides. The answer verifies the URL before it sends data, handles order by version, sets a timeout that fits slow merchants, limits each endpoint and does the arithmetic. |
| Staff | The candidate also designs the merchant contract: versions, replay, the events list and early dispute warnings. The answer covers a loss check, a safe shard move, recovery load and the point where the design must change. |

**Common mistakes:** Some candidates call the merchant inside the payment request. Others promise exactly-once delivery, or publish the event after the commit with no outbox. Some skip registration and send payment data to any URL that a merchant types. Others pick a 5 or 10 second timeout after the interviewer has said that replies take 15. Many check the signature on parsed JSON, or return 200 before the merchant has saved the event.
