# o062 answer: Webhook delivery system

**The idea in four sentences:** The event API writes each event to a durable log and answers at once. A dispatcher finds the one callback URL for this user and event in a cache, records a pending delivery and puts a message on a queue. Workers send the HTTP POST, and a failed message moves through retry queues with waits of 1, 2, 4 and 8 minutes. After the fifth failed attempt it goes to a dead-letter queue, where the user can see it and send it again.

**Plan for the round:** Spend 5 minutes on questions and arithmetic, 8 on the API, 8 on the tables, 7 on the flow, 20 on retries, 7 on the cache and the queue, and 5 on security and monitoring. Write real JSON, real columns and real queue features, because the source says that vague answers fail. Go deepest on retries.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Is it right that one user has exactly one URL for one `event_id`? | Yes. A unique constraint enforces it. |
| Does an event belong to one user, or does it go to every user who registered the name? | It belongs to one user, so it causes at most one delivery. Follow-up 11 covers the other case. |
| Is the load 1 billion events per day? | Yes. That is about 11,500 per second on average. |
| How many attempts before we give up? | Five attempts, with waits of 1, 2, 4 and 8 minutes. |
| Which endpoints are in scope? | Register, read, update, delete, list deliveries and send again. |
| Can a receiver see a duplicate? | Yes. Every attempt carries the same delivery ID. |
| Do we promise order? | No. |

**Scale:**

Only the 1 billion comes from the prompt. The other inputs are assumptions from `question.md`.

| Quantity | Per day | Average per second | Peak per second |
|---|---|---|---|
| Events, and at most as many deliveries | 1 billion | 1 billion / 86,400 = 11,574 | about 60,000 |
| HTTP attempts (x 1.2) | 1.2 billion | 13,889 | 72,000 |

- **Intake:** The peak is 60,000 x 2 KB = 120 MB per second.
- **Payloads:** They take 1 billion x 2 KB = 2 TB per day, or 14 TB for 7 days before replication.
- **Delivery rows:** They take 1 billion x 300 bytes = 300 GB per day, or 9 TB for 30 days.
- **Outgoing traffic:** The peak is 72,000 x 2.5 KB = 180 MB per second, or about 1.4 Gbit per second.
- **Row writes:** One insert for each delivery and one update for each attempt give 60,000 + 72,000 = 132,000 writes per second at peak. At an assumed 5,000 writes per second for one shard, that needs 27 shards. The worker also reads the row before each attempt, which adds 72,000 reads by key.
- **Webhook settings:** 2 million rows x 500 bytes = 1 GB.

*Open calls, using Little's law (calls in flight = rate x time per call):* Assume that 98% of attempts take 300 ms and 2% hit the 10-second timeout. Normal calls need 70,560 x 0.3 = 21,168 slots. Timeouts need 1,440 x 10 = 14,400 slots. The total is about 36,000. So 2% of the calls use about 40% of the slots, and slow receivers set the size of the fleet. An asynchronous worker holds 1,000 calls in this plan. That gives 36 workers, or 54 if the system must survive the loss of one of three zones.

**API:** The user comes from the access token and never from the body. Every callback URL must use HTTPS, and the examples leave the scheme out to stay short.

```text
POST /webhooks
{"event_id": "user.created", "callback_url": "a.example/hook", "headers": {"X-Team": "billing"}}
  201 {"webhook_id": "wh_7f3a", "event_id": "user.created", "callback_url": "a.example/hook",
       "is_active": true, "signing_secret": "shown only here", "created_at": "2025-11-19T10:00:00Z"}
  400 {"error": "invalid_callback_url"}
  409 {"error": "already_registered", "webhook_id": "wh_7f3a"}

GET    /webhooks/:webhook_id          200 the settings, without the secret | 404
PATCH  /webhooks/:webhook_id          {"callback_url"?, "headers"?, "is_active"?}  200
DELETE /webhooks/:webhook_id          204

GET /webhooks/:webhook_id/deliveries?status=failed&limit=50&cursor=...
  200 {"deliveries": [{"delivery_id": "d_91c2", "status": "failed", "attempt_count": 5,
                       "response_code": 503, "error_message": "HTTP 503",
                       "next_retry_at": null, "created_at": "2025-11-19T10:00:03Z"}],
       "next_cursor": "..."}

POST /webhooks/:webhook_id/deliveries/:delivery_id/retry    202
POST /webhooks/:webhook_id/retry   {"status": "failed", "from": "...", "to": "..."}   202, runs at a fixed rate

Internal
POST /internal/events
{"occurrence_id": "evt_123", "user_id": "...", "event_id": "user.created", "occurred_at": "...", "data": {...}}
  202 after the event is stored in more than one zone

What the receiver gets
POST a.example/hook
Webhook-Delivery-Id: d_91c2           the same on every attempt
Webhook-Timestamp: 1763546403         the time of this attempt
Webhook-Signature: v1=<HMAC-SHA256 of id.timestamp.body>
X-Team: billing                       the user's own header
```

