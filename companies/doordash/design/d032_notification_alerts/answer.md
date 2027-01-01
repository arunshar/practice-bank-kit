# d032 answer: Notification and alert system

**Short version:** Save the alert first, expand its audience in small resumable shards, and give every channel and priority its own queue. A durable delivery row controls duplicates, a per-user limiter runs just before the send, and provider pressure pauses the queues so that nothing is lost.

**Time plan for 75 minutes:** Spend 8 minutes on questions, 5 on scale, 7 on the API and data, 10 on the diagram, 35 on deep dives and 10 on failures and wrap-up. Draw the basic fan-out in under 5 minutes.

## **Clarify:**

Ask these questions first. The answer that this design assumes follows each one.

- **What does the cap `N` do to an urgent alert?** The cap is 6 a minute. It weakens only for critical alerts while the Redis limiter is down. Urgent alerts have reserved slots, so promotions cannot use them up.
- **Does "never drop" include alerts over the cap?** It does not. "Never drop" covers provider limits and failures. The cap may delay, merge or suppress an alert.
- **Does "seconds" for push cover a 10M broadcast?** Normal push has a p95 of 5 seconds. A 10M broadcast finishes in 5 minutes.
- **Who defines the audience?** The publisher sends user IDs, a saved segment or a condition. The platform finds the people.
- **Can an alert become stale?** It can, so every alert has `expires_at`.

There are three priority classes:

| Class | Examples | Over the user cap |
|---|---|---|
| Critical | System incident | Wait for the next free slot |
| Transactional | Order ready, dasher arrived | Merge by order, then wait until expiry |
| Bulk | Promotion | Suppress and record the reason |

## **Scale:**

These inputs are assumptions chosen for easy arithmetic. They are not DoorDash figures.

- **Normal traffic:** 10M orders a day times 8 alerts is 80M alerts. At 1.5 channels each, that is 120M deliveries a day. Dividing by 86,400 gives about 1,390 a second, and a 5x peak is about 7,000 a second.
- **Promotions:** 20M sends spread over 4 hours is 20M / 14,400, or about 1,390 a second.
- **Broadcast:** 10M pushes in 300 seconds is about 33,300 a second. At 100 ms per provider call, about 3,330 calls are in flight. At 1,000 sends a second per worker, 34 workers are enough, so run about 50.
- **Provider quota:** If the push provider grants only 10,000 sends a second, the same broadcast takes 1,000 seconds, or about 17 minutes. The quota sets the finish time, so more workers do not help.
- **SMS during a broadcast:** If 5% of 10M users chose SMS, that is 500,000 messages. Normal SMS at 5% of peak uses 350 a second. A contract of 500 a second leaves 150, so the broadcast takes about 3,330 seconds, or 56 minutes. A 2-minute target needs about 4,170 a second on top of the normal 350. Say this conflict aloud, because it needs a larger contract or more providers.
- **Subscriptions:** 50M users times 10 types times 2 enabled channels is 1B rows. At 100 bytes each, that is 100 GB. The fan-out index doubles it to 200 GB, and three replicas make 600 GB.
- **Delivery history:** 140M rows a day times 300 bytes is 42 GB a day. Thirty days is 1.26 TB, or about 3.8 TB with three replicas.
- **Delivery writes:** A broadcast on top of peak traffic is about 42,000 deliveries a second. Each one needs a claim and a result, so the store takes about 84,000 writes a second. At 5,000 a second per shard, that needs 17 shards, so use 32. This store is the first bottleneck.
- **Live connections:** 2M open sockets at 50,000 per gateway needs 40 gateways.

## **API:**

