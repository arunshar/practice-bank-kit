# a137 answer: Notification service with burst traffic and tenant limits

**The idea in three sentences:** The API makes one durable write and returns, so accepting a request never waits for an email or SMS provider. Queues hold the burst, and workers deliver at a rate that the providers and each tenant's limit allow. Every step may run twice, so each step checks a stable notification ID before it acts.

**Plan for the round:** The behavioral part comes first, so expect about 30 minutes for the design. Spend 4 minutes on scope, 3 on arithmetic, 4 on the API and data, 7 on the diagram and 12 on deep dives. In the reported round, time ran out when the diagram was finished. Draw early and name the failure cases while you draw.

**The two versions:** The multi-tenant prompt states the scale, the channels, the guarantee and the tenant limits. It came in a Bar Raiser round with Customer Obsession and Have Backbone; Disagree and Commit, so keep time for both stories. The burst prompt states almost nothing, so you set the numbers yourself. For the burst version, spend your time on the accept path, the queues and backpressure, and keep tenant fairness short.

**Clarify:**

The interviewer in the burst round handed every choice back to the candidate. Ask the question, offer your own answer and move on.

| Question | Choice if the interviewer leaves it open |
|---|---|
| Does low latency mean the accept call or the arrival on the phone? | The accept call has a p99 of 100 ms. Handoff to the provider has a target for each tier. |
| How large is the burst, and how long does it last? | It is 200,000 per second for 5 minutes, over a base of 50,000 per second. |
| Which channels are in scope? | Email, SMS and push are in scope, and a webhook channel can be added later. |
| Can a recipient ever get a duplicate? | Yes, but rarely. Loss is worse than a duplicate here. |
| What happens above a tenant's limit? | The API returns 429 above the accept limit. Accepted work above the delivery limit waits. |
| Do messages expire? | They expire only when the tenant sets an expiry time. |

The delivery targets from acceptance to provider handoff, when providers are healthy, are a p99 of 5 seconds for critical, 5 minutes for standard and 1 hour for bulk. Audience selection, template editing and marketing analytics are out of scope.

**Scale:**

All inputs below are assumptions from `question.md`, except the 50,000 per second.

*Volume and storage*

- Daily volume is 50,000 x 86,400 = 4.32 billion notifications.
- Request records take 4.32 billion x 1 KB = 4.32 TB per day. Seven days take about 30 TB before replication.
- Status events take 4.32 billion x 3 events x 200 bytes = about 2.6 TB per day, and they go to object storage.
- Burst input is 200,000 x 1 KB = 200 MB per second.

*Backlog after a burst*

I size total delivery at 75,000 per second, which is 1.5 times the sustained rate.

- The backlog grows by 200,000 - 75,000 = 125,000 per second. After 300 seconds it holds 37.5 million messages, or about 37.5 GB.
- After the burst, spare capacity is 75,000 - 50,000 = 25,000 per second. The backlog clears in 37.5 million / 25,000 = 1,500 seconds, or 25 minutes.

*What each tier sees when higher tiers go first*

| Tier | Burst arrivals per second | Backlog at the end of the burst | Effect |
|---|---|---|---|
| Critical | 20,000 | 0, because 20,000 is below 75,000 | It stays inside 5 seconds. |
| Standard | 80,000, with 55,000 served | 25,000 x 300 = 7.5 million | The longest wait is 7.5 million / 70,000 = about 107 seconds. |
| Bulk | 100,000, with none served | 100,000 x 300 = 30 million | It clears about 25 minutes after the burst. |

All three tiers meet their targets without a delivery fleet sized for 200,000 per second. The table assumes that the burst keeps the normal channel mix. A burst of only SMS would fill the SMS queues sooner, so I repeat this check for each channel. In practice, I also reserve about 5% of workers for bulk so that it never stops completely.

*Workers, using Little's law (work in flight = rate x time per call)*