- **Smallest useful API:** The source names three calls: register, read one webhook and list its deliveries. I add update, delete and retry, because a user cannot fix a broken URL without them. A test call and a call to change the secret come later.
- **Filters:** `status` and `limit` are query parameters. The limit defaults to 50 and stops at 200. The list uses a cursor on the creation time, because a page number would shift when new rows arrive.
- **409 on a second registration:** The rule allows one URL, so a silent overwrite would hide a mistake. The answer names the existing webhook.
- **Headers:** At most 10 custom headers are allowed. They cannot replace `Host`, `Content-Length` or the three `Webhook-` headers. They may hold a password, so they are encrypted and never logged.

**Data model:** This is PostgreSQL syntax, and it was not run here. The first two tables hold the columns from the source and a few more.

```sql
CREATE TABLE webhooks (
  webhook_id     UUID PRIMARY KEY,
  user_id        UUID NOT NULL,
  event_id       VARCHAR(100) NOT NULL,        -- the event name, such as user.created
  callback_url   TEXT NOT NULL,
  headers_enc    BYTEA,                        -- custom headers, encrypted
  secret_enc     BYTEA NOT NULL,               -- signing secret, encrypted
  is_active      BOOLEAN NOT NULL DEFAULT true,
  version        BIGINT NOT NULL DEFAULT 1,    -- grows with each change, for the cache
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (user_id, event_id)                   -- the core rule
);
CREATE INDEX idx_event_active ON webhooks (event_id, is_active);   -- only for platform-wide events

CREATE TABLE webhook_deliveries (
  delivery_id    UUID NOT NULL,                -- made from webhook_id and occurrence_id
  webhook_id     UUID NOT NULL,                -- refers to webhooks
  occurrence_id  VARCHAR(64) NOT NULL,         -- finds the payload
  status         VARCHAR(10) NOT NULL,         -- pending, retrying, success, failed
  attempt_count  INT NOT NULL DEFAULT 0,
  next_retry_at  TIMESTAMPTZ,                  -- for display, no job polls it
  response_code  INT,
  error_message  TEXT,                         -- cut at 500 characters
  created_at     TIMESTAMPTZ NOT NULL,         -- the time of the event
  PRIMARY KEY (delivery_id, created_at)
) PARTITION BY RANGE (created_at);             -- one partition per day
CREATE INDEX idx_by_webhook ON webhook_deliveries (webhook_id, created_at DESC);
CREATE INDEX idx_failed ON webhook_deliveries (webhook_id, created_at DESC) WHERE status = 'failed';
```

- **The unique constraint:** Two registrations at the same moment cannot both succeed, because the database accepts only one row. A check in the code before the insert has a gap between the check and the write.
- **Delete:** A delete sets `is_active` to false and keeps the row, because old deliveries refer to it. A later registration of the same event finds that row, writes the new URL and secret into it and sets it active again.
- **Lookup index:** The dispatcher reads by `user_id` and `event_id`, and the unique constraint already provides that index. The index on `event_id` and `is_active` helps only when one event goes to all users.
- **Stable delivery ID:** `delivery_id` is a hash of `webhook_id` and `occurrence_id`. When a step runs twice, the insert hits the same key and does nothing. `created_at` is the time of the event, so it is the same for both runs.
- **Status list:** `idx_failed` is a partial index. It stays small, because most deliveries succeed.
- **Old rows:** Dropping the partition of one day removes 1 billion rows at once. A `DELETE` over the same rows would take long and leave dead rows behind.