```text
POST /v1/alerts                      (service identity required)
  { id, type, payload, target_query, expires_at, collapse_key? }
  target_query = { user_ids: [...] }              at most 1,000
               | { segment_id: "..." }
               | { predicate: "role=dasher AND region=SF" }
  202 accepted   the alert is durable
  200 repeated   same id and same body, so return the first result
  409 conflict   same id and a different body
  422 invalid    the schema check failed
  429 slow down  the publisher is over its quota, with Retry-After

GET  /v1/alerts/{id}/status          counts by channel and state
POST /v1/alerts/{id}/cancel          stops shards and sends that have not started

PUT    /v1/me/subscriptions/{type}/{channel}   { enabled }
PUT    /v1/me/mutes                            { type?, channel?, until? }
DELETE /v1/me/mutes/{mute_id}
GET    /v1/me/notifications?cursor=...         the in-app feed
POST   /v1/me/notifications/read               { up_to_id }
```

- The class belongs to the registered alert type. A publisher cannot mark a promotion as critical in a request.
- The publisher creates `id` from its own event, such as `order-123:ready`. A publisher retry then keeps the same ID.
- The API returns 202 only after the alert is committed.

## **Data model:**

```text
alert_types(type PK, owner, class, schema_version, default_ttl)

alerts(alert_id PK, type, payload, body_hash, target_query,
       status, expires_at, created_at)

outbox(alert_id, published_at)            written in the same transaction as alerts

subscriptions(user_id, alert_type, channel, enabled, throttle_class)
       PK (user_id, alert_type, channel)

subscribers_by_type(alert_type, channel, bucket, user_id)
       bucket = hash(user_id) % 1024      the fan-out index

mutes(mute_id, user_id, alert_type or *, channel or *, until)

fanout_shards(alert_id, channel, bucket, cursor, state, lease_until)

notifications(user_id, alert_id, channel, state, attempts,
              lease_until, provider_msg_id, reason, updated_at)
       PK (user_id, alert_id, channel)    dedupe, audit and history

device_sends(user_id, alert_id, device_id, state)

broadcasts(alert_id, type, target_query, created_at)   one row for a huge audience
feed_items(user_id, created_at, alert_id, read_at)     rows for small audiences
```

- **Storage choice:** Put `alerts`, `alert_types` and the outbox in PostgreSQL, because they need transactions. The assumed 5x peak is about 4,600 alerts a second, or about 9,300 row inserts with the outbox. Batch the inserts, partition the tables by day, and shard by `alert_id` when one primary is not enough. Put `notifications` and the feed in a wide key-value store sharded by `user_id`, because they need many simple writes.
- **Why the index has a bucket:** One popular type has millions of subscribers. An index on `(alert_type, channel)` alone would put them all in one hot partition. The bucket splits the type into 1,024 ranges.
- **Why mutes are separate rows:** A channel mute must not erase the choices below it. When the mute ends, the earlier subscriptions still apply.
- **States:** The normal path is `CLAIMED`, `SENT`, `DELIVERED`. The other end states are `SUPPRESSED`, `EXPIRED` and `DEAD`, and each one stores a reason.

## **Architecture:**

```text
 Order    Dasher    Promo    Incident
    \        |        |        /
     v       v        v       v
 +------------------------------+   bad schema   +------------------+
 | Ingestion API                |--------------->| quarantine topic |-> page owner
 | auth, schema, quota, dedupe  |                +------------------+
 +------------------------------+
        | one transaction
        v
 [alerts + outbox] --relay--> Kafka: alerts by class
                                     |
                                     v
                          +--------------------+     +----------------------+
                          | Fan-out planner    |---->| fan-out shard topic  |
                          +--------------------+     +----------------------+
                                                                |
   subscriptions index, segment service ---------> +--------------------+
                                                   | Fan-out workers    |
                                                   | pages of 1,000     |
                                                   +--------------------+
               +-----------------+-----------------+------------+
               v                 v                 v            v
          push queues       email queues       SMS queues    in-app queue
        (crit/txn/bulk)   (crit/txn/bulk)   (crit/txn/bulk)     |
               v                 v                 v            v
          dispatchers       dispatchers       dispatchers   feed writer
               |                 |                 |            |
               |  expiry, mute, claim, provider    |            v
               |  permit, user cap, send, record   |      socket gateways
               v                 v                 v            |
           FCM / APNs      email provider    SMS provider       v
               |                 |                 |           app
               +--------receipts and bounces-------+
                                 |
                                 v
                    notifications table, metrics
```