| Channel | Capacity per second | Assumed provider call | In flight | Workers at 120 calls each |
|---|---|---|---|---|
| Email | 37,500 | 200 ms | 7,500 | 63 |
| Push | 30,000 | 100 ms | 3,000 | 25 |
| SMS | 7,500 | 300 ms | 2,250 | 19 |

A worker can hold 200 calls, and I plan for 60% of that, which gives 120. The total is 107 workers. These numbers need a load test.

*API fleet and database writes*

- If one instance handles 2,500 notifications per second, the burst needs 80 instances at full load. At 60% load it needs 134. Losing one of three zones without passing 60% needs 134 x 1.5 = 201.
- A burst arrives in seconds and new instances take minutes. I therefore keep the API fleet at burst size and scale only the workers.
- Accepting the burst needs 200,000 writes per second of 1 KB each. Delivery adds two small writes per message, so 75,000 x 2 = 150,000 per second. The total is 350,000 writes per second at peak.
- On DynamoDB, one 1 KB write is one write unit and one partition takes about 1,000 per second. The accept table therefore needs at least 200 warm partitions before the burst. DynamoDB rounds each write up to the next 1 KB. Requests average 1 KB, so many cost two units, and I would plan for up to 400 partitions. I would confirm account quotas and pre-warm the table.

*Queue partitions*

With SQS standard queues, I do not choose partitions for throughput. I choose the number of queues, which deep dive 3 sets at 16 for each channel and priority, or 144 in total. If the interviewer wants a partitioned log such as Kafka, the partition count matters, because it caps how many consumers can work.

- I assume that a consumer keeps up to 100 provider calls open for each partition. It commits only up to the oldest unfinished message.
- Each channel and tier must be able to use the whole channel capacity when the other tiers are empty. Email needs 7,500 / 100 = 75 partitions, push needs 3,000 / 100 = 30 and SMS needs 2,250 / 100 = 23.
- I round up to 96, 48 and 32 partitions. With three tiers, that is (96 + 48 + 32) x 3 = 528 partitions.
- A consumer that handles one message at a time would need 7,500 email partitions. That is why the calls must overlap.
- The busiest topic in the burst is bulk email, at 200,000 x 50% x 50% = 50,000 writes per second. Over 96 partitions, that is about 520 per second each.
- The partition key is the notification ID. A tenant ID as the key would put one large tenant on one partition.

**API:**

```
POST /v1/notifications
Authorization: <tenant credential>
Idempotency-Key: order-81-shipped          (required, chosen by the caller)
{
  "channel": "push",                       email | sms | push
  "priority": "standard",                  critical | standard | bulk
  "recipient": {"user_id": "u77"},         or an address or phone number
  "template_id": "order_shipped_v3",
  "variables": {"order": "81"},
  "expires_at": null
}

202 {"notification_id": "n1", "status": "ACCEPTED"}
400 invalid request           409 same key with a different body
429 tenant limit, with Retry-After
503 service overloaded for this priority, with Retry-After

POST /v1/notifications:batch    up to 100 items, with one result per item
GET  /v1/notifications/{id}     current status and attempts
POST /v1/status-webhooks        registers a signed callback for status events
```

- **Promise of 202:** The request is stored in more than one zone. It does not say that the message has been sent.
- **Tenant identity:** The tenant comes from the credential and never from the body.
- **Lost response:** A caller that gets no answer must retry with the same key. The client library does this with backoff and jitter.
- **Who may use critical:** Critical has its own small quota for each tenant. Otherwise every tenant would mark every message critical.

**Data model:**

| Store | Key | Main fields | Reason |
|---|---|---|---|
| `notification` (DynamoDB) | `notification_id` = hash(tenant, idempotency key) | request hash, channel, priority, recipient reference, template ID, variables, accepted_at, delete_after | One conditional insert removes duplicates and stores the request. |
| `delivery` (DynamoDB) | `notification_id` | state, attempt count, lease owner, lease expiry, provider message ID, last error | Small and frequent updates stay away from the request record. |
| `tenant_config` (DynamoDB, cached) | `tenant_id` | accept limits, delivery limits, weights, status | It is read on every request, so instances cache it for about 30 seconds. |
| `suppression` (DynamoDB) | tenant + channel + address hash | reason, time | Workers check opt-outs and hard bounces just before sending. |
| Rate buckets (Redis) | tenant + channel | tokens, last refill | The data is short-lived and can be rebuilt. |
| Status events (object storage) | date + tenant | full event | It serves audits, tenant reports and billing. |

