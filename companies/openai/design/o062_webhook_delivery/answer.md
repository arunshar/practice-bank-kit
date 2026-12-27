# o062 answer: Webhook delivery system

**The idea in four sentences:** The intake API writes each event to a durable log and returns. A fan-out step finds the matching endpoints in a cache and creates one task for each endpoint. Workers send the tasks, and any task that cannot finish now moves to a stored backlog that belongs to its endpoint. A broken endpoint therefore fills only its own backlog, while the shared path keeps moving.

**Plan for the round:** Spend 5 minutes on scope, 5 on arithmetic, 7 on the API and data, 13 on one complete flow and 25 on deep dives. Keep 5 minutes for questions. Go deepest on failure isolation, because it is the hardest part of this problem.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Does 1 billion count events or deliveries? | It counts events. The average fan-out is 2, so there are 2 billion deliveries. |
| Can a receiver see a duplicate? | Yes. Every attempt carries the same event ID, so the receiver can skip copies. |
| How long do we keep trying? | We try for 72 hours. After that, the customer sees EXPIRED and can replay. |
| Do we promise order? | No. Order would let one failed event block every later one. |
| How fast is the first attempt? | The p99 is under 5 seconds for a healthy endpoint. |
| Who submits events? | Internal services do. Customers only manage endpoints. |

Email, push and SMS are out of scope. So is running customer code inside our platform.

**Scale:**

Only the 1 billion comes from the prompt. The other inputs are assumptions from `question.md`.

*Rates*

| Quantity | Per day | Average per second | Peak per second |
|---|---|---|---|
| Events | 1 billion | 1 billion / 86,400 = 11,574 | about 60,000 |
| Deliveries (x 2) | 2 billion | 23,148 | 120,000 |
| HTTP attempts (x 1.2) | 2.4 billion | 27,778 | 144,000 |

*Data*

- Intake at peak is 60,000 x 2 KB = 120 MB per second.
- Payload storage is 1 billion x 2 KB = 2 TB per day. Seven days take 14 TB before replication.
- Delivery rows take 2 billion x 300 bytes = 600 GB per day, or 18 TB for 30 days.
- Attempt records take 2.4 billion x 200 bytes = 480 GB per day, or 14.4 TB for 30 days before compression.
- Outgoing traffic at peak is 144,000 x 2.5 KB = 360 MB per second, or about 2.9 Gbit per second.

*Open calls, using Little's law (calls in flight = rate x time per call)*

- Assume that 98% of attempts take 300 ms and 2% hit the 10-second timeout.
- Normal calls need 141,120 x 0.3 = 42,336 slots.
- Timeouts need 2,880 x 10 = 28,800 slots.
- The total is about 71,000 slots. Only 2% of the calls use about 40% of the slots, so slow endpoints set the size of the fleet.
- An asynchronous worker can hold 2,000 calls, and I plan for 1,000. That gives 72 workers. Surviving the loss of one of three zones needs 72 x 1.5 = 108.

*Recovery of the whole fleet*

If delivery stops for 10 minutes at peak, 120,000 x 600 = 72 million tasks wait in the log. They take 72 million x 2.5 KB = 180 GB. If traffic then returns to its average, the spare capacity is about 144,000 - 28,000 = 116,000 attempts per second. The backlog needs 86.4 million attempts and clears in about 12 minutes.

Bandwidth is small here. The limits are open connections, database writes and slow receivers.

**API:**

```text
Customer API
POST   /v1/webhook_endpoints        {url, event_types[]}  -> 201 {id, signing_secret}
PATCH  /v1/webhook_endpoints/{id}   {url?, event_types?, enabled?}
DELETE /v1/webhook_endpoints/{id}
POST   /v1/webhook_endpoints/{id}/rotate_secret
POST   /v1/webhook_endpoints/{id}/test
GET    /v1/webhook_endpoints/{id}/deliveries?status=EXPIRED&after=...
POST   /v1/webhook_endpoints/{id}/replay   {event_ids[]} or {from, to, status}

Internal API
POST   /internal/events   {event_id, tenant_id, type, created_at, data} -> 202

Request that the customer receives
POST a.example/hook   (HTTPS only)
Webhook-Id: evt_123                 the same on every attempt
Webhook-Timestamp: 1790000000       the time of this attempt
Webhook-Signature: v1=<HMAC-SHA256 of id.timestamp.body>
```