The delivery path has these steps:

1. The API checks the alert and commits it with an outbox row. A relay copies the row to Kafka, so a crash cannot leave a saved alert unsent.
2. The planner creates one job for a short user list. It creates 1,024 shards per channel for a large audience.
3. A fan-out worker reads one page, writes channel messages keyed by `user_id`, and then saves its cursor.
4. A dispatcher runs the final checks and calls the provider.
5. Provider receipts arrive later and move `SENT` to `DELIVERED` or `DEAD`.

## **Deep dives:**

### 1. What a subscription means

The recipients are the target query, joined with enabled subscriptions, minus muted users. Both inputs are sorted by user inside a bucket, so a worker can join them as streams and hold only one page in memory.

The dispatcher checks mutes again just before sending. A broadcast can take minutes, and a user who mutes during that time expects it to work. Preferences are cached in Redis. Each edit commits to the database first and then deletes the cached entry, and a short expiry limits any missed delete. If Redis is down, the worker reads the database.

### 2. Duplicates and the crash window

The dispatcher handles each message like this:

```text
if now > expires_at:               record EXPIRED, ack
if muted(user, type, channel):     record SUPPRESSED, ack
row = claim(user, alert, channel, lease = 60 s)   # conditional write
if row is finished:                ack             # this is a duplicate
if row is leased by another:       schedule a later check, ack
wait for a provider permit         # renew the lease while waiting
if not user_limit.allow(user, class, delivery_key):
                                   delay, merge or suppress
                                   release the claim and the permit, ack
provider.send(message, idempotency_key = hash(user, alert, channel))
record SENT, then ack
```

**The crash window:** The worker can crash after the provider accepts the message and before `SENT` is saved. The lease ends, another worker retries, and it cannot know whether the first call worked.

- **Provider supports an idempotency key:** Send the same key on each attempt, and the provider removes the duplicate. This is the only complete fix, because the provider is the only party that saw both calls.
- **Provider does not support one:** Check this for each provider. For push, a stable collapse ID makes a second copy replace the first on the screen. For SMS and email, first look for a receipt that carries our delivery key.
- **Outcome still unknown:** Choose by class. Resend critical and transactional alerts, because a missing one costs more than a repeat. Do not resend promotions.

I would tell the interviewer that the design is at least once and has a small duplicate window. I would not claim exactly once.

**Dedupe lifetime:** A Redis key that lasts a few hours is cheap, but a queue replay after that time would send again. I keep the durable row for 30 days and use it for dedupe. The expiry check also stops old replays.

**Several devices:** One push delivery may cover a phone and a tablet. `device_sends` stores the result for each token, so a retry reaches only the device that failed. The provider key or collapse ID then also includes the device, or the second device could be treated as a duplicate.

### 3. The per-user cap

A token bucket is the usual answer, but its settings matter. A bucket with capacity 6 and a refill of 6 a minute can release 6 at once and almost 6 more in the next 60 seconds. That breaks "never more than `N`". There are two correct choices:

- **Smaller bucket:** Keep capacity plus one minute of refill at or below `N`. Capacity 3 and a refill of 3 a minute works for `N` = 6, but it limits bursts to 3.
- **Sliding log:** Keep the last send times in a Redis sorted set. With `N` = 6 the set has at most 6 entries, so the exact answer is cheap. I choose this one.

```text
allow(user, class, key):           # one atomic Redis script
  remove entries older than 60 s
  if key is already present:         # a retry keeps one slot
    move its time to now; return true
  total = count(all entries)
  if total >= {bulk: 2, transactional: 4, critical: 6}[class]: return false
  add(key, now)
  return true
```

The class ceilings share one count. Bulk stops at 2 total, transactional stops at 4, and critical may fill all 6. An incident therefore always finds at least 2 slots that lower classes could not take.

A retry must move its entry to the current time. Suppose the first try failed at second 0 and the retry reached the user at second 50. With the old time, the slot would open again at second 60, and the user could get 7 messages in one minute. One gap remains. If the first try did reach the user and its reply was lost, the repeat uses no extra slot.