The hashed ID spreads writes evenly, so a large tenant does not create a hot partition. Records stay for 7 days, and that is also the period in which a repeated key is recognized.

States move in one direction, except for the retry loop:

```
QUEUED -> SENDING -> SENT -> DELIVERED or BOUNCED   (from provider callbacks)
             |  ^
             v  |
         RETRY_WAIT -> FAILED (dead-letter queue)
QUEUED -> SUPPRESSED (opt-out)     QUEUED -> EXPIRED (only if the tenant set it)
```

A missing `delivery` row means QUEUED, so the accept path does not need a second write.

**Architecture:**

```
 callers
    |
    v
 [Load balancer] -> [Notification API, stateless] <-> [Redis token buckets]
                          |  1. check accept limit [R1] and overload level
                          |  2. one conditional insert [I1]
                          |  3. return 202
                          v
                  [notification table] --change stream--> [Relay]
                                                             |
                 one queue group per channel and priority    v
        +----------------------+----------------------+----------------------+
        | email: crit|std|bulk | SMS: crit|std|bulk   | push: crit|std|bulk  |
        +----------+-----------+----------+-----------+----------+-----------+
                   v                      v                      v
            [Email workers]         [SMS workers]          [Push workers]
                   |  check opt-out, take tokens [R2], claim [I2], call provider [I3]
                   v                      v                      v
             email provider         SMS provider          push provider
                   |                      |                      |
                   +---- receipts and bounces -> [Callback API] -+
                                          |
     [delivery table] <- results <--------+-------> [Status events] -> webhooks, archive

 Side paths: retry with delay | overflow queue per throttled tenant | dead-letter queue
             sweeper that finds accepted records with no progress
```

- **Duplicate checks:** `[I1]` is the caller's idempotency key, `[I2]` is the worker's claim by notification ID, and `[I3]` is the request ID sent to the provider.
- **Rate limits:** `[R1]` is the accept limit at the API, and `[R2]` is the delivery token bucket at the workers.

1. The API authenticates the tenant, checks the limits and inserts the record. A repeated key returns the earlier ID.
2. The table's change stream works as the outbox. The relay reads each insert and publishes it to the right queue. It moves its checkpoint only after the queue confirms.
3. A worker checks opt-outs, takes the rate tokens, claims the message and calls the provider.
4. The worker records the result and then deletes the queue message.

I choose SQS standard queues. Each message needs its own acknowledgment and its own retry delay, and SQS gives both. One slow message also does not block the messages behind it.

**Deep dives:**

*1. No accepted message is lost*

The dangerous design writes to the database and then to the queue inside the request. A crash between the two writes leaves an accepted record that nobody delivers. With the change stream, the request makes one write and the relay handles the publish.

- **Relay crash:** The relay restarts from its checkpoint. It may publish a message twice, and the worker handles that.
- **Queue outage:** The API can still accept requests, because the records wait in the stream. DynamoDB Streams keeps changes for 24 hours, so a longer outage needs the sweeper.
- **Sweeper:** Every minute, it looks for accepted records that have made no progress past the target of their tier. It publishes them again. It finds them through sparse time buckets split over many shards, because a full scan would be too large. This index adds writes that the estimate above leaves out, so I would measure its cost.
- **Worker crash:** The queue message becomes visible again after its timeout, because workers delete it only after they save the result.

*2. Duplicate requests and duplicate deliveries*

Duplicates come from two places, and each has its own check.