- **Promise of 202:** The event is stored in more than one zone. The promise does not say that a receiver has the event.
- **Producer retry:** The producer creates `event_id` and uses the same value when it retries. It also needs its own outbox, because an event that never reaches us cannot be saved by us.
- **Secret:** The customer sees the signing secret once, when it is created.
- **Receiver advice:** The docs tell customers to check the signature, store the event, return 200 quickly and do the slow work later.

**Data model:**

| Store | Key | Main fields | Reason |
|---|---|---|---|
| `endpoint` (PostgreSQL) | `endpoint_id`, with an index on `tenant_id` | URL, event types, status, encrypted secrets, limits, version | There are only 2 million rows, and changes need transactions. |
| Event log (Kafka) | random partition | full event, kept for 3 days | It is the durable intake record. |
| `event` (wide-column store) | `event_id` | payload, type, tenant, deleted after 7 days | Retries and replays read the payload by key. |
| Task log (Kafka) | hash of `endpoint_id` | delivery ID, event ID, payload if it is small | One worker sees all fresh tasks for an endpoint. |
| `delivery` (wide-column store) | `delivery_id` = hash(event ID, endpoint ID, replay number) | status, attempt count, last result | A stable key makes repeated work safe. The replay number is 0 until a customer asks for a replay, so a replay is not skipped as a copy. |
| `backlog` (wide-column store) | endpoint and sub-shard, sorted by due time | delivery ID, event ID, attempt count, expiry | It holds waiting work, kept apart for each endpoint. |
| `endpoint_due` (wide-column store) | worker partition, sorted by next due time | endpoint ID, breaker state | It has one timer for each endpoint that has a backlog. |
| Attempt history (columnar store) | tenant, endpoint, time | status code, latency, short response sample | It serves customer searches and dashboards. |

```text
no row (pending) --2xx--> DELIVERED
       |
       +--failure or limit--> WAITING --2xx--> DELIVERED
                                 |  ^
                                 +--+ failed attempt
                                 |
                                 +--72 hours--> EXPIRED --replay--> new delivery
```

A successful first attempt writes only one `delivery` row. A missing row means that the delivery is pending. The peak is therefore about 144,000 result writes per second, one for each attempt. Creating a row first would add 120,000 more writes per second. The check before each send adds about 144,000 key reads per second. A retry that succeeds also deletes its backlog row, and it does so only after DELIVERED is written.

**Architecture:**

```text
 internal services                              customers
        |                                           |
        v                                           v
  [Intake API] --quota, schema check         [Endpoint API] --> [PostgreSQL]
        |                                                            |
        v  202 after replicated write                                | change feed
  [Event log] ---------> [Fan-out workers] <--local cache <-- [Redis cache]
                            |        |
             payload first  |        | then one task per endpoint
                            v        v
                     [event store]  [Task log, keyed by endpoint]
                            |        |
                            |        v
                            +--> [Delivery workers] --> [Egress proxies] --> customer URLs
                                 | limits, breaker,          no route to internal network
                                 | signature
              +------------------+-------------------+
              v                  v                   v
        [delivery rows]   [backlog + endpoint_due]  [attempt stream]
                                 |                        |
                                 +--> same workers        v
                                      when due      [columnar store] --> dashboard
```

1. The intake API checks the producer and the quota. It writes the event to the log and returns 202 after the replicas confirm.
2. A fan-out worker looks up the endpoints for this customer and event type. It stores the payload, publishes the tasks and then commits its position in the log.
3. A delivery worker checks the endpoint state and the `delivery` row. It signs the body and sends the request through an egress proxy.
4. On success, the worker writes DELIVERED. On failure, it writes a backlog row with the next due time.
5. The worker commits its position in the task log only after one of those two writes succeeds.

**Deep dives:**

*1. At least once, step by step*

Each step finishes its own durable write before it marks its input as done. A crash therefore repeats work and never skips it.