*Sharding:* I shard both tables by `user_id`, and the deliveries table carries the same shard number as its webhook. The unique constraint then stays inside one shard. Sharding `webhooks` by `event_id` would also keep it in one shard, but a few popular names such as `user.created` would put most rows on few shards. A call such as `GET /webhooks/:webhook_id` does not name the user, so the ID contains the shard number. In practice the token names the user as well.

| Other store | Key | Content |
|---|---|---|
| Event log (Kafka) | hash of `user_id` and `event_id` | The accepted events, kept for 3 days |
| Payload store (object or wide-column store) | `occurrence_id` | The event body, kept for 7 days |
| Redis | `webhook:{user_id}:{event_id}` | The active settings |

**Architecture:**

```text
 user --> [Webhook API] --> [PostgreSQL: webhooks]
                |                     ^
                +--delete key--> [Redis: settings] <--miss: read the table
                                      ^
 internal service                     | lookup by user and event
      |                               |
      v                               |
 [Event API] --> [event log] --> [Dispatcher] --pending row--> [webhook_deliveries]
   202 after                          |                                ^
   replication                        v                                | result of
                               [deliver queue]                         | each attempt
                                      |                                |
                                      v                                |
      +----------------------> [Delivery workers] ---------------------+
      |                          |    |      |
      |     failed attempt 1..4  |    |      +--> [Egress proxy] --> callback URL
      |                          v    |
      +-- [retry 1m | 2m | 4m | 8m]   +-- 5th failure or final error --> [DLQ]
                                                                          |
                                  user asks for a retry  <----------------+
```

1. The event API checks the producer and the size of the event. It writes the event to the log and returns 202 after the replicas confirm.
2. The dispatcher looks up the active webhook for this user and event. Without one, it drops the event and counts it.
3. The dispatcher stores the payload, inserts the `pending` row and puts a message on the `deliver` queue. Then it commits its offset in the event log.
4. A worker takes the message, checks the limits of this webhook, signs the body and sends the POST through the egress proxy.
5. The worker writes the result into the row. If the attempt failed, it also puts the message on the next retry queue or on the dead-letter queue. Only then does it commit its offset.

**Deep dives:**

*1. Retries with queue features*

| Attempt | Waits before it | Time after the first attempt, if calls fail at once |
|---|---|---|
| 1 | none | 0 minutes |
| 2 | 1 minute | 1 minute |
| 3 | 2 minutes | 3 minutes |
| 4 | 4 minutes | 7 minutes |
| 5 | 8 minutes | 15 minutes |

The database does not drive the waits. A job that searches for `next_retry_at < now()` would scan an index that changes with every retry, and many workers would compete for the same rows. The queue can hold a message until it is due.

*With Kafka (my choice):* There is one topic for each wait: `retry-1m`, `retry-2m`, `retry-4m` and `retry-8m`. All messages in one topic wait equally long, so they become due in the order of their arrival. The consumer reads the first message of a partition. If it is not due, the consumer pauses that partition and keeps calling `poll`, so that the group does not remove it. The message headers hold the attempt number, the time of the first attempt and the due time. No database read is needed to know the attempt.

*With SQS:* There are two ways, and each has a limit.

- **Visibility timeout:** The worker does not delete the failed message. It sets the visibility timeout to the next wait, and the message appears again after that time. `ApproximateReceiveCount` gives the number of receives, and `maxReceiveCount = 5` in the redrive policy names the dead-letter queue. The receive count also grows when a worker crashes, so it can be higher than the number of calls. A waiting message counts as in flight, and a standard queue allows about 120,000 of those (check the current limit). At peak, 12,000 retries per second with a wait of one minute are 720,000 waiting messages, so one queue is not enough.
- **Delayed copy:** The worker sends a new message with `DelaySeconds` and attempt number plus one, and then deletes the old one. The maximum delay is 15 minutes, which covers the longest wait of 8 minutes. A crash between the two calls leaves both messages, and that only causes a duplicate.

*Which results are retried:*