- **Caller retry:** The insert succeeds only if the ID does not exist. If it exists and the request hash matches, the API returns the first ID. If the hash differs, it returns 409.
- **Queue redelivery:** The worker claims the message with a conditional update that sets SENDING and a 60-second lease. If the state is SENT or any final state, the worker deletes the queue message. If another worker holds a valid lease, it tries again later.

One gap remains. The provider may accept the message just before the worker crashes. The next worker sees an expired lease and cannot know the result. It first asks the provider by our ID, if the provider supports that. Otherwise it sends again with the same provider request ID. The recipient may see a duplicate, and strict at-least-once delivery requires this choice. No design can give exactly-once delivery across a provider that does not remove duplicates.

*3. Tenant limits and fairness*

There are two limits, because they protect different things.

| Limit | Place | Protects | Above the limit |
|---|---|---|---|
| Accept limit | API | Our storage and queues | Return 429 with Retry-After. |
| Delivery limit | Workers | Provider quota and other tenants | Wait and send later. |

Both use a token bucket. It refills at rate `r` and holds at most `b` tokens, so a tenant can send at most `b + r x t` messages in `t` seconds. An atomic Redis script does the refill and the take.

One Redis call for each notification would need 200,000 calls per second, and one large tenant would overload one key. Each instance therefore leases a block of tokens, such as 100 ms of its share. The central bucket subtracts the whole block first, so the total never passes the limit. The cost is that an idle instance can waste a few tokens.

A limit alone does not give fairness. If tenant A fills a shared queue, tenant B waits behind it even when A is throttled. I use three steps:

1. Each channel and priority has 16 queues, and each tenant maps to 2 of them. A noisy tenant then affects few others. This makes 3 x 3 x 16 = 144 queues.
2. A worker that finds no tenant token does not sleep with the message. It publishes the message to an overflow queue for that tenant and then deletes the original. A throttle does not count as a failed attempt.
3. A pacer drains each overflow queue at the tenant's delivery rate. While the overflow queue is not empty, the relay sends that tenant's new messages straight to it.

SQS also offers fair queues that use a tenant ID as the message group. I would test that feature first, because it could replace step 1.

*4. Priority and backpressure*

Workers take critical first, then standard, then bulk. A small reserved share stops bulk from starving. The provider quota has the same reservation, because a free worker is useless when bulk has used up the SMS quota.

Autoscaling follows the age of the oldest message and the backlog for each worker. It stops at the provider's quota, since more workers cannot pass that limit. When the queues grow anyway, the API pushes back in steps:

| Level | Trigger | Action |
|---|---|---|
| 1 | The projected bulk wait passes 30 minutes | Slow bulk and alert the team. |
| 2 | The projected bulk wait passes 1 hour | Reject new bulk with 503 and Retry-After. |
| 3 | Standard passes its 5-minute target | Reject new standard for the affected channel. |
| 4 | Critical is at risk | Send all shared capacity to critical and page the on-call engineer. |

The projected wait adds the time already lost to an outage, the time left in a planned burst, and the drain time. The drain time is the work ahead of a new message divided by the rate its tier receives after the burst. Without this rule, the small bulk share during a planned burst would trigger level 2 within a few minutes. A burst is planned to last 5 minutes, and one that runs longer counts as having 5 more minutes left. In the burst in the Scale section, the projected bulk wait rises from about 300 seconds to at most 750 seconds, so no level is triggered. A new bulk message at the end of the burst really waits about 150 + 30 million / 50,000 = 750 seconds. The service rejects only new requests. It never drops work that it has accepted.

*5. Retries*

- **Permanent errors:** An invalid address or an opt-out goes straight to a final state. A hard bounce also adds the address to the suppression list.
- **Temporary errors:** Timeouts, 5xx answers and provider throttling are retried. The wait is random between 0 and min(15 minutes, 1 second x 2^attempt). The random part stops all messages from returning at once.
- **Exhausted messages:** After 24 hours, the message moves to the dead-letter queue and the tenant sees FAILED. An operator can fix the cause and replay it at a controlled rate under the same ID. A critical message gets an alert after 1 minute instead of a day.
- **Circuit breaker:** When most calls to a provider fail, workers stop calling it and send a few test calls. Waiting messages do not use up attempts.