| Crash point | Result |
|---|---|
| Before the event log confirms | The producer gets no 202 and sends again with the same event ID. |
| During fan-out | The event is read again. Task IDs are the same, so the copies are recognized later. |
| After the receiver returns 200 and before the row is written | The task runs again, and the receiver sees a duplicate. |
| After DELIVERED is written and before the commit | The task is read again, and the worker finds the row and skips it. |

The third case cannot be removed. The sender cannot save its record and change the receiver's state in one atomic step. The receiver must use the event ID to skip copies.

Tasks finish out of order inside a partition. The worker commits only up to the oldest unfinished task. Each fresh task ends within about 10 seconds, because it either succeeds or moves to the backlog. The commit position therefore never waits for a long retry.

*2. Failure isolation*

The simple design has one shared queue and lets workers wait on each call. Suppose one busy endpoint gets 1,000 events per second and starts to time out. It then needs 1,000 x 10 = 10,000 open calls, which is the planned load of ten workers. I use five controls:

1. **Short time limits:** Connecting may take 3 seconds, and the whole call may take 10 seconds. The worker reads at most 16 KB of the response.
2. **A limit for each endpoint:** The default is 50 open calls. A task above the limit goes to the backlog at once and does not hold a slot.
3. **A circuit breaker for each endpoint:** The breaker opens after 10 failures in a row, or when more than half of the last 100 calls fail. New tasks then go straight to the backlog with no HTTP call.
4. **A separate slot pool:** Endpoints with high latency or many errors share at most 30% of a worker's slots. A thousand slow endpoints together cannot use up the worker.
5. **Limits for each customer and destination host:** A customer cannot avoid the endpoint limit by registering many URLs. The host limit also protects a third party from being flooded through us. Workers share these counts through Redis, because one customer's endpoints sit on many partitions.

Tasks are keyed by endpoint, so one worker holds the endpoint limit and the breaker in memory. No shared counter is needed for them on each call. A very busy endpoint is the exception. I split it into `k` sub-keys on different partitions, and each part gets `1/k` of the limit. When a partition moves to another worker, the old and new owners may both send for a short time. This can create a duplicate or a brief excess over the limit, and the contract allows both.

*Why the backlog is a table:* Kafka reads a partition in order, so one waiting message would hold back its neighbors. Two million separate topics would also be too many to manage. A table keyed by endpoint gives each endpoint its own queue at a low cost.

*3. Retries*

A failed delivery to a working endpoint waits longer after each attempt:

```text
5 s, 30 s, 2 min, 10 min, 30 min, 1 h, 2 h, 4 h, 8 h, then 12 h four times
```

These 13 waits give 14 attempts, and the last attempt comes about 63.7 hours after the first. Each wait changes by a random amount of up to 20%, so that failed calls do not return together. The delivery expires at 72 hours in every case.

| Response | Action |
|---|---|
| 2xx | Mark as DELIVERED. |
| 429 or 503 with Retry-After | Wait for the stated time, up to 1 hour, and lower the send rate. |
| 410 | Disable the endpoint and tell the customer. |
| 3xx | Treat it as a failure. We do not follow redirects, for safety. |
| Other 4xx | Retry. A 401 or 404 is often a deployment mistake that the customer soon fixes. |
| 5xx, timeout, DNS or TLS error | Retry. |

*A dead endpoint needs one timer:* When the breaker is open, the worker does not retry each waiting delivery. It sends one waiting delivery as a probe, first after 30 seconds and later every 5 minutes. If 1 million deliveries wait for a dead endpoint, the system still makes only 288 calls per day to it. The waiting deliveries do not use up attempts, but their 72-hour limit still runs.

*Recovery:* After a good probe, the worker raises the number of open calls step by step from 1 to the limit. New events use the slots first, so they do not wait behind old ones. The backlog always keeps at least a tenth of the slots, so it cannot stall. Here is an example with 100 events per second and one hour of downtime:

- The backlog is 100 x 3,600 = 360,000 deliveries.
- The limit of 50 calls at 300 ms gives about 167 deliveries per second.
- New events need 100 x 0.3 = 30 slots, which leaves 20 for the backlog.
- The spare rate is 67 per second, so the backlog clears in about 5,400 seconds, or 90 minutes.

The customer can ask for a higher limit when the server can take it.