| Result | Action |
|---|---|
| 2xx within 10 seconds | `success` |
| 5xx, timeout, connection, DNS or TLS error | Retry |
| 408 or 429 | Retry. When `Retry-After` asks for a longer wait, use the first retry topic that is long enough, at most 8 minutes. |
| Other 4xx | `failed` at once, with no further attempt |
| 3xx | `failed` at once. We do not follow redirects, because a redirect can lead to an address that we did not check. |

The source treats every 4xx as final. I keep that rule and add two exceptions, because 408 and 429 ask for another try. There is a good argument against the rule. A 401 or 404 is often a mistake during a deployment, and it may be fixed in minutes. I accept the loss here because the user can list the failed deliveries and send them again with one call. With a long retry window, as in the practice version below, retrying most 4xx errors is the better choice.

*The exact moment for the dead-letter queue:* The worker moves the message right after the fifth failed attempt, or right after a final error. In one step of work, it writes `failed` with the response code, publishes to the dead-letter topic and then commits the offset. With the redrive policy of SQS, the move happens later. The fifth failure makes the message visible again, and SQS moves it when a consumer asks for it the next time. So I let the worker do the move itself, and I keep the redrive policy for messages that crash the worker.

*After the dead-letter queue:* Nothing leaves it by itself. The user sees `status=failed` and calls the retry endpoint. That sets the row back to `pending` and starts a new round of five attempts with the same delivery ID. The dead-letter topic keeps messages for 7 days, as long as the payload exists.

*2. At least once, and idempotency*

Each step finishes its durable write before it marks its input as done. A crash therefore repeats work and never skips it.

| Crash point | Result |
|---|---|
| Before the event log confirms | The producer gets no 202 and sends again with the same `occurrence_id`. |
| In the dispatcher | The event is read again. The insert finds the same `delivery_id`, and a second message may enter the queue. |
| After the receiver returns 200 and before the row is written | The message runs again, and the receiver sees a duplicate. |
| After `success` is written and before the commit | The worker reads the row first, sees `success` and skips the call. |

The third case cannot be removed. The sender cannot save its record and change the receiver's state in one atomic step. So every attempt carries the same `Webhook-Delivery-Id`. The receiver stores the ID with a unique constraint in the same transaction as its own work, and it returns 200 for an ID that it knows. We document how long a repeat can arrive, which is 7 days here, so that the receiver can delete old IDs.

*3. One bad receiver*

Suppose one webhook gets 1,000 events per second and its server starts to time out. The calls then need 1,000 x 10 = 10,000 slots, which is the planned load of ten workers. If every message is tried five times, the traffic to this server also grows to 5,000 attempts per second. That is a retry storm. I use six controls:

1. **Short time limits:** Connecting may take 3 seconds, and the whole call may take 10 seconds. The worker reads at most 16 KB of the response.
2. **A limit for each webhook:** At most 50 calls are open at a time. A short burst waits in the worker's memory, up to 1,000 messages and for at most 10 seconds. A message above that goes to the next retry queue.
3. **A circuit breaker for each webhook:** It opens after 10 failures in a row. Messages then go to the next retry queue without a call. One message every 30 seconds is sent as a test.
4. **Skipped calls count:** A message that is moved without a call also uses up one of its five tries. So every message is moved at most five times, and a dead server cannot fill the queues for ever. The row says `circuit open` or `over limit`, so the user sees the reason.
5. **A separate slot pool:** Webhooks with many errors or slow answers share at most 30% of a worker's slots.
6. **Random extra wait:** Each retry waits up to 10 seconds longer by chance, so that failed calls do not return together.

All topics use `webhook_id` as the key and have the same number of partitions. With Kafka's range assignment, one worker then owns the same partition number in every topic. It sees all messages of a webhook and can keep the limit and the breaker in memory. When a partition moves to another worker, the state starts fresh, and the server may see a few extra calls.

While the breaker is open, the dead server gets one test call every 30 seconds. Other webhooks share its partition, but no message waits for the dead server, so they are not delayed.

*4. Caching*