If a share `e` of calls fails for a short time, each message needs 1 / (1 - e) calls on average. The capacity factor of 1.5 is used up when `e` reaches one third. That point is a good alert threshold.

*6. The two-minute explanation*

Practice saying this aloud.

"At-least-once means that we prefer to send twice over losing a message. A caller can lose our response, so it sends the request again. A queue can deliver one message to two workers. A worker can also crash after the provider accepts the message and before it records that. Every one of these cases repeats work on purpose.

So each step needs a stable key. The caller chooses an idempotency key, and we build the notification ID from the tenant and that key. A conditional insert stops the second request. A worker claims the ID with a lease before it sends, and it skips an ID that is already finished. We also pass the ID to the provider, in case it removes duplicates. Without that last step, a crash at the wrong moment still sends twice.

For retries, the worker first sorts the error. A bad address is permanent, so it goes to a final state at once. A timeout or a 5xx answer is temporary, so the worker waits with exponential backoff and jitter. The attempt count lives in the delivery record, so it survives a republish. After 24 hours, the worker moves the message to the dead-letter queue and marks it FAILED. The queue also has its own redrive rule with a high receive count, which catches a message that keeps crashing workers. An operator fixes the cause and replays the message under the same ID, so the duplicate checks still apply."

One detail matters on replay. A FAILED record is a final state, so the replay tool must reset it to RETRY_WAIT with a conditional update before it publishes the message.

**Trade-offs:**

| Decision | Chosen | Alternative | When the alternative wins |
|---|---|---|---|
| Accept path | One database write and a change stream | Write to a Kafka or Kinesis log first and index later | The log is cheaper at very high volume. Status reads then lag, and duplicate keys need another check. |
| Queue | SQS | Kafka | Kafka suits replay, ordering and many readers. Retry delays and slow messages are harder, because a partition moves in order. |
| Limit store | Leased tokens from Redis | A Redis call for each message | The direct call is simpler and is fine at low volume. |
| Overload | Accept, delay and then reject by tier | Reject early | Early rejection suits callers that can switch to another path. |
| Duplicates | Send again when the result is unknown | Mark as failed and do not resend | At-most-once suits messages where a duplicate causes harm. |
| API fleet | Always sized for the burst | Autoscaling | Autoscaling is cheaper when bursts build slowly. |
| Isolation | Shared queues with overflow queues | A queue for every tenant | Separate queues suit a small number of large tenants. |

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Redis is down | Limits cannot be shared | Each instance uses a fixed local share of the limit. The service does not open without limits. |
| Accept table is slow or throttled | The accept latency rises | The API returns 503 fast, and callers retry with the same key. |
| Relay is behind | Critical delivery slows although the queues look empty | Alert on stream age. Scale the relay by shard. |
| Provider is down | One channel builds a backlog | The breaker opens. Critical moves to a second provider. |
| One message always crashes a worker | It returns again and again | The claim counts each attempt, so the message reaches the dead-letter queue. |
| A zone is lost | A third of the instances go away | The fleet has room for this loss, and the stores span three zones. |
| A bad deployment | Duplicates or errors rise | Release to one worker cell first and roll back on the duplicate or error rate. |

*Metrics to watch*

- **Accept path:** Watch p50 and p99 latency, accepted rate, and the 429 and 503 rates by tenant.
- **Queues:** Watch the oldest message age and projected wait by channel and priority. Age is better than depth, because it can be compared with the target.
- **Delivery:** Watch time from acceptance to handoff, provider errors, retry rate, dead-letter size and unused provider quota.
- **Correctness:** Every hour, compare accepted IDs with IDs that have a final or active state. Any record without progress is a page. Also track sends that followed an expired lease, because they estimate the duplicate rate.

*Alerts*