The limiter sits in the dispatcher because queue delay would make an earlier decision wrong. The user key is the same for all channels, so push and SMS share the cap. The in-app feed writer calls the same limiter before it sends a live banner. If the limiter refuses, the writer still saves the silent feed row. A provider may still delay two messages and deliver them together, and we cannot control that.

### 4. One alert with 10M targets

- **No full list in memory:** Each of 1,024 buckets holds about 9,770 users, which is about 10 pages of 1,000.
- **Resume after a crash:** A worker writes its page and then saves the cursor. A crash repeats at most one page per shard, and the dedupe row absorbs the repeat.
- **Temporary topic or shared topic:** The target set can go to a temporary topic for that alert. I use one shared shard topic, because creating a topic per alert adds cluster metadata and cleanup work. Both choices store the work on disk and split it by user hash.
- **Separate lane:** Broadcast traffic has its own partitions and workers. An "order ready" push does not wait behind 10M messages.
- **Batch the claims:** Workers claim about 500 delivery rows in a batch, grouped by database shard. This eases the bottleneck found in the scale section.
- **In-app is cheaper:** Write one `broadcasts` row and join it with the user's feed when the app opens. This replaces 10M feed writes with one.
- **Protection:** An alert that would reach more than 1M users needs a second approver, unless it is a preapproved incident template. The status page has a cancel button.

### 5. Retries

First classify the result, because only some failures deserve a retry:

| Result | Action |
|---|---|
| Accepted | Record `SENT` |
| Bad address, dead token, unsubscribed phone | Record `DEAD`, disable that address, and send it to the dead-letter queue |
| Timeout, connection error, server error | Retry with the same idempotency key |
| Rate limited | Slow the whole lane for the `Retry-After` time and do not count an attempt |
| Provider outage | Open the circuit breaker, pause the lane and do not count attempts |

The delay before retry `k` is `random(0, min(cap, base * 2^k))`, starting at `k = 0`. This is exponential backoff with full jitter. The randomness keeps failed messages from returning together. Push uses a 1-second base and 5 retries, so its longest total wait is 1 + 2 + 4 + 8 + 16 = 31 seconds. Email and SMS use a 5-second base and 4 retries, so their longest total wait is 5 + 10 + 20 + 40 = 75 seconds. After the last retry, or at expiry, the message goes to the channel's dead-letter queue.

A worker never sleeps while it holds a Kafka partition, because one bad message would block everything behind it. It writes the retry time to a durable schedule and acknowledges the message. Variant 2 below shows that schedule in detail.

### 6. Backpressure

1. Each provider account has a shared rate budget. Critical traffic takes permits first, then transactional, then bulk. Bulk keeps a small minimum share when no incident is active.
2. When permits run out, dispatchers stop pulling. Messages stay in Kafka on disk.
3. When a channel's lag passes a limit, fan-out workers stop expanding bulk shards for that channel. The saved cursor holds the remaining work.
4. When the bulk backlog is still too large, the API returns 429 to bulk publishers. Their alerts were never accepted, so nothing accepted is lost.

Waiting is safe only while the alert is still valid. An alert that expires in the queue is recorded as `EXPIRED`, and the user never gets it. I therefore set long expiry times for email and SMS types, and I page when queue age passes half of the expiry time.

A provider rate change also slows us automatically. The sender cuts its rate when it sees a rate-limit response and raises it slowly afterward.

### 7. One-minute answers for each channel

- **Push:** Expect high concurrency over long-lived connections. Group device tokens where the provider allows it. Remove a token when the provider says it is invalid. Provider acceptance does not prove that the phone showed the message, so use app receipts for true delivery.
- **Email:** Send in batches and limit by recipient domain, because each mailbox provider judges us separately. Warm up new IP addresses with slowly rising volume. Keep promotions and transactional mail on separate IP pools, so spam complaints do not hurt receipts. Handle bounces and unsubscribes at once.
- **SMS:** Choose providers by country and keep a second route. Carriers cap rates, and each message costs money, so set a daily cap per person. Honor opt-out replies before any other rule. A failover after a timeout can cause a duplicate, because two providers do not share an idempotency key.
- **In-app:** Write the durable feed first, and then try the live socket. A lost socket message does not matter, because the next app open reads the feed.