- **What:** I cache the active settings of a webhook: URL, headers, secret and version. I also cache the answer "no webhook", because many events have no receiver. Delivery rows are not cached, because they change with each attempt and are read rarely.
- **Key:** The source uses the key `event_id`. That fits when one event goes to all users who registered it. Here an event belongs to one user, so the key is `webhook:{user_id}:{event_id}`. An entry then stays small, and one change clears one entry.
- **When it is cleared:** After an update or delete commits, the API deletes the key. The lifetime of 5 minutes is the safety net in case the delete is lost.
- **Race:** A reader can load the old row just before the commit and write it into the cache just after the delete. The cache would then be wrong for up to 5 minutes. The entry holds the `version`, and the API writes a small marker with the new version when it deletes the key. A reader with a lower version does not write. The comparison and the write run as one Redis script, so nothing happens between them.
- **How fresh:** A change is normally visible within a few seconds. An event may still go to the old URL during that time. For a leaked secret, the user also gets a new secret, and the old one stops working at the receiver.
- **Does 5 minutes work?** With 2 million equally active webhooks, one webhook gets an event every 173 seconds on average. An entry with a lifetime of 300 seconds is then loaded once in every 473 seconds, which is 4,230 database reads per second. The hit rate is only about 63%. Real traffic is less even, so the real rate is higher. All settings take only 1 GB, so I would raise the lifetime to an hour once the clearing works well. The same arithmetic then gives about 530 reads per second and a hit rate of 95%.
- **When Redis is down:** Workers read from the database, which has the right index. A limit on these reads protects it, and the queue holds the rest.

*5. Choice of the queue*

| | Kafka | SQS |
|---|---|---|
| Delayed retry | One topic per wait, and the consumer pauses | Built in, with visibility timeout or `DelaySeconds` |
| Dead-letter queue | The worker publishes to its own topic | Built in, with the redrive policy |
| Limits per webhook | In memory, because the key decides the partition | In Redis, because any worker can get any message |
| Done marker | Offset of the partition, so one slow call holds back the commit | Each message is deleted alone |
| Throughput at 60,000 per second | Partitions are planned in advance | No planning for a standard queue, and each request costs money |
| Work for the team | A cluster to run | Almost none |

I choose Kafka because the event log needs it anyway and the limits are simple. SQS is the better choice for a small team. One detail matters with Kafka. Calls finish out of order inside a partition, so the worker commits only up to the oldest unfinished message. Every message finishes within about 20 seconds, because it succeeds or moves to another topic.

*6. Security*

- **Calls to our own network:** A user can register a URL that points at an internal service. This attack is called server-side request forgery (SSRF). We accept only HTTPS on allowed ports. The egress proxy resolves the name, blocks private, loopback, link-local and cloud metadata addresses, and connects to the exact address that it checked. The check runs on every new connection, because DNS can change after the registration. The proxy also has no network route to internal services.
- **Ownership:** The registration sends a random value, and the server must return it. This stops a user from aiming our traffic at a stranger.
- **Signature:** The receiver computes the HMAC over the ID, the timestamp and the raw body. It rejects a timestamp older than 5 minutes, which limits replay by an attacker. Every attempt gets a new timestamp and signature.
- **Secrets:** The signing secret is shown once and stored encrypted. Logs never hold payloads, headers or secrets.

**Trade-offs:**

| Decision | Chosen | Alternative | When the alternative wins |
|---|---|---|---|
| Retry window | 5 attempts in 15 minutes | Many attempts over 72 hours | The long window is better when receivers are down for hours and nobody replays by hand. It needs storage for waiting work, as in the practice version. |
| Client errors | Final, except 408 and 429 | Retry most 4xx | Retrying saves deliveries during a short deployment mistake. It wastes calls when the URL is simply wrong. |
| Delivery row | Inserted as `pending` before the first attempt | Written only with the result | The late row saves almost half of the writes. The early row lets the user see waiting deliveries, and it makes a check for lost events easy. |
| Shard key | `user_id` | `event_id` | The event name helps when most events go to all users. |
| Cache lifetime | Cleared on change, with a time limit | Only a short time limit | The short limit is simpler, and it is enough when a stale URL for a few seconds or minutes does no harm. |
| Payload | Full event | ID only | The small form avoids stale and sensitive data, but it adds a read to our API for each event. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A worker dies | Its partitions move, and some calls repeat | The new owner continues from the last committed offset. |
| The event log is down | Intake cannot accept events | Return 503. Producers keep events in their own outbox and retry. |
| A database shard is slow | Results cannot be saved | Workers read fewer messages. The queue holds them for 3 days. |
| Redis is down | Lookups reach the database | Limit these reads and let the queue grow. |
| A large cloud host fails | Thousands of receivers fail together | Breakers open, and the slot pool limits the damage. After 15 minutes the deliveries are in the dead-letter queue, so offer a bulk retry. |
| Our own outgoing network fails | Every receiver seems broken | A global check sees failures across unrelated hosts. It pauses the consumers, so that messages do not use up their five attempts. |
| Bad deployment | Signatures or calls break for all users | Release to a few partitions first, and roll back on their error rate. |