*Long failures:* We email the customer after 1 hour and after 24 hours of steady failure. After 72 hours, we disable the endpoint. New events are then recorded as skipped for that endpoint. Deliveries that already wait stay in the backlog until their own 72-hour limit. The customer can fix the server, enable the endpoint and replay the last 7 days.

*4. Caching*

| Cache | Content | Why it helps | How it stays correct |
|---|---|---|---|
| Subscriptions | (tenant, event type) to endpoint IDs | Fan-out needs 60,000 lookups per second at peak | Change feed, version number and a 60-second lifetime |
| Endpoint settings | URL, secret reference, status, limits | Every attempt needs them | Same method, and the worker checks again just before it sends |
| Signing keys | Decrypted secrets, in memory only | It avoids a key service call for each attempt | Short lifetime and a refresh after rotation |
| DNS and connections | Checked addresses and open TLS connections | It avoids a new handshake for each call | It respects the DNS lifetime and checks each new address |

- **Size:** Two million endpoints x 500 bytes = 1 GB. Redis holds all of it, and each worker keeps the active part in memory.
- **Load on the database:** A 99% hit rate across both cache levels leaves 600 database reads per second at peak.
- **Empty results:** Many customers have no webhook. The cache stores the empty answer too, or every such event would reach the database.
- **Stale data:** A new endpoint may miss events for up to 60 seconds, and a deleted one may still get some. The API documents this. For a leaked secret or an abusive URL, an urgent disable message goes to all workers, and the egress proxies block the host.
- **Cold cache:** After a restart, only one request per key goes to the database, and the others wait for its answer.
- **What we do not cache:** The `delivery` rows are the source of truth for finished work. We could cache recent ones to save reads, but a lost cache entry must only cause a duplicate.

*5. Security*

- **Calls to our own network:** A customer can register a URL that points at an internal service. This attack is called server-side request forgery. We accept only HTTPS on allowed ports. The proxy resolves the name, blocks private, loopback, link-local and cloud metadata addresses, and connects to the exact address that it checked. The check runs on every new connection, because DNS can change after registration. The proxies also have no network route to internal services.
- **Ownership:** Registration sends a random challenge, and the server must return it. This stops a customer from aiming our traffic at a stranger.
- **Signature:** The receiver computes the HMAC over the ID, timestamp and raw body. It rejects a timestamp older than 5 minutes, which limits replay by an attacker. Every retry gets a new timestamp and signature.
- **Secret rotation:** For 24 hours, we send signatures from both the old and the new secret. The customer can switch without losing events.
- **Data exposure:** A sensitive event can carry only an ID, and the receiver then fetches the details with its API key. Logs never hold payloads or secrets.

**Trade-offs:**

| Decision | Chosen | Alternative | When the alternative wins |
|---|---|---|---|
| Intake | Durable log first | Insert into a database with an outbox | The database form is simpler below a few thousand events per second, and it gives instant status reads. |
| Waiting work | Backlog table for each endpoint | Delay queues such as SQS with one retry topic per delay | Managed queues are faster to build. They give weaker isolation, because many endpoints share each queue. |
| Limits | In memory at the owner of the endpoint | Counters in Redis | Redis is better when any worker may send for any endpoint. |
| Order | None | One delivery at a time for each key | Ordered delivery suits state changes, but one bad event blocks its key. |
| Payload | Full event | ID only | The small form avoids stale and sensitive data, but it adds a read to our API for each event. |
| Client errors | Retry most 4xx | Stop at once | Stopping saves traffic, but a short deployment mistake then needs a manual replay. |
| Delivery row | Written with the result | Written before the first attempt | The early row gives exact status and an easy check for loss, but it almost doubles the writes. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A worker dies | Its partitions move, and some calls repeat | The new owner loads the breaker state from `endpoint_due` and continues. |
| The event log is down | Intake cannot accept events | Return 503. Producers keep events in their outbox and retry. |
| The delivery store is slow | Results cannot be saved | Slow the reading of tasks. The log holds them for 3 days. |
| Redis is down | Lookups reach the database | Workers use local copies past their lifetime, and a limit protects the database. Each worker uses a fixed share of the customer and host limits. |
| A large cloud host fails | Thousands of endpoints fail together | Breakers open, the slot pool caps the damage, and backlogs grow in storage. |
| Our egress fails | Every endpoint seems broken | A global check sees failures across unrelated hosts. It stops the automatic disabling and pages us. |
| Bad deployment | Signatures or sends break for all | Release to one group of partitions first, and roll back on its error rate. |