### 8. Variant 2: alerts to downstream services

The receiver is now a service with an endpoint, so the delivery key is `(alert_id, subscriber_id)`. User mutes and the user cap go away. The retry engine becomes the main topic.

```text
service_deliveries(
  alert_id, subscriber_id, shard, state,      -- PENDING, LEASED, DONE, DEAD
  attempt, next_attempt_at, lease_until, lease_token, last_error,
  PRIMARY KEY (alert_id, subscriber_id))
INDEX (shard, state, next_attempt_at)
```

```sql
-- A worker claims due rows from a shard that it owns.
UPDATE service_deliveries d
SET state = 'LEASED', lease_until = now() + interval '30 seconds',
    lease_token = gen_random_uuid(), attempt = attempt + 1
FROM (SELECT alert_id, subscriber_id
      FROM service_deliveries
      WHERE shard = :s
        AND ((state = 'PENDING' AND next_attempt_at <= now())
          OR (state = 'LEASED'  AND lease_until < now()))
      ORDER BY next_attempt_at
      LIMIT 100
      FOR UPDATE SKIP LOCKED) due
WHERE d.alert_id = due.alert_id AND d.subscriber_id = due.subscriber_id
RETURNING d.*;
```

1. **Attempt:** The worker sends a signed POST with `alert_id` and a 5-second timeout. The receiver saves the alert, returns 2xx and does its slow work later.
2. **Success:** The worker sets `DONE`, but only if `lease_token` still matches. A slow worker with an old lease cannot overwrite a newer result.
3. **Temporary failure:** The worker sets `PENDING` and `next_attempt_at = now + random(d/2, d)`, where `d = min(1 hour, 1 second * 4^(attempt - 1))`. The delays grow as 1, 4, 16, 64, 256 and 1,024 seconds, and then stay at 1 hour.
4. **Permanent failure:** A 4xx result goes to `DEAD`, except 408 and 429. A delivery that is still failing after 24 hours also goes to `DEAD`.
5. **Worker crash:** The lease ends, and the same query finds the row again. The receiver may see the alert twice, so it must dedupe by `alert_id`.
6. **Isolation:** Each subscriber has its own concurrency limit and circuit breaker. The real claim query also filters out subscribers whose breaker is open, which the SQL above leaves out. One slow service cannot take every worker.
7. **Recovery:** Suppose a service that gets 200 alerts a second is down for 10 minutes. The backlog is 120,000. If it can take 300 a second, the spare 100 a second clears the backlog in 1,200 seconds, or 20 minutes. Raise the rate slowly after the breaker closes.
8. **Repair:** Owners can inspect dead rows and replay them by subscriber and time range. A replay keeps the original `alert_id`.
9. **Scale:** Workers own shards through a coordinator and add capacity by splitting shards. The table keeps only active rows, and finished rows move to an archive.

A simpler option exists. If every receiver is internal and can run a Kafka consumer, let each one read the topic with its own consumer group. Each team then owns its offsets and retries. I would push over HTTP only when receivers cannot consume Kafka or when we need central delivery tracking.

## **Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Topics | One set per class | Types in a class share a lane | Give a very noisy type its own topic. One topic per type is fine for a small number of types |
| Dedupe store | Durable row | About 84,000 writes a second at the broadcast peak | Use Redis keys if rare duplicates after a Redis failure are acceptable |
| User cap | Sliding log | Slightly more memory than a bucket | Use a small token bucket when `N` is large |
| Large in-app audience | Join on read | A heavier feed read | Write rows when the audience is small |
| Unknown send result | Resend if urgent | A rare duplicate | Never resend when the provider has no key and each send costs a lot |
| In-app transport | SSE plus feed read on open | Open connections to manage | Poll every 30 to 60 seconds if freshness matters little |