*Metrics:* Watch the time from acceptance to the first attempt for healthy receivers, the success rate of the first attempt, the attempts per delivery, the age of the oldest message in each topic, the growth of the dead-letter queue, the open breakers, the used slots by pool and the cache hit rate.

*Alerts:* Page when the p99 to the first attempt passes 5 seconds for 5 minutes, or when many unrelated receivers fail at once, since the cause is probably ours. Notify the user, and not our team, when only their receiver fails. The dashboard shows users their own success rate and last errors.

*Loss check:* An hourly job looks for `pending` or `retrying` rows that are older than one hour, and for accepted events that have a webhook but no row. Most messages finish within 17 minutes of their first attempt, and long `Retry-After` values can stretch this to about 34 minutes. So an older row points to a lost message. The job puts it on the queue again and reports it.

*Recovery of the whole fleet:* If delivery stops for 10 minutes at peak, 60,000 x 600 = 36 million messages wait. At 2.5 KB each, they take 90 GB. If traffic then returns to its average, about 72,000 - 14,000 = 58,000 attempts per second are free. The backlog needs 43.2 million attempts and clears in about 12 minutes.

**Follow-ups:**

1. **The receiver is down:** The first call fails. The row becomes `retrying` with a `next_retry_at`, and the message moves to `retry-1m`. It then moves through the 2, 4 and 8 minute topics. After ten failures in a row the breaker opens, and later messages skip the call but still move on. About 15 minutes after its first try, each message is in the dead-letter queue and its row says `failed`. We email the user when failures continue for an hour. When the server is back, one test call succeeds and the breaker closes. The user then retries the failed deliveries in bulk.
2. **Growing waits without polling:** I use one Kafka topic for each wait, or `DelaySeconds` in SQS. The attempt number in the message header chooses the next topic. The column `next_retry_at` only informs the user.
3. **Exact moment of the move:** The worker moves the message right after the fifth failed attempt or after a final error such as 404. It writes `failed`, publishes to the dead-letter topic and then commits the offset. With the redrive policy of SQS, the move happens at the next receive after the count reaches five.
4. **A storm of retries:** Each webhook has a limit of 50 open calls and a circuit breaker. Each message moves at most five times, and a random extra wait spreads the retries. Slow webhooks share a limited slot pool. A bulk retry runs at a fixed rate, because it could start the same storm again.
5. **Crash after the 200:** The row does not say `success` yet, so the message runs again. The receiver gets a second copy with the same delivery ID and skips it.
6. **A URL that takes 9 seconds:** It holds at most 50 slots and moves to the slow pool. Its rate is then 50 / 9 = about 5.6 calls per second. Extra messages climb the retry topics and fail with the reason `over limit`. Other webhooks do not notice. The user has to answer faster, for example by storing the event and returning 200 at once.
7. **Return after one hour:** The breaker closes after a good test call, and the worker raises the open calls step by step from 1 to 50. Take 100 events per second. The events of the last 15 minutes are still in the retry topics, and the 45 minutes before that are in the dead-letter queue. That is 45 x 60 x 100 = 270,000 deliveries. New events need 100 x 0.3 = 30 slots, which leaves 20 slots, or about 67 calls per second. The bulk retry runs at that rate and takes about 4,050 seconds, or 68 minutes.
8. **Events in order:** I would offer it as an option for each webhook, with an order key such as an object ID. Only one delivery per key is open at a time. A failed event then blocks its key for up to 15 minutes, so the user must choose whether to skip it. A version number in the payload is often enough, because the receiver can ignore older versions.
9. **Internal URL:** The proxy checks the resolved address on each new connection and blocks private ranges. The proxy network also has no route to internal services, so a missed check still fails.
10. **Proof of sender:** The HMAC signature proves that the sender holds the shared secret. We also publish fixed outgoing IP addresses for users who have a firewall, but an address alone is not proof.
11. **One event for 1 million users:** The dispatcher now reads all active webhooks for one `event_id`, and the index on `event_id` and `is_active` serves this. Sharding by user means that it asks every shard. It reads pages of 1,000 rows, and each page is its own job with a saved position. A separate topic sends them at a fixed rate. At 10,000 per second it takes 100 seconds, and normal traffic keeps its capacity. I do not put 1 million rows into one cache entry.
12. **Proof of no loss:** Send test events at 60,000 per second to fake receivers that log each ID. Kill workers, drop responses and pause the stores during the run. Then compare the accepted IDs with the received and the failed IDs. The hourly loss check does the same job in production.
13. **Ten times the volume, or two regions:** At ten times, I split users into cells, and each cell has its own logs, workers and database shards. A failure then affects one cell. For two regions, each user has a home region, and events are copied to the other one. After a failover, some deliveries repeat. The last few seconds of events may be missing unless intake waits for both regions, and that wait raises the intake latency.