*Metrics to watch*

- **Intake:** Watch accepted rate, 503 rate and p99 latency.
- **Freshness:** Watch the time from acceptance to the first attempt, for healthy endpoints only. A single dead customer server should not page us.
- **Log lag:** Watch the age of the oldest task in each partition.
- **Isolation:** Watch used slots by pool, open breakers and backlog size by endpoint.
- **Outcome:** Watch the first-attempt success rate, the attempts per delivery and the expired count.
- **Cache:** Watch the hit rate and the delay of the change feed.

*Alerts*

- Page when the p99 to the first attempt passes 5 seconds for 5 minutes, when intake errors quickly use up the error budget of an assumed 99.99% target, or when the loss check fails.
- Page when many unrelated endpoints fail at once, since the cause is probably ours.
- Notify the customer, and not our team, when only their endpoint fails.

*Loss check:* Fan-out writes each event ID and its number of matched endpoints to an audit stream. An hourly job takes events that the task log has already passed, and it compares these numbers with the `delivery` and `backlog` rows. A delivery with neither row is published again, and the job reports it.

**Follow-ups:**

1. **Crash after the 200:** No DELIVERED row exists, so the task runs again. The receiver gets a second copy with the same event ID and skips it.
2. **An endpoint that takes 9 seconds:** It holds at most 50 slots and moves to the slow pool. Its rate is then 50 / 9 = about 5.6 per second, and the rest waits in its own backlog. Other endpoints do not notice.
3. **Return after one hour:** A probe succeeds and the worker raises the load in steps. New events use the slots first. At 100 events per second, the backlog clears in about 90 minutes.
4. **Events in order:** I would offer it as an option for each endpoint, with an order key such as an object ID. Only one delivery per key is open at a time. A failed event then blocks its key for up to 72 hours, so the customer must choose whether to skip it. A version number in the payload is often enough, because the receiver can ignore older versions.
5. **Internal URL:** The proxy checks the resolved address on each new connection and blocks private ranges. The proxy network also has no route to internal services, so a missed check still fails.
6. **Proof of sender:** The HMAC signature proves that the sender holds the shared secret. We also publish fixed outgoing IP addresses for customers who use a firewall, but an address alone is not proof.
7. **One million endpoints for one event:** This breaks the limit of 20 for one customer, so it is a platform-wide broadcast. Fan-out splits the endpoint list into pages of 1,000, and each page is its own job with a saved position. A separate lane sends them at a fixed rate. At 10,000 per second, it takes 100 seconds, and normal traffic keeps its capacity.
8. **Proof of no loss:** Send test events at 60,000 per second to fake receivers that log each ID. Kill workers, drop responses and pause the stores during the run. Then compare the accepted IDs with the received and expired IDs. The hourly loss check does the same job in production.
9. **Ten times the volume, or two regions:** At ten times, I split customers into cells, and each cell has its own logs, workers and stores. A failure then affects one cell. For two regions, each customer has a home region, and events are copied to the other one. After a failover, some deliveries repeat. The last few seconds of events may be missing unless intake waits for both regions, and that wait raises intake latency.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are our own guide.

| Level | What the interviewer should see |
|---|---|
| Mid-level | The candidate puts a queue between intake and delivery. Failed calls are retried with backoff and jitter, and events carry an ID so that receivers can skip duplicates. |
| Senior | The candidate does the arithmetic and sees that slow calls dominate. The design has limits and a breaker for each endpoint, a clear commit order, a correct cache plan, signatures and protection against internal URLs. |
| Staff | The candidate explains why a shared log needs a separate backlog, and uses one timer for a dead endpoint. The answer also covers recovery load, a proof against loss, cells, and the contract with customers. |

**Common mistakes:** Some candidates call the customer URL inside the intake request. Others promise exactly-once delivery, let workers sleep between retries, or keep retries in the shared queue. Many forget that the URL comes from a user and can point at the internal network.