- Page when critical handoff burns its error budget quickly, when the accept error rate passes 1% for 5 minutes, or when the correctness check finds a lost record.
- Open a ticket when bulk is late or the dead-letter queue grows slowly.
- Compare the duplicate rate and each provider's failure rate with their normal levels.

*Privacy and safety:* Encrypt recipient data and message variables. Keep message bodies and codes out of logs and traces. Sign the status webhooks. Check opt-outs at send time, because a message may wait for minutes after it is accepted.

**Follow-ups:**

1. **Crash after the provider accepts:** The lease expires and another worker takes the message. It looks up the earlier send if the provider allows that. Otherwise it sends again with the same ID, so the recipient may see a duplicate.
2. **One tenant sends 40% of traffic:** The tenant gets its own queues, workers and provider quota, which form a separate cell. Its limit then protects its own cell, and other tenants no longer share a queue with it.
3. **Email is down for 30 minutes:** The API keeps accepting. The backlog is 25,000 x 1,800 = 45 million messages. Spare email capacity is 12,500 per second, so it clears in 3,600 seconds. Critical email uses the second provider. If critical also waited for email, critical and standard would clear 22.5 million messages at a net 25,000 per second, which takes 15 minutes. The oldest bulk message therefore waits at most about 45 minutes, inside its 1-hour target. Standard misses its 5-minute target, so level 3 rejects new standard email until the provider recovers, or the tenant accepts late delivery by contract. An outage of more than about 40 minutes also breaks the bulk target.
4. **One message to 50 million recipients:** Add a campaign endpoint that takes an audience reference. A fan-out job reads the audience in pages and creates notifications with the ID hash(campaign, recipient). A restart then creates no duplicates. At 10,000 per second, it finishes in 5,000 seconds, or about 83 minutes. The pace comes from spare bulk capacity.
5. **Messages in order:** I would offer order only within a key, such as one recipient on one channel. A FIFO queue with that key as the message group provides it. A failing message then blocks its key, so the tenant must choose a skip rule. A sequence number that lets the app ignore old updates is often enough.
6. **Two regions:** Give each tenant a home region, so each idempotency key is checked in one place. Replicate the records to the second region. After a failover, the last few seconds may be missing there, and some messages may be sent twice. Strict no-loss across regions needs a write to both regions before the 202, and that raises latency.
7. **Test for loss:** Run a load test at 200,000 per second against fake providers that log every ID. Kill relays and workers, and add timeouts after the provider accepts. Then check that the accepted IDs equal the IDs that were received or failed visibly. Any missing ID fails the test, and the repeated IDs give the duplicate rate.

**Practice tasks from the report:**

- **Sketch the path:** Draw the diagram in the Architecture section from memory, with the `[I]` and `[R]` marks.
- **Two minutes on duplicates and retries:** Use deep dive 6.
- **Partitions and workers:** Use the Scale section. The short form is 107 workers, 144 SQS queues or 528 log partitions, and a 25-minute drain after the burst.

**What a strong answer shows at each level:**

| Level | What the interviewer should see |
|---|---|
| SDE I | The candidate separates accept from delivery with a queue. The API has an ID, and failed sends are retried and then moved to a dead-letter queue. |
| SDE II (the reported level) | The candidate sets numbers when the interviewer gives none. The design explains the gap between the database and the queue, idempotency in both places, a token bucket for each tenant, backoff with jitter, and the main metrics. |
| SDE III | The candidate calculates the backlog and the time to clear, and shows that critical traffic is safe. The design separates limits from fairness, treats provider quota as the real bottleneck, and says why a duplicate can still happen. |
| Principal | The candidate defines cells, region strategy, cost for each tier and the contract with tenants. The plan includes a staged first version and proof that nothing is lost. |

**Common mistakes:** Many candidates call the provider inside the request. Others claim exactly-once delivery, scale workers past the provider's quota, or let a throttled tenant hold a shared queue. Waiting for the interviewer to supply numbers also costs time in this round.