**The bank's own practice version:** One user has several endpoints, each endpoint lists its event types, and the system tries for 72 hours. This breaks the core rule of the source, so use it only when the interviewer relaxes that rule.

- **Schema:** The unique constraint disappears. `endpoint` holds the URL and the settings, and `endpoint_event` holds pairs of event type and endpoint. The dispatcher writes one delivery for each match, and the delivery ID is a hash of the occurrence and the endpoint.
- **Sizes:** With 2 endpoints per event, there are 2 billion deliveries and 2.4 billion attempts per day. The peaks are 120,000 deliveries and 144,000 attempts per second. Open calls double to about 71,000, which needs 72 workers, or 108 with one zone lost.
- **Waits:** The waits are 5 seconds, 30 seconds, 2, 10 and 30 minutes, then 1, 2, 4 and 8 hours, and then 12 hours four times. These 13 waits give 14 attempts, and the last one comes about 63.7 hours after the first. The delivery expires at 72 hours in every case.
- **Waiting work:** Messages that wait for hours do not fit into a few delay topics. Each endpoint gets its own rows in a `backlog` table, sorted by due time, and a second table holds one timer for each endpoint that has a backlog. A dead endpoint then needs one test call every 5 minutes, or 288 per day, even when 1 million deliveries wait for it. The waiting deliveries do not use up attempts.
- **Client errors:** Most 4xx errors are retried, because the window is long enough for a user to fix a wrong password or path. A 410 disables the endpoint at once.
- **After an hour of downtime:** With 100 events per second, 360,000 deliveries wait. New events use 30 of the 50 slots, so the backlog clears at 67 per second in about 90 minutes, without any action by the user.
- **When I would choose it:** It suits receivers that are down for hours, and users who cannot replay by hand. It costs a large table of waiting work and a scheduler for it.

**What a strong answer shows at each level:**

The source has no level tag, so these bands are our own guide.

| Level | What the interviewer should see |
|---|---|
| Mid-level | The candidate writes the endpoints and both tables with the unique constraint. A queue stands between intake and delivery. Failed calls are retried with growing waits, and a dead-letter queue takes the rest. |
| Senior | The candidate names the queue features and the exact moment of the move. The arithmetic shows that slow calls dominate. Each webhook has a limit and a breaker, the commit order is clear, and the cache plan covers the race. |
| Staff | The candidate defends the retry window and the 4xx rule with their costs. The answer also covers recovery load, a proof against loss, cells, and the contract with users. |

**Common mistakes:** Some candidates draw boxes and never write a column or a JSON body. Others check the core rule only in code, without a constraint in the database. Some let workers sleep between retries, or poll the table for due rows. Many forget that the URL comes from a user and can point at the internal network.