**Polling or server push:** Polling is simple and stateless, but most requests return nothing. With 2M open apps and a 30-second interval, it costs about 67,000 requests a second. SSE sends data one way over HTTP and reconnects by itself, which fits notifications. A websocket is worth it only when the app already has one or needs two-way traffic.

## **Failure modes and monitoring:**

| Failure | What the design does |
|---|---|
| Malformed alert | The API returns 422, stores a copy in the quarantine topic, and pages the owner and the reliability team when the rate rises |
| Valid alert that crashes a worker | It moves to a dead-letter queue after 3 crashes, so the partition continues |
| Publisher floods the platform | Its quota returns 429, and other publishers are not affected |
| Kafka is down | Alerts wait in the outbox, and the relay sends them later |
| Redis limiter is down | Critical alerts pass through a small local limit, and other classes wait. The cap is weaker for this short time |
| Delivery store shard is down | That shard's messages wait, because sending without a claim could duplicate |
| Push provider is down | The breaker pauses push. A critical alert may use SMS only if the user enabled SMS |
| Region is down | Another region takes over from replicated alerts and cursors. Some sends may repeat |

**Service objectives:**

- At least 99.9% of accepted alerts reach a final state before expiry.
- Transactional push has a p95 below 5 seconds from accept to provider acceptance.
- Email and SMS have a p95 below 2 minutes outside a declared broadcast.

**Dashboards:**

- **Funnel by alert type:** Track published, targeted, suppressed, sent, delivered and failed counts. Targeted must equal the sum of the final states plus the work still open. A gap means that alerts were lost.
- **Latency by channel:** Use histograms split by class, and measure queue time apart from provider time.
- **Queue health:** Page on the age of the oldest message, because age maps to the latency target better than count does.
- **User view:** Track failure rate per user, cap hits per user and unsubscribe rate after each promotion.
- **Synthetic test:** Send an alert to a test account on every channel each minute.

**Safety and privacy:** Publishers need permission for each alert type. Keep phone numbers and message bodies out of logs, and encrypt contact details.

## **Follow-ups:**

1. **Crash between the provider call and the dedupe commit:** Reuse one idempotency key and let the provider remove the repeat. Without provider support, use a collapse ID or a receipt lookup, and then decide by class.
2. **10M targets:** Split the audience into 1,024 buckets, read pages with saved cursors, and spread dispatch by user hash. Use a separate lane, and use one shared row for in-app.
3. **Malformed alert:** Check the schema at the API, quarantine a copy and page the owner. Give each alert type a versioned schema, and test publisher changes against it in CI.
4. **Missed alerts:** The app reads the durable feed with a cursor when it opens. The feed merges the user's rows with matching broadcasts. Missed SMS or push messages are not sent again.
5. **One channel in depth:** Use the matching one-minute answer in deep dive 7.
6. **Polling or push:** Use SSE for live updates, and treat the feed as the truth.
7. **Quiet hours:** Store the user's time zone and window. Delay bulk alerts until the window ends, and let critical alerts pass.
8. **Digests:** Hold suppressed items for a user in a short window and send one summary. The summary takes one slot of the cap.

## **What a strong answer shows at each level:**

The report gives no level tag, so these bands are our own guide.

- **Mid level:** The candidate draws the queue-based fan-out, separates channels, retries with backoff and uses the given dedupe key.
- **Senior:** The candidate finds the crash window without a hint, and explains why the cap and the no-loss rule conflict. They split priorities, shard the 10M fan-out with cursors and show how pressure travels upstream. They can write the retry table for variant 2.
- **Staff:** The candidate uses arithmetic to show that provider quotas set broadcast time, and asks the business to choose between cost and speed. They define objectives, an audit equation that detects loss, publisher governance and a rollout plan. They also say when Kafka consumer groups remove the need for this service.
- **Engineering manager:** The candidate covers the same design with less detail. They add ownership of alert types, the cost of SMS, a phased launch and rules that protect users from too many messages.

**Rollout:** Start with one transactional type on push and in-app. Run the new path in shadow mode and compare its recipients with the old sender. Add email and SMS next, and open bulk traffic last.
